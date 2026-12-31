"""Provider failures are logged with safe metadata only, never with request content."""

import logging
import re
import traceback
from pathlib import Path

import httpx
import pytest

from src.evidence import RetrievedEvidence
from src.graph.workflow import TriageWorkflow
from src.llm.base import LLMRequest
from src.llm.cache import SQLiteLLMCache
from src.llm.external import ExternalProvider
from src.llm.mock import MockProvider
from src.llm.router import ProviderRouter

TICKET = "SENTINEL-TICKET my card ending 4242 was stolen"
PROMPT = "SENTINEL-PROMPT classify the ticket"
CANDIDATE = "SENTINEL-CANDIDATE draft reply"
EVIDENCE = "SENTINEL-EVIDENCE earlier customer message"
API_KEY = "SENTINEL-KEY-sk-123456"
ENDPOINT_TOKEN = "SENTINEL-URL-TOKEN"
ENDPOINT = f"https://llm.example.test/v1/{ENDPOINT_TOKEN}"
SECRETS = (TICKET, PROMPT, CANDIDATE, EVIDENCE, API_KEY, ENDPOINT_TOKEN, "SENTINEL")
ROUTER_LOGGER = "src.llm.router"


def raise_connect_error(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError(f"{request.url} {request.headers} {request.content!r}")


def raise_timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout(f"{request.url} {request.headers} {request.content!r}")


def echo_unauthorized(request: httpx.Request) -> httpx.Response:
    return httpx.Response(401, text=f"{request.headers} {request.content!r}")


def echo_invalid_json(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, text=f"not json {request.content!r}")


FAILURES = [
    (raise_connect_error, "ConnectError"),
    (raise_timeout, "ReadTimeout"),
    (echo_unauthorized, "HTTPStatusError"),
    (echo_invalid_json, "JSONDecodeError"),
]


def build_router(tmp_path: Path, handler, max_retries: int = 0) -> ProviderRouter:
    external = ExternalProvider(
        endpoint=ENDPOINT,
        api_key=API_KEY,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    return ProviderRouter(
        providers={"external": external, "mock": MockProvider()},
        priority=["external", "mock"],
        cache=SQLiteLLMCache(tmp_path / "cache.sqlite3", ttl_seconds=60),
        max_retries=max_retries,
        backoff_seconds=0,
    )


def sensitive_request() -> LLMRequest:
    return LLMRequest(
        task="classify_intent",
        workflow_instructions=PROMPT,
        user_ticket=TICKET,
        candidate_response=CANDIDATE,
        evidence=(
            RetrievedEvidence(
                reference_id="case-1",
                message=EVIDENCE,
                intent="other",
                response=EVIDENCE,
                source="test",
                score=0.5,
                created_at=None,
                metadata={},
            ),
        ),
        model="general",
        request_id="req-123",
    )


def router_records(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.name == ROUTER_LOGGER]


def everything_in(record: logging.LogRecord) -> str:
    """All a handler could emit: message, raw attributes and any traceback."""
    parts = [record.getMessage(), repr(record.__dict__)]
    if record.exc_info:
        parts.append("".join(traceback.format_exception(*record.exc_info)))
    return "\n".join(parts)


@pytest.mark.parametrize(("handler", "error_class"), FAILURES)
def test_each_failed_attempt_logs_safe_metadata(tmp_path, caplog, handler, error_class) -> None:
    caplog.set_level(logging.DEBUG)

    result = build_router(tmp_path, handler, max_retries=1).generate(
        sensitive_request(), preferred_provider="external"
    )

    assert result.provider == "mock"
    records = router_records(caplog)
    assert [record.levelno for record in records] == [logging.WARNING] * 2
    for attempt, record in enumerate(records, start=1):
        assert re.fullmatch(
            rf"llm_provider_error provider=external error_class={error_class} "
            rf"attempt={attempt} duration_ms=\d+\.\d request_id=req-123",
            record.getMessage(),
        )


@pytest.mark.parametrize(("handler", "error_class"), FAILURES)
def test_request_content_and_keys_are_never_logged(tmp_path, caplog, handler, error_class) -> None:
    caplog.set_level(logging.DEBUG)

    build_router(tmp_path, handler, max_retries=1).generate(
        sensitive_request(), preferred_provider="external"
    )

    records = router_records(caplog)
    assert records
    for record in records:
        assert record.exc_info is None and record.stack_info is None
        assert not [secret for secret in SECRETS if secret in everything_in(record)]
    # Every other logger too (httpx names the endpoint URL at INFO, which is off by default).
    for record in caplog.records:
        content = everything_in(record)
        assert not [s for s in (TICKET, PROMPT, CANDIDATE, EVIDENCE, API_KEY) if s in content]


def test_success_logs_no_provider_error(tmp_path, caplog) -> None:
    caplog.set_level(logging.DEBUG)

    build_router(tmp_path, raise_timeout).generate(sensitive_request(), preferred_provider="mock")

    assert router_records(caplog) == []


class NoCases:
    def search(self, query: str, top_k: int, intent: str | None = None) -> list:
        return []


def test_workflow_errors_share_one_request_id_per_triage(tmp_path, caplog) -> None:
    caplog.set_level(logging.DEBUG)
    route = ("external", "general")
    workflow = TriageWorkflow(
        build_router(tmp_path, echo_unauthorized),
        NoCases(),
        task_routes={
            task: route for task in ("classify_intent", "detect_urgency", "generate_response")
        },
    )

    results = [workflow.run(TICKET, top_k=1) for _ in range(2)]

    ids = [
        re.search(r"request_id=([0-9a-f]{32})$", record.getMessage()).group(1)
        for record in router_records(caplog)
    ]
    assert len(ids) == 6
    assert len(set(ids[:3])) == len(set(ids[3:])) == 1
    assert ids[0] != ids[3]
    prompts = Path(__file__).resolve().parents[1] / "prompts"
    prompt_lines = [
        line
        for path in prompts.glob("*.md")
        for line in path.read_text(encoding="utf-8").splitlines()
        if len(line) > 20
    ]
    assert prompt_lines
    for record in caplog.records:
        content = everything_in(record)
        assert not [text for text in (TICKET, API_KEY, *prompt_lines) if text in content]
    for result in results:
        assert result["next_action"] == "manual_review"
        assert result["verified_proposals"] == []


def test_request_id_is_not_sent_to_the_provider_or_cached_on(tmp_path) -> None:
    bodies: list[bytes] = []

    def succeed(request: httpx.Request) -> httpx.Response:
        bodies.append(request.content)
        return httpx.Response(200, json={"text": "{}"})

    router = build_router(tmp_path, succeed)
    first = LLMRequest("classify_intent", PROMPT, TICKET, "general", request_id="req-one")
    second = LLMRequest("classify_intent", PROMPT, TICKET, "general", request_id="req-two")

    assert router.generate(first, preferred_provider="external").cached is False
    assert router.generate(second, preferred_provider="external").cached is True
    assert len(bodies) == 1
    assert b"req-one" not in bodies[0]

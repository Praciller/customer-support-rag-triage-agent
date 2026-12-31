# Runbook

## Health checks

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/ready
Invoke-RestMethod http://localhost:8000/dataset-info
Invoke-RestMethod http://localhost:8000/provider-health
```

`/health` confirms process liveness and reports dependencies. `/ready` returns 503 until the demo
index is complete.

## Common failures

### Readiness remains 503

Inspect the `index.error_category` field from `/health`. Verify the fixture path is readable, the
Qdrant target is writable/reachable, and `QDRANT_VECTOR_SIZE` matches the embedding model.

### Free host exits while loading embeddings

Confirm `EMBEDDING_PROVIDER=onnx`, `EMBEDDING_BATCH_SIZE=8`, CPU-only requirements, and the
27-record fixture. A 512 MB host may still be insufficient; use a larger genuinely free CPU tier or
keep the demo local rather than enabling billing.

### Frontend reports API errors

Check `/ready`, `VITE_API_URL`, and `CORS_ORIGINS`. Same-container production uses a blank
`VITE_API_URL`; local Compose uses `http://localhost:8000`.

### Evaluation artifact unavailable

Run `python -m src.evaluation.evaluate_triage` with demo/mock mode, then confirm
`reports/evaluation/results.json` exists and `EVAL_OUTPUT_PATH` points to it.

### Triage responses are degraded

Each failed provider attempt writes one warning to the API log:

```text
llm_provider_error provider=external error_class=ReadTimeout attempt=1 duration_ms=30001.2 request_id=<id>
```

`request_id` is generated per triage run and is the same for all of its provider calls. It is not
returned to the client. The line leaves out the exception message on purpose, because that text can
contain the ticket, prompt, endpoint URL, or key. Do not put a credential in `EXTERNAL_LLM_URL`:
the HTTP client logs that URL if its own logger is set to INFO.

### Rate limited

Respect `Retry-After`. Limits reset in memory and are lost on restart. Do not raise public limits
without reviewing host capacity.

## Verification sequence

1. Run Ruff and backend tests.
2. Run ESLint, Vitest, and the frontend production build.
3. Run deterministic evaluation.
4. Build/start Compose and wait for `/ready`.
5. Smoke test triage, search, evaluation, and blocked ingestion.
6. Load the UI at desktop and mobile widths; confirm no browser console errors.

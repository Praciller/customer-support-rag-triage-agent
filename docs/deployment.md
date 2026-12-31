# Deployment

## Render release snapshot

Deployed December 27 and verified December 29, 2026. PR [#121](https://github.com/Praciller/customer-support-rag-triage-agent/pull/121) merged to `main` at `bf9a8942cb05f892661d11256b5b8c5b068f34a0` on December 27, 2026 at 17:50:52 ICT (10:50:52 UTC). Render then received two owner-triggered manual deployments from that same commit. Both services were live at the read-only verification on December 29. Their Auto Deploy setting remains **off** by owner decision.

| Service | Public URL | Render deployment | Source SHA | Trigger | Verified status |
| --- | --- | --- | --- | --- | --- |
| Frontend | [customer-support-rag-triage-agent.onrender.com](https://customer-support-rag-triage-agent.onrender.com/) | `dep-dcoet7t6e07s73ajjucg` | `bf9a8942cb05f892661d11256b5b8c5b068f34a0` | Manual, started 17:55:27 ICT | Live |
| API | [customer-support-rag-triage-api.onrender.com](https://customer-support-rag-triage-api.onrender.com/) | `dep-dcoetutckfvc738gk990` | `bf9a8942cb05f892661d11256b5b8c5b068f34a0` | Manual, started 17:56:59 ICT | Live |

The API reports version **2.0.0**. Both `POST /triage` and `POST /answer` require the `X-ResolveOps-API-Version: 2` request header at runtime. Missing or unsupported versions receive HTTP 426 before the workflow runs. OpenAPI currently marks this header parameter as optional because the handler accepts a missing value before the application version gate rejects it. The public [`/openapi.json`](https://customer-support-rag-triage-api.onrender.com/openapi.json) lists HTTP 426 for both routes. The v2 contract keeps similar-case retrieval separate from approved policy; this demo has no approved policy source, so proposals are withheld and routed to human review.

### Read-only production evidence

On December 29, 2026, bounded public GET checks returned HTTP 200 for the frontend root and API `/health`, `/ready`, `/openapi.json`, `/eval/results`, `/dataset-info`, and `/provider-health`. Readiness reported `status=ok` and demo mode. The dataset endpoint reported 27 synthetic Banking77-derived demo records and an available index. Provider health reported mock generation, ONNX embeddings, an in-memory Qdrant index, external inference disabled, and public ingestion disabled. No production POST, ingestion, or external provider request was made for this documentation review. Runtime version rejection is established by the release source and API tests; this review did not send a production POST.

The served [`/eval/results`](https://customer-support-rag-triage-api.onrender.com/eval/results) response was compared with `reports/evaluation/results.json` and matched the report's evaluation mode, dataset, retrieval, classification, policy-review, runtime-workflow, mock-mode, and recommendation fields. It is a deterministic report generated at `2026-11-14T19:50:27.40255+07:00`, not a new hosted evaluation. It covers 8 synthetic tickets and a 27-record corpus. Retrieval scores are Precision@5 **0.375**, Recall@5 **0.625**, MRR **0.771**, and nDCG@5 **0.611**. Intent accuracy and macro F1 are **1.0**; urgency accuracy is **1.0** on the same small fixture. Policy counters are structural routing checks: no approved policy 8/8, manual-review routes 8/8, proposals withheld 10/10, verified proposals 0. They do not establish semantic policy correctness. Reported P50/P95 of 6.065/10.522 ms are local workflow measurements, not hosted latency.

The deployed Qdrant index is in memory and is rebuilt from the bounded demo fixture after a restart. Cold starts can delay availability; the November 22, 2026 probe recorded an initial wait exceeding 15 seconds and a subsequent readiness response at 20.13 seconds. That observation is historical and is not a latency target or SLA. The December 29 Render check found no queued or building deployment in the returned service histories.

The observed release order was frontend first (finished 17:55:53 ICT), then API (finished 17:59:18 ICT), both on the exact same source SHA. The coordinated release plan does not claim zero downtime. Since v1 clients receive 426 from the v2 API, any external consumer must support the version header before using this deployment. No complete inventory of external consumers is established by this public demo check.

Verify the public deployment with read-only GETs to [`/ready`](https://customer-support-rag-triage-api.onrender.com/ready), [`/openapi.json`](https://customer-support-rag-triage-api.onrender.com/openapi.json), and [`/eval/results`](https://customer-support-rag-triage-api.onrender.com/eval/results). GitHub `main` may move beyond the pinned deployment SHA: a documentation-only merge does not trigger Render and does not require a production redeploy. A later application release remains a separate, coordinated manual deployment. The release's [PR checks](https://github.com/Praciller/customer-support-rag-triage-agent/actions/runs/51630814034) and [post-merge main CI](https://github.com/Praciller/customer-support-rag-triage-agent/actions/runs/52097480467) passed all five jobs.

## Historical Render snapshot — October 25, 2026 ICT (superseded by PR #121)

- **Frontend:** https://customer-support-rag-triage-agent.onrender.com/
- **API:** https://customer-support-rag-triage-api.onrender.com/ready
- **Evaluation:** https://customer-support-rag-triage-api.onrender.com/eval/results
- **Historical source:** GitHub `main` SHA `a45a9abaae2881bbf14133f981c317206fa7e65c` ([5/5 post-merge CI](https://github.com/Praciller/customer-support-rag-triage-agent/actions/runs/40120551076)). This is not the current Render revision.
- **Deployment:** existing Render free API, `EMBEDDING_PROVIDER=onnx`, `QDRANT_MODE=memory`, synthetic/demo mock routing, public ingestion disabled; 27/27 indexed, seven-stage grounded synthetic triage and anonymous ingestion HTTP 403 verified live.
- **Evaluation:** the API serves the committed eight-case synthetic ONNX report generated on October 24, 2026. Scores do **not** measure real-customer accuracy or live Render latency.

The Render memory index is ephemeral, so restarts/cold starts re-index the demo. Memory headroom is narrow on the free tier; do not silently upgrade to paid resources. See [the full Render evidence guide](render-free-onnx-demo-evaluation.md).

## Docker Compose

```powershell
docker compose up --build
```

The command requires no `.env` file. Compose defaults to demo/mock mode, blocks public ingestion,
loads pinned ONNX BGE-small on CPU, starts Qdrant, waits for `/ready`, and then starts the React console.

```powershell
Invoke-RestMethod http://localhost:8000/ready
Invoke-RestMethod http://localhost:8000/triage -Method Post `
  -ContentType application/json -Headers @{"X-ResolveOps-API-Version"="2"} `
  -Body '{"message":"My card has not arrived","top_k":5}'
```

## Hugging Face Spaces CPU — historical Space, release on hold

Legacy Hugging Face Space (not the current recommended demo): https://pracill-customer-support-rag-triage-agent.hf.space/

This Space still has the old revision described below; newer GitHub/Render security fixes have **not** been deployed to it. Do not call it the current secure production version. Updates require an authorized owner-scoped publisher and independent verification of no-charge existing Docker Space rebuild eligibility. See [the manual release gate](hf-existing-space-manual-release.md) and [Issue #89](https://github.com/Praciller/customer-support-rag-triage-agent/issues/89).

`Dockerfile.hf` is the canonical single-container image. It builds the React app, installs only
production Python dependencies, serves UI and API from FastAPI on port 7860, uses a non-root user,
and writes embedded Qdrant/SQLite data under `/tmp`.

Repository-side verification:

```powershell
docker build -f Dockerfile.hf -t support-rag-hf .
docker run --rm -p 7860:7860 support-rag-hf
```

For a **repeatable pinned-ONNX image smoke**, run
[`scripts/verify_local_onnx.py`](../scripts/verify_local_onnx.py)
after starting the container; CI also builds the exact reviewed Docker bundle and
runs the real ONNX 27-record / seven-node synthetic smoke with blocking installed-image vulnerability audits. This does **not** authorize deployment to Hugging Face. Older FastEmbed-specific evidence remains [historical](local-fastembed-smoke-20261024.md).

The existing Docker Space runs on `cpu-basic`. No secret is required for demo mode. An HF Space
deployment was only considered verified after the live UI loaded, `/ready` returned 200, and a live
deterministic triage request returned seven trace nodes. Those historical HF checks are separate
from the current Render v2 verification above.

### Historical Hugging Face verification — September 5, 2026

- GitHub source SHA: `11df5035e3f4f96b78b21f5c1d993bb6d6deaaba`.
- Current Space revision: `a2661562ff1a2a7b7f15e4b9145cb007c98444a5`.
- Previous healthy rollback revision: `255b7272544c9222e1fde5351598779049615162`.
- Bundle SHA256: `86eeb7f69fede2be2d2f7ba3cf65a98feb24e18e3fb6b0f484737ed8de9ab123`.
- `/ready`: HTTP 200, demo mode active, 27 indexed records ready; hardware `cpu-basic`.
- Triage: HTTP 200, 3 retrieval matches, grounded score 0.86, 7/7 trace nodes, `ask_for_order_id`, no fallback or degraded state.
- Public ingestion: HTTP 403.
- Evaluation: deterministic fixture, 8 labeled tickets, Precision@5 37.5%, Recall@5 62.5%, MRR 0.771, nDCG@5 0.611, with the explicit not-production-SLA limitation.
- Browser: live HF UI verified at 1440px and 390px without page overflow; mobile hierarchy passed; no application console or page errors.

Rollback with `git revert a2661562ff1a2a7b7f15e4b9145cb007c98444a5` followed by `git push origin main`; do not force-push.

Historical verification — July 26, 2026 at 14:43 ICT:

- GitHub governed release: `ac196bddb75527f5d719ca5bbb0775b30700ff49`.
- GitHub synchronized revision, including the mobile Evaluation containment fix:
  `81baa5f727da21e9cd1577ebc4131ace2fbf2b37`.
- Previous Space revision: `1c83ba447b23ff61a0f686816176e580e83ba0a0`.
- Final Space revision: `255b7272544c9222e1fde5351598779049615162`.
- `/ready`: HTTP 200, demo mode active, 27 indexed records ready.
- Triage: 3 retrieval matches, 7/7 trace nodes, grounded score 0.86, `ask_for_order_id`, no fallback
  or degraded state.
- Public ingestion: HTTP 403.
- Evaluation: Precision@5 37.5% (38% displayed), Recall@5 62.5% (63% displayed), MRR 0.771, and
  nDCG@5 0.611 from 8 labeled tickets.
- Browser: 1440-pixel desktop and 390-pixel mobile passed without page-level overflow; the console
  reported no warnings or errors.

This is a single-ticket deployment smoke result, separate from the deterministic evaluation report.

### GitHub and Space synchronization

Before a release, run the non-deploying public-Space preflight in
[`scripts/verify_live_space.py`](../scripts/verify_live_space.py) and consult
[`docs/live-space-preflight-20261023.md`](live-space-preflight-20261023.md).
The preflight records **current Space health and revision only**; it does not
establish a reviewed GitHub source SHA to live-image mapping.

The Space is a separate Hugging Face Git repository and is updated manually; pushing GitHub does
not rebuild it automatically. `Dockerfile.hf` is the canonical source build. The verified Space
pull requests used `deploy/huggingface/Dockerfile.bundle` plus an `app.tar.gz` generated from exact,
reviewed GitHub squash commits. A reproducible bundle after committing is:

```powershell
git archive --format=tar.gz --output=app.tar.gz HEAD src frontend prompts data/demo data/eval reports/evaluation requirements.production.txt requirements.production.lock
```

Upload `app.tar.gz` with `deploy/huggingface/Dockerfile.bundle` renamed to `Dockerfile`, or clone the
Space and copy the GitHub repository with `Dockerfile.hf` renamed to `Dockerfile`.

## Resource controls

- 27-record startup fixture; no full dataset download.
- Pinned ONNX BGE-small embeddings with bounded batch size (current GitHub and Render demo).
- CPU-only production dependencies; no CUDA packages.
- No paid database, vector service, or LLM required.
- Embedded Qdrant and SQLite are ephemeral on free hosts unless persistent storage is added.

Free hosts can still exceed RAM or cold-start limits while loading the embedding model. Do not
claim a live deployment from a successful image build alone.


## Local Compose isolation

Compose is a development/review deployment rather than an internet-facing production configuration.
Its React, API, and Qdrant host ports are explicitly bound to `127.0.0.1`, so they are
accessible from the local machine but not published on every network interface. The
unused host-side Qdrant gRPC port (6334) is not exposed; the API still reaches Qdrant
over Compose's private service network. The checked-in `data` and `reports` mounts
are read-only in this review deployment. Ingestion in this configuration is intentionally
disabled; an authorized writable ingestion deployment needs its own explicit data volume.

The API image runs as non-root UID 10001 and owns its internal SQLite/cache
directories. Its HOME/XDG cache path is `/home/appuser/.cache`, mounted from the named
`model_cache` volume. The previous root-owned `huggingface_cache` volume is no longer
referenced; do not remove old Docker volumes until their contents are reviewed.

GitHub Actions also builds this Docker image, checks the numeric UID and writable cache,
and performs a key-free API smoke against in-memory Qdrant and hashing embeddings with
read-only fixture mounts. This isolated smoke does not exercise the FastEmbed model download,
Compose networking, or the external Qdrant service. These defaults are not substitutes for authentication, TLS, network
policies, or a hardened multi-tenant production deployment.

Run `docker compose config --quiet` before building to validate Compose syntax.


## Pinned-ONNX image lineage — October 24, 2026 (retained by the current Render runtime)

The verified GitHub and Render release removes FastEmbed from both production Docker
recipes and uses the **same Qdrant BGE-small quantized ONNX model**, pinned
at revision `aa8f8b060edb00e03bfdd08813a2949946c8ba55`.
This supersedes the **local release-candidate** FastEmbed instructions above;
the earlier public Space remains the historical FastEmbed build until a
separate authorized deployment is verified.

The verified production-image CI enforces a strict, exception-free Python dependency
audit. The prior Pillow exception baseline was removed, not waived. The latest
pinned-ONNX regression covers 27 synthetic records, 8 evaluation queries and
retrieval top-5 ranking, documented in [the ONNX security review](onnx-bge-security-candidate-20261024.md).

For a new **local** ONNX release-image verification:

```powershell
docker build -f Dockerfile.hf -t csrta-onnx-review .
docker run --rm --name csrta-onnx-review -p 127.0.0.1:17860:7860 csrta-onnx-review
# In another terminal, only when /ready is ready:
python scripts/verify_local_onnx.py
```

The verifier sends only synthetic data, checks strict provider/trace/policy-review
contracts, and checks unauthenticated ingestion returns 403. Do **not** use
this as proof of the installed image dependency versions, human accessibility
review, production Hugging Face provenance or rollback. No paid build or
deployment is authorized by these commands.

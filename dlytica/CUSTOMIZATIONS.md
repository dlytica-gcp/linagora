# DLytica changes to OpenRAG, and what happens to each on 2.3.7

The running DocuContext OpenRAG (namespace `openrag` on sc-test, serving docucontext.dlytica.com) is
upstream **1.1.8** plus our changes, shipped as `quay.io/dlytica_dev/linagora-openrag:v0.2.0-chatfix`
with a patched `entrypoint.sh` mounted over the image's. The full diff against upstream 1.1.8 is
`patches-1.1.8/all-changes-vs-upstream-1.1.8.diff` (36 files).

| Change on 1.1.8 | On 2.3.7 |
|---|---|
| **Legacy Nepali fonts → Unicode** (`legacy_fonts.py`, hooked into the PyMuPDF loader): Preeti-style Devanagari fonts in NRB/bank PDFs become real Unicode text | **Port.** Upstream has nothing like it. Same hook in the 2.3.7 PDF parser worker. |
| **Prompts** (`prompts-1.1.8/`): chunk contextualizer that pins entity, statement and fiscal year; query contextualizer for English, Nepali and romanized Nepali; system prompt | **Keep, no code.** Load them as named prompts in 2.3.7's Prompt Library (`POST /prompts`), set as default. |
| Chat token-limit check only on direct-LLM calls ("chatfix") | Covered: 2.3.7 reworked the token budget in `api/routers/user/chat.py`. Drop. |
| OIDC sign-in (`components/auth/*`, `routers/auth.py`, migration `f5b6c918f741`) | Covered: upstream `services/auth/oidc_client.py`. Configure it against Keycloak. Drop ours. |
| `max_completion_tokens` for newer OpenAI models | Covered upstream. Drop. |
| Embedding batching under the OpenAI request caps | Covered (`EMBEDDER_BATCH_SIZE`). Drop. |
| Retries with backoff for Marker / Docling / Whisper / VLM | Covered (`*_max_task_retry` in config). Drop. |
| Workspaces, file quota, document relationships migrations | Covered upstream. Drop. |
| Retrieval logging (`_log_retrieved`) | Covered: retrieval trace (`include_retrieval_trace`, admin). Drop. |
| Patched `entrypoint.sh` (uv sync, no Ray uv hook, CWD for relative prompt paths) | Not needed: 2.3.7 image has its own entrypoint and the chart runs it. Re-check if Ray uv errors appear. |
| `routers/indexer.py`: `FORBIDDEN_CHARS_IN_FILE_ID = {"/"}` | Check 2.3.7's file-id rules against DocuContext's ids (DocuContext only sends `[A-Za-z0-9._-]`). |

Runtime settings carried over (rag-env): LLM `llama70b` at voir-brain, reranker `qwen3-reranker-4b`
(provider openai) at voir-brain `/reranker`, embedder BGE-M3 on `voir-embedder.voir`, VLM and image
captioning off, contextual retrieval off, `SAVE_UPLOADED_FILES=true`.


## DataNature SSO and Atlas governance (Dec 2026)

- `infra/charts/openrag-stack/values-dlytica-oidc.yaml` turns on OpenRAG's built-in OIDC
  against the DataNature Keycloak realm (client `openrag`), with an ingress for the admin UI.
  People are matched by Keycloak `sub`; unknown ones get a non-admin user on first sign-in.
- Library access is **not** managed in OpenRAG. DataNature Atlas holds it (the `libraries`
  control on data roles) and copies it into OpenRAG memberships keyed by the same `sub`:
  read → viewer, contribute → editor, manage → owner (datanature-paas-base
  `middleware/atlas_core/openrag_sync.py`). Edit access in Atlas, not in OpenRAG's UI; a
  change made in OpenRAG for a Keycloak user is reverted at the next sync.
- Service tokens (DocuContext app, Voir's DocuContext MCP) keep working in OIDC mode.

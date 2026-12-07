#!/bin/bash
# Patched entrypoint:
#  1. `uv sync` from /app (where pyproject.toml and uv.lock live) to build
#     the venv. This avoids Ray's uv-runtime-env hook entirely because we
#     never invoke `uv run`.
#  2. Run the actual app with CWD=/app/openrag so relative paths in
#     conf/config.yaml (e.g. `prompts_dir: ../prompts/example1`) resolve
#     to /app/prompts/example1 as the original image expected.
#  3. Invoke the venv's python directly so Ray sees a regular Python
#     process and skips the uv hook.

set -e

# --- 1. Build/refresh venv at /app ---
cd /app
if [[ ! -x /app/.venv/bin/python ]]; then
  uv sync --no-dev --frozen
fi

# --- 2. Optionally load shared env file ---
if [[ -n "${SHARED_ENV}" && -f "${SHARED_ENV}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${SHARED_ENV}"
  set +a
fi

# --- 3. Defensive: make sure no inherited Ray hook gets invoked. Ray reads
# RAY_RUNTIME_ENV_HOOK as a "module.callable" path; if it's set to any value
# (including ""), Ray tries to load it. We want it unset entirely so Ray
# falls back to its built-in no-op path. Same goes for uv markers that
# would mislead the uv-runtime-env hook into thinking we're in `uv run`.
unset RAY_RUNTIME_ENV_HOOK UV_RUN_RECURSION_DEPTH UV_PROJECT_ENVIRONMENT

# --- 4. Switch to source dir for runtime so relative paths in config resolve.
cd /app/openrag

if [[ "${ENABLE_RAY_SERVE}" == "true" ]]; then
  echo "🔁 Starting with Ray Serve..."
  exec /app/.venv/bin/python api.py
else
  echo "🚀 Starting with Uvicorn..."
  exec /app/.venv/bin/python -m uvicorn api:app \
    --host 0.0.0.0 \
    --port "${APP_iPORT:-8080}" \
    --reload \
    --workers "${API_NUM_WORKERS:-1}"
fi

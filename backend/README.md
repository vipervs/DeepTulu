## DR-Tulu Backend (local MLX setup)

This backend exposes the DR-Tulu research agent (FastAPI + MCP tools) and can be paired with any OpenAI-compatible LLM server. The instructions below target Apple's **MLX 8-bit** build of DR-Tulu so the full agent can run on a 16 GB M2 MacBook Pro.

---

### 1. Install Python deps

```bash
cd backend
uv sync
```

`uv` creates/updates `.venv` and installs the FastAPI service plus `dr-agent`.

---

### 2. Install MLX tooling and download the model

```bash
python -m pip install --upgrade mlx-lm
python -m mlx_lm.download --model Plurigrid/DR-Tulu-8B-MLX-8bit
```

> The download command caches the 8-bit weights in `~/.cache/mlx_lm`. You can pass `--revision main` or `--hf-token` if you need to pin versions or use a private token.

---

### 3. Launch the MLX OpenAI-style server

Run this in a separate terminal to expose an OpenAI-compatible API on `http://127.0.0.1:8009`:

```bash
python -m mlx_lm.serve \
  --model Plurigrid/DR-Tulu-8B-MLX-8bit \
  --host 127.0.0.1 \
  --port 8009 \
  --max-context-length 32000 \
  --max-batch-size 1
```

Leave the server running; the backend will call it via LiteLLM. (MLX does not require an API key, so you can keep `LLM_API_KEY` empty.)

---

### 4. Configure the backend

```bash
cp env.example .env
```

Edit `.env` and set:

```
LLM_MODEL_NAME=Plurigrid/DR-Tulu-8B-MLX-8bit
LLM_BASE_URL=http://127.0.0.1:8009
LLM_API_KEY=

SERPER_API_KEY=...   # search tool
S2_API_KEY=...       # Semantic Scholar
JINA_API_KEY=...     # browse tool fallback
```

> Legacy `OLLAMA_*` variables still work, but the new `LLM_*` keys are the preferred way to point at MLX, Ollama, or remote vLLM servers.

---

### 5. Run the agent backend

```bash
uv run main.py
```

This starts FastAPI on `http://localhost:8000`, spawns the MCP tool server (port `8001` by default), and streams responses to the frontend via `/research`.

---

### 6. Verifying tool calls

1. Start the frontend (`npm install && npm run dev` from `frontend/`).
2. Ask a question (e.g., “Summarize major breakthroughs in gene therapy reported in 2024.”).
3. Watch the Live Feed; you should see `google_search`, `snippet_search`, and `browse_webpage` tool entries once the MLX model emits `<call_tool>` blocks.

If you don’t see tool calls:

- Confirm the MLX server log shows incoming requests.
- Ensure `LLM_BASE_URL` matches the hostname/port and does **not** include `/v1` (the backend appends it automatically).
- Restart the backend after changing `.env`.

---

### Debugging the MLX pipeline

- Set `LLM_DEBUG=true` in `.env` to print the prompt preview, tool-call markup, and SSE events. Logs appear in the backend terminal with the prefix `[LLM]` / `[SSE]` / `[MCP]`.
- Adjust `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, and `LLM_TIMEOUT` if the MLX server struggles with long contexts.
- Control global verbosity via `BACKEND_LOG_LEVEL=DEBUG` (default `INFO`).
- If LiteLLM reports connection errors, check that the MLX server is still running on `127.0.0.1:8009/v1` and that no firewall is blocking the local port.

That’s it—you now have the full DR-Tulu tool stack running locally on the MLX 8-bit model.


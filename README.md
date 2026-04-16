---
title: V2 Production AGI
emoji: 🧠
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
---

# V2 Production AGI

A production-ready agent scaffold with:

- persistent memory
- intent planning
- safe tool execution
- local fallback reasoning
- optional OpenAI-compatible LLM support
- FastAPI web UI + JSON API

## Run locally

```bash
pip install -r requirements.txt
uvicorn api.server:app --host 0.0.0.0 --port 7860
```

Open:

- `http://localhost:7860/` for the web UI
- `http://localhost:7860/docs` for the API docs
- `http://localhost:7860/health` for health checks

## Optional environment variables

- `LLM_API_URL`: OpenAI-compatible `/v1/chat/completions` endpoint
- `LLM_API_KEY`: bearer token for the endpoint
- `LLM_MODEL`: model name to send to the API
- `DATA_DIR`: persistent storage directory
- `APP_NAME`: display name
- `MAX_MEMORY_ITEMS`: limit for recent memory context

## Deploy on Hugging Face Spaces

Use **Docker** as the Space SDK, then push this repository.

## Deploy on GitHub

Push the repository to GitHub as-is. A GitHub Actions CI workflow runs tests on each push.

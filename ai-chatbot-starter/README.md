# Local AI Chatbot Starter — Python

A small, provider-configurable AI chatbot built with Python's standard library and a static browser UI. It calls an OpenAI-compatible Chat Completions endpoint while keeping the provider key on the local Python server.

## Features

- Python `ThreadingHTTPServer` backend; no Python package dependencies.
- OpenAI-compatible provider adapter configured using environment variables.
- Browser chat interface with session-only conversation history.
- API key stays on the server; it is never sent to browser JavaScript.
- Input validation, message-count and body-size limits, fixed server-owned system prompt.
- HTTPS required for remote providers; plain HTTP is allowed only for localhost model servers.
- Security headers, no chat persistence, no request-body logging, and local-only bind by default.

## Requirements

- Python 3.10 or newer
- An API key for your selected provider, or a compatible local model server such as LM Studio

## Run locally (PowerShell)

```powershell
$env:AI_API_KEY="your-key"
$env:AI_API_BASE_URL="https://api.openai.com/v1"
$env:AI_MODEL="gpt-4o-mini"
python app.py
```

Open `http://127.0.0.1:8765`. For an OpenAI-compatible local server, configure `AI_API_BASE_URL` to its localhost `/v1` endpoint and set `AI_MODEL` to a model it serves. A key may not be required by some local servers; set a placeholder value if the adapter requires a non-empty key.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## API

`POST /api/chat`

```json
{
  "messages": [
    {"role": "user", "content": "Explain dependency injection."}
  ]
}
```

The endpoint returns `{ "answer": "..." }`. Browser-supplied `system` messages are rejected; the system prompt is controlled by the server.

## Security and deployment boundaries

- This starter is intended for local development and portfolio demonstration. The server binds to `127.0.0.1` by default.
- Do not expose it to the public internet as-is. A public deployment needs authentication, TLS, rate limiting, quotas, request monitoring, secret management and abuse controls.
- Never commit API keys, `.env` files, private prompts, or customer conversations.
- The UI retains chat turns only in page memory. Clearing or closing the page removes that in-memory history; the server does not persist it.
- Provider requests are external: prompts are sent to the provider configured by the server. Review that provider's data-handling policy before using sensitive information.
- This is a starter implementation, not an enterprise-ready multi-user service.

## Author

Sanju · https://github.com/sanjayselvam-alt

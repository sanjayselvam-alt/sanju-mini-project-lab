# Rust AI Chatbot — RAG + model-provider adapter

**Author:** Sanju  
**Version:** 1.0.0  
**Language:** Rust  
**Web framework:** Axum  
**Live preview:** deployed separately when the Render service is provisioned.

A small, production-minded learning project that demonstrates a Rust HTTP chat server, a local TF-IDF-style retriever, and an optional OpenAI-compatible Chat Completions adapter.

## What works

- Responsive chat interface served by the Rust backend.
- Offline preview mode that retrieves relevant sections from the bundled knowledge notes.
- Lexical TF-IDF-style scoring over Rust, HTTP, SQL, Python, RAG and model-security notes.
- Optional OpenAI-compatible model integration, including compatible local Ollama endpoints.
- Server-side provider key; it is never returned to the browser.
- A separate chat access key is required before model mode can start, so a public endpoint cannot silently expose a billable provider.
- Request validation: only user/assistant roles, a maximum of 12 messages, 4,000 characters per message and a bounded JSON body.
- Provider timeout, explicit CORS origins, no chat persistence and no request-body logging.
- Unit tests for retrieval, input validation, and access-key comparison.

## Run locally

Requirements: stable Rust toolchain and Cargo.

```bash
cargo test
cargo run
```

Open http://127.0.0.1:8787.

The default `CHAT_MODE=demo` requires no provider account or API key. It returns retrieved local notes and clearly labels itself as retrieval-only, not a generative model.

## Connect a model provider

Set these variables on the server. Never put them in frontend JavaScript or commit them:

| Variable | Example | Purpose |
|---|---|---|
| `CHAT_MODE` | `openai_compatible` | Enables model calls |
| `AI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible API base URL |
| `AI_MODEL` | Provider model ID | Model name sent to provider |
| `AI_API_KEY` | Secret value | Provider credential; optional for local Ollama |
| `CHAT_ACCESS_KEY` | Random value, 24+ chars | Protects the public chat endpoint |
| `ALLOWED_ORIGINS` | Comma-separated exact origins | CORS allowlist |
| `HOST` | `127.0.0.1` | Bind host |
| `PORT` | `8787` | Bind port; Render supplies this automatically |

PowerShell example for a local Ollama-compatible endpoint:

```powershell
$env:CHAT_MODE="openai_compatible"
$env:AI_BASE_URL="http://127.0.0.1:11434/v1"
$env:AI_MODEL="llama3.2"
$env:CHAT_ACCESS_KEY="use-a-random-secret-of-at-least-24-characters"
cargo run
```

For a remote provider use HTTPS, add its key as a server environment secret, and keep the separate chat access key private. If you enable model mode on a public host, configure both keys in the hosting dashboard. Do not share either key in the repository or public issue tracker.

## API

- `GET /api/health` — liveness probe.
- `GET /api/config` — public mode metadata; never returns provider credentials.
- `POST /api/chat` — accepts a bounded conversation array and returns `answer`, `mode`, and retrieved `sources`.

Example:

```json
{
  "messages": [
    { "role": "user", "content": "Explain Rust ownership." }
  ]
}
```

## Test and release checks

```bash
cargo fmt --all -- --check
cargo test
cargo clippy --all-targets -- -D warnings
cargo build --release
```

The GitHub Actions workflow runs these checks for this project. The CI result is the authoritative compile/test verification.

## Design and safety boundaries

- The bundled TF-IDF-style retrieval is a small lexical baseline, not a trained ML model and not semantic embedding search.
- Generative answers require a configured external or locally hosted model provider.
- No fine-tuning or model training is performed.
- Conversations are in-memory in the browser only; the server has no chat database.
- Provider prompts leave the app server when model mode is enabled. Review provider privacy and data-retention terms before sending sensitive information.
- Public model mode requires a separate access key. It is not a full authentication system, abuse-prevention platform, or multi-tenant service.
- No medical, financial, legal, or safety-critical advice should be used without independent verification.

## Author

Sanju · https://github.com/sanjayselvam-alt

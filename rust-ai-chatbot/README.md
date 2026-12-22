# Sanju AI — Rust AI/ML Chatbot

**Author:** Sanju  
**Version:** 2.0.0  
**Primary language:** Rust  
**HTTP framework:** Axum  
**Project type:** Retrieval-augmented generation (RAG) chat application  
**Live chatbot:** https://sanju-rust-ai-chatbot.onrender.com  
**Hosting:** Render Free web service, Singapore region; configured to route model calls through the CHIMK gateway

Sanju AI is a Rust-based personal-assistant chatbot with a local retrieval baseline, optional vector-embedding search, and a generative model route through CHIMK. The Windows PC companion is a planned separate application and is not yet implemented or paired. The hosted website cannot currently access the local computer.

## Capabilities

- **Rust backend:** Axum, Tokio, Reqwest, Serde and Tower HTTP.
- **Local knowledge retrieval:** BM25 ranking over the bundled Markdown knowledge base. This is the default, offline, zero-provider-cost search mode.
- **Semantic retrieval (optional):** sends knowledge sections and the current question to an OpenAI-compatible embeddings endpoint; cosine similarity ranks the closest passages.
- **Generative chat (optional):** sends bounded conversation history and retrieved context to an OpenAI-compatible chat-completions endpoint.
- **Provider flexibility:** supports OpenAI-compatible hosted APIs and local servers such as Ollama when the selected models expose the compatible endpoints.
- **In-memory embedding cache:** knowledge vectors are created lazily and cached for the lifetime of the process; they are not written to disk.
- **Responsive web UI:** served by the Rust application itself.
- **Server-side secrets:** provider credentials are never returned through the public configuration endpoint or embedded in browser files.
- **Defensive request handling:** strict message roles, 12-message history, 4,000 characters per message, 12,000 total conversation characters, a 32 KB JSON body limit, explicit CORS origins and a 180-second upstream timeout with a 15-second connection timeout.
- **Abuse controls:** instance-wide sliding-window chat throttling (30 requests/minute by default, configurable from 1 to 600) and a four-request concurrency cap.
- **Access gate:** a separate 24-character minimum chat key is required whenever generation or provider-backed embeddings are enabled; remote HTTPS providers must also have a server-side `AI_API_KEY`.
- **Response hardening:** provider chat responses are capped at 1 MiB, embedding responses at 8 MiB, and browser framing is denied by security headers/CSP.
- **Privacy by default:** chat history exists in browser memory only; the backend does not persist conversations or log request bodies.

## AI modes and honest boundaries

| Configuration | Retrieval | Answer generation | Provider required |
|---|---|---|---|
| Default demo | Local BM25 keyword ranking | Returns retrieved source passages | No |
| Demo + embedding model | Semantic vector search | Returns retrieved source passages | Embedding endpoint |
| Model mode | BM25 by default, semantic when configured | Generative model response grounded with retrieved context | Chat-completions endpoint |

The default BM25 search is a classical information-retrieval algorithm, not a trained neural model. Semantic mode uses vectors produced by the configured embedding model. Model mode uses a separately configured language model for answer generation. This repository does not train, fine-tune, or ship a neural network, and it does not claim offline generative AI.

## Personal assistant and PC companion status

Sanju AI is being extended toward a secure Windows personal assistant. Read the [Personal Assistant & PC Companion specification](docs/PERSONAL_ASSISTANT_SPEC.md) for the architecture, personal context, workflows, device-pairing plan, permission matrix, privacy rules, and 24/7 limitations.

**Current state — important:** the deployed Sanju AI website is still a chatbot. It does not have local desktop-control tools and cannot access your PC's files, applications, clipboard, screen or processes. No Windows companion is installed or paired by this repository change. The UI displays this state intentionally.

The future companion must be a separate visible Windows tray application running as the signed-in user. It should connect outbound over TLS to a dedicated authenticated device gateway, start with zero folder permissions, and use a local policy broker. It must not expose an arbitrary remote shell, read password stores or browser tokens, scan all drives, record the screen/microphone in the background, or perform destructive/external actions without approval. The current CHIMK text completion endpoint must never be treated as a PC command endpoint.

### 24/7 limitation

The existing Render Free web services are suitable for a demo, not guaranteed 24/7 use. Render Free services can spin down after 15 minutes of inactivity, restart, and lose local files; Free Postgres expires after 30 days and does not include backups. The connected CHIMK Free database was observed with an expiry of **16 January 2027**. Export/migrate persistent data before that date. See [Render Free instance limits](https://render.com/docs/free) and the [Render spin-down explanation](https://render.com/articles/do-render-apps-sleep-or-have-cold-starts).

The local Windows companion can run while the PC is powered on, awake, signed in and connected. PC tasks pause while it is offline. Guaranteed remote cloud availability requires reliable always-on compute and persistent storage; do not create paid resources without explicit approval. A local model may reduce dependence on cloud inference if the PC hardware supports it.

## Run locally

Requirements: stable Rust toolchain and Cargo.

    cd rust-ai-chatbot
    cargo fmt --all
    cargo test
    cargo run

Open http://127.0.0.1:8787.

The default demo mode and blank AI_EMBEDDING_MODEL use local BM25 only. No model account, GPU, API key, or separate frontend server is required.

## Enable semantic embedding search

Set the embedding model and access key in the server environment. Leave CHAT_MODE=demo to return retrieved passages without generated answers.

| Variable | Example | Purpose |
|---|---|---|
| AI_BASE_URL | https://api.openai.com/v1 | OpenAI-compatible API base |
| AI_EMBEDDING_MODEL | Provider's embedding model ID | Enables semantic vector retrieval |
| AI_API_KEY | Secret value | Provider credential, if required |
| CHAT_ACCESS_KEY | Random secret, 24+ characters | Protects the endpoint that calls the provider |

The embedding provider must support POST /embeddings and return indexed vectors in the OpenAI-compatible response shape. Knowledge passages are embedded once per running process and cached in memory; each chat question is embedded on demand. A process restart clears this cache and causes the knowledge passages to be embedded again.

## Enable generative AI chat

Set the following on the server. Choose model IDs supported by your provider; the values below are examples, not universal model names.

    CHAT_MODE=openai_compatible
    AI_BASE_URL=https://api.openai.com/v1
    AI_MODEL=your-chat-model
    AI_EMBEDDING_MODEL=your-embedding-model
    AI_API_KEY=your-provider-secret
    CHAT_ACCESS_KEY=replace-with-a-random-secret-of-at-least-24-characters
    ALLOWED_ORIGINS=https://your-approved-frontend.example
    HOST=0.0.0.0
    PORT=8787

To use lexical retrieval with a generative model, leave AI_EMBEDDING_MODEL blank. To use semantic retrieval with a generative model, configure both model IDs. The same provider base URL and credential are used for embeddings and chat completions.

### Run Sanju AI through your local CHIMK + Ollama gateway

For the fully local setup, first start the [CHIMK Ollama stack](https://github.com/sanjayselvam-alt/chimk-ai-agent#free-local-ai-on-windows-ollama--qwen3-4b) on the same Windows PC and pull `qwen3:4b`. This makes the request path:

```text
Sanju AI (localhost:8787)
  → CHIMK gateway (localhost:8000)
  → Ollama (private Docker network)
  → Qwen3 4B running on this PC
```

In a new PowerShell window, from `rust-ai-chatbot`, configure Sanju AI to call that local CHIMK gateway:

```powershell
$env:CHAT_MODE = "openai_compatible"
$env:AI_BASE_URL = "http://127.0.0.1:8000/api/v1"
$env:AI_MODEL = "ollama/qwen3:4b"
$env:AI_EMBEDDING_MODEL = ""
$env:AI_API_KEY = "copy the local CHIMK_SERVICE_API_KEY value from CHIMK .env"
$env:CHAT_ACCESS_KEY = "set a separate random secret of at least 24 characters"
$env:ALLOWED_ORIGINS = "http://127.0.0.1:8787,http://localhost:8787"
cargo run --release
```

Open `http://127.0.0.1:8787` and enter the separate `CHAT_ACCESS_KEY` in the access-key field. Leave `AI_EMBEDDING_MODEL` blank to keep retrieval on local BM25; the answer generation still uses Qwen3 through CHIMK.

A successful response reports `generation_status=generated`. `local_fallback` means Sanju could not reach the CHIMK/Ollama route and returned local notes instead. The CHIMK service key and Sanju chat access key are different secrets. Keep them in local environment variables only; never paste them into ChatGPT, the browser source, or GitHub.

This setup uses no Pollinations, Gemini, OpenAI, or other hosted inference API. The first model/image downloads need internet, but prompts and model inference stay on the same PC after setup. The existing Render apps remain unchanged and cannot access this local model.

## Environment reference

Copy .env.example as a local reference and set values in your shell or hosting provider. The application reads environment variables directly; it does not load a .env file itself.

- CHAT_MODE: demo or openai_compatible.
- AI_BASE_URL: provider's API base URL.
- AI_MODEL: chat-completions model ID.
- AI_EMBEDDING_MODEL: optional embedding model ID; blank means BM25.
- AI_API_KEY: provider secret; required for remote HTTPS providers; optional for local unauthenticated services.
- CHAT_ACCESS_KEY: at least 24 characters when any provider call is enabled.
- CHAT_RATE_LIMIT_PER_MINUTE: instance-wide request budget per 60-second window; defaults to 30 and must be 1-600. Four chat requests can be processed concurrently per instance.
- ALLOWED_ORIGINS: comma-separated exact origins allowed by CORS.
- HOST: bind address; use 0.0.0.0 for container hosting.
- PORT: listen port; hosting platforms commonly inject this value.

Remote providers must use HTTPS. Plain HTTP is accepted only for localhost/loopback.

## API

- GET /api/health — health probe.
- GET /api/config — public mode and retrieval metadata; never returns secrets.
- POST /api/chat — accepts a bounded conversation and returns answer, mode, retrieval, and sources.

Example request:

    {
      "messages": [
        { "role": "user", "content": "Explain Rust ownership." }
      ]
    }

## Verification

    cargo fmt --all -- --check
    cargo test
    cargo clippy --all-targets -- -D warnings
    cargo build --release

The test suite includes HTTP-level checks against the real Axum routes, a local mock OpenAI-compatible chat server, access-key enforcement, public-config secret checks, CORS preflight, rate limiting, and sanitized upstream failures. No live provider key or paid API call is needed for these tests.

GitHub Actions runs formatting, tests, Clippy, and an optimized release build for this project. The workflow result is the authoritative compile verification.

## Deployment notes

The Rust server is deployed at https://sanju-rust-ai-chatbot.onrender.com. It uses CHAT_MODE=openai_compatible and calls the protected CHIMK gateway at https://chimk-ai-live-xmte.onrender.com/api/v1. The existing Sanju route AI_MODEL=pollinations/openai-fast is retained; CHIMK maps that legacy alias to its configured Pollinations model.

The previous CHIMK provider used the legacy text.pollinations.ai/openai endpoint without authentication. CHIMK now uses the current OpenAI-compatible endpoint https://gen.pollinations.ai/v1/chat/completions with a server-side Pollinations secret key. Sanju's AI_API_KEY remains only the private CHIMK gateway bearer credential; the Pollinations key must never be placed in this repository, the browser, or Sanju's environment.

The default free model is community/YoannDev90/vercel-nemotron-3.5-lightning:free. The catalogue lists it at zero model price, but API requests still require an authenticated Pollinations secret key and positive Quest or paid balance. It is a best-effort community model, not an SLA-backed or guaranteed always-free service.

Sanju AI now has an explicit local BM25 fallback. When the hosted model or semantic retrieval fails, the API returns source passages from the local knowledge base with generation_status=local_fallback and a notice that the content is not an LLM-generated answer. The UI labels this state as Local fallback · BM25. Demo mode reports generation_status=local_retrieval; successful provider responses report generated.

For the live generative path, set POLLINATIONS_API_KEY (an sk_ secret key) and POLLINATIONS_MODEL on the CHIMK Render service Environment page. Keep CHIMK_SERVICE_API_KEY on CHIMK and AI_API_KEY on Sanju as separate, private bridge credentials. Never paste either secret into chat or commit it.

GitHub Pages only hosts static files and cannot run the Axum process. For a separate container host, build from this directory using the included Dockerfile. Set HOST=0.0.0.0, let the platform provide PORT, and keep the gateway secret and UI chat access key in the host's secret environment settings. Start with CHAT_MODE=demo for a no-provider-cost local retrieval deployment.

Render Free services can sleep after 15 minutes without inbound traffic and take around a minute to wake. The increased client timeout accommodates a cold start but does not make the service always-on.

Do not enable provider-backed mode on a public service without setting a strong CHAT_ACCESS_KEY and a restrictive ALLOWED_ORIGINS value.

## CHIMK provider bridge

The current bridge contract, exact Render variable mapping, request/response example, authentication boundary, privacy notes and verification checklist are documented in [CHIMK_PROVIDER.md](CHIMK_PROVIDER.md).

## Privacy and limitations

- In default demo mode, user messages are matched against bundled notes locally; no external AI service is contacted.
- In semantic mode, the question and bundled knowledge passages are sent to the configured embedding provider. Document vectors are cached only in process memory.
- In generative mode, the conversation and retrieved context are sent to the configured chat provider.
- Conversations are not stored by this application. Refreshing the page clears browser-side history.
- Provider retention, training, and privacy practices are controlled by the provider; review its terms before sending sensitive data.
- The access key is a simple shared gate, not user accounts or identity management. The built-in rate limiter is instance-wide, resets on process restart, and is not a substitute for per-user quotas, distributed rate limiting, DDoS protection, or a production abuse-monitoring service.
- Retrieval scores are similarity/relevance estimates, not proof that a source is correct.
- Do not use generated answers as the sole basis for medical, financial, legal, or safety-critical decisions.

## Author

Sanju · https://github.com/sanjayselvam-alt

# Sanju AI ↔ CHIMK provider setup

**Updated:** 18 December 2026  
**Model route:** `pollinations/openai-fast`  
**Provider credential:** none required for this fallback  
**Verification:** adapter and gateway mock tests are included; a real upstream completion still needs verification after deployment.

## Architecture

1. The browser sends a message to Sanju AI's `POST /api/chat` with the separate `CHAT_ACCESS_KEY`.
2. Sanju AI retrieves up to three local knowledge passages with BM25.
3. Sanju AI sends the conversation and retrieved context to CHIMK.
4. CHIMK validates the private service bearer key and routes `pollinations/openai-fast` to Pollinations' anonymous OpenAI-compatible endpoint.
5. CHIMK returns `choices[0].message.content` to Sanju AI.

```text
Browser → Sanju AI /api/chat → local BM25 → CHIMK /api/v1/chat/completions → Pollinations anonymous text API
```

## Current Render settings

| Setting | Value / purpose |
|---|---|
| Sanju AI | https://sanju-rust-ai-chatbot.onrender.com |
| CHIMK | https://chimk-ai-live-xmte.onrender.com |
| `CHAT_MODE` | `openai_compatible` |
| `AI_BASE_URL` | `https://chimk-ai-live-xmte.onrender.com/api/v1` |
| `AI_MODEL` | `pollinations/openai-fast` |
| `AI_API_KEY` | Private CHIMK gateway bearer credential used by Sanju |
| `CHAT_ACCESS_KEY` | Separate Sanju UI access key |
| `AI_EMBEDDING_MODEL` | Blank; local BM25 retrieval |

No Google provider key is required for this fallback. Optional Gemini/OpenAI/Anthropic credentials belong only in CHIMK Render if those providers are selected later.

## Pollinations endpoint

CHIMK sends an OpenAI-compatible request to `POST https://text.pollinations.ai/openai` with `model`, `messages` and `stream: false`. The adapter deliberately sends no Authorization header. The chosen model is `openai-fast`, listed in the legacy model catalogue as an anonymous-tier text model.

The newer `gen.pollinations.ai` API is separate and requires a key. This integration uses the legacy anonymous hostname; do not switch to the new host without configuring a key.

## Privacy and reliability

Chat messages and retrieved knowledge snippets leave CHIMK and are sent to a third-party anonymous inference endpoint. No-key access does not mean local or confidential processing. Do not send credentials, personal secrets, sensitive records or confidential work content through this path. Review provider policies before sending non-public information.

The anonymous endpoint is shared, best-effort and may be rate-limited or become unavailable without notice. It has no SLA. Use it for non-sensitive demo traffic only; otherwise add a server-side provider credential or use BM25 retrieval-only mode.

## Verification checklist

- [x] Sanju AI is configured for OpenAI-compatible mode and CHIMK as its base URL.
- [x] CHIMK gateway is protected by a private service bearer key.
- [x] CHIMK implements `pollinations/` routing without a provider secret.
- [x] Unit tests check the anonymous payload and verify no upstream Authorization header is sent.
- [x] CHIMK Render deployment is live and its public health endpoint responds.
- [x] Sanju AI Render deployment is live and its provider configuration reports OpenAI-compatible mode with access-key gating.
- [x] Sanju AI's configured model route is `pollinations/openai-fast`.
- [ ] Send a real test prompt through Sanju AI and verify an upstream-generated response. This still requires an authenticated UI test; mock tests and health checks do not prove a real provider completion.

A mock CI pass and healthy endpoint do not prove third-party generation works.


## User-facing integration

The Sanju AI header now identifies the CHIMK connection when generative mode is enabled. The browser continues to call only Sanju AI; the CHIMK bearer credential stays between the two servers. Sanju AI also adds an HSTS response header so browsers remember HTTPS for the hosted service.

## Transport and storage protection

The CHIMK application now requires TLS for remote PostgreSQL connections. The managed Render Postgres service provides AES-256 encryption at rest; Render documents TLS for external database connections and optional TLS for internal connections. The database is on Render Free and expires on 16 January 2027; do not use it as permanent storage.
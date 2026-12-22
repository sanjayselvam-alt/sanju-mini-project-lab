# Sanju AI ↔ CHIMK provider setup

**Updated:** 22 December 2026
**Sanju route alias:** pollinations/openai-fast
**Default upstream model:** community/YoannDev90/vercel-nemotron-3.5-lightning:free
**Upstream:** authenticated Pollinations Gen API
**Fallback:** local BM25 retrieval, explicitly labelled as non-generated

## Architecture

1. The browser sends a bounded message to Sanju AI's POST /api/chat with the separate CHAT_ACCESS_KEY.
2. Sanju AI retrieves up to three local knowledge passages with BM25.
3. Sanju AI sends the conversation and retrieved context to CHIMK through its private server-to-server bearer key.
4. CHIMK calls the authenticated Pollinations Gen API with a server-side POLLINATIONS_API_KEY.
5. CHIMK returns the OpenAI-compatible completion to Sanju AI.
6. If the hosted generation request fails, Sanju returns local BM25 passages with a clear fallback notice instead of pretending that a model generated the answer.

```text
Browser → Sanju AI /api/chat → local BM25 → CHIMK /api/v1/chat/completions
        → gen.pollinations.ai/v1/chat/completions → CHIMK → Sanju AI
```

## Current Render settings

| Setting | Value / purpose |
|---|---|
| Sanju AI | https://sanju-rust-ai-chatbot.onrender.com |
| CHIMK | https://chimk-ai-live-xmte.onrender.com |
| CHAT_MODE | openai_compatible |
| AI_BASE_URL | https://chimk-ai-live-xmte.onrender.com/api/v1 |
| AI_MODEL | pollinations/openai-fast (legacy alias retained by CHIMK) |
| AI_API_KEY | Private CHIMK gateway bearer credential used by Sanju |
| CHAT_ACCESS_KEY | Separate Sanju UI access key |
| AI_EMBEDDING_MODEL | Blank; local BM25 retrieval |
| CHIMK POLLINATIONS_API_KEY | Secret Pollinations key with sk_ prefix |
| CHIMK POLLINATIONS_MODEL | community/YoannDev90/vercel-nemotron-3.5-lightning:free |

No Pollinations secret is required in the Sanju service. Sanju authenticates only to CHIMK; CHIMK authenticates separately to Pollinations.

## Pollinations API

Use POST https://gen.pollinations.ai/v1/chat/completions with Authorization: Bearer sk_... and an OpenAI-compatible JSON request. Do not call the old text.pollinations.ai/openai endpoint. Do not use a Pollinations App Key (pk_...) as a generation secret.

The default model above is currently listed as zero-price by Pollinations. Zero model price does not mean anonymous access: the API still requires a secret key and positive Quest or paid balance. Model availability and limits are controlled by Pollinations and can change. This is a demo-grade, best-effort upstream, not an SLA.

Official references:
- https://gen.pollinations.ai/docs/tag/text/POST/v1/chat/completions
- https://gen.pollinations.ai/docs/tag/authentication
- https://gen.pollinations.ai/docs/tag/models

## Render environment configuration

### CHIMK — https://dashboard.render.com/web/srv-dcht31hksfps73ad3mq0

Set these in the Render Environment page:
- POLLINATIONS_API_KEY = your Pollinations secret key (sk_...)
- POLLINATIONS_MODEL = community/YoannDev90/vercel-nemotron-3.5-lightning:free
- CHIMK_SERVICE_API_KEY = the existing private Sanju-to-CHIMK bearer credential

Do not copy secrets into source code, GitHub, browser variables or ChatGPT. The values are intentionally not shown here.

### Sanju AI — https://dashboard.render.com/web/srv-dcigfqrncjis73b4udl0

Keep the existing variables:
- CHAT_MODE=openai_compatible
- AI_BASE_URL=https://chimk-ai-live-xmte.onrender.com/api/v1
- AI_MODEL=pollinations/openai-fast
- AI_API_KEY = the same private gateway key as CHIMK_SERVICE_API_KEY
- CHAT_ACCESS_KEY = separate user-facing chat access key

## Failure behavior

- Successful hosted completion: generation_status=generated.
- Demo mode / local search only: generation_status=local_retrieval.
- Hosted model or semantic retrieval unavailable: generation_status=local_fallback; the notice states that local BM25 passages are not an AI-generated response.
- CHIMK upstream provider time budget: up to 90 seconds. Sanju client total timeout: 180 seconds, connection timeout 15 seconds.
- Render Free can spin down after 15 minutes idle. A cold start may take around one minute; this is separate from the provider API failure path.

## Verification checklist

- [ ] Add POLLINATIONS_API_KEY and POLLINATIONS_MODEL to CHIMK Render Environment settings.
- [ ] Confirm CHIMK deploy succeeds and GET /health returns 200.
- [ ] Confirm Sanju deploy succeeds and GET /api/health returns 200.
- [ ] Send a real prompt through Sanju AI and confirm generation_status=generated.
- [ ] Test unavailable-provider mode and confirm generation_status=local_fallback.

Health checks and mock tests verify process availability and adapter behavior; only a real authenticated chat request verifies the external model path.

## Privacy

In generative mode, conversation text and retrieved knowledge snippets are sent from Sanju to CHIMK and then to Pollinations. Do not send passwords, private keys, API keys, sensitive records or confidential work content through the shared community model. For sensitive content, use local BM25-only mode or a provider whose privacy terms you have reviewed.

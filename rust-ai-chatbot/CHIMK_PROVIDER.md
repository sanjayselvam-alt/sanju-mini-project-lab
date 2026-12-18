# Sanju AI ↔ CHIMK provider setup

**Last verified:** 18 December 2026  
**Status:** Sanju AI is deployed and configured for the CHIMK gateway. CHIMK is live. Real Gemini responses remain blocked by the missing `GOOGLE_API_KEY` on CHIMK.

## Architecture

1. Browser sends a message to Sanju AI's `POST /api/chat` with its separate `CHAT_ACCESS_KEY`.
2. Sanju AI retrieves up to three local knowledge passages using BM25.
3. Sanju AI puts those passages in its system context and calls CHIMK.
4. CHIMK validates the server-to-server bearer key, routes on the `gemini/` prefix, and calls Google Gemini with CHIMK's server-side `GOOGLE_API_KEY`.
5. CHIMK returns an OpenAI Chat Completions-compatible response. Sanju AI extracts `choices[0].message.content`.

```text
Browser → Sanju AI /api/chat → local BM25 → CHIMK /api/v1/chat/completions → Gemini
```

Sanju AI does not call Google directly. The Gemini provider key is stored only on CHIMK. The gateway is stateless and does not persist submitted messages.

## Current deployment configuration

| Setting | Value / purpose |
|---|---|
| Sanju AI | https://sanju-rust-ai-chatbot.onrender.com |
| CHIMK | https://chimk-ai-live-xmte.onrender.com |
| `CHAT_MODE` | `openai_compatible` |
| `AI_BASE_URL` | `https://chimk-ai-live-xmte.onrender.com/api/v1` |
| `AI_MODEL` | `gemini/gemini-3.5-flash-lite` at last configuration |
| `AI_API_KEY` | Private CHIMK gateway bearer secret; same as CHIMK `CHIMK_SERVICE_API_KEY` |
| `CHAT_ACCESS_KEY` | Separate Sanju UI access key |
| `AI_EMBEDDING_MODEL` | Blank; local BM25 retrieval |

Sanju's deployed `GET /api/config` response:

```json
{
  "mode": "openai_compatible",
  "model_configured": true,
  "access_key_required": true,
  "retrieval": "bm25"
}
```

This confirms Sanju's local provider mode and retrieval setting. It does not prove that CHIMK has a working upstream Google key.

## Secret separation

- CHIMK Render `CHIMK_SERVICE_API_KEY`: backend-to-backend bearer key.
- Sanju AI Render `AI_API_KEY`: same key for outbound requests from Sanju to CHIMK.
- CHIMK Render `GOOGLE_API_KEY`: actual Gemini credential; **missing at last audit**.
- Sanju AI Render `CHAT_ACCESS_KEY`: user-facing gate entered in the Sanju UI.

Keep all values in Render environment settings. Never copy them into this document or source control. Rotate the shared bridge key on both services together if exposed.

## Enable model responses

Add `GOOGLE_API_KEY` as a secret in [CHIMK Render Environment](https://dashboard.render.com/web/srv-dcht31hksfps73ad3mq0), then deploy CHIMK. Create the key in [Google AI Studio](https://aistudio.google.com/app/apikey). Confirm that the chosen model is available to the Google project and review quota, billing and data-use terms. The configured `gemini/gemini-3.5-flash-lite` route may need updating if this model is unavailable to that project.

After redeployment, make an authenticated gateway request from a trusted server/shell and verify a generated answer. Then test Sanju AI from its UI using its own chat access key. A passing health check is not a model-completion test.

## API and operational boundaries

The CHIMK endpoint is `POST /api/v1/chat/completions`; it expects `Authorization: Bearer <CHIMK_SERVICE_API_KEY>`, a `model` string and a `messages` array. It accepts up to 12 messages and 20,000 total message characters. It is non-streaming and returns an OpenAI-compatible `choices[0].message.content` field. It does not create a CHIMK account session or store bridge messages.

The full API contract, environment map, error responses, test checklist and Free-plan warnings are in [CHIMK's integration runbook](https://github.com/sanjayselvam-alt/chimk-ai-agent/blob/main/docs/SANJU_AI_INTEGRATION.md).

Both services are Render Free; cold starts are possible. Render Free PostgreSQL expires 30 days after creation. Check the database expiry date and migrate before storing important data.

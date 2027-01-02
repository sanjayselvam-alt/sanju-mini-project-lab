# Sanju — Mini Project Lab

**Live website:** https://sanjayselvam-alt.github.io/sanju-mini-project-lab/  
**Source repository:** https://github.com/sanjayselvam-alt/sanju-mini-project-lab  
**Author:** Sanju

A public collection of small, runnable developer tools, Python automation projects, browser workbenches, and a Rust AI chatbot.

## Projects

| Project | What it does | Where to start |
|---|---|---|
| API Pulse | HTTP/HTTPS health checks, status codes, latency, timeout and JSON output | [Source and guide](api-pulse/) |
| CSV Sentinel | Read-only CSV audit for missing columns, blanks, duplicates and malformed rows | [Source and guide](csv-sentinel/) |
| LogLens | Text/JSONL log severity counts, frequent errors and unparsed-line summary | [Source and guide](loglens/) |
| Repo Doctor | Local browser repository hygiene checklist; selected files stay in the browser | [Live demo](repo-doctor/) |
| API Workbench | Browser API client with request collections, environment values, assertions and reports | [Live demo](api-workbench/) |
| JWT Security Workbench | Browser-local JWT decoder and claim/security inspector | [Live demo](jwt-workbench/) |
| LeadFlow | Offline CSV lead follow-up queues and reports | [Source and guide](leadflow-automator/) |
| Local AI Chat (Python) | Local Python chatbot with configurable OpenAI-compatible provider | [Source and guide](ai-chatbot-starter/) |
| Sanju AI (Rust) | Rust/Axum RAG chatbot: local BM25 retrieval and deployed CHIMK model-gateway integration with Pollinations anonymous fallback | [Live chatbot](https://sanju-rust-ai-chatbot.onrender.com) · [Source and guide](rust-ai-chatbot/) · [CHIMK bridge guide](rust-ai-chatbot/CHIMK_PROVIDER.md) |
| Sanju Windows Companion | Local-first Windows desktop app with approved folders/apps, fixed workflows, DPAPI settings, activity log and emergency pause | [Source and guide](windows-companion/) |

## Quick start

Python CLI projects use Python 3.10+ and the standard library. Each project can be used independently:

### API Pulse

    cd api-pulse
    python api_pulse.py https://example.com/health --json
    python -m unittest discover -s tests -v

### CSV Sentinel

    cd csv-sentinel
    python csv_sentinel.py sample.csv --required-column id --required-column email
    python -m unittest discover -s tests -v

### LogLens

    cd loglens
    python loglens.py sample.log --top 10
    python -m unittest discover -s tests -v

### LeadFlow

    cd leadflow-automator
    python leadflow.py sample_leads.csv --output output --as-of 2026-12-18
    python -m unittest discover -s tests -v

### Local AI Chat (Python)

    cd ai-chatbot-starter
    python app.py

The Python starter requires an AI provider key or a compatible local model server. Configure it through environment variables as described in its README.

### Sanju AI (Rust)

    cd rust-ai-chatbot
    cargo test
    cargo run

Open http://127.0.0.1:8787. The default setup uses local BM25 retrieval and requires no provider credentials. Optional semantic search uses an OpenAI-compatible embeddings endpoint; optional generative answers use an OpenAI-compatible chat-completions endpoint. Both provider-backed features require a separate server-side CHAT_ACCESS_KEY. See the Rust chatbot guide for complete setup and privacy details.

### Sanju Windows Companion

    cd windows-companion
    python -m unittest discover -s tests -v
    python app.py

Run on Windows 10/11 with Python 3.11+. The app starts paused, uses Windows DPAPI to encrypt settings, limits folder listing to explicitly approved locations, launches only user-allowlisted executables, and runs fixed developer workflows with per-action confirmation. See the [Windows companion guide](windows-companion/README.md).

**Important:** This version is a local-only desktop MVP. Cloud pairing remains disabled because the deployed Sanju backend does not yet expose a verified device-pairing relay. It does not accept remote PC commands.

## Browser demos

- [API Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/)
- [JWT Security Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/)
- [Repo Doctor](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/repo-doctor/)
- [API Pulse browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-pulse/)
- [CSV Sentinel browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/csv-sentinel/)
- [LogLens browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/loglens/)

These static tools run in the browser. API Pulse sends explicit GET checks from the visitor's browser (target-side CORS still applies); CSV Sentinel and LogLens process selected files locally and do not upload them. API Workbench sends requests directly to the API you choose, so the target API must allow CORS. JWT Security Workbench decodes but does not cryptographically validate signatures. Repo Doctor processes selected files locally and does not upload them.

## Testing

Every Python CLI project includes unit tests. Run tests from its project folder:

    python -m unittest discover -s tests -v

GitHub Actions runs the test suites for LeadFlow, Local AI Chat, API Pulse, CSV Sentinel, and LogLens on pushes and pull requests. The Rust workflow also runs formatting checks, unit and HTTP-level API tests (including a local mock provider), Clippy with warnings denied, and an optimized release build.

### Test examples

Run a single project's full suite from its folder, for example API Pulse:

```bash
cd api-pulse
python -m unittest discover -s tests -v
```

The same pattern works for the other Python projects — replace `api-pulse` with `csv-sentinel`, `loglens`, `leadflow-automator`, `ai-chatbot-starter` or `windows-companion`. For the Rust project, run:

```bash
cd rust-ai-chatbot
cargo test
```

To run one test while you work, filter by test name. This real API Pulse test checks that a mocked `200` response is reported with its status and latency, and that the summary counts it as one healthy endpoint:

```bash
cd api-pulse
python -m unittest discover -s tests -k test_successful_endpoint_reports_status_and_latency -v
```

Example output:

```text
test_successful_endpoint_reports_status_and_latency (test_api_pulse.ApiPulseTests) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.001s

OK
```

Other cases covered by the API Pulse suite include:

- a `503` response is reported as unhealthy;
- redirects are not followed, so a `302` is reported as-is;
- unsafe URLs are rejected, including non-HTTP schemes and URLs containing embedded credentials;
- invalid timeouts and health-check intervals are rejected;
- the CLI emits JSON and uses exit code `0` for healthy endpoints and `1` when a check fails.

API Pulse tests mock the network, so they need no live endpoint or credentials. When adding a test, name it after the behaviour it verifies (for example `test_rejects_embedded_credentials`), keep external services mocked, and run the affected project's suite before committing.

## Deployment

The Mini Project Lab catalogue and six browser tools are deployed as static sites on GitHub Pages and Firebase Hosting. Their analysis and validation engines are written in Rust and compiled to WebAssembly; the browser performs local file processing and CORS-governed API requests. The separate Rust chatbot backend is an Axum service deployed on Render; static hosting does not run that server. Sanju AI is configured to call the protected CHIMK gateway, which now includes Pollinations' no-key anonymous `openai-fast` fallback. It does not need a Google API key, but an actual upstream model completion still needs verification and may be rate-limited.

- Website: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/
- API Pulse demo: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-pulse/
- CSV Sentinel demo: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/csv-sentinel/
- LogLens demo: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/loglens/
- Rust chatbot source and deployment guide: rust-ai-chatbot/
- Windows companion source and setup guide: windows-companion/
- CHIMK integration contract and deployment checklist: rust-ai-chatbot/CHIMK_PROVIDER.md
- CHIMK API: https://chimk-ai-live-xmte.onrender.com
- Pages workflow: .github/workflows/pages.yml
- Python source is available in this public repository; the Python CLIs run locally rather than on GitHub Pages.

## Privacy and safety

- API Pulse sends requests only to URLs explicitly supplied on the command line. It does not store response bodies.
- CSV Sentinel reads source CSV files and never modifies them.
- LogLens reads local log files; review summaries before sharing because log messages may contain sensitive data.
- Repo Doctor's browser edition does not upload selected files or execute project code.
- JWT Security Workbench does not verify signatures or authenticate users. Never paste production tokens or secrets.
- Sanju AI's default mode uses local BM25 retrieval only. Optional semantic mode sends the question and knowledge text to the configured embedding provider; generative mode sends prompts and retrieved context to the configured chat provider. Remote HTTPS providers require a server-side API key. The chat endpoint has an instance-wide request budget and concurrency cap; these are demo safeguards, not full production abuse protection. No neural model is trained or bundled in this repository.
- The AI chatbot does not persist conversations. Avoid sensitive data and review provider retention and privacy terms before enabling external AI calls.
- The Windows companion keeps settings encrypted with Windows DPAPI and does not upload folder listings or activity logs. Developer test workflows can execute project-controlled code; run them only in trusted folders.
- Use API testing tools only against systems you own or are authorized to test.

## Author

**Sanju**  
GitHub: https://github.com/sanjayselvam-alt


## Live AI provider integration status

Sanju AI's Render service is configured for the CHIMK gateway and the `pollinations/openai-fast` route. Its public `GET /api/config` response verifies provider mode, access-key gating and local BM25 retrieval. CHIMK's health endpoint verifies API availability. These checks do not prove a live upstream completion; the anonymous service is shared and may be rate-limited. See [the bridge runbook](rust-ai-chatbot/CHIMK_PROVIDER.md) for privacy and availability caveats.

## Licensing

Unless otherwise noted, original code and documentation authored by Sanjay Selvam
(Sanju) in this repository are made available under either of these licenses,
at your option:

- [MIT License](LICENSE-MIT)
- [Apache License, Version 2.0](LICENSE-APACHE)

**SPDX license expression:** `MIT OR Apache-2.0`

Third-party dependencies, external references, datasets, media, assets, and
separately identified contributions are not relicensed by this notice. They
remain subject to their own copyright, license, attribution, and notice terms.

> Third-party attribution and license boundaries: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Live verification

Last verified live on 2 January 2027: the Mini Project Lab, ANESTHESIA-360, Human-Body-3D-Physiology-Explorer, portfolio and CHIMK API each passed 10 consecutive live load checks.


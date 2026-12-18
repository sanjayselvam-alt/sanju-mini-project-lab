# Sanju — Mini Project Lab

**Live website:** https://sanjayselvam-alt.github.io/sanju-mini-project-lab/  
**Source repository:** https://github.com/sanjayselvam-alt/sanju-mini-project-lab  
**Author:** Sanju

A public collection of small, runnable developer tools, Python automation projects, browser workbenches, and AI assistants.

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
| Sanju AI (Rust) | Rust/Axum RAG chatbot with local BM25 retrieval and CHIMK gateway integration | [Live chatbot](https://sanju-rust-ai-chatbot.onrender.com) · [Source](rust-ai-chatbot/) |
| Sanju Windows Companion | Local-first Windows desktop app with approved folders/apps, fixed workflows, DPAPI settings, activity log and emergency pause | [Source and guide](windows-companion/) |

## Quick start

Python CLI projects use Python 3.10+ and the standard library. Each project can be used independently.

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

Open http://127.0.0.1:8787. The default setup uses local BM25 retrieval and requires no provider credentials. Optional semantic search uses an OpenAI-compatible embeddings endpoint; optional generative answers use an OpenAI-compatible chat-completions endpoint. Provider keys must stay server-side. See the Rust chatbot guide.

### Sanju Windows Companion

    cd windows-companion
    python -m unittest discover -s tests -v
    python app.py

Run on Windows 10/11 with Python 3.11+. The app starts paused, uses Windows DPAPI to encrypt settings, limits file listing to approved folders, launches only user-allowlisted executables, and offers fixed developer workflows with explicit confirmation.

**Important:** This is currently a local-only desktop MVP. Cloud pairing is explicitly disabled because the deployed Sanju backend does not yet have a verified device-pairing relay. The Windows app does not accept remote commands. See [the companion guide](windows-companion/README.md).

## Browser demos

- [API Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/)
- [JWT Security Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/)
- [Repo Doctor](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/repo-doctor/)
- [API Pulse browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-pulse/)
- [CSV Sentinel browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/csv-sentinel/)
- [LogLens browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/loglens/)

These static tools run in the browser. CSV Sentinel and LogLens process selected files locally and do not upload them. API Workbench sends requests directly to the API you choose, so the target API must allow CORS. JWT Security Workbench decodes but does not cryptographically validate signatures. Never paste production tokens or secrets into the browser tools.

## Testing

Python projects include unit tests. Run tests from each project folder:

    python -m unittest discover -s tests -v

GitHub Actions runs the suites for the Python projects and the Rust workflow runs formatting, unit and HTTP-level API tests, Clippy and an optimized release build. The Sanju Windows Companion workflow runs Windows tests and packages a Windows executable artifact.

## Deployment

The showcase and browser demos are deployed through GitHub Pages. The Rust chatbot backend is a separate Axum service deployed on Render; GitHub Pages cannot run the Rust server. Sanju AI is configured to call the protected CHIMK gateway and its configured anonymous fallback may be rate-limited. A health endpoint does not prove that a live upstream model completion succeeds.

- Website: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/
- Rust chatbot source: rust-ai-chatbot/
- Windows companion source: windows-companion/
- CHIMK API: https://chimk-ai-live-xmte.onrender.com
- Pages workflow: .github/workflows/pages.yml

## Privacy and safety

- Sanju AI's default mode uses local BM25 retrieval. When a remote provider is enabled, prompts and retrieved context are sent to that configured provider. Review provider retention and privacy terms before enabling it.
- The Windows companion does not upload local files, prompts or activity logs. Its local settings are encrypted with Windows DPAPI.
- Developer test workflows can execute project-controlled code; only run them in trusted folders and approve each run consciously.
- The Windows emergency pause terminates the tracked top-level workflow process, but a child process spawned by build tooling may not always exit immediately. Verify process state before assuming all work stopped.
- The Windows app has no administrator elevation, auto-start, inbound listener, screenshot, microphone or clipboard capture.
- Never commit API keys, passwords, tokens, or private keys. Keep provider credentials server-side and revoke any key exposed in chat or source control.
- Use developer tools only against systems and repositories you own or are authorized to test.

## Author

**Sanju**  
GitHub: https://github.com/sanjayselvam-alt

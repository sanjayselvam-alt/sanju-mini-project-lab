# Sanju — Mini Project Lab

**Live website:** https://sanjayselvam-alt.github.io/sanju-mini-project-lab/  
**Source repository:** https://github.com/sanjayselvam-alt/sanju-mini-project-lab  
**Author:** Sanju

A public collection of small, runnable developer tools, Python automation projects, browser workbenches, and a local AI chatbot starter.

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
| Local AI Chat | Local Python chatbot with configurable OpenAI-compatible provider | [Source and guide](ai-chatbot-starter/) |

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

### Local AI Chat

    cd ai-chatbot-starter
    python app.py

The chatbot requires an AI provider key or a compatible local model server. Configure it through environment variables as described in its README. The API key stays on the local Python server; do not expose the starter to the public internet as-is.

## Browser demos

- [API Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/)
- [JWT Security Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/)
- [Repo Doctor](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/repo-doctor/)

These static tools run in the browser. API Workbench sends requests directly to the API you choose, so the target API must allow CORS. JWT Security Workbench decodes but does not cryptographically validate signatures. Repo Doctor processes selected files locally and does not upload them.

## Testing

Every Python CLI project includes unit tests. Run tests from its project folder:

    python -m unittest discover -s tests -v

GitHub Actions runs the test suites for LeadFlow, Local AI Chat, API Pulse, CSV Sentinel, and LogLens on pushes and pull requests. Browser apps also receive syntax/content checks in their deployment workflow.

## Deployment

The showcase is deployed through GitHub Pages:

- Website: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/
- Pages workflow: .github/workflows/pages.yml
- Python source is available in this public repository; the Python CLIs run locally rather than on GitHub Pages.

## Privacy and safety

- API Pulse sends requests only to URLs explicitly supplied on the command line. It does not store response bodies.
- CSV Sentinel reads source CSV files and never modifies them.
- LogLens reads local log files; review summaries before sharing because log messages may contain sensitive data.
- Repo Doctor's browser edition does not upload selected files or execute project code.
- JWT Security Workbench does not verify signatures or authenticate users. Never paste production tokens or secrets.
- The AI chatbot sends prompts to the provider configured on the local server. Avoid sensitive data and review the provider's data policy.
- Use API testing tools only against systems you own or are authorized to test.

## Author

**Sanju**  
GitHub: https://github.com/sanjayselvam-alt

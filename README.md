# Sanju — Mini Project Lab

Live website: **https://sanjayselvam-alt.github.io/sanju-mini-project-lab/**

A public showcase for developer utilities, Python automation and an AI chatbot starter built by **Sanju**.

## Projects

| Project | Purpose | Main capabilities |
|---|---|---|
| **API Pulse** | HTTP API health monitor | Checks HTTP/HTTPS endpoints, reports status and latency, supports timeouts and JSON output |
| **CSV Sentinel** | CSV data-quality auditor | Detects missing columns, blank cells, duplicate rows and malformed records |
| **LogLens** | Application log analyzer | Summarizes severity levels, finds recurring errors and reports unparsed lines |
| **Repo Doctor** | Repository health auditor | Checks documentation, CI, dependency hygiene, generated artifacts and possible secret exposure; includes a local browser demo |
| **API Workbench** | Browser API test client | Builds HTTP requests, runs collections, interpolates environment variables, validates assertions and exports JSON/CSV reports |
| **JWT Security Workbench** | JWT decoder and security inspector | Decodes token header/payload, inspects claims and expiry, and flags selected JWT risks without validating signatures |\n| **LeadFlow** | Python lead workflow automator | Creates due, scheduled, closed and review queues from a CSV export; writes CSV and JSON reports |\n| **Local AI Chatbot Starter** | Provider-configurable Python chatbot | Local browser chat UI, server-side provider key, request validation and configurable OpenAI-compatible API |

API Pulse, CSV Sentinel, LogLens and the Repo Doctor CLI use Python's standard library and run locally. Repo Doctor, API Workbench and JWT Security Workbench also have static browser demos. The API Workbench sends requests directly from the browser; the API being tested must allow CORS.

## LeadFlow — Python Workflow Automator\n\nLeadFlow turns a lead-export CSV into due follow-up, scheduled, closed and review queues. It does not send emails or contact customers.\n\n- [Project source and run guide](leadflow-automator/README.md)\n- [Python implementation](leadflow-automator/leadflow.py)\n- [Seven unit tests](leadflow-automator/tests/test_leadflow.py)\n\n## Local AI Chatbot Starter\n\nA small Python chatbot with a browser interface and an OpenAI-compatible provider adapter. The provider key remains on the local Python server; chat history is not persisted.\n\n- [Project source and setup guide](ai-chatbot-starter/README.md)\n- [Python server](ai-chatbot-starter/app.py)\n- [Browser interface](ai-chatbot-starter/web/)\n- [Nine unit tests](ai-chatbot-starter/tests/test_app.py)\n\nThe chatbot runs locally and requires an AI provider key or a compatible local model server. It is not a hosted public chatbot.\n\n## API Workbench live demo

Open the [API Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/) to compose GET/POST/PUT/PATCH/DELETE and other HTTP requests, manage a collection, use session-only environment variables, add response assertions, inspect headers/body/timing, and export JSON/CSV reports. The demo has no backend or proxy. CORS restrictions still apply, and only test APIs you are authorized to access.

## JWT Security Workbench live demo

Open the [JWT Security Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/) to decode a compact JWT, inspect registered claims, review expiry and algorithm warnings, and copy a redacted inspection report. The demo runs locally in your browser and makes no network requests. **It does not verify signatures or authenticate users. Never paste production tokens or secrets.**

## Repo Doctor live demo

Open the [Repo Doctor browser demo](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/repo-doctor/). Choose a project folder (or select files), view findings by severity, and export the report as JSON. The demo runs locally in your browser; it does not upload the selected files or execute repository code.

## Run the tools

The source code is maintained in a separate private repository. Once you have access to that repository, use the relevant project directory:

### API Pulse

```bash
python api_pulse.py https://example.com/health
python api_pulse.py https://example.com/health --json
```

### CSV Sentinel

```bash
python csv_sentinel.py sample.csv --required-column id --required-column email
python csv_sentinel.py sample.csv --json
```

### LogLens

```bash
python loglens.py sample.log
python loglens.py sample.log --top 10 --json
```

## Tests

Each project includes unit tests. Run them from the individual project folder:

```bash
python -m unittest discover -s tests -v
```

The original private source repository uses GitHub Actions for its Python and Node.js project suites (**62 tests**). The two new public projects add **16 unit tests** and are checked by the workflow in this repository.

## Deployment

The showcase is published using GitHub Pages with a GitHub Actions deployment workflow.

- Site source: `index.html`
- Deployment workflow: `.github/workflows/pages.yml`
- Published URL: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/
- API Workbench: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/
- JWT Security Workbench: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/

## Source availability

This repository contains the public showcase site, browser demos, and public source for LeadFlow and the Local AI Chatbot Starter. Source for the original Python CLI utilities, API Workbench engine/tests and JWT Security Workbench source/tests remains in a separate **private** repository.

## Author

**Sanju**

- GitHub: https://github.com/sanjayselvam-alt

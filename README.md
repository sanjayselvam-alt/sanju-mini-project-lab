# Sanju — Mini Project Lab

Live website: **https://sanjayselvam-alt.github.io/sanju-mini-project-lab/**

A public showcase for six practical developer utilities and browser demos built by **Sanju**.

## Projects

| Project | Purpose | Main capabilities |
|---|---|---|
| **API Pulse** | HTTP API health monitor | Checks HTTP/HTTPS endpoints, reports status and latency, supports timeouts and JSON output |
| **CSV Sentinel** | CSV data-quality auditor | Detects missing columns, blank cells, duplicate rows and malformed records |
| **LogLens** | Application log analyzer | Summarizes severity levels, finds recurring errors and reports unparsed lines |
| **Repo Doctor** | Repository health auditor | Checks documentation, CI, dependency hygiene, generated artifacts and possible secret exposure; includes a local browser demo |
| **API Workbench** | Browser API test client | Builds HTTP requests, runs collections, interpolates environment variables, validates assertions and exports JSON/CSV reports |
| **JWT Security Workbench** | JWT decoder and security inspector | Decodes token header/payload, inspects claims and expiry, and flags selected JWT risks without validating signatures |

API Pulse, CSV Sentinel, LogLens and the Repo Doctor CLI use Python's standard library and run locally. Repo Doctor, API Workbench and JWT Security Workbench also have static browser demos. The API Workbench sends requests directly from the browser; the API being tested must allow CORS.

## API Workbench live demo

Open the [API Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/) to compose GET/POST/PUT/PATCH/DELETE and other HTTP requests, manage a collection, use session-only environment variables, add response assertions, inspect headers/body/timing, and export JSON/CSV reports. The demo has no backend or proxy. CORS restrictions still apply, and only test APIs you are authorized to access.

## JWT Security Workbench live demo

Open the [JWT Security Workbench](https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/) to decode a compact JWT, inspect registered claims, review expiry and algorithm warnings, and copy a token-free inspection report. The demo runs locally in your browser and makes no network requests. **It does not verify signatures or authenticate users. Never paste production tokens or secrets.**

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

The private source repository uses GitHub Actions for the four Python project test suites (**30 tests passed**) and a separate Node.js workflow for API Workbench (**12 engine tests passed**) and JWT Security Workbench (**19 engine tests passed**). That is **61 automated tests** across these project tools.

## Deployment

The showcase is published using GitHub Pages with a GitHub Actions deployment workflow.

- Site source: `index.html`
- Deployment workflow: `.github/workflows/pages.yml`
- Published URL: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/
- API Workbench: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/
- JWT Security Workbench: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/jwt-workbench/

## Source availability

This repository contains the public showcase site and browser-demo frontends. The Python CLI source, API Workbench engine/tests and JWT Security Workbench source/tests remain in a separate **private** repository. The browser frontends are public so they can be hosted by GitHub Pages.

## Author

**Sanju**

- GitHub: https://github.com/sanjayselvam-alt

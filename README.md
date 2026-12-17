# Sanju — Mini Project Lab

Live website: **https://sanjayselvam-alt.github.io/sanju-mini-project-lab/**

A small portfolio showcase for four practical developer utilities built by **Sanju**.

## Projects

| Project | Purpose | Main capabilities |
|---|---|---|
| **API Pulse** | HTTP API health monitor | Checks HTTP/HTTPS endpoints, reports status and latency, supports timeouts and JSON output |
| **CSV Sentinel** | CSV data-quality auditor | Detects missing columns, blank cells, duplicate rows and malformed records |
| **LogLens** | Application log analyzer | Summarizes severity levels, finds recurring errors and reports unparsed lines |
| **Repo Doctor** | Repository health auditor | Checks documentation, CI, dependency hygiene, generated artifacts and possible secret exposure; includes a local browser demo |

API Pulse, CSV Sentinel, LogLens and the Repo Doctor CLI use Python's standard library and run locally. The Repo Doctor browser demo is a complementary static implementation that scans a user-selected folder in the browser without uploading files.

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

The private source repository also has a GitHub Actions workflow that compiles all four Python projects and runs their test suites on pushes and pull requests. The latest confirmed run passed **30 tests** across the four projects.

## Deployment

The showcase is published using GitHub Pages with a GitHub Actions deployment workflow.

- Site source: `index.html`
- Deployment workflow: `.github/workflows/pages.yml`
- Published URL: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/

## Source availability

This repository contains the public showcase site. The Python source directories remain in a separate **private** repository and are not copied into this public repository.

## Author

**Sanju**

- GitHub: https://github.com/sanjayselvam-alt

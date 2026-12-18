# API Pulse — HTTP endpoint health monitor

A dependency-free Python CLI that checks one or more HTTP/HTTPS endpoints and reports status codes, availability, and response time.

## Requirements
- Python 3.10+
- Python standard library only

## Quick start
    python api_pulse.py https://example.com/health
    python api_pulse.py https://example.com/health https://api.example.com/ready --timeout 3
    python api_pulse.py https://example.com/health --json

Exit code is 0 when every endpoint returns a 2xx/3xx response, and 1 when at least one check fails. Invalid URLs and connection/time-out errors are shown as unhealthy results. Use only endpoints you own or are authorized to check.

## Tests
    python -m unittest discover -s tests -v

Tests use a temporary local HTTP server and do not need internet access.

## Safety and scope
- Sends a small GET request and reads at most one response byte; response bodies are never stored or printed.
- Accepts only absolute HTTP and HTTPS URLs and rejects embedded URL credentials.
- Timeout is configurable from 0.1 to 60 seconds per endpoint.
- This is a one-shot checker, not a background monitor, alerting service, or load-testing tool.

## Author
Sanju · https://github.com/sanjayselvam-alt

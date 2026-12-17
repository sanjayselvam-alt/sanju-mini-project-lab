# JWT Security Workbench

A browser-local educational tool to decode compact JSON Web Tokens, inspect headers and claims, and flag selected security foot-guns.

## Features

- Decode and display JWT header and payload JSON.
- Inspect iss, sub, aud, exp, nbf, iat and jti claims.
- Flag expired or soon-to-expire tokens, alg=none, unknown algorithms, empty signatures, token-supplied remote key URLs, critical headers and sensitive-looking claim names.
- Export a token-free JSON inspection report.
- Fictional sample token; no runtime dependencies.

## Run locally

Run a static server from this directory:

    python -m http.server 8080

Open http://localhost:8080.

## Security boundary

- Decoding is not cryptographic validation. A signature being present does not mean it is correct.
- The tool does not authenticate a user, fetch keys, validate issuer/audience policy, or decide server acceptance.
- No network requests, server backend, telemetry or browser storage are used.
- A JWT payload is base64url-encoded, not encrypted. Never put passwords, API keys, signing secrets or private data in a token.
- Findings are educational heuristics, not a complete security audit. Enforce algorithm allow-lists and trusted key selection on the server.

Author: Sanju
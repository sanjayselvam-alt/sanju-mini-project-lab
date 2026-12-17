# API Testing Workbench

**Author:** Sanju  
**Type:** Browser API client + Node.js testable request/assertion engine  
**Runtime dependencies:** None

Live demo: https://sanjayselvam-alt.github.io/sanju-mini-project-lab/api-workbench/

## Features

- HTTP methods: GET, POST, PUT, PATCH, DELETE, HEAD and OPTIONS
- URL query parameters, custom headers, JSON and text request bodies
- Environment variables with {{VARIABLE}} interpolation
- Reusable request collections, JSON import and export
- Assertions for status, response time, body text, JSON paths and response headers
- Response body/header inspection, status, size and latency
- Session-only response-time analytics
- JSON test reports and CSV results export
- cURL command copy
- No backend, no third-party runtime dependency, no automatic persistence

## Use the live demo

1. Open the live URL and choose Load demo collection.
2. Press Send request to try the JSONPlaceholder example, or edit the URL to target an API you control.
3. Add assertions and environment variables, then save requests to a collection.
4. Run the collection and export a JSON or CSV report.

## Local development

Serve this folder over HTTP (ES modules do not work reliably from a file URL):

```bash
python -m http.server 8080
```

Open http://localhost:8080 in your browser.

## Run automated tests

Use Node.js 20 or newer:

```bash
node --test tests/*.test.mjs
node --check app.js
```

## Browser networking and CORS

The browser sends requests directly to the target API. The target server must allow cross-origin browser access from the GitHub Pages origin. An API may work in curl or Postman and still be blocked by CORS in this browser app. This static edition intentionally does not include a server-side proxy.

## Privacy and safety

- Environment values are held only in the current page's JavaScript memory; refreshing the page clears them.
- Requests are made only after the user clicks Send or Run collection.
- Fetch uses credentials omit, does not use cookies from the visitor's API sessions, and does not use a proxy.
- No request data is sent to this project, saved to local storage, or sent to analytics.
- Collection exports can include URLs, request headers other than common credential headers, and request bodies. Review the exported JSON before sharing it.
- Test-report exports omit request/response bodies, redact common credential headers, and mask sensitive URL query parameters.
- Use only endpoints you own or are authorized to test. Avoid placing production credentials into an untrusted device or shared browser.
- The response body inspector stops after 2 MB to limit memory use.
- Browser CORS policy, forbidden request headers, TLS and mixed-content rules still apply.

## Scope

This is a browser-native API testing workbench, not a full Postman replacement. It does not provide a cloud runner, team workspaces, scheduled monitoring, authentication vault or a CORS bypass. A future local/server runner can cover APIs that do not enable browser CORS.

## Author

Sanju

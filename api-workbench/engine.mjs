import init, {
  evaluate_api_assertions,
  validate_api_request
} from "../assets/rust/sanju_mini_lab_core.js";

await init();

export const SECRET_HEADER_PATTERN = /authorization|cookie|token|secret|api[-_]?key|x-auth/i;

export function interpolate(value, environment = {}) {
  return String(value ?? "").replace(/\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g, (_, key) => {
    if (!Object.prototype.hasOwnProperty.call(environment, key)) throw new Error("Missing environment variable: " + key);
    return String(environment[key]);
  });
}

export function evaluateAssertions(assertions = [], response = {}) {
  return JSON.parse(evaluate_api_assertions(JSON.stringify(assertions), JSON.stringify(response)));
}

export function prepareRequest(request, environment = {}) {
  const raw = interpolate(request.url, environment);
  let url;
  try { url = new URL(raw); }
  catch { throw new Error("Enter a valid absolute HTTP(S) URL after resolving variables."); }
  (request.params || []).filter((item) => item.key).forEach((item) => {
    url.searchParams.set(interpolate(item.key, environment), interpolate(item.value, environment));
  });
  const resolved = { ...request, url: url.toString(), body: interpolate(request.body || "", environment) };
  const validated = validateRequest(resolved);
  return { ...resolved, method: validated.method, url: validated.url };
}

export function validateRequest(request) {
  return JSON.parse(validate_api_request(JSON.stringify(request)));
}

export function sanitizeUrl(input) {
  try {
    const url = new URL(input);
    for (const key of [...url.searchParams.keys()]) {
      if (/key|token|secret|password|auth|signature|credential/i.test(key)) url.searchParams.set(key, "[REDACTED]");
    }
    return url.toString();
  } catch { return String(input || ""); }
}

export function sanitizeHeaders(headers = {}) {
  const result = {};
  for (const [name, value] of Object.entries(headers)) result[name] = SECRET_HEADER_PATTERN.test(name) ? "[REDACTED]" : value;
  return result;
}

export function createReportEntry(request, response, assertions) {
  return {
    name: request.name || "Untitled request",
    method: request.method,
    url: sanitizeUrl(request.url),
    status: response.status ?? null,
    statusText: response.statusText || "",
    responseTimeMs: response.responseTimeMs ?? null,
    ok: Boolean(response.ok),
    timestamp: new Date().toISOString(),
    headers: sanitizeHeaders(response.headers || {}),
    assertions: (assertions || []).map((item) => ({ type: item.type, passed: Boolean(item.passed), message: item.message }))
  };
}

export function validateCollection(collection) {
  if (!collection || typeof collection !== "object" || !Array.isArray(collection.requests)) throw new Error("Collection JSON must contain a requests array.");
  if (collection.requests.length > 100) throw new Error("A collection can contain at most 100 requests.");
  for (const [index, request] of collection.requests.entries()) {
    if (!request || typeof request !== "object" || typeof request.url !== "string") throw new Error("Request " + (index + 1) + " must have a URL.");
    const candidateUrl = request.url.replace(/\{\{\s*[A-Za-z0-9_.-]+\s*\}\}/g, "PLACEHOLDER");
    const validationUrl = candidateUrl.startsWith("PLACEHOLDER")
      ? candidateUrl.replace(/^PLACEHOLDER/, "https://placeholder.example")
      : candidateUrl;
    validateRequest({ ...request, url: validationUrl, body: request.body || "" });
  }
  return true;
}

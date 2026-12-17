export const SECRET_HEADER_PATTERN = /authorization|cookie|token|secret|api[-_]?key|x-auth/i;

export function interpolate(value, environment = {}) {
  return String(value ?? "").replace(/\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g, (_, key) => {
    if (!Object.prototype.hasOwnProperty.call(environment, key)) throw new Error("Missing environment variable: " + key);
    return String(environment[key]);
  });
}

export function resolveJsonPath(document, expression) {
  if (expression === "$" || expression === "") return document;
  if (typeof expression !== "string" || !expression.startsWith("$")) throw new Error("JSON path must start with $");
  const tail = expression.slice(1).replace(/^\./, "");
  if (!tail) return document;
  const tokens = tail.match(/[^.[\]]+|\[(?:\d+|"[^"]+"|'[^']+')\]/g) || [];
  let value = document;
  for (const raw of tokens) {
    const key = raw.startsWith("[") ? raw.slice(1, -1).replace(/^["']|["']$/g, "") : raw;
    if (value === null || value === undefined || !(key in Object(value))) return undefined;
    value = value[key];
  }
  return value;
}

function comparable(value) {
  return typeof value === "string" ? value.toLowerCase() : value;
}

function compare(actual, operator, expected) {
  if (operator === "exists") return actual !== undefined && actual !== null;
  if (operator === "contains") return actual !== undefined && actual !== null && String(actual).toLowerCase().includes(String(expected).toLowerCase());
  if (operator === "notEquals") return comparable(actual) !== comparable(expected);
  if (operator === "lessThan") return Number(actual) < Number(expected);
  if (operator === "greaterThan") return Number(actual) > Number(expected);
  return comparable(actual) === comparable(expected);
}

export function evaluateAssertions(assertions = [], response = {}) {
  return assertions.map((assertion, index) => {
    const type = assertion.type || "status";
    const operator = assertion.operator || "equals";
    const expected = assertion.expected;
    let actual;
    let passed = false;
    let description = "Assertion " + (index + 1);
    try {
      if (type === "status") {
        actual = response.status;
        passed = compare(actual, operator, Number(expected));
        description = "HTTP status " + operator + " " + expected;
      } else if (type === "responseTime") {
        actual = response.responseTimeMs;
        passed = compare(actual, operator, Number(expected));
        description = "Response time " + operator + " " + expected + " ms";
      } else if (type === "bodyContains") {
        actual = response.bodyText || "";
        passed = String(actual).toLowerCase().includes(String(expected ?? "").toLowerCase());
        description = "Response body contains the expected text";
      } else if (type === "jsonPath") {
        if (!response.bodyJsonAvailable) throw new Error("Response body is not valid JSON");
        actual = resolveJsonPath(response.bodyJson, assertion.path || "$");
        const parsedExpected = (() => { try { return JSON.parse(String(expected)); } catch { return expected; } })();
        passed = compare(actual, operator, parsedExpected);
        description = "JSON path " + (assertion.path || "$") + " " + operator + " expected value";
      } else if (type === "header") {
        actual = response.headers ? response.headers[String(assertion.headerName || "").toLowerCase()] : undefined;
        passed = compare(actual, operator, expected);
        description = "Response header " + (assertion.headerName || "(unnamed)") + " " + operator;
      } else {
        throw new Error("Unsupported assertion type: " + type);
      }
    } catch (error) {
      passed = false;
      description += " — " + error.message;
    }
    return { type, passed, message: description };
  });
}

export function prepareRequest(request, environment = {}) {
  const raw = interpolate(request.url, environment);
  let url;
  try { url = new URL(raw); }
  catch { throw new Error("Enter a valid absolute HTTP or HTTPS URL after resolving variables."); }
  (request.params || []).filter((item) => item.key).forEach((item) => {
    url.searchParams.set(interpolate(item.key, environment), interpolate(item.value, environment));
  });
  const resolved = { ...request, url: url.toString(), body: interpolate(request.body || "", environment) };
  const validated = validateRequest(resolved);
  return { ...resolved, method: validated.method, url: validated.url };
}

export function validateRequest(request) {
  const method = String(request.method || "GET").toUpperCase();
  const allowed = new Set(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]);
  if (!allowed.has(method)) throw new Error("Unsupported HTTP method: " + method);
  let parsed;
  try { parsed = new URL(String(request.url || "")); }
  catch { throw new Error("Enter a valid absolute HTTP or HTTPS URL."); }
  if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname) throw new Error("Only HTTP and HTTPS endpoints are supported.");
  if (parsed.username || parsed.password) throw new Error("Do not embed credentials in the URL. Use a request header instead.");
  if ((method === "GET" || method === "HEAD") && request.body && String(request.body).trim()) throw new Error(method + " requests cannot include a body in this workbench.");
  return { method, url: parsed.toString() };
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

export function sanitizeCollectionRequest(request) {
  return {
    ...request,
    url: sanitizeUrl(request.url),
    headers: (request.headers || []).map((item) => ({
      ...item,
      value: SECRET_HEADER_PATTERN.test(item.key || "") ? "{{REPLACE_ME}}" : item.value
    }))
  };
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

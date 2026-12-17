const KNOWN_ALGORITHMS = new Set(["HS256","HS384","HS512","RS256","RS384","RS512","PS256","PS384","PS512","ES256","ES384","ES512","EdDSA"]);
const SENSITIVE_KEYS = new Set(["password","passwd","secret","client_secret","api_key","access_token","refresh_token","private_key"]);

function decodeSegment(segment, label) {
  if (!segment || !/^[A-Za-z0-9_-]+$/.test(segment) || segment.length % 4 === 1) {
    throw new Error(label + " segment is not valid base64url.");
  }
  const base64 = segment.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(segment.length / 4) * 4, "=");
  let text;
  try {
    const binary = atob(base64);
    const bytes = Uint8Array.from(binary, function (ch) { return ch.charCodeAt(0); });
    text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch (error) {
    throw new Error(label + " segment could not be decoded as UTF-8 base64url.");
  }
  return text;
}

function parseObject(segment, label) {
  let value;
  try { value = JSON.parse(decodeSegment(segment, label)); }
  catch (error) {
    if (error instanceof SyntaxError) throw new Error(label + " segment does not contain valid JSON.");
    throw error;
  }
  if (!value || Array.isArray(value) || typeof value !== "object") {
    throw new Error(label + " JSON must be an object.");
  }
  return value;
}

export function parseJwt(input) {
  if (typeof input !== "string") throw new TypeError("Paste a JWT as text.");
  let token = input.trim().replace(/^Bearer\s+/i, "").trim();
  if (!token) throw new Error("Paste a JWT to begin.");
  if (token.length > 32768) throw new Error("Token exceeds the 32,768-character safety limit.");
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("A compact JWT must contain exactly three dot-separated segments.");
  if (parts[2] && !/^[A-Za-z0-9_-]+$/.test(parts[2])) throw new Error("Signature segment contains invalid base64url characters.");
  return {
    tokenLength: token.length,
    header: parseObject(parts[0], "Header"),
    payload: parseObject(parts[1], "Payload"),
    signaturePresent: parts[2].length > 0
  };
}

function validNumericDate(value) { return typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= 8.64e12; }

function add(findings, id, severity, title, detail) {
  findings.push({ id: id, severity: severity, title: title, detail: detail });
}

function collectSensitive(value, path, found) {
  if (!value || typeof value !== "object" || found.length >= 8) return;
  Object.entries(value).forEach(function (entry) {
    const key = entry[0], child = entry[1];
    const next = path ? path + "." + key : key;
    if (SENSITIVE_KEYS.has(key.toLowerCase())) found.push(next);
    if (child && typeof child === "object" && found.length < 8) collectSensitive(child, next, found);
  });
}

export function analyzeJwt(decoded, nowMs) {
  if (!decoded || !decoded.header || !decoded.payload) throw new TypeError("A decoded JWT is required.");
  const now = Math.floor((nowMs === undefined ? Date.now() : nowMs) / 1000);
  const h = decoded.header, p = decoded.payload, findings = [];
  const alg = typeof h.alg === "string" ? h.alg : "(missing)";
  if (alg === "none") add(findings, "alg-none", "critical", "Unsecured algorithm", "The token declares alg=none. Never accept it for authentication or authorization.");
  else if (alg.startsWith("HS")) add(findings, "symmetric", "warning", "Shared-secret algorithm", "HMAC uses a shared secret. Keep key handling server-side and enforce an algorithm allow-list.");
  else if (!KNOWN_ALGORITHMS.has(alg)) add(findings, "unknown-alg", "warning", "Unknown or missing algorithm", "Reject unexpected algorithms using a server-side allow-list.");
  if (!decoded.signaturePresent && alg !== "none") add(findings, "empty-signature", "critical", "Empty signature segment", "A token using a signing algorithm must have a signature.");
  else if (decoded.signaturePresent) add(findings, "signature-unverified", "info", "Signature not verified", "A signature is present, but this tool does not verify its cryptographic validity.");
  if (!Object.hasOwn(p, "exp")) add(findings, "missing-exp", "warning", "No expiration claim", "Define a short, explicit token lifetime.");
  else if (!validNumericDate(p.exp)) add(findings, "invalid-exp", "warning", "Invalid expiration claim", "The exp claim should be a finite NumericDate in seconds.");
  else if (p.exp <= now) add(findings, "expired", "critical", "Token is expired", "The exp time has passed.");
  else if (p.exp - now <= 300) add(findings, "expiring", "warning", "Token expires soon", "The token expires within five minutes.");
  if (Object.hasOwn(p, "nbf") && (!validNumericDate(p.nbf))) add(findings, "invalid-nbf", "warning", "Invalid not-before claim", "The nbf value should be a finite NumericDate.");
  else if (validNumericDate(p.nbf) && p.nbf > now) add(findings, "not-yet-valid", "warning", "Token is not active yet", "The nbf time is in the future.");
  if (validNumericDate(p.iat) && p.iat > now + 60) add(findings, "future-iat", "warning", "Issued-at time is in the future", "Check clock synchronization and issuer logic.");
  if (validNumericDate(p.exp) && validNumericDate(p.iat) && p.exp - p.iat > 86400) add(findings, "long-life", "warning", "Long token lifetime", "The exp-to-iat interval exceeds 24 hours.");
  if (h.jku || h.x5u) add(findings, "remote-key-url", "warning", "Remote key URL supplied", "Treat jku and x5u as untrusted. Do not fetch token-provided URLs blindly.");
  if (Object.hasOwn(h, "crit")) add(findings, "critical-header", "warning", "Critical JOSE header present", "Reject unsupported critical extensions.");
  if (Object.hasOwn(h, "kid")) add(findings, "kid", "info", "Key ID is untrusted input", "Use kid only to select from a fixed trusted key set.");
  const sensitive = [];
  collectSensitive(p, "", sensitive);
  if (sensitive.length) add(findings, "sensitive-claims", "warning", "Possible sensitive data", "Sensitive-looking claim names: " + sensitive.join(", ") + ". JWT payloads are encoded, not encrypted.");
  else add(findings, "readable-payload", "info", "Payload is readable", "Base64url is encoding, not encryption.");
  if (!Object.hasOwn(p, "iss")) add(findings, "missing-iss", "info", "No issuer claim", "Validate iss against the expected identity provider where required.");
  if (!Object.hasOwn(p, "aud")) add(findings, "missing-aud", "info", "No audience claim", "Validate aud so a token is not accepted by an unintended service.");
  return {
    algorithm: alg,
    signatureStatus: decoded.signaturePresent ? "Present — not verified" : "Empty",
    findings: findings,
    counts: findings.reduce(function (acc, finding) { acc[finding.severity] = (acc[finding.severity] || 0) + 1; return acc; }, {})
  };
}

export function formatNumericDate(value) {
  if (!validNumericDate(value)) return "—";
  return new Date(value * 1000).toISOString();
}
import { parseJwt, analyzeJwt, formatNumericDate } from "./engine.mjs";

const $ = function (id) { return document.getElementById(id); };
const tokenInput = $("token-input");
const output = $("results");
const status = $("status");
let latest = null;

function make(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function safeJson(value) { return JSON.stringify(value, null, 2); }

function redactSensitive(value) {
  const sensitive = new Set(["password","passwd","secret","client_secret","api_key","access_token","refresh_token","private_key"]);
  if (Array.isArray(value)) return value.map(redactSensitive);
  if (value && typeof value === "object") {
    const clean = {};
    Object.entries(value).forEach(function (entry) {
      clean[entry[0]] = sensitive.has(entry[0].toLowerCase()) ? "[REDACTED]" : redactSensitive(entry[1]);
    });
    return clean;
  }
  return value;
}

function render(decoded, analysis) {
  output.replaceChildren();
  const summary = make("div", "summary");
  [
    ["Algorithm", analysis.algorithm],
    ["Signature", analysis.signatureStatus],
    ["Token size", decoded.tokenLength + " chars"],
    ["Findings", analysis.findings.length + " checks"]
  ].forEach(function (item) {
    const card = make("div", "metric");
    card.append(make("span", "", item[0]), make("strong", "", item[1]));
    summary.append(card);
  });
  output.append(summary);

  const sections = [
    ["Header", decoded.header],
    ["Payload", decoded.payload]
  ];
  sections.forEach(function (item) {
    const panel = make("section", "panel");
    panel.append(make("h2", "", item[0]));
    const pre = make("pre", "");
    pre.textContent = safeJson(item[1]);
    panel.append(pre);
    output.append(panel);
  });

  const findings = make("section", "panel");
  findings.append(make("h2", "", "Security observations"));
  if (!analysis.findings.length) findings.append(make("p", "muted", "No heuristic flags were raised."));
  analysis.findings.forEach(function (item) {
    const row = make("article", "finding " + item.severity);
    row.append(make("span", "severity", item.severity));
    row.append(make("h3", "", item.title));
    row.append(make("p", "", item.detail));
    findings.append(row);
  });
  output.append(findings);

  const claims = make("section", "panel");
  claims.append(make("h2", "", "Registered claim reference"));
  const table = make("table", "");
  [["Claim","Value","Interpretation"],
   ["iss", decoded.payload.iss, "Issuer"],
   ["sub", decoded.payload.sub, "Subject"],
   ["aud", decoded.payload.aud, "Intended audience"],
   ["exp", decoded.payload.exp, "Expiration"],
   ["nbf", decoded.payload.nbf, "Not valid before"],
   ["iat", decoded.payload.iat, "Issued at"],
   ["jti", decoded.payload.jti, "Token identifier"]
  ].forEach(function (row, index) {
    const tr = make("tr");
    row.forEach(function (cell, cellIndex) {
      const td = make(index === 0 ? "th" : "td");
      let value = cell;
      if (index > 0 && cellIndex === 1 && ["exp","nbf","iat"].includes(row[0]) && typeof value === "number") {
        value = String(value) + " · " + formatNumericDate(value);
      }
      td.textContent = value === undefined ? "—" : (typeof value === "object" ? safeJson(value) : String(value));
      tr.append(td);
    });
    table.append(tr);
  });
  claims.append(table);
  output.append(claims);

  const note = make("p", "disclaimer", "Decoded content is untrusted input. This tool does not verify signatures, resolve keys, validate issuer/audience, or determine whether a server should accept a token.");
  output.append(note);
  output.hidden = false;
}

function inspect() {
  try {
    const decoded = parseJwt(tokenInput.value);
    const analysis = analyzeJwt(decoded);
    latest = { header: decoded.header, payload: decoded.payload, analysis: analysis };
    render(decoded, analysis);
    status.textContent = "JWT decoded. Signature and trust claims remain unverified.";
    status.className = "status success";
  } catch (error) {
    latest = null;
    output.hidden = true;
    output.replaceChildren();
    status.textContent = error.message || "Could not inspect this JWT.";
    status.className = "status error";
  }
}

function b64url(value) {
  const bytes = new TextEncoder().encode(JSON.stringify(value));
  let binary = "";
  bytes.forEach(function (byte) { binary += String.fromCharCode(byte); });
  return btoa(binary).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}

function loadExample() {
  const now = Math.floor(Date.now() / 1000);
  tokenInput.value = b64url({ alg: "HS256", typ: "JWT", kid: "example-key" }) + "." +
    b64url({ iss: "https://identity.example.test", sub: "demo-user", aud: ["demo-api"], iat: now - 30, exp: now + 1800, role: "reader", note: "Fictional sample data" }) +
    ".ZGVtby1zaWduYXR1cmU";
  inspect();
}

$("inspect").addEventListener("click", inspect);
$("example").addEventListener("click", loadExample);
$("clear").addEventListener("click", function () {
  tokenInput.value = "";
  latest = null;
  output.replaceChildren();
  output.hidden = true;
  status.textContent = "Cleared. Paste a token or load the safe example.";
  status.className = "status";
});
$("copy-report").addEventListener("click", async function () {
  if (!latest) { status.textContent = "Inspect a token first."; return; }
  const report = JSON.stringify({
    tool: "JWT Security Workbench",
    note: "Raw compact JWT omitted; sensitive-looking claim values redacted; signature not verified.",
    header: redactSensitive(latest.header),
    payload: redactSensitive(latest.payload),
    analysis: latest.analysis
  }, null, 2);
  try {
    await navigator.clipboard.writeText(report);
    status.textContent = "Token-free inspection report copied.";
  } catch (error) {
    status.textContent = "Clipboard unavailable. Copy the visible JSON manually.";
  }
});
loadExample();
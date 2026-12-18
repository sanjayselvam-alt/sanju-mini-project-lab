import init, {
  analyze_jwt,
  parse_jwt
} from "../assets/rust/sanju_mini_lab_core.js";

await init();

export function parseJwt(input) {
  return JSON.parse(parse_jwt(input));
}

export function analyzeJwt(decoded, nowMs) {
  const nowSeconds = (nowMs === undefined ? Date.now() : nowMs) / 1000;
  return JSON.parse(analyze_jwt(JSON.stringify(decoded), nowSeconds));
}

export function formatNumericDate(value) {
  if (typeof value !== "number" || !Number.isFinite(value) || Math.abs(value) > 8.64e12) return "—";
  try { return new Date(value * 1000).toISOString(); }
  catch { return "—"; }
}

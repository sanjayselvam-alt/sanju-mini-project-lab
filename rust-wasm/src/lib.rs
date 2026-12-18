use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use base64::Engine;
use regex::Regex;
use serde_json::{json, Map, Value};
use std::collections::{BTreeMap, HashMap, HashSet};
use wasm_bindgen::prelude::*;
use url::Url;

#[cfg(target_arch = "wasm32")]
fn js_error(message: impl AsRef<str>) -> JsValue {
    JsValue::from_str(message.as_ref())
}

// Native unit tests cannot create JavaScript exception values. They only need
// to observe the error branch; production WASM builds keep the readable message.
#[cfg(not(target_arch = "wasm32"))]
fn js_error(_message: impl AsRef<str>) -> JsValue {
    JsValue::NULL
}

fn safe_http_url(raw: &str) -> Result<Url, String> {
    let parsed = Url::parse(raw.trim()).map_err(|_| "Enter a valid absolute HTTP(S) URL.".to_string())?;
    if !matches!(parsed.scheme(), "http" | "https") || parsed.host_str().is_none() {
        return Err("Only absolute HTTP and HTTPS URLs are supported.".to_string());
    }
    if !parsed.username().is_empty() || parsed.password().is_some() {
        return Err("Do not embed usernames or passwords in URLs.".to_string());
    }
    if parsed.scheme() == "http" {
        let host = parsed.host_str().unwrap_or_default();
        let loopback = host.eq_ignore_ascii_case("localhost")
            || host.parse::<std::net::IpAddr>().map(|ip| ip.is_loopback()).unwrap_or(false);
        if !loopback {
            return Err("Use HTTPS for public endpoints. HTTP is allowed only for localhost/loopback development.".to_string());
        }
    }
    Ok(parsed)
}

#[wasm_bindgen]
pub fn core_version() -> String {
    "1.0.0".to_string()
}

#[wasm_bindgen]
pub fn validate_endpoint_list(input: &str) -> Result<String, JsValue> {
    let mut urls = Vec::<String>::new();
    let mut seen = HashSet::<String>::new();

    for line in input.lines().map(str::trim).filter(|line| !line.is_empty()) {
        let url = safe_http_url(line).map_err(js_error)?;
        let normalized = url.to_string();
        if seen.insert(normalized.clone()) {
            urls.push(normalized);
        }
    }

    if urls.is_empty() {
        return Err(js_error("Enter at least one HTTPS endpoint."));
    }
    if urls.len() > 10 {
        return Err(js_error("Please check no more than 10 unique endpoints per run."));
    }

    serde_json::to_string(&urls).map_err(|error| js_error(error.to_string()))
}

#[derive(Debug)]
struct CsvRecord {
    cells: Vec<String>,
    line: usize,
}

fn parse_csv(input: &str) -> Result<Vec<CsvRecord>, String> {
    let mut rows = Vec::<CsvRecord>::new();
    let mut row = Vec::<String>::new();
    let mut field = String::new();
    let mut quoted = false;
    let mut line = 1usize;
    let mut start_line = 1usize;
    let mut chars = input.chars().peekable();

    while let Some(ch) = chars.next() {
        if quoted {
            if ch == '"' {
                if chars.peek() == Some(&'"') {
                    chars.next();
                    field.push('"');
                } else {
                    quoted = false;
                }
            } else {
                if ch == '\n' { line += 1; }
                field.push(ch);
            }
            continue;
        }

        match ch {
            '"' => {
                if !field.is_empty() {
                    return Err(format!("Unexpected quote at line {line}."));
                }
                quoted = true;
            }
            ',' => {
                row.push(std::mem::take(&mut field));
            }
            '\n' | '\r' => {
                if ch == '\r' && chars.peek() == Some(&'\n') { chars.next(); }
                row.push(std::mem::take(&mut field));
                if row.iter().any(|value| !value.trim().is_empty()) {
                    rows.push(CsvRecord { cells: std::mem::take(&mut row), line: start_line });
                } else {
                    row.clear();
                }
                line += 1;
                start_line = line;
            }
            _ => field.push(ch),
        }
    }

    if quoted {
        return Err(format!("Unclosed quoted field beginning near line {start_line}."));
    }

    row.push(field);
    if row.iter().any(|value| !value.trim().is_empty()) {
        rows.push(CsvRecord { cells: row, line: start_line });
    }
    Ok(rows)
}

#[wasm_bindgen]
pub fn audit_csv(input: &str, filename: &str, required_json: &str) -> Result<String, JsValue> {
    let clean = input.strip_prefix('\u{feff}').unwrap_or(input);
    let records = parse_csv(clean).map_err(js_error)?;
    if records.is_empty() {
        return Err(js_error("The file is empty."));
    }

    let required: Vec<String> = serde_json::from_str(required_json)
        .map_err(|_| js_error("Required columns must be supplied as a JSON string array."))?;
    let headers: Vec<String> = records[0].cells.iter().map(|value| value.trim().to_string()).collect();

    let mut header_counts = HashMap::<String, usize>::new();
    for header in &headers {
        *header_counts.entry(header.clone()).or_insert(0) += 1;
    }
    let mut duplicate_headers: Vec<String> = header_counts
        .iter()
        .filter(|(name, count)| !name.is_empty() && **count > 1)
        .map(|(name, _)| name.clone())
        .collect();
    duplicate_headers.sort();

    let missing: Vec<String> = required.into_iter().filter(|name| !headers.contains(name)).collect();
    let mut blank_rows = Vec::<Value>::new();
    let mut duplicate_rows = Vec::<Value>::new();
    let mut malformed_rows = Vec::<Value>::new();
    let mut seen = HashMap::<String, usize>::new();
    let mut record_count = 0usize;

    for record in records.iter().skip(1) {
        record_count += 1;
        if record.cells.len() != headers.len() {
            malformed_rows.push(json!({
                "line": record.line,
                "expected": headers.len(),
                "actual": record.cells.len()
            }));
            continue;
        }

        let empty: Vec<String> = record.cells.iter().enumerate()
            .filter(|(_, value)| value.trim().is_empty())
            .map(|(index, _)| headers.get(index).cloned().filter(|v| !v.is_empty()).unwrap_or_else(|| format!("column_{}", index + 1)))
            .collect();
        if !empty.is_empty() {
            blank_rows.push(json!({ "line": record.line, "columns": empty }));
        }

        let normalized: Vec<String> = record.cells.iter().map(|value| value.trim().to_lowercase()).collect();
        let key = serde_json::to_string(&normalized).unwrap_or_default();
        if let Some(first) = seen.get(&key) {
            duplicate_rows.push(json!({ "line": record.line, "first_seen_line": first }));
        } else {
            seen.insert(key, record.line);
        }
    }

    let issues = blank_rows.len() + duplicate_rows.len() + malformed_rows.len() + missing.len() + duplicate_headers.len();
    let report = json!({
        "file": filename,
        "headers": headers,
        "record_count": record_count,
        "issues": issues,
        "ok": issues == 0,
        "missing_required_columns": missing,
        "duplicate_headers": duplicate_headers,
        "blank_rows": blank_rows,
        "duplicate_rows": duplicate_rows,
        "malformed_rows": malformed_rows
    });
    serde_json::to_string(&report).map_err(|error| js_error(error.to_string()))
}

fn normalize_level(level: &str) -> Option<String> {
    let mut value = level.trim().to_ascii_uppercase();
    if value == "WARN" { value = "WARNING".to_string(); }
    matches!(value.as_str(), "TRACE" | "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL" | "FATAL")
        .then_some(value)
}

fn parse_log_line(line: &str) -> Option<(String, String)> {
    let trimmed = line.trim();
    if trimmed.is_empty() { return None; }

    if trimmed.starts_with('{') {
        let value: Value = serde_json::from_str(trimmed).ok()?;
        if !value.is_object() { return None; }
        let object = value.as_object()?;
        let level = object.get("level")
            .or_else(|| object.get("severity"))
            .or_else(|| object.get("log_level"))
            .and_then(Value::as_str)
            .and_then(normalize_level)?;
        let message = object.get("message")
            .or_else(|| object.get("msg"))
            .or_else(|| object.get("event"))
            .map(value_to_text)
            .unwrap_or_else(|| "(empty message)".to_string());
        return Some((level, if message.trim().is_empty() { "(empty message)".to_string() } else { compact_whitespace(&message) }));
    }

    let pattern = Regex::new(r"(?i)^(?:\[[^\]]+\]\s*)?(?:\d{4}-\d\d-\d\d[T ][^\s]+\s+)?(TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\b\s*(?::|\||-)?\s*(.*)$").ok()?;
    let captures = pattern.captures(trimmed)?;
    let level = normalize_level(captures.get(1)?.as_str())?;
    let message = captures.get(2).map(|m| compact_whitespace(m.as_str())).unwrap_or_default();
    Some((level, if message.is_empty() { "(empty message)".to_string() } else { message }))
}

fn compact_whitespace(input: &str) -> String {
    input.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn value_to_text(value: &Value) -> String {
    match value {
        Value::String(text) => text.clone(),
        Value::Null => String::new(),
        _ => value.to_string(),
    }
}

#[wasm_bindgen]
pub fn analyze_logs(input: &str, filename: &str, top: usize) -> Result<String, JsValue> {
    let clean = input.strip_prefix('\u{feff}').unwrap_or(input);
    let lines: Vec<&str> = clean.split('\n').collect();
    let mut severity_counts = BTreeMap::<String, usize>::new();
    let mut error_counts = HashMap::<String, usize>::new();
    let mut unparsed = Vec::<Value>::new();
    let mut parsed_lines = 0usize;
    let mut blank_lines = 0usize;

    for (index, raw_line) in lines.iter().enumerate() {
        let line = raw_line.strip_suffix('\r').unwrap_or(raw_line);
        if line.trim().is_empty() {
            blank_lines += 1;
            continue;
        }
        if let Some((level, message)) = parse_log_line(line) {
            parsed_lines += 1;
            *severity_counts.entry(level.clone()).or_insert(0) += 1;
            if matches!(level.as_str(), "ERROR" | "CRITICAL" | "FATAL") {
                *error_counts.entry(message).or_insert(0) += 1;
            }
        } else if unparsed.len() < 100 {
            let sample: String = line.chars().take(300).collect();
            unparsed.push(json!({ "line": index + 1, "text": sample }));
        }
    }

    let mut top_errors: Vec<(String, usize)> = error_counts.into_iter().collect();
    top_errors.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    let top_limit = top.clamp(1, 100);
    let top_errors: Vec<Value> = top_errors.into_iter().take(top_limit)
        .map(|(message, count)| json!({ "message": message, "count": count }))
        .collect();
    let unparsed_count = lines.iter().filter(|line| !line.trim().is_empty())
        .filter(|line| parse_log_line(line).is_none()).count();

    let report = json!({
        "file": filename,
        "total_lines": lines.len(),
        "parsed_lines": parsed_lines,
        "unparsed_lines": unparsed_count,
        "blank_lines": blank_lines,
        "severity_counts": severity_counts,
        "top_errors": top_errors,
        "unparsed_samples": unparsed
    });
    serde_json::to_string(&report).map_err(|error| js_error(error.to_string()))
}

#[derive(serde::Deserialize)]
struct RepoManifest {
    root: String,
    files: Vec<RepoFile>,
}

#[derive(serde::Deserialize)]
struct RepoFile {
    path: String,
    size: u64,
    #[serde(default)]
    content: Option<String>,
}

#[derive(Debug)]
struct Finding {
    value: Value,
    deduction: u32,
    severity: String,
    path: String,
    code: String,
}

fn add_finding(findings: &mut Vec<Finding>, code: &str, severity: &str, path: &str, message: &str, recommendation: &str, deduction: u32) {
    findings.push(Finding {
        value: json!({
            "code": code, "severity": severity, "path": path,
            "message": message, "recommendation": recommendation, "deduction": deduction
        }),
        deduction, severity: severity.to_string(), path: path.to_string(), code: code.to_string()
    });
}

fn path_ignored(path: &str) -> bool {
    let ignored: HashSet<&str> = [
        ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__",
        ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", "dist", "build", "coverage", ".next", ".turbo"
    ].into_iter().collect();
    path.split('/').any(|part| ignored.contains(part))
}

fn file_extension(path: &str) -> String {
    let name = path.rsplit('/').next().unwrap_or(path);
    name.rsplit_once('.').map(|(_, ext)| format!(".{}", ext.to_lowercase())).unwrap_or_default()
}

fn is_test_path(path: &str) -> bool {
    let directory = Regex::new(r"(?i)(^|/)(tests?|__tests__)(/|$)").unwrap();
    let python = Regex::new(r"(?i)(^|/)(test_[^/]+|[^/]+_test)\.py$").unwrap();
    let js = Regex::new(r"(?i)(^|/)[^/]+\.(test|spec)\.[cm]?[jt]sx?$").unwrap();
    directory.is_match(path) || python.is_match(path) || js.is_match(path)
}

fn is_manifest(name: &str) -> bool {
    matches!(name,
        "requirements.txt" | "pyproject.toml" | "Pipfile" | "Pipfile.lock" | "poetry.lock" | "uv.lock" |
        "package.json" | "package-lock.json" | "pnpm-lock.yaml" | "yarn.lock" | "Cargo.toml" | "Cargo.lock" |
        "go.mod" | "go.sum" | "Gemfile" | "Gemfile.lock" | "composer.json" | "composer.lock" |
        "pom.xml" | "build.gradle" | "build.gradle.kts")
}

fn is_lock(name: &str) -> bool {
    matches!(name, "Pipfile.lock" | "poetry.lock" | "uv.lock" | "package-lock.json" | "pnpm-lock.yaml" |
        "yarn.lock" | "Cargo.lock" | "go.sum" | "Gemfile.lock" | "composer.lock")
}

fn is_text_extension(ext: &str) -> bool {
    matches!(ext,
        ".py" | ".js" | ".jsx" | ".ts" | ".tsx" | ".java" | ".kt" | ".go" | ".rs" | ".rb" |
        ".php" | ".cs" | ".cpp" | ".c" | ".h" | ".hpp" | ".sh" | ".ps1" | ".yaml" | ".yml" |
        ".toml" | ".ini" | ".cfg" | ".json" | ".xml" | ".properties" | ".env" | ".txt" |
        ".conf" | ".gradle" | ".md")
}

fn is_secret_file(path: &str) -> bool {
    let expression = Regex::new(r"(?i)(^|/)(\.env(?:\.[^/]*)?|id_rsa|id_ed25519|credentials\.json)$|\.(pem|p12|pfx|key)$").unwrap();
    expression.is_match(path)
}

fn grade(score: u32) -> &'static str {
    if score >= 90 { "Excellent" }
    else if score >= 75 { "Good" }
    else if score >= 55 { "Needs attention" }
    else { "At risk" }
}

#[wasm_bindgen]
pub fn audit_repository(manifest_json: &str) -> Result<String, JsValue> {
    if manifest_json.len() > 20 * 1024 * 1024 {
        return Err(js_error("Repository scan metadata exceeds the 20 MB safety limit."));
    }
    let mut manifest: RepoManifest = serde_json::from_str(manifest_json)
        .map_err(|_| js_error("Repository scan manifest is invalid."))?;
    if manifest.files.is_empty() { return Err(js_error("Choose a repository folder or a set of files first.")); }
    if manifest.files.len() > 20_000 { return Err(js_error("This demo scans at most 20,000 files at a time. Choose a smaller project folder.")); }

    for file in &mut manifest.files {
        file.path = file.path.replace('\\', "/").trim_start_matches("./").to_string();
    }
    manifest.files.retain(|file| !path_ignored(&file.path));
    if manifest.files.is_empty() { return Err(js_error("No files remained after excluding common generated folders.")); }

    if manifest.files.iter().all(|file| file.path.contains('/')) {
        let mut roots = HashSet::<String>::new();
        for file in &manifest.files {
            roots.insert(file.path.split('/').next().unwrap_or_default().to_string());
        }
        if roots.len() == 1 {
            let prefix = format!("{}/", roots.iter().next().unwrap());
            for file in &mut manifest.files {
                if file.path.starts_with(&prefix) { file.path = file.path[prefix.len()..].to_string(); }
            }
        }
    }

    let paths: Vec<String> = manifest.files.iter().map(|file| file.path.clone()).collect();
    let has_root_name = |names: &[&str]| paths.iter().any(|path| {
        !path.contains('/') && names.iter().any(|name| path.eq_ignore_ascii_case(name))
    });
    let mut findings = Vec::<Finding>::new();

    if !has_root_name(&["README.md", "README.rst", "README.txt"]) {
        add_finding(&mut findings, "README_MISSING", "medium", "README.md", "No README file was found at the repository root.", "Add the project's purpose, setup steps, usage examples, architecture notes and verification instructions.", 8);
    }
    if !paths.iter().any(|path| path.rsplit('/').next().unwrap_or(path).to_lowercase().starts_with("license")) {
        add_finding(&mut findings, "LICENSE_MISSING", "low", "LICENSE", "No license file was detected.", "Choose and add a license that matches how you intend others to use the project.", 3);
    }
    if !paths.iter().any(|path| path == ".gitignore") {
        add_finding(&mut findings, "GITIGNORE_MISSING", "medium", ".gitignore", "No root .gitignore file was found.", "Ignore virtual environments, caches, build output, local secrets and generated files.", 8);
    }

    let workflows: Vec<&String> = paths.iter().filter(|path| Regex::new(r"(?i)^\.github/workflows/.+\.ya?ml$").unwrap().is_match(path)).collect();
    if workflows.is_empty() {
        add_finding(&mut findings, "CI_WORKFLOW_MISSING", "high", ".github/workflows/", "No GitHub Actions workflow was detected.", "Add CI to install dependencies, run tests and perform a lightweight build or syntax check.", 15);
    }

    let manifests: Vec<String> = paths.iter().map(|path| path.rsplit('/').next().unwrap_or(path).to_string()).filter(|name| is_manifest(name)).collect();
    let has_lock = paths.iter().any(|path| is_lock(path.rsplit('/').next().unwrap_or(path)));
    if !manifests.is_empty() && !has_lock {
        add_finding(&mut findings, "LOCKFILE_MISSING", "low", "dependency manifest", "A dependency manifest exists, but no common dependency lockfile was detected.", "Commit a lockfile or document a deliberate version-management strategy for reproducible installs.", 3);
    }

    let mut content_scanned = 0usize;
    let mut content_skipped = 0usize;
    for file in &manifest.files {
        let name = file.path.rsplit('/').next().unwrap_or(&file.path);
        if name == "requirements.txt" {
            if let Some(content) = &file.content {
                for (index, line) in content.lines().enumerate() {
                    let value = line.trim();
                    if value.is_empty() || value.starts_with('#') || value.starts_with('-') || value.starts_with("git+") ||
                        value.starts_with("http://") || value.starts_with("https://") { continue; }
                    let unpinned = Regex::new(r"^[A-Za-z0-9_.-]+\s*(?:\[[^]]+\])?\s*$").unwrap();
                    if unpinned.is_match(value) {
                        add_finding(&mut findings, "UNPINNED_DEPENDENCY", "low", &format!("requirements.txt:{}", index + 1),
                            &format!("Dependency '{}' has no version constraint.", value),
                            "Pin or constrain this dependency, or use a lockfile to make installs reproducible.", 2);
                    }
                }
            }
        }
    }

    let mut critical_files = HashSet::<String>::new();
    for file in &manifest.files {
        let path = &file.path;
        let base = path.rsplit('/').next().unwrap_or(path);
        if is_secret_file(path) && !Regex::new(r"(?i)\.(example|template|sample)$").unwrap().is_match(base) {
            critical_files.insert(path.clone());
            add_finding(&mut findings, "SECRET_FILE", "critical", path,
                "A file name commonly associated with credentials or private keys was found.",
                "Remove real secrets from version control, rotate them, and keep only clearly fake example files.", 25);
        }
        if file.size > 5 * 1024 * 1024 {
            add_finding(&mut findings, "LARGE_FILE", "low", path, "File is larger than the 5 MB browser-demo threshold.",
                "Check whether this file belongs in Git; use Git LFS or external artifact storage for large binaries.", 3);
        }
        if [".ds_store", "thumbs.db"].contains(&base.to_lowercase().as_str()) || path.contains("/__pycache__/") || path.ends_with(".pyc") {
            add_finding(&mut findings, "GENERATED_ARTIFACT", "low", path, "A generated or operating-system-specific artifact appears in the selected files.",
                "Remove generated artifacts from version control and add matching ignore rules.", 3);
        }
    }

    let assignment = Regex::new(r#"(?i)\b(api[_-]?key|access[_-]?token|client[_-]?secret|password|secret)\b\s*[:=]\s*['"]?([A-Za-z0-9_./+=-]{12,})"#).unwrap();
    let placeholders: HashSet<&str> = ["changeme","change_me","replace_me","your_api_key","your-token","example","placeholder","dummy","redacted","none","null"].into_iter().collect();
    for file in &manifest.files {
        if critical_files.contains(&file.path) || !is_text_extension(&file_extension(&file.path)) { continue; }
        let Some(content) = &file.content else {
            if file.size <= 1_000_000 { content_skipped += 1; }
            continue;
        };
        content_scanned += 1;
        for (index, line) in content.lines().enumerate() {
            if let Some(captures) = assignment.captures(line) {
                let key = captures.get(1).map(|m| m.as_str()).unwrap_or_default();
                let value = captures.get(2).map(|m| m.as_str()).unwrap_or_default().trim_matches(|ch| ch == '\'' || ch == '"').to_lowercase();
                let placeholder = placeholders.contains(value.as_str()) || value.starts_with("your_") ||
                    value.starts_with("example_") || value.starts_with("dummy_") || value.chars().all(|ch| matches!(ch, 'x' | '*' | '_' | '-'));
                if !placeholder {
                    add_finding(&mut findings, "POSSIBLE_SECRET", "critical", &format!("{}:{}", file.path, index + 1),
                        &format!("A value assigned to '{}' resembles a hard-coded secret.", key),
                        "Verify the match, remove any real credential from source history, rotate it, and load secrets from environment variables or a secret manager.", 25);
                    break;
                }
            }
        }
    }

    let rank = |severity: &str| match severity { "critical" => 0, "high" => 1, "medium" => 2, "low" => 3, _ => 4 };
    findings.sort_by(|a, b| rank(&a.severity).cmp(&rank(&b.severity)).then_with(|| a.path.cmp(&b.path)).then_with(|| a.code.cmp(&b.code)));
    let deductions: u32 = findings.iter().map(|finding| finding.deduction).sum();
    let score = 100u32.saturating_sub(deductions);
    let mut summary = Map::new();
    for level in ["critical", "high", "medium", "low", "info"] {
        summary.insert(level.to_string(), json!(findings.iter().filter(|item| item.severity == level).count()));
    }
    let passed = !findings.iter().any(|item| item.severity == "critical" || item.severity == "high");
    let report = json!({
        "root": manifest.root,
        "files_scanned": manifest.files.len(),
        "content_files_scanned": content_scanned,
        "content_files_skipped_due_to_limit": content_skipped,
        "score": score,
        "grade": grade(score),
        "passed": passed,
        "summary": summary,
        "findings": findings.into_iter().map(|item| item.value).collect::<Vec<_>>()
    });
    serde_json::to_string(&report).map_err(|error| js_error(error.to_string()))
}

#[wasm_bindgen]
pub fn validate_api_request(request_json: &str) -> Result<String, JsValue> {
    let request: Value = serde_json::from_str(request_json).map_err(|_| js_error("Request configuration is invalid JSON."))?;
    let method = request.get("method").and_then(Value::as_str).unwrap_or("GET").to_ascii_uppercase();
    if !matches!(method.as_str(), "GET" | "POST" | "PUT" | "PATCH" | "DELETE" | "HEAD" | "OPTIONS") {
        return Err(js_error(format!("Unsupported HTTP method: {method}")));
    }
    let raw_url = request.get("url").and_then(Value::as_str).unwrap_or_default();
    let parsed = safe_http_url(raw_url).map_err(js_error)?;
    let body = request.get("body").and_then(Value::as_str).unwrap_or_default();
    if matches!(method.as_str(), "GET" | "HEAD") && !body.trim().is_empty() {
        return Err(js_error(format!("{method} requests cannot include a body in this workbench.")));
    }
    if body.len() > 2 * 1024 * 1024 {
        return Err(js_error("Request body exceeds the 2 MB safety limit."));
    }
    serde_json::to_string(&json!({ "method": method, "url": parsed.to_string() }))
        .map_err(|error| js_error(error.to_string()))
}

fn json_path<'a>(document: &'a Value, expression: &str) -> Result<Option<&'a Value>, String> {
    if expression.is_empty() || expression == "$" { return Ok(Some(document)); }
    if !expression.starts_with('$') { return Err("JSON path must start with $".to_string()); }
    let chars: Vec<char> = expression.chars().collect();
    let mut index = 1usize;
    let mut value = document;
    while index < chars.len() {
        if chars[index] == '.' { index += 1; }
        if index >= chars.len() { break; }
        let token: String;
        if chars[index] == '[' {
            index += 1;
            let start = index;
            while index < chars.len() && chars[index] != ']' { index += 1; }
            if index >= chars.len() { return Err("Unclosed JSON path bracket".to_string()); }
            token = chars[start..index].iter().collect::<String>().trim_matches(['\'', '"']).to_string();
            index += 1;
        } else {
            let start = index;
            while index < chars.len() && chars[index] != '.' && chars[index] != '[' { index += 1; }
            token = chars[start..index].iter().collect::<String>();
        }
        if token.is_empty() { return Err("JSON path contains an empty segment".to_string()); }
        value = if let Ok(position) = token.parse::<usize>() {
            value.get(position).ok_or_else(|| "JSON path did not match a value".to_string())?
        } else {
            value.get(&token).ok_or_else(|| "JSON path did not match a value".to_string())?
        };
    }
    Ok(Some(value))
}

fn comparable_equal(actual: &Value, expected: &Value) -> bool {
    match (actual, expected) {
        (Value::String(a), Value::String(b)) => a.eq_ignore_ascii_case(b),
        _ => actual == expected,
    }
}

fn number_value(value: &Value) -> Option<f64> {
    match value {
        Value::Number(number) => number.as_f64(),
        Value::String(text) => text.trim().parse::<f64>().ok(),
        _ => None,
    }
}

fn compare_values(actual: Option<&Value>, operator: &str, expected: &Value) -> bool {
    let Some(actual) = actual else { return operator == "notEquals"; };
    match operator {
        "exists" => !actual.is_null(),
        "contains" => value_to_text(actual).to_lowercase().contains(&value_to_text(expected).to_lowercase()),
        "notEquals" => !comparable_equal(actual, expected),
        "lessThan" => number_value(actual).zip(number_value(expected)).map(|(a, b)| a < b).unwrap_or(false),
        "greaterThan" => number_value(actual).zip(number_value(expected)).map(|(a, b)| a > b).unwrap_or(false),
        _ => comparable_equal(actual, expected),
    }
}

#[wasm_bindgen]
pub fn evaluate_api_assertions(assertions_json: &str, response_json: &str) -> Result<String, JsValue> {
    let assertions: Vec<Value> = serde_json::from_str(assertions_json).map_err(|_| js_error("Assertions must be a JSON array."))?;
    let response: Value = serde_json::from_str(response_json).map_err(|_| js_error("Response metadata is invalid JSON."))?;
    let mut results = Vec::<Value>::new();

    for (index, assertion) in assertions.iter().enumerate() {
        let kind = assertion.get("type").and_then(Value::as_str).unwrap_or("status");
        let operator = assertion.get("operator").and_then(Value::as_str).unwrap_or("equals");
        let expected = assertion.get("expected").cloned().unwrap_or(Value::Null);
        let mut actual: Option<&Value> = None;
        let mut passed = false;
        let mut description = format!("Assertion {}", index + 1);
        let mut error: Option<String> = None;

        match kind {
            "status" => {
                actual = response.get("status");
                let expected_number = number_value(&expected).map(|n| json!(n as i64)).unwrap_or(expected.clone());
                passed = compare_values(actual, operator, &expected_number);
                description = format!("HTTP status {operator} {}", value_to_text(&expected));
            }
            "responseTime" => {
                actual = response.get("responseTimeMs");
                let expected_number = number_value(&expected).map(|n| json!(n)).unwrap_or(expected.clone());
                passed = compare_values(actual, operator, &expected_number);
                description = format!("Response time {operator} {} ms", value_to_text(&expected));
            }
            "bodyContains" => {
                actual = response.get("bodyText");
                passed = value_to_text(actual.unwrap_or(&Value::String(String::new())))
                    .to_lowercase().contains(&value_to_text(&expected).to_lowercase());
                description = "Response body contains the expected text".to_string();
            }
            "jsonPath" => {
                if response.get("bodyJsonAvailable").and_then(Value::as_bool) != Some(true) {
                    error = Some("Response body is not valid JSON".to_string());
                } else if let Some(document) = response.get("bodyJson") {
                    let path = assertion.get("path").and_then(Value::as_str).unwrap_or("$");
                    match json_path(document, path) {
                        Ok(value) => {
                            actual = value;
                            let parsed_expected = expected.as_str().and_then(|text| serde_json::from_str::<Value>(text).ok()).unwrap_or(expected.clone());
                            passed = compare_values(actual, operator, &parsed_expected);
                        }
                        Err(message) => error = Some(message),
                    }
                    description = format!("JSON path {path} {operator} expected value");
                }
            }
            "header" => {
                let name = assertion.get("headerName").and_then(Value::as_str).unwrap_or_default().to_lowercase();
                actual = response.get("headers").and_then(|headers| headers.get(&name));
                passed = compare_values(actual, operator, &expected);
                description = format!("Response header {} {operator}", if name.is_empty() { "(unnamed)" } else { &name });
            }
            _ => error = Some(format!("Unsupported assertion type: {kind}")),
        }

        if let Some(message) = error {
            description.push_str(" — ");
            description.push_str(&message);
            passed = false;
        }
        results.push(json!({ "type": kind, "passed": passed, "message": description }));
    }

    serde_json::to_string(&results).map_err(|error| js_error(error.to_string()))
}

const KNOWN_ALGORITHMS: &[&str] = &[
    "HS256", "HS384", "HS512", "RS256", "RS384", "RS512", "PS256", "PS384", "PS512",
    "ES256", "ES384", "ES512", "EdDSA"
];
const SENSITIVE_KEYS: &[&str] = &[
    "password", "passwd", "secret", "client_secret", "api_key", "access_token", "refresh_token", "private_key"
];

fn decode_jwt_segment(segment: &str, label: &str) -> Result<Value, String> {
    if segment.is_empty() || !segment.bytes().all(|byte| byte.is_ascii_alphanumeric() || byte == b'_' || byte == b'-') || segment.len() % 4 == 1 {
        return Err(format!("{label} segment is not valid base64url."));
    }
    let bytes = URL_SAFE_NO_PAD.decode(segment).map_err(|_| format!("{label} segment could not be decoded as base64url."))?;
    let text = String::from_utf8(bytes).map_err(|_| format!("{label} segment is not valid UTF-8."))?;
    let value: Value = serde_json::from_str(&text).map_err(|_| format!("{label} segment does not contain valid JSON."))?;
    if !value.is_object() { return Err(format!("{label} JSON must be an object.")); }
    Ok(value)
}

#[wasm_bindgen]
pub fn parse_jwt(input: &str) -> Result<String, JsValue> {
    let token = input.trim().strip_prefix("Bearer ").or_else(|| input.trim().strip_prefix("bearer "))
        .unwrap_or(input.trim()).trim();
    if token.is_empty() { return Err(js_error("Paste a JWT to begin.")); }
    if token.len() > 32_768 { return Err(js_error("Token exceeds the 32,768-character safety limit.")); }
    let parts: Vec<&str> = token.split('.').collect();
    if parts.len() != 3 { return Err(js_error("A compact JWT must contain exactly three dot-separated segments.")); }
    if !parts[2].is_empty() && !parts[2].bytes().all(|byte| byte.is_ascii_alphanumeric() || byte == b'_' || byte == b'-') {
        return Err(js_error("Signature segment contains invalid base64url characters."));
    }
    let header = decode_jwt_segment(parts[0], "Header").map_err(js_error)?;
    let payload = decode_jwt_segment(parts[1], "Payload").map_err(js_error)?;
    let report = json!({
        "tokenLength": token.len(),
        "header": header,
        "payload": payload,
        "signaturePresent": !parts[2].is_empty()
    });
    serde_json::to_string(&report).map_err(|error| js_error(error.to_string()))
}

fn valid_numeric_date(value: Option<&Value>) -> Option<f64> {
    let number = value?.as_f64()?;
    (number.is_finite() && number.abs() <= 8.64e12).then_some(number)
}

fn add_jwt_finding(findings: &mut Vec<Value>, id: &str, severity: &str, title: &str, detail: &str) {
    findings.push(json!({ "id": id, "severity": severity, "title": title, "detail": detail }));
}

fn collect_sensitive_claims(value: &Value, path: &str, found: &mut Vec<String>) {
    if found.len() >= 8 { return; }
    match value {
        Value::Object(object) => {
            for (key, child) in object {
                let next = if path.is_empty() { key.clone() } else { format!("{path}.{key}") };
                if SENSITIVE_KEYS.iter().any(|sensitive| key.eq_ignore_ascii_case(sensitive)) && found.len() < 8 {
                    found.push(next.clone());
                }
                collect_sensitive_claims(child, &next, found);
                if found.len() >= 8 { break; }
            }
        }
        Value::Array(items) => for item in items { collect_sensitive_claims(item, path, found); if found.len() >= 8 { break; } },
        _ => {}
    }
}

#[wasm_bindgen]
pub fn analyze_jwt(decoded_json: &str, now_seconds: f64) -> Result<String, JsValue> {
    let decoded: Value = serde_json::from_str(decoded_json).map_err(|_| js_error("Decoded JWT data is invalid."))?;
    let header = decoded.get("header").filter(|value| value.is_object()).ok_or_else(|| js_error("A decoded JWT header is required."))?;
    let payload = decoded.get("payload").filter(|value| value.is_object()).ok_or_else(|| js_error("A decoded JWT payload is required."))?;
    let signature_present = decoded.get("signaturePresent").and_then(Value::as_bool).unwrap_or(false);
    let h = header.as_object().unwrap();
    let p = payload.as_object().unwrap();
    let now = now_seconds.floor();
    let alg = h.get("alg").and_then(Value::as_str).unwrap_or("(missing)");
    let mut findings = Vec::<Value>::new();

    if alg == "none" {
        add_jwt_finding(&mut findings, "alg-none", "critical", "Unsecured algorithm", "The token declares alg=none. Never accept it for authentication or authorization.");
    } else if alg.starts_with("HS") {
        add_jwt_finding(&mut findings, "symmetric", "warning", "Shared-secret algorithm", "HMAC uses a shared secret. Keep key handling server-side and enforce an algorithm allow-list.");
    } else if !KNOWN_ALGORITHMS.contains(&alg) {
        add_jwt_finding(&mut findings, "unknown-alg", "warning", "Unknown or missing algorithm", "Reject unexpected algorithms using a server-side allow-list.");
    }
    if !signature_present && alg != "none" {
        add_jwt_finding(&mut findings, "empty-signature", "critical", "Empty signature segment", "A token using a signing algorithm must have a signature.");
    } else if signature_present {
        add_jwt_finding(&mut findings, "signature-unverified", "info", "Signature not verified", "A signature is present, but this tool does not verify its cryptographic validity.");
    }
    match p.get("exp") {
        None => add_jwt_finding(&mut findings, "missing-exp", "warning", "No expiration claim", "Define a short, explicit token lifetime."),
        Some(value) if valid_numeric_date(Some(value)).is_none() => add_jwt_finding(&mut findings, "invalid-exp", "warning", "Invalid expiration claim", "The exp claim should be a finite NumericDate in seconds."),
        Some(value) if value.as_f64().unwrap_or(f64::INFINITY) <= now => add_jwt_finding(&mut findings, "expired", "critical", "Token is expired", "The exp time has passed."),
        Some(value) if value.as_f64().unwrap_or(f64::INFINITY) - now <= 300.0 => add_jwt_finding(&mut findings, "expiring", "warning", "Token expires soon", "The token expires within five minutes."),
        _ => {}
    }
    if let Some(value) = p.get("nbf") {
        if valid_numeric_date(Some(value)).is_none() {
            add_jwt_finding(&mut findings, "invalid-nbf", "warning", "Invalid not-before claim", "The nbf value should be a finite NumericDate.");
        } else if value.as_f64().unwrap_or(0.0) > now {
            add_jwt_finding(&mut findings, "not-yet-valid", "warning", "Token is not active yet", "The nbf time is in the future.");
        }
    }
    if valid_numeric_date(p.get("iat")).map(|iat| iat > now + 60.0).unwrap_or(false) {
        add_jwt_finding(&mut findings, "future-iat", "warning", "Issued-at time is in the future", "Check clock synchronization and issuer logic.");
    }
    if let (Some(exp), Some(iat)) = (valid_numeric_date(p.get("exp")), valid_numeric_date(p.get("iat"))) {
        if exp - iat > 86_400.0 {
            add_jwt_finding(&mut findings, "long-life", "warning", "Long token lifetime", "The exp-to-iat interval exceeds 24 hours.");
        }
    }
    if h.contains_key("jku") || h.contains_key("x5u") {
        add_jwt_finding(&mut findings, "remote-key-url", "warning", "Remote key URL supplied", "Treat jku and x5u as untrusted. Do not fetch token-provided URLs blindly.");
    }
    if h.contains_key("crit") {
        add_jwt_finding(&mut findings, "critical-header", "warning", "Critical JOSE header present", "Reject unsupported critical extensions.");
    }
    if h.contains_key("kid") {
        add_jwt_finding(&mut findings, "kid", "info", "Key ID is untrusted input", "Use kid only to select from a fixed trusted key set.");
    }
    let mut sensitive = Vec::new();
    collect_sensitive_claims(payload, "", &mut sensitive);
    if !sensitive.is_empty() {
        add_jwt_finding(&mut findings, "sensitive-claims", "warning", "Possible sensitive data", &format!("Sensitive-looking claim names: {}. JWT payloads are encoded, not encrypted.", sensitive.join(", ")));
    } else {
        add_jwt_finding(&mut findings, "readable-payload", "info", "Payload is readable", "Base64url is encoding, not encryption.");
    }
    if !p.contains_key("iss") { add_jwt_finding(&mut findings, "missing-iss", "info", "No issuer claim", "Validate iss against the expected identity provider where required."); }
    if !p.contains_key("aud") { add_jwt_finding(&mut findings, "missing-aud", "info", "No audience claim", "Validate aud so a token is not accepted by an unintended service."); }

    let mut counts = Map::new();
    for level in ["critical", "warning", "info"] {
        counts.insert(level.to_string(), json!(findings.iter().filter(|item| item.get("severity").and_then(Value::as_str) == Some(level)).count()));
    }
    let report = json!({
        "algorithm": alg,
        "signatureStatus": if signature_present { "Present — not verified" } else { "Empty" },
        "findings": findings,
        "counts": counts
    });
    serde_json::to_string(&report).map_err(|error| js_error(error.to_string()))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_jwt() -> String {
        let header = URL_SAFE_NO_PAD.encode(r#"{"alg":"HS256","typ":"JWT"}"#);
        let payload = URL_SAFE_NO_PAD.encode(r#"{"sub":"demo","exp":2000000000,"iss":"test","aud":"api"}"#);
        let signature = URL_SAFE_NO_PAD.encode("test-signature");
        format!("{header}.{payload}.{signature}")
    }

    #[test]
    fn endpoint_validation_deduplicates_and_blocks_cleartext_public_urls() {
        let result = validate_endpoint_list("https://example.com/health\nhttps://example.com/health\nhttp://localhost:3000/health").unwrap();
        let values: Vec<String> = serde_json::from_str(&result).unwrap();
        assert_eq!(values.len(), 2);
        assert!(validate_endpoint_list("http://example.com/").is_err());
        assert!(validate_endpoint_list("https://user:pass@example.com/").is_err());
    }

    #[test]
    fn csv_handles_quotes_duplicates_and_missing_cells() {
        let result = audit_csv("id,name\n1,\"Ada, Lovelace\"\n1,\"Ada, Lovelace\"\n2,\n", "sample.csv", r#"["email"]"#).unwrap();
        let report: Value = serde_json::from_str(&result).unwrap();
        assert_eq!(report["record_count"], 3);
        assert_eq!(report["missing_required_columns"][0], "email");
        assert_eq!(report["duplicate_rows"].as_array().unwrap().len(), 1);
        assert_eq!(report["blank_rows"].as_array().unwrap().len(), 1);
    }

    #[test]
    fn csv_rejects_unclosed_quoted_values() {
        assert!(audit_csv("name\n\"broken", "bad.csv", "[]").is_err());
    }

    #[test]
    fn loglens_groups_structured_and_plain_text_errors() {
        let result = analyze_logs("2026-12-18T10:00:01Z ERROR database timeout\n{\"level\":\"error\",\"message\":\"database timeout\"}\nplain text\n", "sample.log", 5).unwrap();
        let report: Value = serde_json::from_str(&result).unwrap();
        assert_eq!(report["parsed_lines"], 2);
        assert_eq!(report["top_errors"][0]["count"], 2);
        assert_eq!(report["unparsed_lines"], 1);
    }

    #[test]
    fn repository_doctor_flags_secret_files_and_missing_ci() {
        let input = json!({
            "root": "sample",
            "files": [
                {"path":"README.md","size":10},
                {"path":".env","size":20},
                {"path":".gitignore","size":10},
                {"path":"main.py","size":80,"content":"API_KEY = 'abcdefghijklmnopqrstuvwxyz123456'\n"},
                {"path":"tests/test_main.py","size":40,"content":"def test_ok(): pass\n"}
            ]
        }).to_string();
        let result = audit_repository(&input).unwrap();
        let report: Value = serde_json::from_str(&result).unwrap();
        assert_eq!(report["summary"]["critical"], 2);
        assert!(report["findings"].as_array().unwrap().iter().any(|item| item["code"] == "CI_WORKFLOW_MISSING"));
    }

    #[test]
    fn api_request_validation_rejects_embedded_credentials_and_cleartext_public_urls() {
        assert!(validate_api_request(r#"{"method":"GET","url":"https://example.com","body":""}"#).is_ok());
        assert!(validate_api_request(r#"{"method":"GET","url":"https://user:secret@example.com","body":""}"#).is_err());
        assert!(validate_api_request(r#"{"method":"GET","url":"http://example.com","body":""}"#).is_err());
    }

    #[test]
    fn assertions_support_json_paths_and_numeric_comparisons() {
        let assertions = r#"[{"type":"jsonPath","path":"$.data[0].id","operator":"equals","expected":"7"},{"type":"responseTime","operator":"lessThan","expected":"500"}]"#;
        let response = r#"{"bodyJsonAvailable":true,"bodyJson":{"data":[{"id":7}]},"responseTimeMs":120}"#;
        let result = evaluate_api_assertions(assertions, response).unwrap();
        let values: Value = serde_json::from_str(&result).unwrap();
        assert_eq!(values[0]["passed"], true);
        assert_eq!(values[1]["passed"], true);
    }

    #[test]
    fn jwt_parser_and_security_review_never_claim_signature_verification() {
        let decoded: Value = serde_json::from_str(&parse_jwt(&sample_jwt()).unwrap()).unwrap();
        assert_eq!(decoded["header"]["alg"], "HS256");
        let analysis: Value = serde_json::from_str(&analyze_jwt(&decoded.to_string(), 1_900_000_000.0).unwrap()).unwrap();
        assert_eq!(analysis["signatureStatus"], "Present — not verified");
        assert!(analysis["findings"].as_array().unwrap().iter().any(|item| item["id"] == "signature-unverified"));
    }

    #[test]
    fn jwt_input_has_strict_size_and_segment_limits() {
        assert!(parse_jwt("a.b.c").is_err());
        assert!(parse_jwt(&"x".repeat(33_000)).is_err());
    }
}

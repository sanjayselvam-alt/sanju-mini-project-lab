import init, { audit_repository } from "../assets/rust/sanju_mini_lab_core.js";

await init();

"use strict";

const $ = (selector) => document.querySelector(selector);
const IGNORED_DIRS = new Set([".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", "dist", "build", "coverage", ".next", ".turbo"]);
const TEXT_EXTS = new Set([".py",".js",".jsx",".ts",".tsx",".java",".kt",".go",".rs",".rb",".php",".cs",".cpp",".c",".h",".hpp",".sh",".ps1",".yaml",".yml",".toml",".ini",".cfg",".json",".xml",".properties",".env",".txt",".conf",".gradle",".md"]);
const SECRET_NAME = /(^|\/)(\.env(?:\.[^/]*)?|id_rsa|id_ed25519|credentials\.json)$|\.(pem|p12|pfx|key)$/i;
let latestReport = null;

async function scanFiles(fileList, label) {
  const selected = Array.from(fileList || []);
  if (!selected.length) return null;
  if (selected.length > 20_000) throw new Error("This demo scans at most 20,000 files at a time. Choose a smaller project folder.");

  let all = selected.map(file => ({
    file,
    path: (file.webkitRelativePath || file.name).replace(/\\/g, "/").replace(/^\.\//, "")
  })).filter(item => !item.path.split("/").some(part => IGNORED_DIRS.has(part)));

  if (all.length && all.every(item => item.path.includes("/"))) {
    const roots = new Set(all.map(item => item.path.split("/")[0]));
    if (roots.size === 1) {
      const prefix = [...roots][0] + "/";
      all.forEach(item => { item.path = item.path.slice(prefix.length); });
    }
  }
  if (!all.length) throw new Error("No files remained after excluding common generated folders.");

  const manifest = [];
  let contentBytes = 0;
  const maxContentBytes = 12 * 1024 * 1024;
  for (const item of all) {
    const entry = { path: item.path, size: item.file.size };
    const base = item.path.split("/").pop();
    const ext = base.includes(".") ? "." + base.split(".").pop().toLowerCase() : "";
    if (item.file.size <= 1_000_000 && TEXT_EXTS.has(ext) && !SECRET_NAME.test(item.path)) {
      try {
        const content = await item.file.text();
        const size = new TextEncoder().encode(content).length;
        if (contentBytes + size <= maxContentBytes) {
          entry.content = content;
          contentBytes += size;
        }
      } catch { /* File content is optional; path and size checks still run locally. */ }
    }
    manifest.push(entry);
  }
  return JSON.parse(audit_repository(JSON.stringify({ root: label, files: manifest })));
}

function render(report) {
  latestReport = report;
  $("#results").classList.remove("hidden");
  $("#scan-meta").textContent = `${report.root} · completed locally in your browser`;
  $("#score").textContent = report.score;
  $("#score-fill").style.width = report.score + "%";
  $("#grade").textContent = report.grade;
  $("#files-count").textContent = report.files_scanned.toLocaleString();
  $("#findings-count").textContent = report.findings.length;
  $("#severity-grid").replaceChildren();
  ["critical","high","medium","low","info"].forEach(level => {
    const card = document.createElement("div"); card.className = `severity ${level}`;
    const value = document.createElement("b"); value.textContent = report.summary[level] || 0;
    const name = document.createElement("span"); name.textContent = level;
    card.append(value,name); $("#severity-grid").append(card);
  });
  renderFindings();
  $("#results").scrollIntoView({behavior:"smooth",block:"start"});
}
function renderFindings() {
  const list=$("#findings-list"); list.replaceChildren();
  const filter=$("#severity-filter").value;
  const data=latestReport.findings.filter(item => filter==="all" || item.severity===filter);
  if(!data.length){const empty=document.createElement("div");empty.className="empty-state";empty.textContent=latestReport.findings.length?"No findings at this severity.":"No issues detected by the configured checks.";list.append(empty);return;}
  data.forEach(item=>{
    const card=document.createElement("article"); card.className="finding";
    const head=document.createElement("div");head.className="finding-head";
    const badge=document.createElement("span");badge.className=`badge ${item.severity}`;badge.textContent=item.severity;
    const code=document.createElement("code");code.textContent=item.code+" · "+item.path;
    head.append(badge,code);
    const title=document.createElement("h4");title.textContent=item.message;
    const fix=document.createElement("p");fix.className="fix";fix.textContent="Recommendation: "+item.recommendation;
    card.append(head,title,fix);list.append(card);
  });
}
async function handleSelection(input,label) {
  if(!input.files?.length)return;
  $("#selection").textContent=`Selected ${input.files.length.toLocaleString()} files. Checking locally…`;
  try {
    const report=await scanFiles(input.files,label);
    $("#selection").textContent=`Scan complete: ${report.files_scanned.toLocaleString()} files checked. No files were changed or uploaded. Rust inspected ${report.content_files_scanned} readable file(s) for text-based rules; ${report.content_files_skipped_due_to_limit} file(s) were skipped by the local scan limits.`;
    render(report);
  } catch(error) {
    $("#selection").textContent=error.message||"Scan failed.";
  }
}
$("#folder-input").addEventListener("change",event=>handleSelection(event.target,"Selected repository folder"));
$("#files-input").addEventListener("change",event=>handleSelection(event.target,"Selected files"));
$("#severity-filter").addEventListener("change",renderFindings);
$("#copy-btn").addEventListener("click",async()=>{
  if(!latestReport)return;
  try { await navigator.clipboard.writeText(JSON.stringify(latestReport,null,2)); $("#copy-btn").textContent="Copied"; setTimeout(()=>$("#copy-btn").textContent="Copy JSON",1200); }
  catch { $("#copy-btn").textContent="Clipboard unavailable"; }
});
$("#download-btn").addEventListener("click",()=>{
  if(!latestReport)return;
  const blob=new Blob([JSON.stringify(latestReport,null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);const anchor=document.createElement("a");anchor.href=url;anchor.download="repo-doctor-report.json";anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
$("#sample-btn").addEventListener("click",()=>{
  const findings=[
    {code:"SECRET_FILE",severity:"critical",path:".env",message:"A file name commonly associated with credentials or private keys was found.",recommendation:"Remove real secrets from version control, rotate them, and keep only clearly fake example files.",deduction:25},
    {code:"CI_WORKFLOW_MISSING",severity:"high",path:".github/workflows/",message:"No GitHub Actions workflow was detected.",recommendation:"Add CI to install dependencies, run tests and perform a lightweight build or syntax check.",deduction:15},
    {code:"LOCKFILE_MISSING",severity:"low",path:"dependency manifest",message:"A dependency manifest exists, but no common dependency lockfile was detected.",recommendation:"Commit a lockfile or document a deliberate version-management strategy for reproducible installs.",deduction:3},
    {code:"UNPINNED_DEPENDENCY",severity:"low",path:"requirements.txt:1",message:"Dependency 'requests' has no version constraint.",recommendation:"Pin or constrain this dependency, or use a lockfile to make installs reproducible.",deduction:2}
  ];
  $("#selection").textContent="Loaded a simulated example. This is sample data, not a scan of your files.";
  render({root:"sample-repository/",files_scanned:8,content_files_scanned:1,content_files_skipped_due_to_limit:0,score:55,grade:"Needs attention",passed:false,summary:{critical:1,high:1,medium:0,low:2,info:0},findings});
});
document.querySelectorAll(".choose-btn").forEach(label=>{
  label.addEventListener("keydown",event=>{
    if(event.key==="Enter"||event.key===" "){event.preventDefault();document.getElementById(label.htmlFor)?.click();}
  });
});

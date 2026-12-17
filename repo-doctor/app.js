"use strict";

const $ = (selector) => document.querySelector(selector);
const ignoredDirs = new Set([".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", "dist", "build", "coverage", ".next", ".turbo"]);
const textExts = new Set([".py",".js",".jsx",".ts",".tsx",".java",".kt",".go",".rs",".rb",".php",".cs",".cpp",".c",".h",".hpp",".sh",".ps1",".yaml",".yml",".toml",".ini",".cfg",".json",".xml",".properties",".env",".txt",".conf",".gradle",".md"]);
const lockNames = new Set(["Pipfile.lock","poetry.lock","uv.lock","package-lock.json","pnpm-lock.yaml","yarn.lock","Cargo.lock","go.sum","Gemfile.lock","composer.lock"]);
const manifestNames = new Set(["requirements.txt","pyproject.toml","Pipfile","Pipfile.lock","poetry.lock","uv.lock","package.json","package-lock.json","pnpm-lock.yaml","yarn.lock","Cargo.toml","Cargo.lock","go.mod","go.sum","Gemfile","Gemfile.lock","composer.json","composer.lock","pom.xml","build.gradle","build.gradle.kts"]);
const secretName = /(^|\/)(\.env(?:\.[^/]*)?|id_rsa|id_ed25519|credentials\.json)$|\.(pem|p12|pfx|key)$/i;
const secretAssignment = /\b(api[_-]?key|access[_-]?token|client[_-]?secret|password|secret)\b\s*[:=]\s*['"]?([A-Za-z0-9_./+=-]{12,})/i;
const placeholders = new Set(["changeme","change_me","replace_me","your_api_key","your-token","example","placeholder","dummy","redacted","none","null"]);

let latestReport = null;

function ignored(path) {
  return path.split("/").some((part) => ignoredDirs.has(part));
}
function extension(path) {
  const name = path.split("/").pop();
  const i = name.lastIndexOf(".");
  return i < 0 ? "" : name.slice(i).toLowerCase();
}
function hasTest(path) {
  return /(^|\/)(tests?|__tests__)(\/|$)/i.test(path)
    || /(^|\/)(test_[^/]+|[^/]+_test)\.py$/i.test(path)
    || /(^|\/)[^/]+\.(test|spec)\.[cm]?[jt]sx?$/i.test(path);
}
function grade(score) {
  return score >= 90 ? "Excellent" : score >= 75 ? "Good" : score >= 55 ? "Needs attention" : "At risk";
}
async function readSmall(file) {
  if (file.size > 1_000_000) return null;
  try { return await file.text(); } catch { return null; }
}
async function scanFiles(fileList, label) {
  const selected = Array.from(fileList);
  if (!selected.length) return null;
  const all = selected.map((file) => ({
    file,
    path: (file.webkitRelativePath || file.name).replace(/\\/g, "/").replace(/^\.\//, "")
  })).filter((item) => !ignored(item.path));
  // Folder pickers include the selected directory name in webkitRelativePath.
  // Strip that one shared prefix so root README/.gitignore and .github paths match.
  if (all.length && all.every((item) => item.path.includes("/"))) {
    const firstParts = new Set(all.map((item) => item.path.split("/")[0]));
    if (firstParts.size === 1) {
      const prefix = [...firstParts][0] + "/";
      all.forEach((item) => { item.path = item.path.slice(prefix.length); });
    }
  }
  if (!all.length) throw new Error("No files remained after excluding common generated folders.");
  if (all.length > 20000) throw new Error("This demo scans at most 20,000 files at a time. Choose a smaller project folder.");
  const paths = all.map((item) => item.path);
  const findings = [];
  const add = (code,severity,path,message,recommendation,deduction) => findings.push({code,severity,path,message,recommendation,deduction});
  const hasRootName = (names) => paths.some((path) => {
    const parts = path.split("/");
    return parts.length === 1 && names.includes(parts[0].toLowerCase());
  });

  if (!hasRootName(["readme.md","readme.rst","readme.txt"])) add("README_MISSING","medium","README.md","No README file was found at the repository root.","Add the project's purpose, setup steps, usage examples, architecture notes and verification instructions.",8);
  if (!paths.some((path) => path.split("/").pop().toLowerCase().startsWith("license"))) add("LICENSE_MISSING","low","LICENSE","No license file was detected.","Choose and add a license that matches how you intend others to use the project.",3);
  if (!paths.includes(".gitignore")) add("GITIGNORE_MISSING","medium",".gitignore","No root .gitignore file was found.","Ignore virtual environments, caches, build output, local secrets and generated files.",8);

  const workflows = paths.filter((path) => /^\.github\/workflows\/.+\.ya?ml$/i.test(path));
  if (!workflows.length) add("CI_WORKFLOW_MISSING","high",".github/workflows/","No GitHub Actions workflow was detected.","Add CI to install dependencies, run tests and perform a lightweight build or syntax check.",15);

  const names = new Set(paths.map((path) => path.split("/").pop()));
  const manifests = paths.filter((path) => manifestNames.has(path.split("/").pop()));
  const hasLock = paths.some((path) => lockNames.has(path.split("/").pop()));
  if (manifests.length && !hasLock) add("LOCKFILE_MISSING","low","dependency manifest","A dependency manifest exists, but no common dependency lockfile was detected.","Commit a lockfile or document a deliberate version-management strategy for reproducible installs.",3);
  const req = all.find((item) => item.path.split("/").pop() === "requirements.txt");
  if (req) {
    const content = await readSmall(req.file);
    if (content) content.split(/\r?\n/).forEach((line,index) => {
      const text = line.trim();
      if (!text || text.startsWith("#") || text.startsWith("-") || /^(git\+|https?:\/\/)/i.test(text)) return;
      if (/^[A-Za-z0-9_.-]+\s*(?:\[[^]]+\])?\s*$/.test(text)) add("UNPINNED_DEPENDENCY","low",`requirements.txt:${index+1}`,`Dependency '${text}' has no version constraint.`,"Pin or constrain this dependency, or use a lockfile to make installs reproducible.",2);
    });
  }
  if (!paths.some(hasTest)) add("TESTS_MISSING","medium","tests/","No common automated test file or test directory was detected.","Add tests for core logic, edge cases and failure paths, then run them in CI.",8);

  const criticalFiles = [];
  for (const item of all) {
    const path = item.path;
    const base = path.split("/").pop();
    if (secretName.test(path) && !/\.(example|template|sample)$/i.test(base)) {
      criticalFiles.push(path);
      add("SECRET_FILE","critical",path,"A file name commonly associated with credentials or private keys was found.","Remove real secrets from version control, rotate them, and keep only clearly fake example files.",25);
    }
    if (item.file.size > 5 * 1024 * 1024) add("LARGE_FILE","low",path,"File is larger than the 5 MB browser-demo threshold.","Check whether this file belongs in Git; use Git LFS or external artifact storage for large binaries.",3);
    if ([".ds_store","thumbs.db"].includes(base.toLowerCase()) || /(^|\/)__pycache__\//.test(path) || path.endsWith(".pyc")) add("GENERATED_ARTIFACT","low",path,"A generated or operating-system-specific artifact appears in the selected files.","Remove generated artifacts from version control and add matching ignore rules.",3);
  }

  for (const item of all) {
    if (criticalFiles.includes(item.path) || !textExts.has(extension(item.path))) continue;
    const content = await readSmall(item.file);
    if (!content) continue;
    const lines = content.split(/\r?\n/);
    for (let i = 0; i < lines.length; i++) {
      const match = lines[i].match(secretAssignment);
      if (!match) continue;
      const value = match[2].replace(/^['"]|['"]$/g,"").toLowerCase();
      if (placeholders.has(value) || value.startsWith("your_") || value.startsWith("example_") || value.startsWith("dummy_") || /^[x*_\-]+$/.test(value)) continue;
      add("POSSIBLE_SECRET","critical",`${item.path}:${i+1}`,`A value assigned to '${match[1]}' resembles a hard-coded secret.`,"Verify the match, remove any real credential from source history, rotate it, and load secrets from environment variables or a secret manager.",25);
      break;
    }
  }

  const rank = {critical:0,high:1,medium:2,low:3,info:4};
  findings.sort((a,b) => rank[a.severity]-rank[b.severity] || a.path.localeCompare(b.path) || a.code.localeCompare(b.code));
  const score = Math.max(0,100-findings.reduce((sum,item)=>sum+item.deduction,0));
  const summary = Object.fromEntries(["critical","high","medium","low","info"].map((level)=>[level,findings.filter((f)=>f.severity===level).length]));
  return {root:label,files_scanned:all.length,score,grade:grade(score),passed:!findings.some((f)=>["critical","high"].includes(f.severity)),summary,findings};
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
  ["critical","high","medium","low","info"].forEach((level)=>{
    const card=document.createElement("div");card.className=`severity ${level}`;
    const value=document.createElement("b");value.textContent=report.summary[level]||0;
    const name=document.createElement("span");name.textContent=level;
    card.append(value,name);$("#severity-grid").append(card);
  });
  renderFindings();
  $("#results").scrollIntoView({behavior:"smooth",block:"start"});
}
function renderFindings() {
  const list=$("#findings-list");list.replaceChildren();
  const filter=$("#severity-filter").value;
  const data=latestReport.findings.filter((item)=>filter==="all"||item.severity===filter);
  if(!data.length){
    const empty=document.createElement("div");empty.className="empty-state";
    empty.textContent=latestReport.findings.length ? "No findings at this severity." : "No issues detected by the configured checks.";
    list.append(empty);return;
  }
  data.forEach((item)=>{
    const card=document.createElement("article");card.className="finding";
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
    $("#selection").textContent=`Scan complete: ${report.files_scanned.toLocaleString()} files checked. No files were changed or uploaded.`;
    render(report);
  } catch(error) {
    $("#selection").textContent=error.message||"Scan failed.";
  }
}
$("#folder-input").addEventListener("change",(event)=>handleSelection(event.target,"Selected repository folder"));
$("#files-input").addEventListener("change",(event)=>handleSelection(event.target,"Selected files"));
$("#severity-filter").addEventListener("change",renderFindings);
$("#copy-btn").addEventListener("click",async()=>{
  if(!latestReport)return;
  try {await navigator.clipboard.writeText(JSON.stringify(latestReport,null,2));$("#copy-btn").textContent="Copied";setTimeout(()=>$("#copy-btn").textContent="Copy JSON",1200);}
  catch {$("#copy-btn").textContent="Clipboard unavailable";}
});
$("#download-btn").addEventListener("click",()=>{
  if(!latestReport)return;
  const blob=new Blob([JSON.stringify(latestReport,null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);const anchor=document.createElement("a");
  anchor.href=url;anchor.download="repo-doctor-report.json";anchor.click();URL.revokeObjectURL(url);
});

$("#sample-btn").addEventListener("click",()=>{
  const sample=[
    "README.md",".env",".gitignore","requirements.txt","main.py",
    "src/app.py","tests/test_app.py","assets/archive.bin"
  ];
  const findings=[
    {code:"SECRET_FILE",severity:"critical",path:".env",message:"A file name commonly associated with credentials or private keys was found.",recommendation:"Remove real secrets from version control, rotate them, and keep only clearly fake example files.",deduction:25},
    {code:"CI_WORKFLOW_MISSING",severity:"high",path:".github/workflows/",message:"No GitHub Actions workflow was detected.",recommendation:"Add CI to install dependencies, run tests and perform a lightweight build or syntax check.",deduction:15},
    {code:"LOCKFILE_MISSING",severity:"low",path:"dependency manifest",message:"A dependency manifest exists, but no common dependency lockfile was detected.",recommendation:"Commit a lockfile or document a deliberate version-management strategy for reproducible installs.",deduction:3},
    {code:"UNPINNED_DEPENDENCY",severity:"low",path:"requirements.txt:1",message:"Dependency 'requests' has no version constraint.",recommendation:"Pin or constrain this dependency, or use a lockfile to make installs reproducible.",deduction:2}
  ];
  const summary={critical:1,high:1,medium:0,low:2,info:0};
  const report={root:"sample-repository/",files_scanned:sample.length,score:55,grade:"Needs attention",passed:false,summary,findings};
  $("#selection").textContent="Loaded a simulated example. This is sample data, not a scan of your files.";
  render(report);
});

// A focused keyboard experience for file inputs.
document.querySelectorAll(".choose-btn").forEach((label)=>{
  label.addEventListener("keydown",(event)=>{
    if(event.key==="Enter"||event.key===" "){event.preventDefault();const input=document.getElementById(label.htmlFor);input?.click();}
  });
});

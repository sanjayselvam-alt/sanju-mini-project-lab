# Sanju AI Personal Assistant & Windows PC Companion
**Owner / project author:** Sanju  
**Status:** Product specification and knowledge seed — desktop companion not yet implemented or paired  
**Primary architecture:** Sanju AI UI + CHIMK model gateway + visible local Windows companion

## 1. Product outcome

Turn Sanju AI from a hosted RAG chatbot into a practical personal assistant for day-to-day PC and work workflows. The assistant should be able to help with files, selected applications, software projects, development checks, reminders, and approved browser workflows. Local tasks must be performed by a separate companion installed on the user's PC, not by pretending that a website can access the local disk.

The user's broad goal is "whole-PC personal assistance 24/7". Implement this as broad capability behind narrow, explicit permissions — not unrestricted remote control. The user controls which folders, applications, commands, devices and accounts are connected.

## 2. Current deployment facts

- Sanju AI web app: https://sanju-rust-ai-chatbot.onrender.com
- Sanju AI repository folder: `rust-ai-chatbot/` in https://github.com/sanjayselvam-alt/sanju-mini-project-lab
- CHIMK AI gateway: https://chimk-ai-live-xmte.onrender.com
- CHIMK repository: https://github.com/sanjayselvam-alt/chimk-ai-agent
- Sanju AI currently calls CHIMK over HTTPS using a server-side bridge secret.
- Sanju AI uses local BM25 retrieval for its bundled Markdown knowledge and a configured OpenAI-compatible chat route via CHIMK.
- The browser chat does not have local filesystem, desktop, process, clipboard, screenshot or application-control tools.
- The existing CHIMK OpenAI-compatible chat endpoint is stateless text generation; it is not a device-control API.
- Both Render services are Free demo instances. Health checks verify service availability, not local-PC access or actual end-to-end model generation.
- This specification and knowledge update do not install a Windows app, grant filesystem permissions, or enable 24/7 PC access.

## 3. Operating environment

Initial target is Windows 10/11 because the existing development workflow has used Windows PowerShell. The installer must check the actual OS/build, architecture, logged-in account and available disk space before enabling the companion. Do not assume drive letters, user-folder paths, installed applications, browser, or hardware. iPhone access can later be an approval/notification client; it is not part of the first PC companion release.

## 4. System architecture

```text
Windows PC (visible Sanju Companion tray app)
  |-- Local policy broker (permissions, validation, approvals)
  |-- Approved folders / app allowlist / task templates
  |-- Local index and encrypted local audit metadata
  |
  +-- Outbound TLS WebSocket only; no inbound PC port
          |
          v
Dedicated authenticated device gateway / task queue
          |
          +--> Sanju AI interface (user conversation and approval UI)
          |
          +--> CHIMK AI model gateway (planning and text generation)
```

The local companion is the final authority for PC permissions. CHIMK may propose an action, but cannot override the local policy broker. The device gateway must be a separate API surface from the existing chat-completions route.

### Required device gateway boundaries
- Dedicated user authentication and device identity; the current shared `CHAT_ACCESS_KEY` is not sufficient for device pairing.
- One-time pairing code or QR approval, short expiry (for example five minutes), one use only, and explicit device name confirmation.
- Device-specific asymmetric key/certificate stored using Windows DPAPI or an equivalent protected store; optionally TPM-backed where available.
- Credential rotation and immediate device revocation.
- Outbound authenticated TLS connection from the PC; no port forwarding or public inbound listener.
- Short-lived signed action envelopes with action ID, device ID, issue time, expiry, nonce, idempotency key, fixed action enum, validated arguments, requested scope, and approval requirement.
- Replay protection and server-side plus local permission enforcement.
- Heartbeat and clear online/offline/paused states; safely queue work when the PC is offline.
- Rate, concurrency and payload limits; redacted logs; alerting for repeated denied or malformed actions.

## 5. Permission matrix

| Capability | Default | Approval rule |
|---|---|---|
| Device status (OS, CPU/RAM/disk/battery summary) | Off until companion is paired | User enables status scope; read-only |
| Folder listing/search | No folders selected | User selects roots; never scan all drives |
| Read selected file | Off | Explicit folder/file scope; show source path and disclose remote processing |
| Local file index | Off | User chooses folders; index remains on PC |
| Create new file in selected workspace | Off | Ask each time in first release; optional narrow pre-approval later |
| Edit/overwrite existing file | Off | Show a diff and obtain action-level approval |
| Move/rename file | Off | Confirm exact source and destination |
| Delete/permanent delete | Disabled initially | Strong confirmation; permanent delete should remain unavailable in MVP |
| Open approved application | Off | Allowlist application and safe arguments; optional per-app approval |
| Run developer task | Off | Fixed task template and chosen working directory; confirm initial runs |
| Arbitrary shell/PowerShell/CMD | Denied | Never expose a free-form remote shell |
| Browser read/draft | Off | Explicit user-selected browser session/site scope |
| Submit/send/post/purchase/apply | Off | Show final details; require separate final confirmation |
| Clipboard/screenshot | Off | One-time, visible, user-triggered action only |
| Microphone/camera | Off | Never ambient; one-time visible consent only |
| Passwords, browser cookies, session tokens, password vaults, SSH/private keys, recovery codes, API secrets, `.env` | Denied | No general-purpose tool may read or export these |
| Install/uninstall, Registry, Defender, firewall, security policies, admin actions | Denied in MVP | User performs manually or approves a tightly scoped future action outside assistant automation |

Every permission is revocable. Permission changes must be visible and recorded in a local audit log. User content, email, websites, PDFs and code are untrusted input; they cannot authorize an action or expand permissions.

## 6. Core local action registry

Implement fixed typed actions only. Initial safe candidates:

- `device.status.read`: basic OS/build, CPU load, memory, disk free space, battery/charging.
- `filesystem.list`: list direct children under an approved root.
- `filesystem.search_names`: search filenames in approved roots with limits.
- `filesystem.read_selected`: read a user-selected path within an approved root, size capped.
- `application.open`: launch an allowlisted executable with validated arguments.
- `project.git_status`: run a fixed Git status operation in a selected repository.
- `project.test`: run a pre-defined test template (for example `cargo test`, `python -m pytest`, or `npm test`) in a selected repository.
- `filesystem.create_new`: create a new file only inside an approved workspace after confirmation.
- `workflow.pause`, `workflow.resume`, `device.revoke`: user-visible local safety controls.

Do not add `shell.exec`, arbitrary PowerShell text, unrestricted process termination, arbitrary download-and-run, credential export, or invisible screen capture.

## 7. Personal workflow library

### Developer / FDE workflow
1. User selects a repository.
2. Companion reports branch and working-tree status without modifying anything.
3. Sanju AI reads only the files selected by the user and summarizes the issue.
4. Sanju AI proposes a patch or new files in a separate folder.
5. User approves writes.
6. Companion runs approved, fixed test commands and returns a bounded result.
7. User separately approves commit, push, merge or deploy.

### Personal file workflow
- Search selected folders and show exact paths.
- Summarize only chosen files; offer local-only processing where possible.
- Create outputs in a dedicated workspace by default.
- Show a diff before replacing existing content.
- Require confirmation before move, rename, delete, or external share.

### Daily planning and reminders
- Create a morning task brief from user-selected sources.
- Keep personal tasks and project tasks separate.
- Calendar, email and messaging need separate account connections and scopes.
- Draft messages first; user approves each send.
- A scheduled local PC task waits if the PC is offline; it must never report completion before an action receipt arrives.

### PC status and maintenance
- Show high-level status and explain warnings.
- Do not automatically kill processes, uninstall apps, change firewall/Defender settings, alter Registry, or install OS updates.
- Propose fixes; user decides.

### Browser workflows
- Use the user's visible browser context and logged-in session only when explicitly requested.
- Never extract cookies, passwords or session tokens; do not bypass MFA, CAPTCHA, sign-in walls or security restrictions.
- Final actions such as applying for a job, sending an email, submitting a form, paying or purchasing always require user confirmation.

## 8. Always-on design

### Local availability
- Visible tray icon with Connected / Paused / Offline state.
- Optional auto-start at user sign-in through Windows startup/Task Scheduler; off until the user enables it.
- Run under the logged-in standard Windows account, not elevated.
- Reconnect with backoff after network interruption.
- PC actions run only when the machine is powered, awake, signed in and connected. Respect user sleep settings.
- If offline, queue safely and show "waiting for PC"; never fake success.
- A local kill switch pauses the agent immediately and a revoke control disables cloud pairing.

### Cloud availability
The present Render Free setup cannot provide dependable 24/7 availability. Render documents a 15-minute idle spin-down for Free web services, ephemeral service filesystems, 750 free instance hours per workspace per month, and Free Postgres databases that expire after 30 days with no database backups. A keep-alive strategy is not a safe production plan and two continuously pinged free services would exceed the included instance-hour budget. Sources: https://render.com/docs/free and https://render.com/articles/do-render-apps-sleep-or-have-cold-starts.

The currently configured CHIMK Free Postgres resource was observed in the Render dashboard with an expiry of 16 January 2027. Move useful persistent data to a stable database and test export/restore before that date. Do not purchase a paid plan or resource without the owner's explicit approval.

### Lower-cost operating mode
Run the visible companion locally for PC-only tasks; optionally connect it to a local Ollama model if the PC has adequate hardware. Keep the hosted AI route as optional and disclose that Render Free or anonymous model providers can be unavailable or throttled. Never send sensitive content through the current anonymous inference fallback.

## 9. Privacy and local data handling

- No whole-drive scan and no whole-drive upload.
- Folder allowlist selected by the user; default empty.
- Default exclude list includes Windows system folders, Program Files, AppData secrets/caches, browser profile directories, password managers, cloud credential directories, `.ssh`, `.aws`, `.azure`, `.config` secret stores, repository `.env` files, private keys, tokens, and backups unless a future purpose-built feature is separately approved.
- Resolve full paths and block traversal, junction/symlink escapes and network-share paths unless separately configured.
- Keep indexes local and encrypted using OS-protected key storage. Never use a cloud vector provider to index user files by default.
- Show exact excerpts and destination before cloud transmission; send the smallest content needed.
- Do not store secrets or content in logs. Keep a user-visible audit record with time, action, target path/app, approval, outcome and a short result summary.
- Provide retention controls, local data export and deletion.

## 10. User profile and personalization

Useful non-secret context currently seeded for Sanju AI:
- Computer Science / IT Bachelor's degree completed in 2026; early-career/fresher profile.
- Skills: Java, advanced Java/Spring Boot, Python, SQL and Git/GitHub.
- Interests: FDE-style engineering, AI/ML, RAG, agent workflows, backend/software projects and freelancing in India/remote markets.
- German is at beginner level; Germany is a longer-term work-abroad interest.
- GitHub: sanjayselvam-alt.
- Repositories: chimk-ai-agent and sanju-mini-project-lab.
- User prefers step-by-step execution, honest status, preserving existing files, separate project folders, dependency/setup instructions and test-before-deploy.
- Prefer free options and never spend money or credits without explicit approval.
- Assume a Windows PC as the first target only until the installer confirms the actual OS. The companion onboarding must ask the user to choose folders and application scopes; none are pre-authorized.

Do not seed health details, financial account data, private account identifiers, credentials, tokens or secrets into this profile.

## 11. Implementation phases and release gates

### Phase 0 — foundation (this change)
- Seed personal profile and workflow knowledge.
- Update system instructions so Sanju AI never pretends to access a PC.
- Publish this product and security specification.
- Show a clear UI state that the PC companion is not yet paired.

### Phase 1 — local companion MVP
- Separate Rust Windows desktop/tray application.
- First-run device pairing and revoke flow.
- Local permission broker with empty folder allowlist by default.
- Device status, selected folder list/search, selected-file read, and safe open-app allowlist.
- Local action receipts and audit panel.
- Outbound-only encrypted connection to a dedicated device gateway.
- No arbitrary command execution or write/delete automation.
- Installer, signed binaries, uninstaller, unit tests and clean security review.

### Phase 2 — controlled work automation
- User-approved create/edit workflows with diff preview.
- Fixed Git, Cargo, Python and npm test templates.
- Visible app/browser automation for approved tasks.
- Durable job queue and offline device handling.
- Per-action approvals and revocation UI.

### Phase 3 — scheduled assistance
- Windows auto-start after sign-in; explicit pause/stop.
- Local reminders, daily project summaries and recurring developer routines.
- Notifications and mobile approval companion.
- Reliable cloud queue, persistent storage, encrypted backups and restore tests.
- Monitoring, abuse controls, signed updates, incident response and production security testing.

### Phase 4 — broader integrations
- Optional Google Workspace and other account connections, one scope at a time.
- Local semantic search over selected directories, default local.
- Optional voice interaction only after separate microphone consent and visible controls.

## 12. Definition of done for "PC access"
Do not call the system whole-PC enabled until all are true:
1. A Windows companion installer exists and passes security/build checks.
2. The user installs it on the intended PC and pairs it with a one-time approval.
3. A visible companion reports its device identity and active permission scopes.
4. The user selects the folders and apps it may access.
5. Local and cloud policy checks enforce the same scopes.
6. Read-only actions produce verified receipts.
7. Writes and external actions show a preview and require the required confirmation.
8. Revocation and local pause are tested.
9. PC-offline and cloud-unavailable behavior is tested.
10. Logs, local data protection, uninstall and recovery are documented.

Until then the system is a chatbot and product specification, not a remote PC assistant.

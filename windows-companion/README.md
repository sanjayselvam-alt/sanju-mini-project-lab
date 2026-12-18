# Sanju Windows Companion (local-first MVP)

A Windows 10/11 desktop companion that gives Sanju a tightly scoped local tool surface. The current build intentionally does not accept remote commands.

## Included

- Starts paused. The user must explicitly resume local actions.
- Folder allowlist with canonical-path checks and symlink/traversal escape rejection.
- Non-recursive folder listing; no background drive scans and no file upload.
- User-selected Windows executable allowlist. Launching uses the exact approved executable, without a shell and without extra command-line arguments.
- Fixed developer workflows only: Git status, Git diff summary, Rust format check, Rust tests, Python syntax compile, Python pytest.
- Every workflow requires an explicit confirmation. Test workflows are labelled as executing project-controlled code.
- Emergency Pause disables future actions and terminates the currently tracked top-level workflow process.
- Visible activity log; it stores timestamps, action labels and outcomes, not prompts, file contents, API keys or file paths.
- Settings encrypted for the current Windows user with Windows DPAPI. No plaintext fallback is used.
- No administrator privilege, inbound listener, shell prompt, PowerShell runner, screenshot, microphone or clipboard capture.

## Critical current limitation: cloud pairing

The existing hosted Sanju AI API does not yet expose a verified device-pairing / command-relay contract. Therefore this local MVP displays Cloud pairing NOT CONNECTED and does not accept network commands. Do not treat a generated pairing PIN, browser preview, or API key as proof that a device is paired.

To enable remote Sanju control safely, a separate relay service and Sanju integration still need to be implemented and reviewed. It must provide one-time expiring enrollment, device-bound revocable credentials, authenticated outbound polling or WebSocket over TLS, per-action consent, replay protection, an audit trail, and a server-side emergency-revocation path. The current CHIMK chat-completions endpoint is not a remote shell and must not be repurposed as one.

## Run locally

Install Python 3.11+ on Windows 10/11, then:

    cd windows-companion
    python -m unittest discover -s tests -v
    python app.py

The app uses only the Python standard library at runtime. It uses Windows DPAPI for settings encryption.

## Build the Windows executable

GitHub Actions runs the tests on Windows and packages SanjuCompanion.exe using PyInstaller. Run the Sanju Windows Companion workflow manually, or push a change under this directory. Download the SanjuCompanion-Windows-x64 artifact from the completed workflow run. The artifact is a test build, not a signed installer; Windows SmartScreen may show an unknown-publisher warning.

## Security notes

- Use only folders and projects you own or are authorized to work on.
- cargo test and python -m pytest execute project-defined code; approve them only for trusted repositories.
- The pause control terminates the tracked top-level workflow process. A child process spawned by a build tool may not always exit immediately; verify the process has stopped before treating the PC as idle.
- Activity logs are local and are not uploaded.
- The app has no auto-start, no background operation after exit, no admin elevation and no 24/7 guarantee.
- Keep AI provider keys server-side in an approved secrets manager. Never add keys to this repository, app settings, screenshots or chat messages.
- Do not paste an API key into source code, GitHub, or this conversation. Revoke any key previously exposed in chat and create a replacement.

## Roadmap before remote pairing

1. Add a durable relay backend with rate limits, persistent device registry, one-time pairing expiry, revocation and replay protection.
2. Add device-bound credential storage (DPAPI) and outbound TLS-only connection to the relay.
3. Connect the Sanju chat tool contract to the relay with a strict action schema and human approval for every action.
4. Add end-to-end tests, threat modelling, signing and a proper installer.
5. Verify pause, revoke, offline behavior and failure recovery on a real Windows 10/11 device.

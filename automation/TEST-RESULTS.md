# Verification record — 28 November 2026

## Passed in development workspace

- 13 unittest cases: owner/service authentication separation; disabled/unknown projects;
  fixed job allowlist; payload field validation; STOP persistence and resume; exact-draft
  approval and replay rejection; no external send; durable tasks and local report;
  disconnected account reporting/no secret echo; origin and body-size rejection;
  security response headers; private-IP rejection and failure audit; bounded commands;
  rate limiting; read-only MCP tool enumeration; HTML parsing; 15 workflow structures.
- JavaScript syntax (`node --check web/automation/app.js`).
- Python syntax compilation for gateway and preflight.
- Reproducible generation of fifteen inactive n8n JSON templates.

## Not yet verified

- Local browser UI test could not launch: system Chromium wrapper exists but its
  executable is absent. Desktop/mobile interaction test is included in CI, including
  real local gateway auth, tasks, draft review, STOP/resume, theme, no browser token
  storage, all sixteen sections and horizontal overflow at 1440/390 widths.
- No Docker binary in this workspace: image build and Compose parser check are in CI.
- No deployed n8n: JSON structure checks do not prove version-compatible imports or
  actual n8n execution. A staging host, exact release, credential binding and acceptance
  tests in DEPLOYMENT.md remain required.
- No real website/GitHub outbound probe was reported as successful in this workspace.
- No provider OAuth, WhatsApp, Gmail, social, WordPress, Gemini automation, GSC/GA,
  external backup restore, remote ChatGPT MCP or end-user Windows regression test.
- No backend deployment, active schedule or confirmed live dashboard URL.

Existing desktop source and existing Actions were not edited. CI results, once
available, should be read alongside this local record rather than inferred as passed.

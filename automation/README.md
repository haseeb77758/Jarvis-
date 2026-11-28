# JARVIS AI — Powered by Haseeb Crafts

Single-owner business automation extension for the existing Jarvis Windows project.
The Python desktop app, voice bridge, Gemini key storage and current browser chat are unchanged.
New static entry point: `web/automation/index.html` (Pages path `/Jarvis-/automation/`).

## What actually works

- Responsive dark/light dashboard with all 16 navigation sections, animated orb and explicit offline state.
- Authenticated FastAPI gateway; separate owner/service tokens; configured project allowlist.
- Homepage HTTP checks; DNS/IP restrictions; redirects not followed; bounded HTML SEO inspection.
- Public GitHub repository metadata for configured repositories (not authenticated account access).
- SQLite tasks, draft proposals, immutable proposal hashes, review decisions, audit records and execution history.
- Deterministic Roman Urdu/English commands for health, SEO, GitHub and local reports.
- Persistent gateway STOP; reports and notifications from actual local records.
- Fifteen inactive n8n JSON drafts, including one optional scheduled health check.
- Local stdio MCP adapter with three read-only tools. No remote OAuth server or ChatGPT plugin is deployed.
- Docker Compose, HTTPS gateway configuration, setup preflight, backup procedure and automated tests.

## Explicitly pending

This is the implemented foundation, **not a fully connected autonomous business system**.
Dashboard OAuth/account credential editing, Gemini automation, autonomous LLM agents,
Gmail reading/native drafts, WhatsApp API, Sheets CRM sync, social publishing, WordPress
production changes, Search Console, Analytics, Calendar and Drive need further provider
adapters and individual credential setup. Agent JSON files are policy configurations,
not trained/running LLM agents. Several templates only save local review proposals.
Approval records a decision for the exact local draft; it never sends or publishes it.
No scraping, unsolicited outreach, unrestricted shell or automatic paid fallback exists.

## Architecture and repository inspection

Inspected main tree, `README.md`, `app.py`, `dashboard.py`, `requirements.txt`, existing
`automation/IMPLEMENTATION.md`, browser entry/connect code, and Pages/browser Actions.
Existing system is a Tkinter Windows assistant with reviewed desktop actions, optional
Gemini text and LiveKit WebRTC voice. Existing Pages workflow uploads `web/` manually.
There was no n8n backend implementation in the existing automation folder.

The new module is independent: dashboard -> HTTPS gateway -> bounded read/local-draft
jobs. n8n can orchestrate those same jobs over the internal Docker network. The
dashboard's immediate checks run directly in the gateway and do **not** pretend to
be n8n executions. Workflow authoring happens in the real private n8n editor.
SQLite business records and n8n's encrypted credential database use separate volumes.

Each project has separate record IDs and settings. This is a single-owner deployment,
not multi-tenant RBAC: the owner and the private internal credential can access every
enabled project. Use separate instances/tokens before delegating access to client staff.
Haseeb & Co is disabled until its website and authorization are configured.

See [DEPLOYMENT.md](DEPLOYMENT.md), [SECURITY.md](SECURITY.md),
[TROUBLESHOOTING.md](TROUBLESHOOTING.md), and [TEST-RESULTS.md](TEST-RESULTS.md).

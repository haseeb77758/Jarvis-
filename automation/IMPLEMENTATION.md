# Jarvis Business Automation — implementation plan

Personal/internal use only. Preserve existing Windows assistant. GitHub Pages is a static frontend, not an n8n host.

## Deployment
- Provision a user-controlled free-tier Linux VM if available; no paid upgrade by default.
- Install n8n Community Edition with Docker, persistent volume, encrypted credentials, authenticated HTTPS reverse proxy and backups.
- Keep the n8n editor private. Expose only explicitly approved MCP workflows over authenticated HTTPS; test ChatGPT plan compatibility.
- Never place tokens, secrets or client data in GitHub Pages, source control or browser storage.

## Implementation order
1. Deploy backend and verify persistence and authentication.
2. Add read-only GitHub status and public website health workflows.
3. Connect Gmail, Drive, Sheets and Calendar using scoped OAuth.
4. Add separate WordPress site credentials and SEO reporting.
5. Enable reviewed email drafts, website edits and publishing with explicit approvals.
6. Add WhatsApp and social integrations only after official API access and cost review.
7. Add opt-in Gemini agent routing with quota controls; no automatic paid fallback.
8. Add static dashboard with links to the authenticated backend and execution history. No fake connected statuses.

## Acceptance
A workflow is connected only after a real authorized test. Keep desktop voice and commands unchanged. Log actions, support revocation, avoid unrestricted shell and deletion. Hosting availability and external API quotas are not guaranteed. No backend is deployed by this document.

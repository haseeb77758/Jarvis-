# Install and deploy

## Current deployment state

The user confirmed no backend server is available and requested deployment files.
No VM was provisioned, no domain was changed, no backend is live, and no paid service
or API was enabled. Docker is absent in the execution workspace, so container builds,
Compose startup and n8n runtime imports must be verified on the staging host.

## Host requirements

A user-controlled Linux host with Docker Engine and Compose v2, persistent disk,
outbound HTTPS, and a DNS hostname pointing to it. Open 80/443 only to the public;
restrict SSH to your access path. Do not expose 5678 or 8000. Use a provider's free
allocation only after verifying current regional availability, account eligibility,
capacity and billing limits. No provider is promised as free or available here.
A spare always-on computer is an alternative, subject to power/network availability.

## Configure

1. Check out this branch/PR into the existing repository; do not replace the desktop app.
2. Enter `automation/`, copy `.env.example` to `.env`, and set its permissions to 600.
3. Generate three distinct random secrets (example command appears in `.env.example`).
4. Set a specific official n8n release/digest in `N8N_IMAGE`. Review that release's
   requirements, security notices and node compatibility first. No release is marked
   runtime-tested by this work. Do not use a mutable `latest` tag.
5. Set `JARVIS_DOMAIN` and exact allowed origins, including the gateway's HTTPS origin
   and `https://haseeb77758.github.io` if using Pages. Never put the owner token in Pages.
6. Confirm enabled projects and their URLs/repositories in `backend/config.json`.
7. Run `python preflight.py`, then `docker compose config --quiet`.
8. Run `docker compose up -d --build`. Confirm gateway health and Caddy certificate.
9. Connect dashboard using its HTTPS gateway URL and owner token. The token stays
   in tab memory, with no local/session storage or token in the URL.

The n8n editor uses a localhost-only HTTP SSH tunnel. `N8N_SECURE_COOKIE=false`
is deliberately limited to this local editor path. Never expose it publicly with
that setting. If moving the editor behind private authenticated HTTPS, configure
secure cookies and its editor/webhook URLs for that topology first.

## Private n8n setup

From your own computer:

```bash
ssh -L 5678:127.0.0.1:5678 your-user@your-server
```

Open `http://localhost:5678`, finish owner setup, choose a strong unique password,
and configure available MFA. Create two Header Auth credentials:

| Credential | Header | Value |
| --- | --- | --- |
| Jarvis internal gateway | Authorization | Bearer followed by the private JARVIS_INTERNAL_TOKEN |
| Jarvis webhook caller | Authorization | Bearer followed by a different random webhook caller secret |

Import each file in `workflows/`. Bind the matching credentials manually; exports
contain credential names only. Never paste secrets into a node's URL/body/expression.
The HTTP Request node calls only `http://gateway:8000/internal/run/<fixed-job>`.
Webhook callers pass `{ "project": "haseeb-crafts", "text": "optional draft" }`.
Manual runs default to Haseeb Crafts; change the explicit default for another project.
Draft jobs require a nonempty text value, so use an authenticated test webhook or
insert a Set/Edit Fields node with safe sample text before the HTTP Request node.

### Required staging acceptance

- Confirm imports have no unknown-node errors in the chosen exact n8n version.
- Test unauthenticated webhook rejection and invalid project rejection.
- Run `daily-report` first with no external credentials.
- Run a homepage check only for a configured project; inspect the real response.
- Verify draft workflows create local proposals, with no external messages.
- Activate the optional schedule only after changing its project/time as desired.
- Enable gateway STOP and confirm n8n-initiated jobs return 423; pause other
  independent workflows in n8n manually.
- Restart containers and verify records, STOP and n8n credentials survive.
- Record actual version, import results and safe execution IDs in TEST-RESULTS.md.

All templates ship inactive. The scheduled template is 09:00 Asia/Karachi daily;
this is a configured example, not an active task.

## GitHub Pages

The current Pages Action uploads `web/`; it will include `web/automation/` after
merge and a manually approved/manual workflow run. Existing browser chat stays at
the root. The new path is `/Jarvis-/automation/`. Do not report this URL as live
until an actual Pages deployment and HTTP check succeed. A PR is not a deployment.

## MCP

Install backend requirements in a private Python environment. A compatible local
MCP client can launch `python automation/backend/mcp_server.py` with private
`JARVIS_GATEWAY_URL` (HTTPS origin) and `JARVIS_OWNER_TOKEN` environment variables.
Three tools only: list workflows, account setup state, existing project records.
No arbitrary URL, shell, sending, approvals or scheduling is exposed via MCP.
This stdio adapter is not directly usable as a remote ChatGPT custom connector.
A remote OAuth/Streamable HTTP deployment and actual account/plan compatibility
test are still required; no ChatGPT Plus write-tool support is claimed.

## Backup and recovery

For a consistent backup, stop gateway/n8n, then archive both named data volumes
using your host's approved backup tool. Also back up `.env`/encryption key separately
in encrypted private storage. Never add a backup to this public repository. Restart
services after capture. Test recovery into a separate staging Compose project:
restore volumes and the same encryption key, start services, authenticate, verify
task history and credential decryption. A volume alone is not an offsite backup.
Do not use `docker compose down -v` during normal upgrades or rollback.

Before upgrades: capture consistent backups, pin new images, test imports in staging,
then deploy. To roll back, restore the previous exact image versions and matching
pre-upgrade data backups; incompatible database migrations may prevent image-only rollback.

## Costs

No purchases or paid API calls were made by this implementation. Hosting, domain,
bandwidth, OAuth/API availability and future AI/WhatsApp usage depend on the chosen
providers and current allowances. Nothing enables automatic paid fallback. This
release makes no model, WhatsApp or social API calls. Existing optional desktop
LiveKit usage is separate and unchanged.

Official node references consulted:
- https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/
- https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/

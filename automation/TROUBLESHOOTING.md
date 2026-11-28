# Troubleshooting

| Symptom | Check |
| --- | --- |
| Backend not connected | Deploy it first; GitHub Pages serves only static files. |
| 401 | Use the owner token for dashboard, internal token only for private n8n requests. |
| 403 origin | Add the exact page origin (without path) to JARVIS_ALLOWED_ORIGINS; restart gateway. |
| 403 project | Review enabled project allowlist; Haseeb & Co is intentionally disabled. |
| 409 busy | Another check is running; retry after completion. |
| 422 draft | Supply nonempty draft text; templates cannot invent a real message. |
| 423 | STOP is active; the authenticated owner must Resume. |
| 429 | Wait a minute; one gateway source has exceeded its request limit. |
| Website redirect | Inspect the configured canonical URL; redirects are deliberately not followed. |
| 502 website/GitHub | Inspect execution error; TLS, public DNS, timeout or provider limits may be involved. |
| n8n unreachable | Check Docker service health/internal network; editor is not public. |
| Missing credentials in imported template | Bind both Header Auth credentials manually. |
| n8n unknown node/version | Test a compatible exact n8n image and adjust node versions in staging. |
| Approval did not send a message | Expected: this version records local review only. Provider adapters are pending. |
| MCP cannot connect from ChatGPT | Included adapter uses local stdio, not remote OAuth; no direct ChatGPT connection is deployed. |
| Credentials fail after restore | Restore the original n8n encryption key along with its data volume. |

Never fix editor access by publicly opening port 5678. Never paste secrets into an
issue, screenshot, chat, repository file or URL. Avoid disabling TLS verification.

# Security model and practical limits

- Owner bearer token and internal service token must be distinct and >=40 characters.
  Generate cryptographically random values. No passwords or real tokens are committed.
- TLS terminates at Caddy. Internal gateway routes are blocked at the public proxy.
  n8n is reachable only through localhost/SSH and the private container network.
- Provider credentials belong to n8n's encrypted credential store, not this static UI.
  Rotate/revoke provider grants separately; changing the owner token is not provider revocation.
- Dashboard never persists tokens. API data is rendered with textContent, never innerHTML.
  Confirm the destination before submitting a token. Never use someone else's gateway URL.
- Exact origin CORS, no cookies, no-cache responses, security headers, request size limits,
  bounded inputs and a per-source request limit protect the exposed gateway.
- The API accepts project IDs and fixed job names, never arbitrary target URLs, shell
  commands, code, credential values or file paths. URLs are reviewed configuration.
- Public website probes require HTTPS, reject nonpublic IPs, pin vetted DNS addresses,
  verify TLS against the original hostname, disable redirects and environment proxies,
  cap returned HTML and time out. HTML is data, not browser-executed instructions.
- No LLM chooses tools in this release. Future model integrations must retain these
  server-side allowlists and reject instructions in untrusted websites/emails.
- Single worker only: execution exclusion and rate buckets are local process state.
  Persistent STOP is in SQLite. STOP blocks new gateway jobs; it cannot retract a
  network request already in progress or stop independent n8n/provider work.
- Proposals are immutable stored text with a project/type/content hash. Reviews expire
  after 24 hours and cannot replay. Approval is recorded only; external execution is
  intentionally absent until a provider adapter binds the exact payload, recipient,
  project, credential and idempotency key to a one-use approval.
- Business reports include local drafts/client data. Protect the host and backups.
  Do not share owner token or MCP output with other clients. Logs/records are local
  operational history, not a tamper-proof compliance archive. No multi-tenant RBAC.
- Container/image hardening and application tests are not a penetration test. The
  Docker/n8n runtime, HTTPS certificate, provider revocation and backup restore remain
  staging acceptance items until a host is available.

In an incident: STOP gateway, pause n8n workflows, revoke compromised provider grants,
rotate gateway/webhook tokens, inspect audit records and recover from verified backups.

---
name: ring0
description: Provision, operate, and automate ring0.run isolated KVM microVMs via the ring0 CLI (v0.4.0), Zero-Auth Docs MCP (https://ring0.run/docs/mcp), Hosted OAuth 2.1 MCP (https://api.ring0.run/mcp) and @ring0/mcp-server (231 tools, 100% API parity), TypeScript/Python SDKs, and REST API. Use when running commands, tests, RL rollouts, or batch evals in cloud sandboxes, managing named sandboxes, observability alarms, managed credential packs, native SSH gateway, Wake-on-TCP VLAN grants, passkey step-up approvals and bounded leases, sleep auto-delete retention, API key grace rotation/disable/usage, OTLP export, governed Go Procedures, live resizing, right-sizing advice, CI job debugging, custom templates, Safe YOLO egress, upstream proxies, OIDC WIF, Slack approvals, tainted-volume DLP, Tailscale VLAN peering, hibernation, live forks, rewind, VCR cassettes, crash artifacts, durable runs, preview links, or agent deployments.
license: MIT
metadata:
  author: ring0.run
  version: "0.4.0"
  homepage: https://ring0.run
---

# ring0.run MicroVMs

Use this skill whenever the user wants to run code, tests, previews, or autonomous agents on [ring0.run](https://ring0.run) dedicated Ubuntu 24.04 KVM microVMs.

An active subscription is required to provision workloads. If the API returns `subscription_required`, direct the user to the [Console](https://ring0.run/console).

## Default Workflow

1. **Check CLI installation and version (`v0.4.0+`):**
   ```bash
   ring0 --version || curl -fsSL https://ring0.run/install.sh | sh
   ```
   Upgrade an older binary with `ring0 self-update`.
2. **Authenticate (browser login locally, `RING0_API_KEY` in CI):**
   ```bash
   ring0 auth status || ring0 auth login
   ```
3. **Prefer the right tool for the job:**
   - **One-shot remote test / build run (upload local repo, auto-destroy on pass, optional hibernate + preview link on failure):**
     ```bash
     ring0 run --size small --ttl 1800 --keep-on-failure --preview-port 3000 -- npm test
     ```
   - **Persistent workspace or multi-step workflow:** boot with `ring0 --json new`, run commands with `ring0 exec`, use `--detach` + `ring0 logs --follow` for long jobs, live-fork before risky refactors (`ring0 fork --mode live`), generate reviewer links (`ring0 review`), and `ring0 hibernate` between tasks.
   - **MCP clients (Claude Desktop, Claude Code, Cursor, ChatGPT, Windsurf):** connect to the hosted OAuth 2.1 Streamable HTTP server at `https://api.ring0.run/mcp` (supports browser OAuth 2.1 login and Bearer API keys, 231 tools), connect with zero auth for docs search/read at `https://ring0.run/docs/mcp`, or run local stdio via `npx -y @ring0/mcp-server`.
   - **Deterministic, human-governed operational workflows (refunds, payouts, hotfix merges, privileged writes):** use the dedicated `ring0-procedures` skill (`github.com/ring0run/procedure-go/ring0`, `ring0 procedures`, and the 26 MCP `procedures` tools).
   - **Application code:** use `@ring0/sdk` (TypeScript/Node 20+) or `ring0-sdk` (Python 3.10+), or inspect `https://ring0.run/openapi/v1.yaml`.

## Core CLI Commands (`ring0 v0.4.0`)

Always pass `--json` when scripting so IDs can be parsed cleanly with `jq`.

```bash
# Provision a microVM (sizes: micro, small, default, large, xlarge)
SBX_ID=$(ring0 --json new --name dev-box --size small --idle-hibernate-secs 600 | jq -r .id)

# Synchronous command execution
ring0 exec "$SBX_ID" --cwd /workspace -- uname -a

# Disconnect-safe durable run (persists up to 16 MiB / 24h on host, resumable by byte offset)
RUN_ID=$(ring0 --json exec --detach --idempotency-key build-1 "$SBX_ID" -- npm test | jq -er .run_id) &&
ring0 logs "$SBX_ID" "$RUN_ID" --offset 0 --follow
ring0 runs "$SBX_ID"
ring0 cancel "$SBX_ID" "$RUN_ID"

# Live resize, RAM+disk fork (1.59 s), PR reviewer card with Wake-on-HTTP preview, sleep, wake, destroy
ring0 resize "$SBX_ID" --size default
FORK_ID=$(ring0 --json fork "$SBX_ID" --mode live --name branch-b --idempotency-key fork-1 | jq -r .id)
ring0 review "$SBX_ID" --compare "$FORK_ID" --port 3000 --ttl 3600
ring0 hibernate "$SBX_ID"
ring0 wake "$SBX_ID"
ring0 rm "$FORK_ID"
```

## Security First: Safe YOLO Egress and Org Vault

Never write real API keys into a microVM when running untrusted code or autonomous agents. Store keys in the encrypted org vault and let the host swap placeholders outside KVM:

```bash
# 1. Store key in encrypted org vault (never returned as plaintext)
ring0 secrets set ANTHROPIC_API_KEY --value-env ANTHROPIC_API_KEY --allow-domain api.anthropic.com

# 2. Boot locked down with placeholder in guest and host-side injection + 429 cap + approval hold
ring0 new --name agent-safe --size small \
  --outbound allow \
  --allow-domain api.anthropic.com \
  --allow-domain api.github.com \
  --inject "api.anthropic.com:x-api-key:ring0_ph_ant=secret:ANTHROPIC_API_KEY" \
  --env ANTHROPIC_API_KEY=ring0_ph_ant \
  --budget "api.anthropic.com:/v1/messages:600:3600" \
  --approve "api.github.com:POST:/repos"
```

## Progressive References

Load the matching reference file on demand for exact parameters, schemas, and recipes:

- Full CLI subcommand and flag reference: `references/cli-reference.md`
- Two-phase Safe YOLO egress, vault injection, spend caps, and approvals: `references/safe-yolo-egress.md`
- Live-verified agent deployment guides (with direct Markdown URLs): `references/deploy-guides.md`
- Copy-paste migration guides from Runloop/Ona, E2B, Daytona, and Boat.dev (with direct Markdown URLs): `references/migration-guides.md`
- Hosted MCP (`https://api.ring0.run/mcp`) & `@ring0/mcp-server` (231 tools), Zero-Auth Docs MCP (`https://ring0.run/docs/mcp`), `@ring0/sdk`, `ring0-sdk`, adapters, and OpenAPI 3.1: `references/sdks-and-mcp.md`

## Live Documentation Endpoints

- Complete single-file reference: `https://ring0.run/llms-full.txt`
- OpenAPI 3.1 YAML schema: `https://ring0.run/openapi/v1.yaml`
- Safe YOLO overview (Markdown): `https://ring0.run/docs/guides/safe-yolo-overview.md`
- Agent API access diagnostics (Markdown): `https://ring0.run/docs/guides/agent-access.md`
- Deployment guide index (Markdown): `https://ring0.run/deploy.md`
- Migration guides (Markdown): `https://ring0.run/docs/migrate/from-runloop.md`, `https://ring0.run/docs/migrate/from-e2b.md`, `https://ring0.run/docs/migrate/from-daytona.md`, `https://ring0.run/docs/migrate/from-boat.md`

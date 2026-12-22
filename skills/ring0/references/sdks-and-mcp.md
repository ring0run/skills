# SDKs, Hosted MCP Server, Adapters, and OpenAPI 3.1

All official client packages are open source under `github.com/ring0run`.

## 1. Hosted OAuth 2.1 MCP Server & Local `@ring0/mcp-server` (184 Tools, 100% API Parity)

### Hosted Remote MCP (Recommended: Browser OAuth 2.1 or Bearer API Key)

Connect Claude Desktop, Claude Code, Cursor, ChatGPT, or Windsurf directly to `https://api.ring0.run/mcp`:

```bash
claude mcp add --transport http ring0 https://api.ring0.run/mcp
```

- **Browser OAuth 2.1:** automatic metadata discovery, PKCE S256, workspace consent at `https://ring0.run/oauth/authorize`, rotating refresh tokens, and instant revocation under Console -> API Keys.
- **Bearer API Key:** send `Authorization: Bearer ring0_live_...` to `https://api.ring0.run/mcp` for CI or headless agents.
- **Toolset filter:** append `?toolsets=sandboxes,files,runs,network` to narrow the exposed toolset list.

### Local Stdio (`@ring0/mcp-server`)

Runs locally using `RING0_API_KEY` or `~/.ring0/credentials.json` (from `ring0 auth login`), sharing the exact same 184 tools:

```json
{
  "mcpServers": {
    "ring0": {
      "command": "npx",
      "args": ["-y", "@ring0/mcp-server"],
      "env": {
        "RING0_API_KEY": "ring0_live_..."
      }
    }
  }
}
```

Select a plan in the [Console](https://ring0.run/console) before using the CLI, SDKs or MCP.

Exported tools (184 across 19 toolsets):
- **Sandboxes, Schedules & Checkpoints (`sandboxes`, 21):** `ring0_create_sandbox`, `ring0_list_sandboxes` (supports optional `state`, `size`, `name`, `limit`, `offset`), `ring0_get_sandbox`, `ring0_update_sandbox`, `ring0_resize_sandbox`, `ring0_destroy_sandbox`, `ring0_hibernate`, `ring0_wake`, `ring0_stop_sandbox`, `ring0_fork`, `ring0_recover_sandbox`, `ring0_get_sandbox_metrics`, `ring0_create_preview_token`, `ring0_exec`, `ring0_create_schedule`, `ring0_list_schedules`, `ring0_delete_schedule`, `ring0_create_checkpoint`, `ring0_list_checkpoints`, `ring0_rewind_sandbox`, `ring0_delete_checkpoint` (note: microVM `deletion_protection` is disabled by default, read-only over MCP/SDK/CLI/API, and can only be toggled from an authenticated Dashboard UI session; deleting a protected microVM returns `409 deletion_protected` until disabled in the Dashboard UI)
- **Files (`files`, 2):** `ring0_read_file`, `ring0_write_file`
- **Durable Runs & Agent Prompts (`runs`, 6):** `ring0_start_run`, `ring0_list_runs`, `ring0_get_run`, `ring0_read_run_output`, `ring0_cancel_run`, `ring0_prompt_sandbox`
- **Safe YOLO Egress, Approvals, Guardrails, VCR & VLANs (`network`, 22):** `ring0_update_network_policy`, `ring0_get_network_policy_observations`, `ring0_lock_network_policy`, `ring0_allow_network_policy_domain`, `ring0_relearn_network_policy`, `ring0_list_all_approvals`, `ring0_list_approvals`, `ring0_resolve_approval`, `ring0_list_vlans`, `ring0_create_vlan`, `ring0_delete_vlan`, `ring0_attach_sandbox_vlan`, `ring0_detach_sandbox_vlan`, `ring0_reset_doom_loop`, `ring0_list_cassettes`, `ring0_create_cassette`, `ring0_get_cassette`, `ring0_delete_cassette`, `ring0_flush_vcr`, `ring0_get_vlan_tailscale`, `ring0_configure_vlan_tailscale`, `ring0_disconnect_vlan_tailscale`
- **Desktop, Recording & Browser (`desktop`, 9):** `ring0_start_desktop`, `ring0_stop_desktop`, `ring0_desktop_screenshot`, `ring0_desktop_input`, `ring0_get_desktop_recording_status`, `ring0_start_desktop_recording`, `ring0_stop_desktop_recording`, `ring0_start_browser`, `ring0_stop_browser`
- **Snapshots & CoW Volumes (`storage`, 9):** `ring0_create_snapshot`, `ring0_list_snapshots`, `ring0_delete_snapshot`, `ring0_list_volumes`, `ring0_create_volume`, `ring0_get_volume`, `ring0_update_volume`, `ring0_snapshot_volume`, `ring0_delete_volume`
- **Custom Templates & Warm Pools (`templates`, 6):** `ring0_list_templates`, `ring0_create_template`, `ring0_get_template`, `ring0_update_template`, `ring0_delete_template`, `ring0_build_template`
- **Batch Eval Runner (`evals`, 4):** `ring0_list_evals`, `ring0_create_eval`, `ring0_get_eval`, `ring0_delete_eval`
- **Forkable Multi-VM Stacks (`stacks`, 7):** `ring0_list_stacks`, `ring0_create_stack`, `ring0_get_stack`, `ring0_hibernate_stack`, `ring0_wake_stack`, `ring0_fork_stack`, `ring0_delete_stack`
- **Speculative Races (`races`, 6):** `ring0_start_race`, `ring0_list_races`, `ring0_get_race`, `ring0_get_race_diffs`, `ring0_promote_race`, `ring0_cancel_race`
- **Signed Execution Receipts & Crash Artifacts (`receipts`, 10):** `ring0_get_receipt_jwks`, `ring0_issue_sandbox_receipt`, `ring0_list_sandbox_receipts`, `ring0_list_org_receipts`, `ring0_get_receipt`, `ring0_verify_receipt`, `ring0_freeze_debug_artifact`, `ring0_debug_fork_receipt`, `ring0_list_debug_artifacts`, `ring0_delete_debug_artifact`
- **Environments (`config`, 5):** `ring0_list_environments`, `ring0_create_environment`, `ring0_get_environment`, `ring0_upsert_environment`, `ring0_delete_environment`
- **Encrypted Org Vault Secrets (`secrets`, 5):** `ring0_list_secrets`, `ring0_create_secret`, `ring0_get_secret`, `ring0_rotate_secret`, `ring0_delete_secret`
- **SSH Keys, API Keys & OAuth Apps (`access`, 11):** `ring0_list_ssh_keys`, `ring0_add_ssh_key`, `ring0_delete_ssh_key`, `ring0_list_api_keys`, `ring0_create_api_key`, `ring0_revoke_api_key`, `ring0_lock_api_key`, `ring0_relearn_api_key`, `ring0_update_api_key_scopes`, `ring0_list_oauth_grants`, `ring0_revoke_oauth_grant`
- **Webhooks & Slack Approvals (`automation`, 9):** `ring0_list_webhooks`, `ring0_create_webhook`, `ring0_delete_webhook`, `ring0_rotate_webhook`, `ring0_test_webhook`, `ring0_get_slack_approvals`, `ring0_configure_slack_approvals`, `ring0_delete_slack_approvals`, `ring0_test_slack_approvals`
- **Organizations (`orgs`, 5):** `ring0_list_orgs`, `ring0_create_org`, `ring0_update_org`, `ring0_delete_org`, `ring0_set_active_org`
- **GitHub Actions Runners & GitHub App (`ci`, 11):** `ring0_list_gha_integrations`, `ring0_create_gha_integration`, `ring0_get_gha_integration`, `ring0_update_gha_integration`, `ring0_delete_gha_integration`, `ring0_list_gha_integration_jobs`, `ring0_list_gha_jobs`, `ring0_get_gha_job_detail`, `ring0_get_github_app_status`, `ring0_list_github_app_installation_repos`, `ring0_link_github_app_installation`
- **Account, Billing, Audit & Nodes (`account`, 10):** `ring0_health`, `ring0_get_me`, `ring0_get_account_overview`, `ring0_get_balance`, `ring0_get_billing_plans`, `ring0_create_billing_checkout`, `ring0_create_billing_portal`, `ring0_list_nodes`, `ring0_list_audit_logs`, `ring0_create_ws_ticket`
- **Procedures & Event-Bound Authority (`procedures`, 26):** `list_procedures`, `create_procedure`, `get_procedure`, `create_procedure_revision`, `simulate_procedure`, `submit_procedure_for_approval`, `test_procedure_input`, `save_procedure_test_case`, `approve_procedure`, `update_procedure_policy`, `invoke_procedure`, `list_procedure_invocations`, `get_procedure_invocation`, `decide_procedure_approval`, `act_on_procedure_invocation`, `list_authority_sources`, `create_authority_source`, `get_authority_source`, `update_authority_source`, `rotate_authority_source_secret`, `test_authority_source_extract`, `mint_authority_event`, `list_authority_grants`, `get_authority_grant`, `revoke_authority_grant`, `reconcile_authority_grant`

## 2. TypeScript SDK (`@ring0/sdk` v0.12.0, Node 20+, zero runtime deps)

```bash
npm install @ring0/sdk
```

```ts
import { Ring0Client } from "@ring0/sdk";

const client = new Ring0Client({ apiKey: process.env.RING0_API_KEY });
const sbx = await client.createSandbox({
  name: "worker-1",
  size: "small",
  hard_ttl_secs: 3600,
  ttl_action: "destroy",
  idempotency_key: "worker-1-init",
});
const active = await client.listSandboxes({ state: "running", size: "small", name: "worker", limit: 20, offset: 0 });
const run = await client.startRun(sbx.id, { cmd: "npm test", idempotency_key: "test-1" });
const chunk = await client.readRunOutput(sbx.id, run.id, { offset: 0 });
await client.resizeSandbox(sbx.id, { size: "default" });
```

## 3. Python SDK (`ring0-sdk` v0.11.0, Python 3.10+, zero runtime deps)

```bash
pip install ring0-sdk
```

```python
import os
from ring0_sdk import Ring0Client

client = Ring0Client(api_key=os.environ["RING0_API_KEY"])
sbx = client.create_sandbox(name="py-worker", size="small", ttl_action="destroy", idempotency_key="py-1")
active = client.list_sandboxes(state="running", size="small", name="py-worker", limit=20, offset=0)
run = client.start_run(sbx.id, cmd="pytest -q", idempotency_key="pytest-1")
out = client.read_run_output(sbx.id, run.id, offset=0)
client.resize_sandbox(sbx.id, "default")
```

## 4. Go Procedures SDK & Ecosystem Adapters

- **Go Procedures SDK (`github.com/ring0run/procedure-go/ring0`):** zero-dependency helper SDK for authoring deterministic two-phase Go Procedures (`Plan` and `Execute`), injected automatically during offline compilation and installable locally via `go get github.com/ring0run/procedure-go/ring0`.
- **Gas City (`ring0-gascity-pack` v0.6.0):** `npm install ring0-gascity-pack` for `bootCity()` whole-city persistent microVMs and `pack.toml` Exec Session Provider (`protocol = 0`).
- **Vercel Eve (`@ring0/eve-adapter` v0.5.0):** `npm install @ring0/eve-adapter` drop-in sandbox provider (`transformHeaders`, `forwardURL`, OIDC JWT).
- **GitHub Actions (`ring0run/setup-ring0@v1`):** SHA-256 verified CLI installer action plus ephemeral bare-metal runners.

## 5. OpenAPI 3.1 Schema

Fetch the live OpenAPI 3.1 YAML schema directly:
- `https://ring0.run/openapi/v1.yaml` (alias: `https://ring0.run/openapi.yaml`)
- `https://api.ring0.run/api/v1/openapi.yaml`

# SDKs, Hosted MCP Server, Adapters, and OpenAPI 3.1

All official client packages are open source under `github.com/ring0run`.

## 1. Zero-Auth Public Docs MCP (`https://ring0.run/docs/mcp`) & Hosted Control Plane MCP (`https://api.ring0.run/mcp`, 231 Tools)

### Zero-Auth Public Docs MCP (No Account Required)

Give coding agents read-only documentation search (`search_docs`, `read_doc`, `submit_feedback`) without an API key:

```bash
claude mcp add --transport http ring0-docs https://ring0.run/docs/mcp
```

### Hosted Remote MCP (Recommended: Browser OAuth 2.1 or Bearer API Key)

Connect Claude Desktop, Claude Code, Cursor, ChatGPT, or Windsurf directly to `https://api.ring0.run/mcp`:

```bash
claude mcp add --transport http ring0 https://api.ring0.run/mcp
```

- **Browser OAuth 2.1:** automatic metadata discovery, PKCE S256, workspace consent at `https://ring0.run/oauth/authorize`, rotating refresh tokens, and instant revocation under Console -> API Keys.
- **Bearer API Key:** send `Authorization: Bearer ring0_live_...` to `https://api.ring0.run/mcp` for CI or headless agents.
- **Toolset filter & core preset:** append `?toolsets=core` for the essential 16-tool workflow preset, or `?toolsets=sandboxes,files,runs,network` for specific toolsets.
- **Single-sandbox scoping:** append `?sandbox=<SANDBOX_ID>` to expose only in-sandbox tools for that microVM with server-enforced pinning (`sandbox_id` is auto-injected if omitted and mismatched IDs are rejected).
- **Automatic output scrubbing:** sensitive credential fields and the caller's Bearer token are automatically replaced with `[redacted]` in MCP responses without breaking token-minting tools.

### Local Stdio (`@ring0/mcp-server`)

Runs locally using `RING0_API_KEY` or `~/.ring0/credentials.json` (from `ring0 auth login`), sharing the exact same 231 tools, `--toolsets core` (`RING0_MCP_TOOLSETS`), `--sandbox <SANDBOX_ID>` (`RING0_MCP_SANDBOX`), and `[redacted]` output scrubbing:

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

Exported tools (231 across 19 toolsets):
- **Sandboxes, Schedules & Checkpoints (`sandboxes`, 32):** `ring0_create_sandbox` (supports optional org vault `secrets`, one-flag `credential_packs` (`github:ro|rw`, `npm`, `oci`), compute spend cap, zero-retention `ephemeral: true`, unique `external_id` / `on_conflict`, `ttl_warning_secs`, `pre_hibernate_grace_secs`, `pre_delete_grace_secs`, and indexed `labels`), `ring0_get_or_create_named_sandbox`, `ring0_get_named_sandbox`, `ring0_list_sandboxes` (supports optional `state`, `size`, `name`, `label`, `label_key`, `label_value`, `limit`, `offset`), `ring0_get_sandbox`, `ring0_update_sandbox`, `ring0_resize_sandbox`, `ring0_destroy_sandbox`, `ring0_hibernate`, `ring0_wake`, `ring0_get_keep_awake`, `ring0_set_keep_awake`, `ring0_release_keep_awake`, `ring0_get_sandbox_timeline`, `ring0_stop_sandbox`, `ring0_fork` (supports optional `ephemeral: true` and `labels`; omit or pass `false` to promote an ephemeral sandbox into a persistent fork), `ring0_recover_sandbox`, `ring0_get_sandbox_metrics`, `ring0_sandbox_right_sizing`, `ring0_create_preview_token`, `ring0_list_preview_ports`, `ring0_set_preview_ports`, `ring0_delete_preview_port`, `ring0_exec`, `ring0_create_schedule`, `ring0_list_schedules`, `ring0_delete_schedule`, `ring0_create_checkpoint`, `ring0_list_checkpoints`, `ring0_rewind_sandbox`, `ring0_delete_checkpoint`, `ring0_mint_sandbox_oidc_token` (note: microVM `deletion_protection` is disabled by default, read-only over MCP/SDK/CLI/API, and can only be toggled from an authenticated Dashboard UI session; deleting a protected microVM returns `409 deletion_protected` until disabled in the Dashboard UI; ephemeral sandboxes auto-destroy on stop or idle timeout and return `409 ephemeral_sandbox` on manual hibernation or persistent snapshot creation)
- **Files (`files`, 2):** `ring0_read_file`, `ring0_write_file`
- **Durable Runs & Agent Prompts (`runs`, 7):** `ring0_start_run`, `ring0_list_runs`, `ring0_get_run`, `ring0_wait_run`, `ring0_read_run_output`, `ring0_cancel_run`, `ring0_prompt_sandbox`
- **Safe YOLO Egress, Approvals, Guardrails, VCR & VLANs (`network`, 28):** `ring0_update_network_policy`, `ring0_get_network_policy_observations`, `ring0_lock_network_policy`, `ring0_allow_network_policy_domain`, `ring0_relearn_network_policy`, `ring0_list_all_approvals`, `ring0_list_approvals`, `ring0_resolve_approval`, `ring0_list_approval_leases`, `ring0_revoke_approval_lease`, `ring0_list_vlans`, `ring0_create_vlan`, `ring0_delete_vlan`, `ring0_attach_sandbox_vlan`, `ring0_detach_sandbox_vlan`, `ring0_reset_doom_loop`, `ring0_list_cassettes`, `ring0_create_cassette`, `ring0_get_cassette`, `ring0_delete_cassette`, `ring0_flush_vcr`, `ring0_get_vlan_tailscale`, `ring0_configure_vlan_tailscale`, `ring0_disconnect_vlan_tailscale`, `ring0_list_vlan_grants`, `ring0_create_vlan_grant`, `ring0_delete_vlan_grant`, `ring0_test_upstream_proxy`
- **Desktop, Recording & Browser (`desktop`, 9):** `ring0_start_desktop`, `ring0_stop_desktop`, `ring0_desktop_screenshot`, `ring0_desktop_input`, `ring0_get_desktop_recording_status`, `ring0_start_desktop_recording`, `ring0_stop_desktop_recording`, `ring0_start_browser`, `ring0_stop_browser`
- **Snapshots & CoW Volumes (`storage`, 9):** `ring0_create_snapshot`, `ring0_list_snapshots`, `ring0_delete_snapshot`, `ring0_list_volumes`, `ring0_create_volume`, `ring0_get_volume`, `ring0_update_volume`, `ring0_snapshot_volume`, `ring0_delete_volume`
- **Custom Templates & Warm Pools (`templates`, 6):** `ring0_list_templates`, `ring0_create_template`, `ring0_get_template`, `ring0_update_template`, `ring0_delete_template`, `ring0_build_template`
- **Batch Eval Runner (`evals`, 4):** `ring0_list_evals`, `ring0_create_eval`, `ring0_get_eval`, `ring0_delete_eval`
- **Forkable Multi-VM Stacks (`stacks`, 7):** `ring0_list_stacks`, `ring0_create_stack`, `ring0_get_stack`, `ring0_hibernate_stack`, `ring0_wake_stack`, `ring0_fork_stack`, `ring0_delete_stack`
- **Speculative Races (`races`, 6):** `ring0_start_race`, `ring0_list_races`, `ring0_get_race`, `ring0_get_race_diffs`, `ring0_promote_race`, `ring0_cancel_race`
- **Signed Execution Receipts & Crash Artifacts (`receipts`, 10):** `ring0_get_receipt_jwks`, `ring0_issue_sandbox_receipt`, `ring0_list_sandbox_receipts`, `ring0_list_org_receipts`, `ring0_get_receipt`, `ring0_verify_receipt`, `ring0_freeze_debug_artifact`, `ring0_debug_fork_receipt`, `ring0_list_debug_artifacts`, `ring0_delete_debug_artifact`
- **Environments (`config`, 5):** `ring0_list_environments`, `ring0_create_environment`, `ring0_get_environment`, `ring0_upsert_environment`, `ring0_delete_environment`
- **Encrypted Org Vault Secrets & Credential Packs (`secrets`, 6):** `ring0_list_credential_packs`, `ring0_list_secrets`, `ring0_create_secret` (supports typed `secret_kind`: `static`, `aws_sigv4`, `oauth2_refresh`, `oci_registry`, `mtls_client`), `ring0_get_secret`, `ring0_rotate_secret`, `ring0_delete_secret`
- **SSH Keys, API Keys & OAuth Apps (`access`, 16):** `ring0_list_ssh_keys`, `ring0_add_ssh_key`, `ring0_delete_ssh_key`, `ring0_list_api_keys`, `ring0_create_api_key`, `ring0_api_key_self`, `ring0_attenuate_api_key`, `ring0_revoke_api_key`, `ring0_lock_api_key`, `ring0_relearn_api_key`, `ring0_update_api_key_scopes`, `ring0_update_api_key`, `ring0_rotate_api_key`, `ring0_get_api_key_usage`, `ring0_list_oauth_grants`, `ring0_revoke_oauth_grant`
- **Observability Alarms, Webhooks, Slack Approvals & OpenTelemetry Export (`automation`, 21):** `ring0_list_webhooks`, `ring0_create_webhook`, `ring0_delete_webhook`, `ring0_rotate_webhook`, `ring0_test_webhook`, `ring0_get_slack_approvals`, `ring0_configure_slack_approvals`, `ring0_delete_slack_approvals`, `ring0_test_slack_approvals`, `ring0_get_otel_config`, `ring0_set_otel_config`, `ring0_delete_otel_config`, `ring0_test_otel_config`, `list_alarms`, `create_alarm`, `get_alarm`, `update_alarm`, `delete_alarm`, `mute_alarm`, `test_alarm`, `list_alarm_events`
- **Organizations (`orgs`, 5):** `ring0_list_orgs`, `ring0_create_org`, `ring0_update_org`, `ring0_delete_org`, `ring0_set_active_org`
- **GitHub Actions Runners & GitHub App (`ci`, 13):** `ring0_list_gha_integrations`, `ring0_create_gha_integration`, `ring0_get_gha_integration`, `ring0_update_gha_integration`, `ring0_delete_gha_integration` (supports `allowed_github_actors`, least-privilege `onboarding_scope: "org_runner_group"` + `runner_group_name`, and structured `skip_code`/`refusal_reason` diagnostics), `ring0_list_gha_integration_jobs`, `ring0_list_gha_jobs`, `ring0_get_gha_job_detail`, `ring0_debug_gha_job`, `ring0_gha_job_right_sizing`, `ring0_get_github_app_status`, `ring0_list_github_app_installation_repos`, `ring0_link_github_app_installation`
- **Account, Billing, Audit & Nodes (`account`, 19):** `ring0_health`, `ring0_get_me`, `ring0_get_account_overview`, `ring0_get_balance`, `ring0_billing_usage`, `ring0_sandbox_usage`, `ring0_get_billing_plans`, `ring0_create_billing_checkout`, `ring0_create_billing_portal`, `ring0_list_nodes`, `ring0_list_audit_logs`, `ring0_create_ws_ticket`, `ring0_docs_ask`, `ring0_get_oidc_jwks`, `ring0_list_oidc_trust_bindings`, `ring0_create_oidc_trust_binding`, `ring0_delete_oidc_trust_binding`, `ring0_list_passkeys`, `ring0_delete_passkey`
- **Procedures & Event-Bound Authority (`procedures`, 26):** `list_procedures`, `create_procedure`, `get_procedure`, `create_procedure_revision`, `simulate_procedure`, `submit_procedure_for_approval`, `test_procedure_input`, `save_procedure_test_case`, `approve_procedure`, `update_procedure_policy`, `invoke_procedure`, `list_procedure_invocations`, `get_procedure_invocation`, `decide_procedure_approval`, `act_on_procedure_invocation`, `list_authority_sources`, `create_authority_source`, `get_authority_source`, `update_authority_source`, `rotate_authority_source_secret`, `test_authority_source_extract`, `mint_authority_event`, `list_authority_grants`, `get_authority_grant`, `revoke_authority_grant`, `reconcile_authority_grant`

## 2. TypeScript SDK (`@ring0/sdk` v0.14.0, Node 20+, zero runtime deps)

```bash
npm install @ring0/sdk
```

```ts
import { Ring0Client } from "@ring0/sdk";

const client = new Ring0Client({ apiKey: process.env.RING0_API_KEY });
const sbx = await client.createSandbox({
  name: "worker-1",
  size: "small",
  labels: { team: "ml", env: "prod" },
  hard_ttl_secs: 3600,
  ttl_action: "destroy",
  secrets: ["ANTHROPIC_API_KEY", { name: "prod_openai", env: "OPENAI_API_KEY" }],
  idempotency_key: "worker-1-init",
});
const active = await client.listSandboxes({ state: "running", size: "small", name: "worker", label: "team:ml", limit: 20, offset: 0 });
const run = await client.startRun(sbx.id, { cmd: "npm test", idempotency_key: "test-1" });
const chunk = await client.readRunOutput(sbx.id, run.run_id, { offset: 0 });
await client.resizeSandbox(sbx.id, { size: "default" });
const usage = await client.getBillingUsage({ group_by: "label:team", label: "env:prod" });
```

## 3. Python SDK (`ring0-sdk` v0.13.0, Python 3.10+, zero runtime deps)

```bash
pip install ring0-sdk
```

```python
import os
from ring0_sdk import Ring0Client

client = Ring0Client(api_key=os.environ["RING0_API_KEY"])
sbx = client.create_sandbox(
    name="py-worker",
    size="small",
    labels={"team": "ml", "env": "prod"},
    ttl_action="destroy",
    secrets=["ANTHROPIC_API_KEY"],
    idempotency_key="py-1",
)
active = client.list_sandboxes(state="running", size="small", name="py-worker", label="team:ml", limit=20, offset=0)
run = client.start_run(sbx.id, cmd="pytest -q", idempotency_key="pytest-1")
out = client.read_run_output(sbx.id, run.run_id, offset=0)
client.resize_sandbox(sbx.id, "default")
usage = client.get_billing_usage(group_by="label:team", label="env:prod")
```

## 4. Go Procedures SDK & Ecosystem Adapters

- **Go Procedures SDK (`github.com/ring0run/procedure-go/ring0`):** zero-dependency helper SDK for authoring deterministic two-phase Go Procedures (`Plan` and `Execute`), injected automatically during offline compilation and installable locally via `go get github.com/ring0run/procedure-go/ring0`.
- **Capy Org Docks (`@ring0/capy-dock` v0.2.0):** `npm install -g @ring0/capy-dock` (`ring0-capy-dock` `--dispatch` driver + zero-Node `scripts/dispatch.sh` + `warmup`/`verify` helpers) implementing Capy's full Org Docks contract including Project Snapshots (`commit`, `image_list`, `image_delete`).
- **Gas City (`ring0-gascity-pack` v0.6.0):** `npm install ring0-gascity-pack` for `bootCity()` whole-city persistent microVMs and `pack.toml` Exec Session Provider (`protocol = 0`).
- **Vercel Eve (`@ring0/eve-adapter` v0.5.0):** `npm install @ring0/eve-adapter` drop-in sandbox provider (`transformHeaders`, `forwardURL`, OIDC JWT).
- **GitHub Actions (`ring0run/setup-ring0@v1`):** SHA-256 verified CLI installer action plus ephemeral bare-metal runners.

## 5. OpenAPI 3.1 Schema

Fetch the live OpenAPI 3.1 YAML schema directly:
- `https://ring0.run/openapi/v1.yaml` (alias: `https://ring0.run/openapi.yaml`)
- `https://api.ring0.run/api/v1/openapi.yaml`

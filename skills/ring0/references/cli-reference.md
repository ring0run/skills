# ring0 CLI Reference (v0.4.0)

Every command below is checked against the real `ring0` CLI parser in CI.

## Global Flags

- `--api-key <API_KEY>` (or `RING0_API_KEY` env var)
- `--json` (machine-readable JSON output)

## Authentication & Updates

```bash
ring0 auth login                     # Browser login (or --with-token / --no-browser)
ring0 auth login --no-browser --scope sandboxes:read --scope sandboxes:operate --ttl-days 7
ring0 auth status                    # Active account and organization
ring0 auth logout                    # Remove local credentials and revoke device key
ring0 auth token                     # Print resolved API token
ring0 self-update                    # Update ring0 binary to latest verified release
```

## Sandbox Lifecycle

```bash
ring0 new --name coder --size default --hard-ttl-secs 86400 --ttl-action stop --idle-hibernate-secs 600 --max-compute-cost 2.00 --compute-cost-action hibernate --pre-hibernate-grace-secs 30 --pre-delete-grace-secs 15 --ttl-warning-secs 300
ring0 new --name app --size small --template node-22 --max-llm-spend 5.00 --label team=ml --label env=staging
ring0 new --name scratch --size small --ephemeral
ring0 named up worker-1 --size small --idle-hibernate-secs 600 --ttl-warning-secs 300
ring0 named get worker-1
ring0 list
ring0 ls --state running --size small --name coder --label team=ml --limit 20 --offset 0
ring0 inspect <sandbox-id>
ring0 update <sandbox-id> --name coder-v2 --idle-hibernate-secs 900 --ttl-action hibernate --max-compute-cost 3.00 --pre-hibernate-grace-secs 30 --pre-delete-grace-secs 15 --label team=ml
ring0 resize <sandbox-id> --size default  # Resize compute tier (live in place when supported)
ring0 right-sizing <sandbox-id> --range 24h  # Inspect CPU/RAM right-sizing advice and savings
ring0 right-sizing <sandbox-id> --apply      # Apply recommended live resize when advised
ring0 hibernate <sandbox-id>         # Live RAM+disk snapshot, zero idle compute billing
ring0 wake <sandbox-id>              # Sub-500 ms restore
ring0 wake <sandbox-id> --reboot     # Clean disk-only cold boot preserving files without restoring RAM
ring0 keep-awake <sandbox-id> --for 2h   # Renewable keep-awake lease pausing idle auto-hibernation
ring0 keep-awake <sandbox-id> --status
ring0 keep-awake <sandbox-id> --release
ring0 timeline <sandbox-id> --limit 25   # Historical billing-aligned lifecycle events & termination reason
ring0 --json stop <sandbox-id> --snapshot
ring0 fork <sandbox-id> --mode live --name branch-b --label branch=candidate --idempotency-key fork-1
ring0 fork <sandbox-id> --mode disk --name clone-b
ring0 fork <sandbox-id> --mode disk --name trial-b --ephemeral
ring0 rm <sandbox-id>                # Destroy sandbox and settle billing (alias: delete)
ring0 snapshot-rm <snapshot-id>
```

## Ephemeral Runs, Exec, Durable Runs, and Review

```bash
# One-command ephemeral workspace run (uploads local repo, streams output, auto-destroys on pass)
ring0 run --size small --ttl 1800 --keep-on-failure --preview-port 3000 --label team=ci -- npm test
ring0 run --size small --no-upload --ephemeral -- npm test

# Synchronous or SSE-streamed execution
ring0 exec <sandbox-id> --cwd /workspace --timeout 120 -- npm test
ring0 exec --stream <sandbox-id> -- cargo test

# Disconnect-safe durable runs (16 MiB / 24h host buffer, byte-offset cursor resume, wait, exit webhooks)
ring0 exec --detach --idempotency-key run-1 --callback-url https://hooks.example.com/run <sandbox-id> -- npm test
ring0 runs <sandbox-id>
ring0 runs wait <sandbox-id> <run-id> --timeout-secs 60
ring0 logs <sandbox-id> <run-id> --offset 0 --follow
ring0 cancel <sandbox-id> <run-id>

# PR reviewer handoff card with scoped expiring Wake-on-HTTP preview URLs
ring0 review <sandbox-id> --compare <fork-id> --port 3000 --ttl 3600 --branch fix/cart --commit abc1234 --test-result "24 passed"

# Per-port inbound preview authentication policies (private, password, key, public_webhook)
ring0 preview-ports list <sandbox-id>
ring0 preview-ports set <sandbox-id> --port 3000 --mode password --password "shared-demo-pass" --label "Staging UI"
ring0 preview-ports set <sandbox-id> --port 8080 --mode key --rotate-key
ring0 preview-ports set <sandbox-id> --port 8372 --mode public_webhook --webhook-secret-ref STRIPE_WEBHOOK_SECRET --webhook-signature-header X-Hub-Signature-256 --webhook-signature-prefix "sha256="
ring0 preview-ports rm <sandbox-id> 8080

# Multi-turn agent prompt over SSE (echo | shell | claude | codex | opencode)
ring0 prompt <sandbox-id> --agent claude --thread thr-01 "Fix failing tests"
```

## Interactive Access, Desktop, and Schedules

```bash
ring0 ssh <sandbox-id>               # Authenticated WebSocket SSH (no inbound ports required)
ring0 ssh <sandbox-id> -i ~/.ssh/id_ed25519
ring0 tunnel <sandbox-id> 3000 --local-port 13000
ring0 ssh-keys list
ring0 ssh-keys add --name laptop --public-key ~/.ssh/id_ed25519.pub
ring0 ssh-keys rm <ssh-key-id>

ring0 browser <sandbox-id> --profile /root/.config/ring0-browser --open
ring0 browser <sandbox-id> --stop
ring0 desktop <sandbox-id> --width 1920 --height 1080 --fps 60
ring0 desktop record start <sandbox-id> --target desktop --fps 30
ring0 desktop record status <sandbox-id> --target desktop
ring0 desktop record stop <sandbox-id> --target desktop --download demo.mp4
ring0 desktop input click <sandbox-id> 400 300 --count 2 --modifier ctrl
ring0 desktop input drag <sandbox-id> 100 200 500 450 --steps 12 --modifier shift
ring0 desktop input scroll <sandbox-id> 400 300 --delta-x -4 --delta-y 2
ring0 desktop input mouse-down <sandbox-id> --x 120 --y 240 --button 1
ring0 desktop input mouse-up <sandbox-id> --button 1
ring0 desktop input key-down <sandbox-id> shift
ring0 desktop input key-up <sandbox-id> shift
ring0 screenshot <sandbox-id> -o screenshot.png --format png
ring0 desktop <sandbox-id> --stop

ring0 schedule <sandbox-id> --every-secs 1800 --rehibernate --cmd "sleep 45"
ring0 schedules <sandbox-id>
ring0 schedule-rm <sandbox-id> <schedule-id>
```

## Vault Secrets, Approvals, Keys, Audit, and GitHub Actions

```bash
ring0 secrets set ANTHROPIC_API_KEY --value-env ANTHROPIC_API_KEY --allow-domain api.anthropic.com
ring0 secrets list
ring0 secrets rm ANTHROPIC_API_KEY

ring0 approvals <sandbox-id>
ring0 approve <sandbox-id> <approval-id> --reason "verified"
ring0 deny <sandbox-id> <approval-id> --reason "unauthorized"
ring0 slack-approvals show
ring0 slack-approvals configure --channel C01234567 --bot-token xoxb-example --signing-secret example-secret
ring0 slack-approvals test
ring0 slack-approvals disable
ring0 otel get
ring0 otel set --endpoint https://otlp.example.com/v1/traces --auth-secret-ref secret:OTEL_TOKEN --include-event sandbox.lifecycle --include-event sandbox.exec
ring0 otel test
ring0 otel rm

ring0 alarms list
ring0 alarms create --name "Agent Heartbeat" --sandbox <sandbox-id> --condition inactivity --window 24h --domain api.anthropic.com --require-success --when-not-running fire-on-unexpected-stop --webhook --slack
ring0 alarms create --name "Inference Error Spike" --label env=prod --condition error-spike --window 15m --min-requests 5 --error-rate-pct 80
ring0 alarms get <alarm-id>
ring0 alarms update <alarm-id> --disabled
ring0 alarms mute <alarm-id> --duration 24h
ring0 alarms mute <alarm-id> --duration 0
ring0 alarms test <alarm-id>
ring0 alarms events <alarm-id> --limit 50
ring0 alarms delete <alarm-id>

ring0 keys list
ring0 keys create --name ci-runner --auto-scope-days 7 --expires-days 90
ring0 keys lock <key-id>
ring0 keys relearn <key-id> --days 7
ring0 keys grant <key-id> sandboxes:snapshots
ring0 keys revoke <key-id>
ring0 policy show <sandbox-id>
ring0 policy lock <sandbox-id>
ring0 policy allow <sandbox-id> api.stripe.com
ring0 policy observe-l7 <sandbox-id> --observe-l7-domain api.anthropic.com
ring0 policy relearn <sandbox-id> --window 24h

ring0 audit --limit 50
ring0 account
ring0 balance
ring0 usage --group-by label:team --label env=prod
ring0 usage --sandbox <sandbox-id>

ring0 orgs list
ring0 orgs create "Acme Lab"
ring0 orgs update --name "Acme Lab" --auto-attach-default-vlan false
ring0 vlans list
ring0 vlans create "Staging Mesh" --slug staging
ring0 new --name db --size small --outbound deny --vlan default
ring0 vlans attach <sandbox-id> staging
ring0 vlans detach <sandbox-id>
ring0 vlans tailscale status staging
ring0 vlans tailscale connect staging --auth-key tskey-auth-example --advertise-vlan-routes --accept-tailnet-routes --allow-cidr 10.0.0.0/16
ring0 vlans tailscale disconnect staging
ring0 vlans rm staging

ring0 gha list
ring0 gha create --name acme-ci --owner acme-corp --repo monorepo --token-secret GITHUB_RUNNER_PAT --size default --labels self-hosted,ring0
ring0 gha jobs
ring0 gha debug <job-id> --size default --ttl 7200 --ssh
ring0 gha right-sizing <job-id>
```

## Receipts, Speculative Races, Multi-VM Stacks, and CoW Volumes

```bash
ring0 receipt issue <sandbox-id>
ring0 receipt list --sandbox <sandbox-id>
ring0 receipt show <receipt-id>
ring0 --json receipt show <receipt-id> | ring0 receipt verify - --offline

ring0 race start <sandbox-id> --count 3 --max-cost 2.50 --max-llm-spend 5.00 --name fix-auth
ring0 race list
ring0 race status <race-id>
ring0 race diff <race-id> --path /workspace
ring0 race promote <race-id> <winner-sandbox-id>
ring0 race cancel <race-id>
ring0 race rm <race-id>

ring0 stacks create staging --service agent:small --service postgres:small
ring0 stacks list
ring0 stacks show <stack-id>
ring0 stacks hibernate <stack-id>
ring0 stacks wake <stack-id>
ring0 stacks fork <stack-id> --name staging-pr-42 --mode live
ring0 stacks rm <stack-id>

ring0 volumes create monorepo --size-gib 50
ring0 volumes create repo --size-gib 20 --tainted --dlp-action approval_hold --dlp-exempt-domain api.anthropic.com --dlp-canary CANARY_TOKEN
ring0 volumes update repo --tainted true --dlp-exempt-domain api.anthropic.com
ring0 new --name worker-1 --size small --volume monorepo:/workspace
ring0 volumes snapshot monorepo --sandbox <sandbox-id> --revision v2
ring0 new --name worker-2 --size small --volume monorepo@v2:/workspace:ro
ring0 volumes list
ring0 volumes show monorepo
ring0 volumes rm monorepo

ring0 templates list
ring0 templates show node-22
ring0 templates create my-tpl --dockerfile ./Dockerfile --warm-pool-size 2 --warm-pool-tier small
ring0 templates build my-tpl
ring0 templates update my-tpl --warm-pool-size 2
ring0 templates rm my-tpl

ring0 eval list
ring0 eval run --name suite-1 --tasks-file ./tasks.json --template node-22 --cassette cas-123 --max-concurrency 4 --max-llm-spend 10.00 --freeze-on-failure
ring0 eval show <eval-id>
ring0 eval rm <eval-id>
```

## Time-Travel Rewind, Host-Gateway VCR, Doom-Loop Guardrails & Live Crash Artifacts

```bash
# Semantic checkpoint ring and sub-second rewind / branching
ring0 new --name rewind-box --size small --rewind-buffer 8 --auto-checkpoint-on-exec
ring0 checkpoint <sandbox-id> --label pre-migration
ring0 history <sandbox-id>
ring0 rewind <sandbox-id> --steps 1
ring0 rewind <sandbox-id> --to <checkpoint-id> --fork-name branch-retry
ring0 checkpoint-delete <sandbox-id> <checkpoint-id>

# Host-Gateway VCR record and air-gapped replay
ring0 cassettes create eval-v1 --description "Recorded API responses"
ring0 new --name recorder --size small --outbound allow --allow-domain api.openai.com --record-egress api.openai.com --cassette <cassette-id>
ring0 cassettes flush <sandbox-id>
ring0 new --name replayer --size small --outbound deny --replay-egress <cassette-id> --vcr-on-miss fail
ring0 cassettes list
ring0 cassettes show <cassette-id>
ring0 cassettes delete <cassette-id>

# Deterministic doom-loop guardrails
ring0 new --name overnight-agent --size small --outbound allow --allow-domain api.anthropic.com --doom-loop-max-spend 10 --doom-loop-max-errors 4 --doom-loop-max-stalled 6 --doom-loop-action hibernate --doom-loop-freeze-debug
ring0 doom-loop-reset <sandbox-id>

# Live crash artifacts attached to signed execution receipts
ring0 run --freeze-on-failure --freeze-ttl-hours 48 -- npm test
ring0 freeze-debug <sandbox-id> --reason "triage" --ttl-hours 48
ring0 debug <receipt-id> --ssh
ring0 debug-artifacts list
ring0 debug-artifacts delete <artifact-id>
```

## Governed Procedures

```bash
ring0 procedures list
ring0 procedures get <procedure-id>
ring0 procedures create --slug stripe-refund --name "Stripe Refund" --description "Issue governed refunds" --source ./procedure.go --input-schema ./input.json --output-schema ./output.json --capabilities ./caps.json --fixtures ./fixtures.json
ring0 procedures revise <procedure-id> --summary "Add currency guard" --source ./procedure.go
ring0 procedures simulate <procedure-id> --revision 1
ring0 procedures test-input <procedure-id> --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"duplicate"}' --simulate-decision approve --simulate-drift
ring0 procedures submit <procedure-id> --revision 1
ring0 procedures approve <procedure-id> --revision 1 --note "Verified"
ring0 procedures policy <procedure-id> --policy-field refund_cents --require-approval-always false --auto-approve-max 25000 --daily-value-cap 250000
ring0 procedures invoke <procedure-id> --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"duplicate"}' --idempotency-key refund-101
ring0 procedures invocations <procedure-id>
ring0 procedures invocation <procedure-id> <invocation-id>
ring0 procedures decide <procedure-id> <invocation-id> --decision approve
ring0 procedures retry-outbox <procedure-id> <invocation-id>
```

## BYO Upstream Egress Proxy & OIDC Workload Identity / Cloud WIF

```bash
# Launch sandbox routed through a BYO upstream proxy with Vault-backed off-VM credentials
ring0 new --name corp-agent --size small --outbound allow --allow-domain api.openai.com --upstream-proxy socks5s://egress.corp.example:1080 --upstream-proxy-user corp-agent --upstream-proxy-secret-ref secret:CORP_PROXY_PASS --upstream-proxy-bypass internal.corp --upstream-proxy-sandbox-id-header
ring0 policy test-upstream <sandbox-id> --url socks5s://egress.corp.example:1080 --username corp-agent --secret-ref secret:CORP_PROXY_PASS --timeout-secs 5

# Outbound ES256 workload identity & inbound keyless Cloud WIF trust bindings
ring0 auth oidc-jwks
ring0 auth oidc-token <sandbox-id> --audience sts.amazonaws.com --ttl-secs 300
ring0 auth oidc-bindings list
ring0 auth oidc-bindings create --name gha-deploy --issuer https://token.actions.githubusercontent.com --audience https://api.ring0.run --subject-pattern "repo:acme/*:ref:refs/heads/main" --claim repository_owner=acme --scopes sandboxes:read,sandboxes:operate --max-ttl-secs 900
ring0 auth oidc-bindings delete <binding-id>
ring0 auth oidc-exchange --binding-id <binding-id> --token-env ACTIONS_ID_TOKEN --ttl-secs 600
```

## Exact Flag and Subcommand Conventions

- Destroy a sandbox with `ring0 rm <id>` (alias: `ring0 delete <id>`).
- Scope vault secrets to specific domains with `--allow-domain <DOMAIN>` on `ring0 secrets set`.
- Capture a final disk snapshot on stop with `ring0 --json stop <id> --snapshot` (returns `snapshot_id`).
- Configure GitHub Actions runner integrations with `--token-secret`, `--size`, and `--labels` on `ring0 gha create` (omit `--repo` for org-scoped runners).

---
name: ring0-procedures
description: Author, simulate, submit for human review, and invoke deterministic two-phase Go Procedures on ring0.run via Hosted OAuth 2.1 MCP (https://api.ring0.run/mcp), @ring0/mcp-server, and the ring0 CLI (v0.3.0). Use whenever a user asks an agent to codify a repeatable, high-stakes, or approval-gated operational workflow (such as Stripe refunds, vendor payouts, GitHub hotfix merges, DNS or infrastructure changes, or account actions) that must run deterministically with strict schemas, vault-bound secrets, host-enforced spend or approval thresholds, offline adversarial simulation, and signed receipts.
license: MIT
metadata:
  author: ring0.run
  version: "0.3.0"
  homepage: https://ring0.run/docs/guides/procedures
---

# Author and Operate ring0.run Procedures

Procedures turn an agent-designed workflow into a compiled, deterministic Go program (`package procedure`) that runs inside fresh, stateless, ephemeral KVM microVMs on [ring0.run](https://ring0.run).

Use Procedures whenever a workflow touches money, production state, customer accounts, or privileged APIs where prompt injection or nondeterministic model reasoning is unacceptable.

## How Procedures Work

Every Procedure splits work into two isolated phases enforced by the host:

1. **Plan (read-only):** Runs in a fresh ephemeral microVM with only declared `read` capabilities allowed. Validates inputs, fetches live upstream state, checks business preconditions, and either returns `ring0.Reject(...)` (clean stop, zero writes) or `ring0.Propose(plan, meta)`.
2. **Host Policy and Human Approval:** No microVM runs while waiting. The host evaluates `policy_field` against `auto_approve_max`, `daily_value_cap`, `require_approval_always`, rate limits, and concurrency keys. If held, a human reviews host-verified facts and approves or denies in the Console (`https://ring0.run/console/procedures`) or via Slack.
3. **Execute (write-once):** After auto-approval or human approval, the host revalidates preconditions and boots a fresh ephemeral microVM that unlocks declared `write` capabilities with vault-injected credentials, runs `Execute(ctx, in, plan, approval)`, queues any `outbox` notifications, destroys the microVM, and issues a signed execution receipt.

## End-to-End Agent Workflow

Prefer the Hosted MCP server (`https://api.ring0.run/mcp`, toolset `procedures`) when connected, or the `ring0 procedures` CLI.

### Step 1: Design the Contract Before Writing Code

Clarify four things with the user:
- **Strict input and output JSON Schemas:** Always set `"additionalProperties": false`, explicit `required` fields, `minimum`/`maximum` bounds, `enum` lists, and regex `pattern` guards on IDs (such as `^ch_[A-Za-z0-9_]+$`).
- **Least-privilege capabilities:** Split into `read` (allowed in Plan and Execute), `write` (Execute only), and `outbox` (post-commit notifications delivered by the host after Execute). Bind credentials via `secret:<VAULT_SECRET_NAME>` (never hardcode keys).
- **Host governance policy:** Set `policy_field` (such as `refund_cents` or `amount_cents`), `auto_approve_max` or `require_approval_always`, `daily_value_cap`, and `concurrency_key` (such as `charge_id` or `invoice_id`).
- **Realistic fixtures:** Author 2 to 4 custom fixtures covering:
  1. Happy path within auto-approve threshold (`expected_status: "completed"`),
  2. High-value path exceeding `auto_approve_max` (`expected_status: "awaiting_approval"` so simulation automatically verifies both Approve and Deny branches),
  3. Clean rejection path such as disputed or invalid upstream state (`expected_status: "rejected"`).

### Step 2: Author Two-Phase Go Code (`package procedure`)

Use only the Go standard library plus `github.com/ring0run/procedure-go/ring0` (injected automatically during offline compilation; also installable locally via `go get github.com/ring0run/procedure-go/ring0` for editor/IDE support).

Critical authoring rules:
- Declare `package procedure` with `func Plan(ctx context.Context, in Input) (ring0.PlanResult[PlanType, Output], error)` and `func Execute(ctx context.Context, in Input, plan PlanType, approval ring0.Approval) (Output, error)`.
- Use `ring0.HTTP` (`Get`, `PostJSON`, `PostForm`, `PutJSON`, `Delete`) with `ring0.WithConnection("<target_name>")` and `ring0.URL("https://.../{id}", ring0.Param("id", val))`. Never import `net/http`, `os/exec`, `unsafe`, `syscall`, or `plugin`, and never build URLs with `+` or `fmt.Sprintf("https://...")`.
- In `Execute`, always re-fetch upstream read state and compare against `plan` before mutating; if state drifted, return `Output{Decision: "stale_plan"}, nil` without issuing writes.
- Pass `ring0.WithIdempotencyKey(ring0.IdempotencyKey(ctx, "<label>"))` on every mutating write call.
- Emit post-commit alerts (such as Slack webhooks) via `ring0.NotifyOutbox(ctx, "<target_name>", payload)` instead of making notification HTTP calls inside `Execute`.

See `references/go-sdk-and-patterns.md` for complete Go code templates, capability JSON formats, and fixture schemas.

### Step 3: Create Draft, Simulate Offline, and Submit for Review

Using MCP tools:
1. Call `create_procedure` with `slug`, `name`, `description`, `source_go`, `input_schema`, `output_schema`, `requested_capabilities`, `fixtures`, and `policy`.
2. Call `simulate_procedure` on the draft revision. This runs static safety checks, compiles the Go binary offline, executes every fixture and approval branch against mocked HTTP responses in an air-gapped microVM, and runs adversarial fuzz inputs. Zero real external calls or vault secrets are touched.
3. If simulation reports any failure or untested capability, iterate by pushing a new revision with `create_procedure_revision` and re-running `simulate_procedure` until `passed: true`.
4. Call `submit_procedure_for_approval` and share the returned `review_url` (`https://ring0.run/console/procedures/<id>?revision=<n>`) with the user. Agents cannot self-approve revisions; a human must review and approve in the Console or via `ring0 procedures approve`.
5. Remind the user to store any referenced vault secrets (via Console Secrets or `ring0 secrets set <NAME> --value-env <NAME> --allow-domain <DOMAIN>`) before live invocations.

Using the CLI:
```bash
ring0 procedures create \
  --slug stripe-customer-refund \
  --name "Stripe Customer Refund" \
  --description "Issue Stripe refunds with human approval above $250" \
  --source ./procedure.go \
  --input-schema ./input.schema.json \
  --output-schema ./output.schema.json \
  --capabilities ./capabilities.json \
  --fixtures ./fixtures.json

ring0 procedures simulate stripe-customer-refund --revision 1
ring0 procedures submit stripe-customer-refund --revision 1
```

### Step 4: Invoke Active Procedures and Handle Approvals

Once a human approves the revision and activates the Procedure:
- Always provide a deterministic `idempotency_key` when invoking any Procedure that declares a `write` capability.
- Call `invoke_procedure` (MCP) or `ring0 procedures invoke`:
  ```bash
  ring0 procedures invoke stripe-customer-refund \
    --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"requested_by_customer"}' \
    --idempotency-key refund-ticket-4812
  ```
- Inspect the returned `status`:
  - `completed`: write succeeded, receipt issued.
  - `awaiting_approval`: held by host policy; share the Console review link and wait for human approval. Check status later with `get_procedure_invocation` (`ring0 procedures invocation <proc> <inv-id>`).
  - `rejected`: Plan rejected the request cleanly with zero writes.
  - `stale_plan`: upstream state changed before Execute; zero writes performed.
  - `completed_with_warnings`: primary write succeeded, but an outbox notification failed; retry safely with `act_on_procedure_invocation` (`action: "retry_outbox"`) or `ring0 procedures retry-outbox <proc> <inv-id>`.

### Step 5: Safe Iteration and Governance

- Approved and pending-approval revisions are immutable. To update code, schemas, or capabilities, push a new draft via `create_procedure_revision` (`ring0 procedures revise`), run `simulate_procedure`, and submit for approval.
- All human-saved regression tests (`save_procedure_test_case`) run automatically on every future revision to detect behavioral drift before approval.
- Humans can adjust thresholds, toggle the kill switch (`status: "disabled"`), or roll back to any previously approved revision without touching code.

## Progressive Reference

- Full Go SDK API, static safety rules, capability/fixture JSON schemas, drift revalidation pattern, and complete CLI/MCP reference: `references/go-sdk-and-patterns.md`
- Live guide: `https://ring0.run/docs/guides/procedures`
- Public Go SDK module: `https://github.com/ring0run/procedure-go`

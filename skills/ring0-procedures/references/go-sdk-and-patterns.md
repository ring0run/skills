# ring0.run Procedures: Go SDK, Schemas, Fixtures, MCP, and CLI Reference

## 1. Go Helper SDK (`github.com/ring0run/procedure-go/ring0`)

Install locally if you want editor completion or local `go test`:

```bash
go get github.com/ring0run/procedure-go/ring0
```

At build time on ring0.run, the platform compiles your `package procedure` offline with this exact package injected automatically.

### Core Symbols

- `ring0.PlanResult[P, O]`: Return type of `Plan(ctx, in)`.
- `ring0.Propose(plan, ring0.PlanMeta{ PolicyFields, Summary })`: Propose an execution plan. Populate `PolicyFields` with the exact field name configured in `policy.policy_field` (for example `"refund_cents"` or `"amount_cents"`).
- `ring0.Reject[PlanType](output)`: Cleanly reject the request during `Plan` with zero writes.
- `ring0.Approval`: Passed to `Execute(ctx, in, plan, approval)` with `ApprovalID`, `ApprovedBy`, and `ApprovedAt`.
- `ring0.HTTP`: Typed HTTP client with `Get`, `PostJSON`, `PostForm`, `PutJSON`, and `Delete`. Enforces timeouts, disables redirects, and caps response sizes.
- `ring0.URL(template, ring0.Param("key", value)...)`: Escapes every path parameter safely and rejects traversal or control characters.
- `ring0.WithConnection(name)`: Routes the request through a declared capability (`target_name`) so the host injects vault credentials outside the guest VM.
- `ring0.WithHeader(name, value)`: Adds non-Authorization headers (such as `Accept` or API version headers).
- `ring0.WithTimeout(duration)`: Sets a per-request timeout.
- `ring0.WithIdempotencyKey(key)` and `ring0.IdempotencyKey(ctx, label)`: Attaches a deterministic, invocation-scoped idempotency key to downstream writes.
- `ring0.NotifyOutbox(ctx, target, payload)`: Queues a durable post-commit notification delivered by the host after `Execute` succeeds (not allowed on Event-Bound Authority Procedures).
- `ring0.Authority(ctx)`: Returns `*ring0.AuthorityGrant` (`GrantID`, `SourceID`, `SourceSlug`, `EventType`, `ExpiresAt`, `Facts`, `OperationSHA256`) for Event-Bound Authority invocations, or `nil` when unbound. Always check `grant == nil` before reading facts.
- `grant.FactString(key)`, `grant.FactInt64(key)`, `grant.FactBool(key)`: Type-safe accessors returning `(value, ok)` for host-extracted grant facts.
- `ring0.DispatchApproved(ctx, &out)`: Triggers the single host-compiled write operation during `Execute` on Event-Bound Authority Procedures. Valid once per invocation; decodes 2xx JSON into `out` and returns `*ring0.HTTPError` on non-2xx.

### Complete Two-Phase Go Pattern (with Drift Revalidation)

This example accepts positive USD amounts only. Keep integer cents in policy fields and Stripe requests. Display dollars and cents in the reviewer summary.

```go
package procedure

import (
	"context"
	"fmt"
	"net/url"
	"strconv"

	"github.com/ring0run/procedure-go/ring0"
)

type Input struct {
	ChargeID    string `json:"charge_id"`
	RefundCents int64  `json:"refund_cents"`
	Currency    string `json:"currency"`
	Reason      string `json:"reason"`
}

type RefundPlan struct {
	ChargeID             string `json:"charge_id"`
	RefundCents          int64  `json:"refund_cents"`
	Currency             string `json:"currency"`
	Reason               string `json:"reason"`
	OriginalCents        int64  `json:"original_cents"`
	AlreadyRefundedCents int64  `json:"already_refunded_cents"`
}

type Output struct {
	Decision      string `json:"decision"`
	RefundID      string `json:"refund_id,omitempty"`
	RefundedCents int64  `json:"refunded_cents,omitempty"`
	Reason        string `json:"reason,omitempty"`
}

type stripeCharge struct {
	ID             string `json:"id"`
	Amount         int64  `json:"amount"`
	AmountRefunded int64  `json:"amount_refunded"`
	Currency       string `json:"currency"`
	Disputed       bool   `json:"disputed"`
}

type stripeRefund struct {
	ID string `json:"id"`
}

func fetchCharge(ctx context.Context, chargeID string) (*stripeCharge, error) {
	var charge stripeCharge
	err := ring0.HTTP.Get(
		ctx,
		ring0.WithConnection("stripe"),
		ring0.URL("https://api.stripe.com/v1/charges/{id}", ring0.Param("id", chargeID)),
		&charge,
	)
	if err != nil {
		return nil, err
	}
	return &charge, nil
}

func Plan(ctx context.Context, in Input) (ring0.PlanResult[RefundPlan, Output], error) {
	if in.RefundCents <= 0 || in.Currency != "usd" {
		return ring0.Reject[RefundPlan](Output{Decision: "rejected", Reason: "expected positive USD cents"}), nil
	}
	charge, err := fetchCharge(ctx, in.ChargeID)
	if err != nil {
		return ring0.PlanResult[RefundPlan, Output]{}, err
	}
	remaining := charge.Amount - charge.AmountRefunded
	if charge.Disputed || charge.Currency != in.Currency || in.RefundCents > remaining {
		return ring0.Reject[RefundPlan](Output{
			Decision: "rejected",
			Reason:   "charge disputed, currency mismatch, or insufficient refundable balance",
		}), nil
	}
	return ring0.Propose(RefundPlan{
		ChargeID:             charge.ID,
		RefundCents:          in.RefundCents,
		Currency:             charge.Currency,
		Reason:               in.Reason,
		OriginalCents:        charge.Amount,
		AlreadyRefundedCents: charge.AmountRefunded,
	}, ring0.PlanMeta{
		PolicyFields: map[string]any{
			"refund_cents": in.RefundCents,
			"charge_id":    charge.ID,
		},
		Summary: fmt.Sprintf("Refund USD %d.%02d on %s", in.RefundCents/100, in.RefundCents%100, charge.ID),
	}), nil
}

func Execute(ctx context.Context, _ Input, plan RefundPlan, _ ring0.Approval) (Output, error) {
	// Re-check upstream preconditions before writing to catch state drift during approval.
	current, err := fetchCharge(ctx, plan.ChargeID)
	if err != nil {
		return Output{}, err
	}
	remaining := current.Amount - current.AmountRefunded
	if current.Disputed || current.Currency != plan.Currency || remaining < plan.RefundCents {
		return Output{Decision: "stale_plan", Reason: "upstream charge changed before execute"}, nil
	}

	var refund stripeRefund
	err = ring0.HTTP.PostForm(
		ctx,
		ring0.WithConnection("stripe"),
		ring0.URL("https://api.stripe.com/v1/refunds"),
		ring0.WithIdempotencyKey(ring0.IdempotencyKey(ctx, "stripe_refund")),
		url.Values{
			"charge": {plan.ChargeID},
			"amount": {strconv.FormatInt(plan.RefundCents, 10)},
			"reason": {plan.Reason},
		},
		&refund,
	)
	if err != nil {
		return Output{}, err
	}

	ring0.NotifyOutbox(ctx, "slack_refunds", map[string]any{
		"charge_id":    plan.ChargeID,
		"refund_id":    refund.ID,
		"refund_cents": plan.RefundCents,
	})

	return Output{
		Decision:      "refunded",
		RefundID:      refund.ID,
		RefundedCents: plan.RefundCents,
	}, nil
}
```

### Event-Bound Authority Go Pattern

Use `ring0.Authority(ctx)` in `Plan` (checking `grant == nil` first so offline adversarial checks handle unbound inputs cleanly) and `ring0.DispatchApproved(ctx, &out)` in `Execute`:

```go
func Plan(ctx context.Context, in Input) (ring0.PlanResult[RefundPlan, Output], error) {
	grant := ring0.Authority(ctx)
	if grant == nil {
		return ring0.Reject[RefundPlan](Output{Decision: "rejected", Reason: "missing authority grant"}), nil
	}
	chargeID, okCharge := grant.FactString("charge_id")
	maxCents, okMax := grant.FactInt64("max_amount_cents")
	currency, okCurr := grant.FactString("currency")
	if !okCharge || !okMax || !okCurr || currency != "usd" || in.ChargeID != chargeID ||
		in.Currency != currency || in.RefundCents <= 0 || in.RefundCents > maxCents {
		return ring0.Reject[RefundPlan](Output{Decision: "rejected", Reason: "input violates verified event grant"}), nil
	}
	return ring0.Propose(RefundPlan{
		ChargeID:    chargeID,
		RefundCents: in.RefundCents,
		Currency:    currency,
		Reason:      in.Reason,
	}, ring0.PlanMeta{
		PolicyFields: map[string]any{"refund_cents": in.RefundCents, "charge_id": chargeID},
		Summary:      fmt.Sprintf("Refund USD %d.%02d on %s", in.RefundCents/100, in.RefundCents%100, chargeID),
	}), nil
}

func Execute(ctx context.Context, _ Input, plan RefundPlan, _ ring0.Approval) (Output, error) {
	var refund stripeRefund
	if err := ring0.DispatchApproved(ctx, &refund); err != nil {
		return Output{}, err
	}
	return Output{
		Decision:      "refunded",
		RefundID:      refund.ID,
		RefundedCents: plan.RefundCents,
	}, nil
}
```

### Static Safety Rules Checked Before Build

- Must declare `package procedure`, `func Plan(`, and `func Execute(`.
- Only Go standard library packages and `github.com/ring0run/procedure-go/ring0` are permitted (no external third-party imports).
- Banned imports: `net/http`, `os/exec`, `unsafe`, `plugin`, `syscall`, `runtime/cgo`, `C`.
- Banned compiler directives: `//go:linkname`, `//go:embed`, `//go:build`, `// +build`, `//export`.
- No direct `http.DefaultClient` / `http.NewRequest` calls and no URL string concatenation or `fmt.Sprintf("https://...")`; always use `ring0.URL` and `ring0.Param`.
- On Event-Bound Authority Procedures (`authority.require_grant: true`): `ring0.NotifyOutbox` and `outbox` capabilities are disallowed, and exactly 1 `write` capability must be declared.

## 2. Capability and Fixture JSON Shapes

### Capabilities (`requested_capabilities`)

Use `secret:<VAULT_SECRET_NAME>` to bind a host vault secret without ever exposing plaintext credentials inside the microVM:

```json
[
  {
    "kind": "read",
    "domain": "api.stripe.com",
    "methods": ["GET"],
    "path_prefix": "/v1/charges/",
    "secret_ref": "secret:STRIPE_API_KEY",
    "header_name": "Authorization",
    "header_prefix": "Bearer ",
    "target_name": "stripe",
    "description": "Read Stripe charge status and refundable balance"
  },
  {
    "kind": "write",
    "domain": "api.stripe.com",
    "methods": ["POST"],
    "path_prefix": "/v1/refunds",
    "secret_ref": "secret:STRIPE_API_KEY",
    "header_name": "Authorization",
    "header_prefix": "Bearer ",
    "target_name": "stripe",
    "description": "Create a Stripe refund"
  },
  {
    "kind": "outbox",
    "domain": "hooks.slack.com",
    "methods": ["POST"],
    "path_prefix": "/services/",
    "secret_ref": "secret:SLACK_REFUNDS_WEBHOOK",
    "target_name": "slack_refunds",
    "description": "Notify finance channel after refund commits"
  }
]
```

### Fixtures (`fixtures`)

Each Procedure carries its own domain-specific fixtures. These fixtures power both automated simulation and the Example selector in the Console Playground:

```json
[
  {
    "name": "small_auto_refund",
    "kind": "golden",
    "input": {
      "charge_id": "ch_auto_100",
      "refund_cents": 5000,
      "currency": "usd",
      "reason": "requested_by_customer"
    },
    "http_mocks": [
      {
        "method": "GET",
        "domain": "api.stripe.com",
        "path_prefix": "/v1/charges/ch_auto_100",
        "status": 200,
        "body": { "id": "ch_auto_100", "amount": 10000, "amount_refunded": 0, "currency": "usd", "disputed": false }
      },
      {
        "method": "POST",
        "domain": "api.stripe.com",
        "path_prefix": "/v1/refunds",
        "status": 200,
        "body": { "id": "re_auto_100" }
      }
    ],
    "expected_status": "completed",
    "expected_decision": "refunded"
  },
  {
    "name": "large_refund_holds_for_approval",
    "kind": "golden",
    "input": {
      "charge_id": "ch_hold_500",
      "refund_cents": 40000,
      "currency": "usd",
      "reason": "requested_by_customer"
    },
    "http_mocks": [
      {
        "method": "GET",
        "domain": "api.stripe.com",
        "path_prefix": "/v1/charges/ch_hold_500",
        "status": 200,
        "body": { "id": "ch_hold_500", "amount": 60000, "amount_refunded": 0, "currency": "usd", "disputed": false }
      },
      {
        "method": "POST",
        "domain": "api.stripe.com",
        "path_prefix": "/v1/refunds",
        "status": 200,
        "body": { "id": "re_hold_500" }
      }
    ],
    "expected_status": "awaiting_approval"
  }
]
```

### Event-Bound Authority Config (`authority`) and Fixture Grants (`authority_grant`)

Bind a Procedure to one or more Authority Sources and declare the host-compiled downstream write operation (`encoding`: `"json"`, `"form"`, or `"empty"`; field sources: `"fact"`, `"plan"` with optional `lte_fact` / `eq_fact` / `one_of`, or `"literal"`):

```json
{
  "require_grant": true,
  "allowed_source_ids": ["asrc_01jfk8x9m2a"],
  "waive_human_approval": false,
  "operation": {
    "connection": "stripe",
    "method": "POST",
    "origin": "https://api.stripe.com",
    "path_template": "/v1/refunds",
    "encoding": "form",
    "fields": {
      "charge": { "source": "fact", "fact": "charge_id", "value_type": "string" },
      "amount": { "source": "plan", "plan_pointer": "/refund_cents", "value_type": "positive_integer", "lte_fact": "max_amount_cents" },
      "reason": { "source": "plan", "plan_pointer": "/reason", "value_type": "string", "one_of": ["duplicate", "fraudulent", "requested_by_customer"] }
    }
  }
}
```

Include an `authority_grant` object on each fixture (`{ "source_id": "asrc_01jfk8x9m2a", "event_type": "return.received", "facts": { "charge_id": "ch_123", "max_amount_cents": 10000, "currency": "usd" } }`) so offline simulation compiles and verifies the bound operation.

## 3. MCP Tools (26 Tools in `procedures` Toolset)

Available via Hosted OAuth 2.1 MCP (`https://api.ring0.run/mcp` or `https://api.ring0.run/mcp?toolsets=procedures`) and local `@ring0/mcp-server`:

- **Procedure Authoring & Verification:** `list_procedures`, `get_procedure`, `create_procedure`, `create_procedure_revision`, `simulate_procedure`, `submit_procedure_for_approval`, `test_procedure_input`
- **Procedure Governance (requires owner/approval privilege):** `save_procedure_test_case`, `approve_procedure`, `update_procedure_policy`, `decide_procedure_approval`
- **Procedure Invocation & Operations:** `invoke_procedure`, `list_procedure_invocations`, `get_procedure_invocation`, `act_on_procedure_invocation`
- **Event-Bound Authority Sources & Minting (`authority:admin` / `authority:mint`):** `list_authority_sources`, `create_authority_source`, `get_authority_source`, `update_authority_source`, `rotate_authority_source_secret`, `test_authority_source_extract`, `mint_authority_event`
- **Event-Bound Authority Grants:** `list_authority_grants`, `get_authority_grant` (`procedures:invoke` or `authority:admin`), `revoke_authority_grant`, `reconcile_authority_grant` (`authority:admin`)

## 4. CLI Commands (`ring0 procedures` and `ring0 authority`)

Treat these commands as separate examples. Run only the requested operation. Use test credentials for refund examples. Invoking a Procedure or approving a held invocation can cause a write.

### Inspect and author Procedures

- `ring0 procedures list`
- `ring0 procedures get my-proc`
- `ring0 procedures create --slug my-proc --name "My Procedure" --description "Deterministic workflow" --source ./procedure.go --input-schema ./input.json --output-schema ./output.json --capabilities ./caps.json --fixtures ./fixtures.json --authority ./authority.json`
- `ring0 procedures revise my-proc --summary "Add currency guard" --source ./procedure.go --authority ./authority.json`

### Simulate, test ad-hoc inputs, and submit for human review

- `ring0 procedures simulate my-proc --revision 1`
- `ring0 procedures test-input my-proc --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"duplicate"}' --simulate-decision approve --simulate-drift`
- `ring0 procedures test-input my-proc --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"duplicate"}' --authority-grant ./sample-grant.json`
- `ring0 procedures submit my-proc --revision 1`

### Human governance (approval, rollback, policy, kill switch)

- `ring0 procedures approve my-proc --revision 1 --note "Reviewed permissions and fixtures"`
- `ring0 procedures request-changes my-proc --revision 2 --note "Tighten charge_id pattern"`
- `ring0 procedures rollback my-proc --revision 1`
- `ring0 procedures policy my-proc --policy-field refund_cents --require-approval-always false --auto-approve-max 25000 --daily-value-cap 250000 --concurrency-key charge_id`
- `ring0 procedures policy my-proc --status disabled`

### Invoke and manage invocations

- `ring0 procedures invoke my-proc --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"duplicate"}' --idempotency-key refund-101`
- `ring0 procedures invoke my-proc --input '{"charge_id":"ch_123","refund_cents":5000,"currency":"usd","reason":"duplicate"}' --idempotency-key refund-102 --grant-id agrt_01jfk8x9m2a`
- `ring0 procedures invocations my-proc`
- `ring0 procedures invocation my-proc pinv_01jfk8x9m2a`
- `ring0 procedures decide my-proc pinv_01jfk8x9m2a --decision approve --note "Verified with finance"`
- `ring0 procedures cancel my-proc pinv_01jfk8x9m2a`
- `ring0 procedures retry-outbox my-proc pinv_01jfk8x9m2a`

### Event-Bound Authority sources and grants

- `ring0 authority sources list`
- `ring0 authority sources get asrc_01jfk8x9m2a`
- `ring0 authority sources create --config ./source.json`
- `ring0 authority sources update asrc_01jfk8x9m2a --config ./source-pinned.json`
- `ring0 authority sources update asrc_01jfk8x9m2a --status disabled`
- `ring0 authority sources rotate-secret asrc_01jfk8x9m2a --grace-period-secs 3600`
- `ring0 authority sources test-extract asrc_01jfk8x9m2a --payload ./sample-event.json`
- `ring0 authority mint asrc_01jfk8x9m2a --payload ./event.json`
- `ring0 authority grants list --source-id asrc_01jfk8x9m2a --procedure-id my-proc --status active --limit 20`
- `ring0 authority grants get agrt_01jfk8x9m2a`
- `ring0 authority grants revoke agrt_01jfk8x9m2a --reason "Return cancelled"`
- `ring0 authority grants reconcile agrt_01jfk8x9m2a --action mark_consumed --note "Verified in Stripe"`

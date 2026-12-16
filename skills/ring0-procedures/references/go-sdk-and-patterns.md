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
- `ring0.NotifyOutbox(ctx, target, payload)`: Queues a durable post-commit notification delivered by the host after `Execute` succeeds.

### Complete Two-Phase Go Pattern (with Drift Revalidation)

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
		Summary: fmt.Sprintf("Refund %d %s on charge %s", in.RefundCents, charge.Currency, charge.ID),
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

### Static Safety Rules Checked Before Build

- Must declare `package procedure`, `func Plan(`, and `func Execute(`.
- Only Go standard library packages and `github.com/ring0run/procedure-go/ring0` are permitted (no external third-party imports).
- Banned imports: `net/http`, `os/exec`, `unsafe`, `plugin`, `syscall`, `runtime/cgo`, `C`.
- Banned compiler directives: `//go:linkname`, `//go:embed`, `//go:build`, `// +build`, `//export`.
- No direct `http.DefaultClient` / `http.NewRequest` calls and no URL string concatenation or `fmt.Sprintf("https://...")`; always use `ring0.URL` and `ring0.Param`.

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

## 3. MCP Tools (15 Tools in `procedures` Toolset)

Available via Hosted OAuth 2.1 MCP (`https://api.ring0.run/mcp` or `https://api.ring0.run/mcp?toolsets=procedures`) and local `@ring0/mcp-server`:

- **Authoring & Verification:** `list_procedures`, `get_procedure`, `create_procedure`, `create_procedure_revision`, `simulate_procedure`, `submit_procedure_for_approval`, `test_procedure_input`
- **Human Governance (requires owner/approval privilege):** `save_procedure_test_case`, `approve_procedure`, `update_procedure_policy`, `decide_procedure_approval`
- **Invocation & Operations:** `invoke_procedure`, `list_procedure_invocations`, `get_procedure_invocation`, `act_on_procedure_invocation`

## 4. CLI Commands (`ring0 procedures`)

Every command below is validated against the `ring0` CLI parser:

```bash
# Inspect and author
ring0 procedures list
ring0 procedures get <procedure-id>
ring0 procedures create --slug my-proc --name "My Procedure" --description "Deterministic workflow" --source ./procedure.go --input-schema ./input.json --output-schema ./output.json --capabilities ./caps.json --fixtures ./fixtures.json
ring0 procedures revise <procedure-id> --summary "Add currency guard" --source ./procedure.go

# Simulate, test ad-hoc inputs, and submit for human review
ring0 procedures simulate <procedure-id> --revision 1
ring0 procedures test-input <procedure-id> --input '{"charge_id":"ch_123","refund_cents":5000}' --simulate-decision approve --simulate-drift
ring0 procedures submit <procedure-id> --revision 1

# Human governance (approval, rollback, policy, kill switch)
ring0 procedures approve <procedure-id> --revision 1 --note "Reviewed permissions and fixtures"
ring0 procedures request-changes <procedure-id> --revision 2 --note "Tighten charge_id pattern"
ring0 procedures rollback <procedure-id> --revision 1 --note "Revert to rev 1"
ring0 procedures policy <procedure-id> --policy-field refund_cents --auto-approve-max 25000 --daily-value-cap 250000 --concurrency-key charge_id
ring0 procedures policy <procedure-id> --status disabled

# Invoke and manage invocations
ring0 procedures invoke <procedure-id> --input '{"charge_id":"ch_123","refund_cents":5000}' --idempotency-key refund-101
ring0 procedures invocations <procedure-id>
ring0 procedures invocation <procedure-id> <invocation-id>
ring0 procedures decide <procedure-id> <invocation-id> --decision approve --note "Verified with finance"
ring0 procedures cancel <procedure-id> <invocation-id>
ring0 procedures retry-outbox <procedure-id> <invocation-id>
```

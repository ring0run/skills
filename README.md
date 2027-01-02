# ring0.run Agent Skills (`ring0run/skills`)

Official [Agent Skills](https://agentskills.io) package for [ring0.run](https://ring0.run) isolated KVM microVMs, compatible with [skills.sh](https://skills.sh), Claude Code, OpenAI Codex, Cursor, OpenCode, and other Agent Skills clients.

## Install

Install all ring0 skills at once via `skills.sh`:

```bash
npx skills add ring0run/skills
```

Or install a single skill:

```bash
npx skills add ring0run/skills --skill ring0
npx skills add ring0run/skills --skill ring0-procedures
npx skills add ring0run/skills --skill ring0-deploy-agents
npx skills add ring0run/skills --skill ring0-github-runners
```

List available skills before installing:

```bash
npx skills add ring0run/skills --list
```

## Included Skills

| Skill | Purpose |
| :--- | :--- |
| [`ring0`](./skills/ring0/SKILL.md) | Operate ring0 microVMs via the `ring0` CLI (`v0.4.0`), Zero-Auth Public Docs MCP (`https://ring0.run/docs/mcp`), Hosted OAuth 2.1 MCP (`https://api.ring0.run/mcp`) & `@ring0/mcp-server` (231 tools), `@ring0/sdk`, `ring0-sdk`, observability alarms (`ring0 alarms`), one-flag managed credential packs (`--credentials`), native SSH gateway (`ssh <id>@ssh.ring0.run`), per-port Wake-on-TCP VLAN service grants (`ring0 vlans grants`), WebAuthn passkey step-up & bounded temporary approval leases (`ring0 approvals leases`, `ring0 auth passkeys`), opt-in hibernated auto-delete TTL (`--sleep-ttl-secs`), zero-downtime API key grace rotation and reversible disable, atomic named sandboxes (`ring0 named`), OpenTelemetry OTLP/HTTP export (`ring0 otel`), governed Go Procedures, live resizing, right-sizing advice, Safe YOLO egress, BYO upstream egress proxies, asymmetric ES256 OIDC workload identity & Cloud WIF, Slack interactive approvals, tainted-volume DLP, Tailscale VLAN peering, custom templates, batch evals, RL post-training cookbooks, doom-loop guardrails, semantic rewind, Host-Gateway VCR, crash artifacts, durable runs, live forks, hibernation, and PR preview cards (`ring0 review`). |
| [`ring0-procedures`](./skills/ring0-procedures/SKILL.md) | Author, simulate, submit for human review, and invoke deterministic two-phase Go Procedures (`github.com/ring0run/procedure-go/ring0`) with strict JSON Schemas, vault-bound capabilities, host-enforced approval thresholds, adversarial fuzzing, and durable outbox notifications. |
| [`ring0-deploy-agents`](./skills/ring0-deploy-agents/SKILL.md) | Deploy Claude Code, Codex CLI, Gas City, Hermes Agent, OpenClaw, OpenCode, Rakazo, and OpenBot inside isolated KVM microVMs using the Two-Phase Safe YOLO install-then-lockdown workflow and live-verified Markdown guides. |
| [`ring0-github-runners`](./skills/ring0-github-runners/SKILL.md) | Configure drop-in ephemeral bare-metal GitHub Actions runners (`ring0 gha`), warm-cache snapshots, and the `ring0run/setup-ring0@v1` action. |

## Links

- Documentation: [https://ring0.run/docs](https://ring0.run/docs)
- Agent Deployment Guides: [https://ring0.run/docs/deploy](https://ring0.run/docs/deploy) ([Markdown index](https://ring0.run/deploy.md))
- OpenAPI 3.1 Specification: [https://ring0.run/openapi/v1.yaml](https://ring0.run/openapi/v1.yaml)
- LLM Reference: [https://ring0.run/llms.txt](https://ring0.run/llms.txt) and [https://ring0.run/llms-full.txt](https://ring0.run/llms-full.txt)

## Validation

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](./LICENSE).

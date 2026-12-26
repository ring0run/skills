# Live-Verified Agent Deployment Guides

The deployment guides on `ring0.run` are maintained in sync with `ring0` CLI `v0.3.0+` and ship token-efficient raw Markdown twins (`.md`) designed for direct agent ingestion.

- **Guide Hub:** `https://ring0.run/docs/deploy` (Markdown: `https://ring0.run/deploy.md`)

| Agent / Stack | Category | Tier | Raw Markdown Twin (Fetch This) | Interactive Guide |
| :--- | :--- | :--- | :--- | :--- |
| **Capy Org Docks** (`@ring0/capy-dock` + `dispatch.sh`) | Org dock KVM backend | `small` to `xlarge` (`default` warmup) | `https://ring0.run/deploy/capy-docks.md` | `https://ring0.run/docs/deploy/capy-docks` |
| **Claude Code** (Anthropic) | Coding agent | `small` / `default` | `https://ring0.run/deploy/claude-code.md` | `https://ring0.run/deploy/claude-code` |
| **Codex CLI** (OpenAI) | Coding agent | `small` / `default` | `https://ring0.run/deploy/codex.md` | `https://ring0.run/deploy/codex` |
| **DeerFlow** | Private file analysis with Ollama and Qwen | `large` | `https://ring0.run/deploy/deerflow.md` | `https://ring0.run/docs/deploy/deerflow` |
| **Gas City** (`gastownhall/gascity` + `ring0-gascity-pack`) | Multi-agent factory | `default` city / `small` session | `https://ring0.run/deploy/gascity.md` | `https://ring0.run/deploy/gascity` |
| **Hermes Agent** (Nous Research) | Persistent agent | `small` (`default` w/ browser) | `https://ring0.run/deploy/hermes.md` | `https://ring0.run/deploy/hermes` |
| **OpenClaw** | Personal assistant | `small` (`default` w/ browser) | `https://ring0.run/deploy/openclaw.md` | `https://ring0.run/deploy/openclaw` |
| **OpenCode** | Multi-provider coding agent | `small` / `default` | `https://ring0.run/deploy/opencode.md` | `https://ring0.run/deploy/opencode` |
| **Personal Agents** (Hermes, OpenClaw, Rakazo, OpenBot) | Self-hosted persistent stacks | `small` to `large` | `https://ring0.run/deploy/personal-agents.md` | `https://ring0.run/deploy/personal-agents` |

## Base Image Preinstalled in Every MicroVM

- Ubuntu 24.04 LTS (`HOME=/root`, `USER=root`)
- Node.js v22, Python 3.12
- Native Docker Engine 29 + Docker Compose v5.8.1
- `git`, `jq`, `curl`, `tmux`, `cron`

When a user asks to deploy one of these agents on ring0, fetch the corresponding `.md` twin above (or follow `ring0-deploy-agents`) for the exact verified install commands, allowlist domains, and day-2 lifecycle commands.

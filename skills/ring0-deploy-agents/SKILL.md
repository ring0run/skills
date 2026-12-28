---
name: ring0-deploy-agents
description: Deploy autonomous coding and personal AI agents (Claude Code, OpenAI Codex CLI, Gas City, Hermes Agent, OpenClaw, OpenCode, Rakazo, OpenBot) safely inside ring0.run isolated KVM microVMs with host-enforced Safe YOLO egress, vault secret injection, live forks, Wake-on-Cron patrols, and hibernation. Use when a user asks to host, isolate, or deploy any AI agent on ring0.run.
license: MIT
metadata:
  author: ring0.run
  version: "0.4.0"
  homepage: https://ring0.run/docs/deploy
---

# Deploy Autonomous Agents on ring0.run

Follow the **Two-Phase Safe YOLO** pattern for every agent deployment so untrusted install scripts run with zero secrets and unattended agents run behind host-enforced egress allowlists.

## Step 1: Authenticate and Store Provider Keys in Vault

```bash
ring0 --version || curl -fsSL https://ring0.run/install.sh | sh
ring0 auth status || ring0 auth login
ring0 secrets set ANTHROPIC_API_KEY --value-env ANTHROPIC_API_KEY
```

Store whichever provider keys the agent needs (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`). Real secrets stay outside KVM and are injected by the host via `secret:<NAME>`.

## Step 2: Fetch the Exact Live-Verified Guide (Markdown Twin)

Each supported agent has a token-efficient raw Markdown guide synchronized with `ring0` CLI `v0.4.0+`:

- **Claude Code:** `https://ring0.run/deploy/claude-code.md`
- **Codex CLI:** `https://ring0.run/deploy/codex.md`
- **Gas City (`ring0-gascity-pack`):** `https://ring0.run/deploy/gascity.md`
- **Hermes Agent:** `https://ring0.run/deploy/hermes.md`
- **OpenClaw:** `https://ring0.run/deploy/openclaw.md`
- **OpenCode:** `https://ring0.run/deploy/opencode.md`
- **Personal Agents (Hermes, OpenClaw, Rakazo, OpenBot):** `https://ring0.run/deploy/personal-agents.md`
- **Full guide index:** `https://ring0.run/deploy.md`

## Step 3: Phase 1 (Secret-Free Install) -> Snapshot -> Phase 2 (Locked Egress)

```bash
# Phase 1: boot clean microVM (use --size default for Gas City or Docker Compose stacks like Rakazo)
SBX_ID=$(ring0 --json new --name agent-build --size small --outbound open --idle-hibernate-secs 600 | jq -r .id)

# Install the chosen agent inside the microVM (example: Claude Code)
ring0 exec "$SBX_ID" -- bash -lc "curl -fsSL https://claude.ai/install.sh | bash && ln -sf /root/.local/bin/claude /usr/local/bin/claude"

# Snapshot the installed image
SNAP_ID=$(ring0 --json stop "$SBX_ID" --snapshot | jq -r .snapshot_id)

# Phase 2: boot locked down with allowlisted domains and host-side key injection
SAFE_ID=$(ring0 --json new \
  --name agent-safe \
  --size small \
  --from-snapshot "$SNAP_ID" \
  --outbound allow \
  --allow-domain api.anthropic.com \
  --allow-domain github.com \
  --allow-domain api.github.com \
  --inject "api.anthropic.com:x-api-key:ring0_ph_ant=secret:ANTHROPIC_API_KEY" \
  --env ANTHROPIC_API_KEY=ring0_ph_ant \
  --budget "api.anthropic.com:/v1/messages:600:3600" \
  --approve "api.github.com:POST:/repos" \
  --idle-hibernate-secs 600 \
  | jq -r .id)
```

## Step 4: Day-2 Operations

- **Disconnect-safe agent tasks:** `RUN_ID=$(ring0 --json exec --detach "$SAFE_ID" --cwd /root/app -- <cmd> | jq -er .run_id)` and follow via `ring0 logs "$SAFE_ID" "$RUN_ID" --offset 0 --follow`.
- **Parallel experiments:** `FORK_ID=$(ring0 --json fork "$SAFE_ID" --mode live --name alt | jq -r .id)` (1.59 s live RAM+disk fork inheriting egress policy).
- **Interactive TUI / onboarding:** `ring0 ssh "$SAFE_ID"`.
- **Web UI / PR preview link:** `ring0 review "$SAFE_ID" --port 3000 --ttl 3600`.
- **Scheduled patrols (Hermes / personal agents):** `ring0 schedule "$SAFE_ID" --every-secs 1800 --rehibernate --cmd "sleep 45"`.
- **Sleep / wake:** `ring0 hibernate "$SAFE_ID"` and `ring0 wake "$SAFE_ID"`.

## Critical Tips

- Non-interactive `ring0 exec` does not source login shell profiles. Symlink binaries installed under `/root/.local/bin/` or `/root/.opencode/bin/` into `/usr/local/bin/`.
- For **Gas City**, use `ring0-gascity-pack` (`npm install ring0-gascity-pack`) either via `bootCity()` for a whole-city persistent microVM or `pack.toml` (`provider = "ring0"`) for per-session microVMs.
- Every ring0 microVM ships Ubuntu 24.04, Node.js 22, Python 3.12, Docker Engine 29 + Compose v5.8.1, `git`, `jq`, `curl`, `tmux`, and `cron`.

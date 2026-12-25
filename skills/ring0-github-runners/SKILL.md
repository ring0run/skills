---
name: ring0-github-runners
description: Configure ephemeral bare-metal GitHub Actions microVM runners on ring0.run using ring0 gha, warm-cache snapshots, nested /dev/kvm labels, and the ring0run/setup-ring0@v1 action. Use when setting up CI runners, faster Docker/Rust/Node builds, PR Fork and Review previews, or GitHub Actions workflows on ring0.run.
license: MIT
metadata:
  author: ring0.run
  version: "0.3.0"
  homepage: https://ring0.run/docs
---

# GitHub Actions Runners and Workflows on ring0.run

ring0.run supports two complementary GitHub Actions modes:
1. **Drop-in ephemeral bare-metal microVM runners** (`runs-on: [self-hosted, ring0, default]`) triggered by signed `workflow_job` webhooks.
2. **CLI Setup Action (`ring0run/setup-ring0@v1`)** to run `ring0` CLI commands (such as `ring0 run`, `ring0 fork`, and `ring0 review`) inside any GitHub Actions job.

## Mode 1: Drop-In Ephemeral Runners

Connect your repository or org via the ring0 GitHub App in `https://ring0.run/console/ci-runners`, or register via CLI with a vault-stored PAT:

```bash
# 1. Store GitHub PAT in encrypted org vault (restricted to api.github.com)
ring0 secrets set GITHUB_RUNNER_PAT --value-env GITHUB_RUNNER_PAT --allow-domain api.github.com

# 2. Register runner integration (omit --repo for org-scoped runners)
ring0 gha create \
  --name acme-ci \
  --owner acme-corp \
  --repo monorepo \
  --token-secret GITHUB_RUNNER_PAT \
  --size default \
  --labels self-hosted,ring0

# 3. Inspect integrations and dispatched jobs
ring0 gha list
```

Target ring0 in `.github/workflows/ci.yml`:

```yaml
jobs:
  test:
    runs-on: [self-hosted, ring0, ring0-large]
    steps:
      - uses: actions/checkout@v4
      - run: docker compose version && npm ci && npm test
```

### Default Security Guardrails

- Integrations default to **private repositories only** (`allow_public_repos: false`) and **block external fork pull requests and public-repo `pull_request_target` workflows** (`allow_fork_prs: false`). Same-repo PRs on private repositories (including internal `pull_request_target` runs) work by default.
- Fine-grained PATs need `Actions: Read` in addition to runner registration permissions so Ring0 can verify workflow-run origin before booting a microVM.
- Explicitly opt in via `--allow-public-repos` / `--allow-fork-prs` on `ring0 gha create` or in the Console (requires a browser session or admin privileges).

### Per-Job Label Overrides

- Size tiers: `ring0-micro`, `ring0-small`, `ring0-default`, `ring0-large`, `ring0-xlarge`
- Opt-in hardware nested virtualization: `ring0-kvm` (exposes `/dev/kvm`)
- Persistent warm-cache snapshot: `ring0-snapshot:<snapshot-id>`

### Creating a Warm-Cache Snapshot

```bash
SBX_ID=$(ring0 --json new --name ci-template --size large --outbound open | jq -r .id)
ring0 exec "$SBX_ID" -- bash -lc "npm ci && cargo fetch"
SNAP_ID=$(ring0 --json stop "$SBX_ID" --snapshot | jq -r .snapshot_id)
```

Pass `--cache-snapshot "$SNAP_ID"` to `ring0 gha create` or target `ring0-snapshot:<snap-id>` in `runs-on`.

### Debugging Failed Jobs and Right-Sizing Runners

Launch a clean, secret-free Safe YOLO debug sandbox for any non-blocked CI job, or inspect CPU and RAM right-sizing telemetry advice:

```bash
ring0 gha jobs
ring0 gha debug <job-id> --size default --ttl 7200 --ssh
ring0 gha right-sizing <job-id>
ring0 right-sizing <sandbox-id> --range 24h
```

Debug sandboxes enforce default-deny outbound networking, never copy CI workflow secrets or runner tokens, and seed `/root/.ring0-ci-debug.json` and `/root/ring0-ci-repro.sh`.

## Mode 2: CLI Setup Action (`ring0run/setup-ring0@v1`)

Install the SHA-256 verified `ring0` CLI on any GitHub-hosted runner:

```yaml
jobs:
  ephemeral-run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ring0run/setup-ring0@v1
        with:
          version: latest
          api-key: ${{ secrets.RING0_API_KEY }}
      - run: ring0 run --size small --ttl 1800 --keep-on-failure --preview-port 3000 -- npm test
```

Or provision, execute, review, and destroy explicitly:

```yaml
      - run: |
          SBX_ID="$(ring0 new --name ci-${GITHUB_RUN_ID} --size default --json | jq -r '.id')"
          ring0 exec "${SBX_ID}" -- npm test
          ring0 rm "${SBX_ID}"
```

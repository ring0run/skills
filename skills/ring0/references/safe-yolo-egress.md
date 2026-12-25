# Safe YOLO Egress and Encrypted Org Vault

Every ring0 microVM supports host-enforced Safe YOLO egress at zero add-on fee. Rules execute strictly outside KVM so compromised guest `root` cannot bypass them or read real secrets.

## Two-Phase Pattern (Install, Then Lock Down)

1. **Phase 1 (Build Image, zero secrets in guest):** Boot with `--outbound open`, install packages/agents, and take a snapshot.
2. **Phase 2 (Locked Working MicroVM):** Boot from `--from-snapshot` with `--outbound allow`, explicit `--allow-domain` entries, host-side `--inject` secret rules, `--budget` 429 spend caps, and `--approve` human holds.

```bash
# Store real keys in the encrypted org vault
ring0 secrets set ANTHROPIC_API_KEY --value-env ANTHROPIC_API_KEY --allow-domain api.anthropic.com

# Phase 1: build clean image without secrets
SBX_ID=$(ring0 --json new --name agent-build --size small --outbound open --idle-hibernate-secs 600 | jq -r .id)
ring0 exec "$SBX_ID" -- bash -lc "curl -fsSL https://claude.ai/install.sh | bash && ln -sf /root/.local/bin/claude /usr/local/bin/claude"
SNAP_ID=$(ring0 --json stop "$SBX_ID" --snapshot | jq -r .snapshot_id)

# Phase 2: boot locked down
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

## Rule Syntax

- `--secret <NAME>` or `--secret <ENV_VAR=NAME>`: Server-side org vault attach on `ring0 new` / `ring0 run` (and `secrets` array on `POST /api/v1/sandboxes`, SDKs, MCP, and Console). Mints a unique random opaque guest placeholder, injects the guest environment variable, binds host-side credential injection strictly to the secret's allowed domains (or a narrower subset), and enables automatic response scrubbing. Fails closed if the secret does not exist or has empty allowed domains.
- `--allow-domain <DOMAIN>`: Repeatable domain allowlist (implies `--outbound allow`). Unlisted domains get DNS `REFUSED`; raw IP connections drop before TCP handshake.
- `--inject "<domain>:<header>:<placeholder>=secret:<VAULT_NAME>"`: Swaps `<placeholder>` for the encrypted vault secret strictly on TLS-verified requests to `<domain>`.
  - Anthropic: `api.anthropic.com:x-api-key:ring0_ph_ant=secret:ANTHROPIC_API_KEY`
  - OpenAI: `api.openai.com:Authorization:ring0_ph_oai=secret:OPENAI_API_KEY`
  - OpenRouter: `openrouter.ai:Authorization:ring0_ph_or=secret:OPENROUTER_API_KEY`
  - Gemini: `generativelanguage.googleapis.com:x-goog-api-key:ring0_ph_gem=secret:GEMINI_API_KEY`
- `--budget "<domain>:<path_prefix>:<max_requests>:<window_secs>"`: Sliding-window counter that returns `HTTP 429` from the host before hitting upstream.
- `--approve "<domain>:<METHOD>:<path_prefix>"`: Holds matching outbound requests open outside KVM until resolved via `ring0 approvals`, `ring0 approve`, `ring0 deny`, webhook, or Web Console.
- `--approve-hibernate-after <secs>` and `--approve-timeout <secs>`: Automatically hibernate a microVM to zero compute cost while waiting on a held approval (up to `86400`s) and wake it transparently when resolved.
- `--git-push "<domain>:<repo_prefix>:<allow_ref_prefix>"`: Auto-allows Git HTTPS pushes to matching feature branches while holding or blocking pushes to protected branches and ref deletions.
- **Ordered L7 allow/deny matchers (`l7_rules`) & JSON-body secret substitution (`inject_in_json_body`):** Configure ordered `l7_rules` on `network_policy` (first match wins) to allow or directly deny (`403 Forbidden` with `X-Ring0-Policy-Denied` header, never contacting upstream) HTTP/1.1, HTTP/2, and gRPC requests by domain, method (including `negate_methods`), canonicalized `path_prefix` or bounded `path_regex`, `query_match`, and `header_match`. Set `inject_in_json_body: true` on `credentials` rules to substitute secret placeholders inside JSON request bodies up to 1 MiB.
- **HTTP/2 & gRPC (`credentials`, `budgets`, `approvals`):** Reuse existing HTTP rules on `network_policy` for HTTP/2 and gRPC endpoints by matching `domain`, `methods: ["POST"]`, and a service or RPC `path_prefix` (for example `"/acme.billing.v1.BillingService/"` or `"/acme.billing.v1.BillingService/CreateCharge"`). Metadata headers (`authorization`, `x-api-key`, etc.) are injected from host RAM and `grpc-status` trailers are preserved.
- **Postgres, SSH / Git-over-SSH, Redis, MySQL, MongoDB, & Kafka wire proxies (`postgres_rules`, `ssh_rules`, `redis_rules`, `mysql_rules`, `mongo_rules`, `kafka_rules`):** Configure `postgres_rules` (`postgres.internal:5432`), `ssh_rules` (`ssh.internal:22`), `redis_rules` (`redis.internal:6379`), `mysql_rules` (`mysql.internal:3306`), `mongo_rules` (`mongo.internal:27017`), and `kafka_rules` (`kafka.internal:9092`) on `network_policy` via REST API, SDKs, MCP (`ring0_update_network_policy`), or Console so private keys and database/cache/broker passwords stay strictly in the encrypted org vault. `ssh_rules` pin upstream SSH host keys automatically for `github.com`, `ssh.github.com`, `gitlab.com`, `altssh.gitlab.com`, and `bitbucket.org` (and require explicit `upstream_host_key_sha256` in `SHA256:<base64>` format for custom SSH hosts), gating Git ref pushes (`allow_ref_prefixes`, `protected_refs`, `require_approval_on_protected`, `require_approval_on_delete`) and SSH exec commands (`allow_commands`, `require_approval_on_unknown_cmd`).

### Redis wire proxy (`redis_rules`)

Store your Redis password in the encrypted org vault (`ring0 secrets set STAGING_REDIS_PASS --allow-domain redis.staging.example.com`) and configure `redis_rules` on `network_policy` via REST API, SDKs, MCP (`ring0_update_network_policy`), or Console. Agents connect to `redis.internal:6379` while the host injects real credentials over TLS (`upstream_tls: true`), pins logical DB `upstream_db` (`0` to `15`), restricts keys to `allow_key_prefixes`, and enforces `read_only`, `approve_writes`, or `approve_destructive` modes:

```json
{
  "outbound": "allow",
  "redis_rules": [
    {
      "id": "redis-staging",
      "host_alias": "redis.internal",
      "listen_port": 6379,
      "upstream_host": "redis.staging.example.com",
      "upstream_port": 6379,
      "upstream_username": "agent_ro",
      "upstream_password": "secret:STAGING_REDIS_PASS",
      "upstream_tls": true,
      "upstream_db": 0,
      "dummy_password": "dummy_redis_password",
      "mode": "approve_writes",
      "allow_key_prefixes": ["agent:", "cache:"],
      "approval_timeout_secs": 300,
      "approval_hibernate_after_secs": 60
    }
  ]
}
```

### MySQL wire proxy (`mysql_rules`)

Store your MySQL password in the encrypted org vault (`ring0 secrets set STAGING_MYSQL_PASS --allow-domain mysql.staging.example.com`) and configure `mysql_rules` on `network_policy` via REST API, SDKs, MCP (`ring0_update_network_policy`), or Console. Agents connect to `mysql.internal:3306` with dummy guest credentials while the host injects real vault passwords over TLS (`upstream_tls: true`) and enforces `read_only`, `approve_writes`, or `approve_destructive` modes:

```json
{
  "outbound": "allow",
  "mysql_rules": [
    {
      "id": "mysql-staging",
      "host_alias": "mysql.internal",
      "listen_port": 3306,
      "upstream_host": "mysql.staging.example.com",
      "upstream_port": 3306,
      "upstream_database": "staging_app",
      "upstream_user": "app_svc",
      "upstream_password": "secret:STAGING_MYSQL_PASS",
      "upstream_tls": true,
      "dummy_user": "agent",
      "dummy_password": "dummy_mysql_password",
      "mode": "approve_writes",
      "approval_timeout_secs": 300,
      "approval_hibernate_after_secs": 60
    }
  ]
}
```

### MongoDB wire proxy (`mongo_rules`)

Store your MongoDB password in the encrypted org vault (`ring0 secrets set STAGING_MONGO_PASS --allow-domain mongo.staging.example.com`) and configure `mongo_rules` on `network_policy` via REST API, SDKs, MCP (`ring0_update_network_policy`), or Console. Agents connect to `mongo.internal:27017` with dummy guest credentials while the host injects real vault passwords over TLS (`upstream_tls: true`, authentication database `auth_source`, default `admin`) and enforces `read_only`, `approve_writes`, or `approve_destructive` modes:

```json
{
  "outbound": "allow",
  "mongo_rules": [
    {
      "id": "mongo-staging",
      "host_alias": "mongo.internal",
      "listen_port": 27017,
      "upstream_host": "mongo.staging.example.com",
      "upstream_port": 27017,
      "upstream_database": "staging_app",
      "auth_source": "admin",
      "upstream_user": "app_svc",
      "upstream_password": "secret:STAGING_MONGO_PASS",
      "upstream_tls": true,
      "dummy_user": "agent",
      "dummy_password": "dummy_mongo_password",
      "mode": "approve_writes",
      "approval_timeout_secs": 300,
      "approval_hibernate_after_secs": 60
    }
  ]
}
```

### Kafka wire proxy (`kafka_rules`)

Store your Kafka SASL password in the encrypted org vault (`ring0 secrets set STAGING_KAFKA_PASS --allow-domain kafka.staging.example.com`) and configure `kafka_rules` on `network_policy` via REST API, SDKs, MCP (`ring0_update_network_policy`), or Console. Agents connect to `kafka.internal:9092` with dummy guest SASL credentials while the host authenticates upstream over TLS (`upstream_tls: true`) using `sasl_mechanism` (`SCRAM-SHA-256`, `SCRAM-SHA-512`, `PLAIN`, or `NONE`), scopes topics with `allow_topics`, and enforces `read_only`, `approve_writes`, or `approve_destructive` modes:

```json
{
  "outbound": "allow",
  "kafka_rules": [
    {
      "id": "kafka-staging",
      "host_alias": "kafka.internal",
      "listen_port": 9092,
      "upstream_host": "kafka.staging.example.com",
      "upstream_port": 9092,
      "sasl_mechanism": "SCRAM-SHA-256",
      "sasl_username": "kafka_svc",
      "sasl_password": "secret:STAGING_KAFKA_PASS",
      "upstream_tls": true,
      "dummy_username": "agent",
      "dummy_password": "dummy_kafka_password",
      "mode": "approve_writes",
      "allow_topics": ["events.staging", "agent-tasks"],
      "approval_timeout_secs": 300,
      "approval_hibernate_after_secs": 60
    }
  ]
}
```
- `--doom-loop-max-spend <USD>`, `--doom-loop-max-errors <N>`, `--doom-loop-max-stalled <N>`, `--doom-loop-action <hibernate|approval_hold|block>`, `--doom-loop-webhook <URL>`, `--doom-loop-freeze-debug`: Host-enforced doom-loop guardrail that halts runaway agents and hibernates them to zero compute cost. Reset via `ring0 doom-loop-reset <sandbox-id>`.
- `--record-egress <DOMAINS>`, `--replay-egress <CASSETTE_ID>`, `--cassette <CASSETTE_ID>`, `--vcr-on-miss <fail|passthrough|record>`: Host-Gateway VCR recording (with secrets/auth headers scrubbed) and deterministic offline replay under `--outbound deny`.

## Signed Execution Receipts

Verify host-signed out-of-band execution receipts offline against the public Ed25519 JWKS:

```bash
ring0 receipt issue <sandbox-id>
ring0 --json receipt show <receipt-id> | ring0 receipt verify - --offline
```

## BYO Host-Enforced Upstream Egress Proxy

Route allowed outbound sandbox traffic through a corporate `http://`, `https://`, `socks5://`, or `socks5s://` gateway after Safe YOLO allowlists, DLP, spend caps, approvals, and Vault secret injection execute:

```bash
ring0 new --name corp-agent --size small \
  --outbound allow \
  --allow-domain api.openai.com \
  --upstream-proxy socks5s://egress.corp.example:1080 \
  --upstream-proxy-user corp-agent \
  --upstream-proxy-secret-ref secret:CORP_PROXY_PASS \
  --upstream-proxy-bypass internal.corp \
  --upstream-proxy-sandbox-id-header

ring0 policy test-upstream <sandbox-id> \
  --url socks5s://egress.corp.example:1080 \
  --username corp-agent \
  --secret-ref secret:CORP_PROXY_PASS \
  --timeout-secs 5
```

## OIDC Workload Identity & Inbound Cloud WIF

Verify sandbox ES256 workload JWTs via `GET /.well-known/openid-configuration` and `GET /.well-known/jwks.json`, mint audience-scoped sandbox JWTs for AWS STS or GCP WIF, or create inbound OIDC trust bindings for keyless CI/cloud access:

```bash
ring0 auth oidc-jwks
ring0 auth oidc-token <sandbox-id> --audience sts.amazonaws.com --ttl-secs 300
ring0 auth oidc-bindings create --name gha-deploy --issuer https://token.actions.githubusercontent.com --audience https://api.ring0.run --subject-pattern "repo:acme/*:ref:refs/heads/main" --claim repository_owner=acme --scopes sandboxes:read,sandboxes:operate --max-ttl-secs 900
ring0 auth oidc-bindings list
ring0 auth oidc-exchange --binding-id <binding-id> --token-env ACTIONS_ID_TOKEN --ttl-secs 600
ring0 auth oidc-bindings delete <binding-id>
```

## Hot-Updating Policy Live

Apply or tighten a network policy on a running microVM without restarting it via `PUT /api/v1/sandboxes/{id}/network-policy` (or `client.updateNetworkPolicy(id, policy)` in `@ring0/sdk`).

## Guest Self-Discovery (`ring0-env` and `http://ring0.internal/v1/capabilities`)

Autonomous agents running inside a microVM can inspect their active egress policy, placeholder credential bindings, wire proxy aliases, LLM budget status, and deep links to the Console without asking users for raw API keys:

```bash
# Run inside the guest microVM
ring0-env capabilities
ring0-env capabilities --json
ring0-env check api.anthropic.com
```

The endpoint (`http://ring0.internal/v1/capabilities`) is strictly read-only, scoped to the calling microVM, works across all egress modes (including `deny`), and never exposes plaintext secret values. Default guidance is also installed at `/etc/ring0/AGENTS.md`.

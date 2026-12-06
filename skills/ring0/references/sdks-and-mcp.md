# SDKs, MCP Server, Adapters, and OpenAPI 3.1

All official client packages are open source under `github.com/ring0run`.

## 1. MCP Server (`@ring0/mcp-server` v0.3.0, 17 Tools)

Add to Claude Code, Cursor, or Windsurf (`RING0_API_KEY` env required):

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

Exported tools (17):
- Lifecycle: `ring0_create_sandbox` (supports `ttl_action`, `idempotency_key`, Safe YOLO `network_policy`), `ring0_list_sandboxes`, `ring0_hibernate`, `ring0_wake`, `ring0_fork` (`idempotency_key`), `ring0_destroy_sandbox`
- Execution and Durable Runs: `ring0_exec` (`idempotency_key`), `ring0_start_run` (`idempotency_key`), `ring0_get_run`, `ring0_read_run_output` (cursor `offset` + retention gap reporting), `ring0_cancel_run`
- Files: `ring0_read_file`, `ring0_write_file`
- Safe YOLO Approvals: `ring0_list_approvals`, `ring0_resolve_approval`
- Virtual Desktop: `ring0_desktop_screenshot`, `ring0_desktop_input`

## 2. TypeScript SDK (`@ring0/sdk` v0.4.0, Node 20+, zero runtime deps)

```bash
npm install @ring0/sdk
```

```ts
import { Ring0Client } from "@ring0/sdk";

const client = new Ring0Client({ apiKey: process.env.RING0_API_KEY });
const sbx = await client.createSandbox({
  name: "worker-1",
  size: "small",
  hard_ttl_secs: 3600,
  ttl_action: "destroy",
  idempotency_key: "worker-1-init",
});
const run = await client.startRun(sbx.id, { cmd: "npm test", idempotency_key: "test-1" });
const chunk = await client.readRunOutput(sbx.id, run.id, { offset: 0 });
```

## 3. Python SDK (`ring0-sdk` v0.4.0, Python 3.10+, zero runtime deps)

```bash
pip install ring0-sdk
```

```python
import os
from ring0_sdk import Ring0Client

client = Ring0Client(api_key=os.environ["RING0_API_KEY"])
sbx = client.create_sandbox(name="py-worker", size="small", ttl_action="destroy", idempotency_key="py-1")
run = client.start_run(sbx.id, cmd="pytest -q", idempotency_key="pytest-1")
out = client.read_run_output(sbx.id, run.id, offset=0)
```

## 4. Ecosystem Adapters

- **Gas City (`ring0-gascity-pack` v0.3.0):** `npm install ring0-gascity-pack` for `bootCity()` whole-city persistent microVMs and `pack.toml` Exec Session Provider (`protocol = 0`).
- **Vercel Eve (`@ring0/eve-adapter` v0.3.0):** `npm install @ring0/eve-adapter` drop-in sandbox provider (`transformHeaders`, `forwardURL`, OIDC JWT).
- **GitHub Actions (`ring0run/setup-ring0@v1`):** SHA-256 verified CLI installer action plus ephemeral bare-metal runners.

## 5. OpenAPI 3.1 Schema

Fetch the live OpenAPI 3.1 YAML schema directly:
- `https://ring0.run/openapi/v1.yaml` (alias: `https://ring0.run/openapi.yaml`)
- `https://api.ring0.run/api/v1/openapi.yaml`

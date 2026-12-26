# Verified Migration Guides

Use these copy-paste migration guides when a user wants to move an existing coding-agent, devbox, or evaluation codebase onto `ring0.run` KVM microVMs. Each guide ships a token-efficient raw Markdown twin (`.md`) with a coding-agent migration prompt, Before -> After SDK and CLI mapping tables, and verified cleanup steps. See [Sizing, Billing & Limits](https://ring0.run/docs/guides/sizing-billing) for current plans and compute rates.

| Source Platform | Key Migration Drivers | Raw Markdown Twin (Fetch This) | Interactive Guide |
| :--- | :--- | :--- | :--- |
| **Runloop & Ona (Gitpod)** | Displaced Runloop Devboxes/Benchmarks and Ona workspaces -> `ring0 eval`, custom warm-pool templates, live RAM sleep/fork, named workspaces, Safe YOLO egress | `https://ring0.run/docs/migrate/from-runloop.md` | `https://ring0.run/docs/migrate/from-runloop` |
| **E2B** | Lower dedicated bare-metal compute, compute-backed plans without split platform fees, single-VM Safe YOLO L7 method/path + 7-protocol wire guardrails vs 2-VM OpenShell | `https://ring0.run/docs/migrate/from-e2b.md` | `https://ring0.run/docs/migrate/from-e2b` |
| **Daytona** | Lower US Linux compute, live hibernation without paused RAM storage rent, hibernate with attached CoW volumes, self-serve `/dev/kvm` with secrets/volumes intact, Safe YOLO vs hostname-only rules | `https://ring0.run/docs/migrate/from-daytona.md` | `https://ring0.run/docs/migrate/from-daytona` |
| **Boat.dev** | Safe YOLO egress included on every plan without enterprise security paywalls, US bare-metal KVM, durable live RAM hibernation, live RAM fork, stable `ring0 ssh` identities | `https://ring0.run/docs/migrate/from-boat.md` | `https://ring0.run/docs/migrate/from-boat` |

## Safe Post-Migration Smoke Check

After updating imports and vault secret bindings, run a single self-cleaning microVM check before tearing down old provider credentials:

```bash
ring0 --json run --no-upload --cwd / --size small --timeout 30 -- uname -s
```

Verify `exit_code == 0`, `destroyed == true`, and `cleanup_error == null` in the JSON output.

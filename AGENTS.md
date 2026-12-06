# Agent Instructions (`ring0run/skills`)

- Every skill lives under `skills/<skill-name>/SKILL.md` where `<skill-name>` exactly matches the YAML frontmatter `name` field.
- Keep `name` lowercase alphanumeric + hyphens (`<= 64` chars) and `description` trigger-focused (`<= 1024` chars) per the Agent Skills specification (`agentskills.io` / `skills.sh`).
- Keep all `ring0` CLI commands strictly synchronized with the latest `ring0` CLI release; never invent unverified flags or subcommands.
- Keep all files free of em dashes, emojis, internal infrastructure details, and pricing tables.
- Run `python3 -m unittest discover -s tests -v` before committing changes.

# agent-skills

Reusable skills (SKILL.md playbooks) for coding agents.

## Skills

| Skill | Description |
|---|---|
| [`pdf-manual-translation`](skills/pdf-manual-translation/SKILL.md) | Stage-based pipeline for translating, cleaning, restoring, and print-preparing scanned or vector PDF instruction manuals. Each stage is optional, has a fixed dependency order, and is marked with its token weight (Heavy / Medium / Light). |

## Install

Clone the repository and symlink the skill(s) into your agent's skills directory:

```bash
git clone git@github.com:kirill-zak/agent-skills.git ~/Project/github.com/kirill-zak/agent-skills

# OpenCode
ln -s ~/Project/github.com/kirill-zak/agent-skills/skills/pdf-manual-translation \
      ~/.config/opencode/skills/pdf-manual-translation
```

For other runtimes (Claude Code, Codex, etc.) point their skills directory at `skills/<skill-name>` the same way, or copy the folder.

## Structure

```
skills/
  pdf-manual-translation/
    SKILL.md
```

Each skill lives in its own folder under `skills/` and follows the `SKILL.md` format: YAML frontmatter with `name` and `description`, followed by the instructions.

## License

MIT

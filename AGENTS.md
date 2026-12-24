# AGENTS.md

This repository holds agent skills: one folder per skill under `skills/<name>/` with a required `SKILL.md` (YAML frontmatter + Markdown body). Supporting files for a skill live in its folder.

## Adding or editing a skill

1. Create or edit `skills/<name>/SKILL.md`. The folder name and frontmatter `name` must match.
2. Frontmatter rules (Agent Skills spec): `name` is at most 64 chars matching `^[a-z0-9]+(-[a-z0-9]+)*$`; `description` is 1–1024 chars, starts with "Use when..." and names the triggering requests; optional fields are `license`, `compatibility` (≤500 chars), `metadata`, `allowed-tools`. Keep the body under 500 lines.
3. Write skill content in English.
4. Add a row for the skill to the Skills table in `README.md`.
5. Run `python3 scripts/validate_skills.py`. Done when it prints `OK: N skill(s) validated.` and exits 0.

## CI

`.github/workflows/validate-skills.yml` runs `scripts/validate_skills.py` on pull requests, pushes to `master`, and manual dispatch. A change is ready when local validation passes and the workflow is green.

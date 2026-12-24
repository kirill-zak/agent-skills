#!/usr/bin/env python3
"""Validate skills/<name>/SKILL.md against the Agent Skills spec (stdlib only).

Supports plain/single-quoted/double-quoted scalars and |/> block scalars, which
covers normal SKILL.md frontmatter. Nested YAML is only skipped for `metadata:`.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$")
ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
BAD_START = "[]{}&*!%@`?,|>#"


def parse_frontmatter(text, rel, errors):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append(f"{rel}: must start with a '---' frontmatter line")
        return None, 0
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        errors.append(f"{rel}: frontmatter is not closed with a '---' line")
        return None, 0
    fm, body_lines, data, i = lines[1:end], len(lines) - end - 1, {}, 0
    while i < len(fm):
        raw = fm[i]
        i += 1
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = KEY_RE.match(raw)
        if not m or raw[0] in " \t":
            errors.append(f"{rel}:{i + 1}: expected a top-level 'key: value' line")
            continue
        key, value = m.group(1), (m.group(2) or "").strip()
        if key in data:
            errors.append(f"{rel}: duplicate key '{key}'")
        if value[:1] in ("|", ">"):
            block = []
            while i < len(fm) and (not fm[i].strip() or fm[i][0] in " \t"):
                block.append(fm[i].strip())
                i += 1
            data[key] = ("\n" if value[0] == "|" else " ").join(b for b in block if b)
        elif value == "" and i < len(fm) and fm[i][:1] in (" ", "\t"):
            if key != "metadata":
                errors.append(f"{rel}: nested YAML is not supported for '{key}'")
            while i < len(fm) and (not fm[i].strip() or fm[i][0] in " \t"):
                i += 1
            data[key] = {}
        else:
            if len(value) >= 2 and value[0] == value[-1] == "'":
                value = value[1:-1].replace("''", "'")
            elif len(value) >= 2 and value[0] == value[-1] == '"':
                value = value[1:-1].replace('\\"', '"')
            elif ": " in value or value[:1] in BAD_START or value.startswith(("- ", "? ")):
                errors.append(f"{rel}: '{key}' is not valid unquoted YAML; quote it or use |/>")
            data[key] = value
    return data, body_lines


def main():
    errors, warnings = [], []
    dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()) if SKILLS_DIR.is_dir() else []
    if not dirs:
        print(f"No skill directories found under {SKILLS_DIR}")
        return 1
    for d in dirs:
        md = d / "SKILL.md"
        rel = md.relative_to(ROOT)
        if not md.is_file():
            errors.append(f"{rel}: missing SKILL.md")
            continue
        data, body_lines = parse_frontmatter(md.read_text(encoding="utf-8"), rel, errors)
        if data is None:
            continue
        for key in data:
            if key not in ALLOWED:
                errors.append(f"{rel}: unexpected frontmatter field '{key}'")
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{rel}: missing required 'name'")
        else:
            if len(name) > 64 or not NAME_RE.match(name):
                errors.append(f"{rel}: 'name' must be <=64 chars of a-z, 0-9, single hyphens: {name!r}")
            if name != d.name:
                errors.append(f"{rel}: 'name' ({name}) must match directory name ({d.name})")
        desc = data.get("description")
        if not isinstance(desc, str) or not desc.strip():
            errors.append(f"{rel}: missing required 'description'")
        elif len(desc) > 1024:
            errors.append(f"{rel}: 'description' is {len(desc)} chars, max 1024")
        compat = data.get("compatibility")
        if compat is not None and (not isinstance(compat, str) or len(compat) > 500):
            errors.append(f"{rel}: 'compatibility' must be a string <=500 chars")
        if body_lines > 500:
            warnings.append(f"{rel}: body is {body_lines} lines (spec recommends <500)")
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    if errors:
        print(f"\n{len(errors)} error(s) in {len(dirs)} skill(s).")
        return 1
    print(f"OK: {len(dirs)} skill(s) validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

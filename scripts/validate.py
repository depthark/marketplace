#!/usr/bin/env python3
"""Validate every plugin in plugins/ against Agent Plugins 1.0 and this repo's client shims.

Stdlib only. Run from anywhere: python3 scripts/validate.py
Exit 1 on any error. The client CLIs remain the final word:
`claude plugin validate`, `agy plugin validate`, `copilot --plugin-dir`, `codex plugin`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"

AP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
AG_SCHEMA = "https://antigravity.google/schemas/v1/plugin.json"
AP_FIELDS = {"$schema", "name", "version", "description", "author", "homepage", "repository",
             "license", "keywords", "extensions"}
AG_FIELDS = {"$schema", "name", "displayName", "description", "version", "disabled", "logo",
             "suggestedPrompts", "skills", "author", "homepage", "repository", "license", "keywords",
             "extensions"}
AUTHOR_FIELDS = {"name", "email", "url"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$")
SYNCED = ("name", "version", "description")

errors: list[str] = []


def err(where: Path | str, msg: str) -> None:
    errors.append(f"{Path(where).relative_to(ROOT) if isinstance(where, Path) else where}: {msg}")


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        err(path, "missing")
    except json.JSONDecodeError as exc:
        err(path, f"invalid JSON: {exc}")
    return None


def frontmatter(path: Path) -> tuple[dict[str, str], str] | None:
    """Parse the simple YAML subset used here: `key: value` and folded `key: >-` blocks."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        err(path, "no YAML frontmatter")
        return None
    fields: dict[str, str] = {}
    key = None
    for line in match.group(1).splitlines():
        if line.startswith((" ", "\t")) and key:
            fields[key] = (fields[key] + " " + line.strip()).strip()
            continue
        kv = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if not kv:
            err(path, f"unparsable frontmatter line: {line!r}")
            continue
        key, value = kv.groups()
        if value in (">-", ">", "|", "|-"):
            fields[key] = ""
        else:
            if value[:1] not in ("'", '"') and ": " in value:
                err(path, f"`{key}` contains ': ' unquoted, which is invalid YAML")
            fields[key] = value.strip("'\"")
    return fields, match.group(2)


def check_author(path: Path, author) -> None:
    if author is None:
        return
    if not isinstance(author, dict) or set(author) - AUTHOR_FIELDS:
        err(path, "author must be an object with only name, email, url")


def check_skills(plugin: Path) -> list[str]:
    skills_dir = plugin / "skills"
    if not skills_dir.is_dir():
        return []
    names = []
    for skill in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        md = skill / "SKILL.md"
        if not md.is_file():
            err(skill, "skill folder without SKILL.md (clients never recurse into nested folders)")
            continue
        parsed = frontmatter(md)
        if not parsed:
            continue
        fm, _ = parsed
        if fm.get("name") != skill.name:
            err(md, f"name {fm.get('name')!r} must equal the folder name {skill.name!r}")
        if not NAME_RE.match(skill.name) or len(skill.name) > 64:
            err(md, "skill name must be 1-64 chars of a-z, 0-9 and single hyphens")
        desc = fm.get("description", "")
        if not 1 <= len(desc) <= 1024:
            err(md, f"description must be 1-1024 characters (is {len(desc)})")
        if len(fm.get("compatibility", "")) > 500:
            err(md, "compatibility must be at most 500 characters")
        names.append(skill.name)
    return names


def check_agents(plugin: Path, claude: dict | None) -> None:
    copilot_dir = plugin / "com.github.copilot" / "agents"
    copilot = sorted(copilot_dir.glob("*.agent.md")) if copilot_dir.is_dir() else []
    listed = sorted((claude or {}).get("agents", []))
    expected = [f"./com.github.copilot/agents/{p.name}" for p in copilot]
    if listed != expected:
        err(plugin / ".claude-plugin/plugin.json", f"agents must list exactly {expected}, has {listed}")
    antigravity_dir = plugin / "agents"
    antigravity = {p.stem: p for p in antigravity_dir.glob("*.md")} if antigravity_dir.is_dir() else {}
    for path in copilot:
        parsed = frontmatter(path)
        if not parsed:
            continue
        fm, body = parsed
        name = path.name.removesuffix(".agent.md")
        if fm.get("name") != name or not fm.get("description"):
            err(path, f"needs name {name!r} and a description")
        twin = antigravity.pop(name, None)
        if twin is None:
            err(plugin, f"agents/{name}.md is missing (Antigravity reads agents only from agents/)")
            continue
        twin_parsed = frontmatter(twin)
        if twin_parsed and (twin_parsed[1] != body or twin_parsed[0].get("description") != fm.get("description")):
            err(twin, f"body and description must match com.github.copilot/agents/{path.name}")
    for stray in antigravity.values():
        err(stray, "Antigravity agent without a com.github.copilot/agents/*.agent.md twin")


def check_plugin(plugin: Path) -> dict | None:
    portable = load_json(plugin / "plugin.json")
    if portable is None:
        return None
    if portable.get("$schema") != AP_SCHEMA:
        err(plugin / "plugin.json", f"$schema must be {AP_SCHEMA}")
    if extra := set(portable) - AP_FIELDS:
        err(plugin / "plugin.json", f"fields outside the closed Agent Plugins schema: {sorted(extra)}")
    if portable.get("name") != plugin.name or not NAME_RE.match(plugin.name):
        err(plugin / "plugin.json", f"name must equal the folder name {plugin.name!r} (kebab-case)")
    if not SEMVER_RE.match(str(portable.get("version", ""))):
        err(plugin / "plugin.json", "version must be SemVer")
    check_author(plugin / "plugin.json", portable.get("author"))

    claude = load_json(plugin / ".claude-plugin/plugin.json")
    codex = load_json(plugin / ".codex-plugin/plugin.json")
    antigravity = load_json(plugin / ".antigravity-plugin/plugin.json")
    for label, manifest in ((".claude-plugin", claude), (".codex-plugin", codex), (".antigravity-plugin", antigravity)):
        if manifest is None:
            continue
        for field in SYNCED:
            if manifest.get(field) != portable.get(field):
                err(plugin / label / "plugin.json", f"{field} differs from plugin.json")
        check_author(plugin / label / "plugin.json", manifest.get("author"))
    if antigravity is not None:
        if antigravity.get("$schema") != AG_SCHEMA:
            err(plugin / ".antigravity-plugin/plugin.json", f"$schema must be {AG_SCHEMA}")
        if extra := set(antigravity) - AG_FIELDS:
            err(plugin / ".antigravity-plugin/plugin.json", f"fields outside the Antigravity schema: {sorted(extra)}")
        if len(antigravity.get("suggestedPrompts", [])) > 3:
            err(plugin / ".antigravity-plugin/plugin.json", "suggestedPrompts allows at most 3 entries")
    if codex is not None and codex.get("skills") not in (None, "./skills/", "./skills"):
        err(plugin / ".codex-plugin/plugin.json", "skills must point at ./skills/")

    skills = check_skills(plugin)
    check_agents(plugin, claude)
    if not skills and not (plugin / "com.github.copilot").is_dir():
        err(plugin, "plugin ships no skills and no agents")
    if not (plugin / "README.md").is_file():
        err(plugin, "README.md is missing")
    for junk in list(plugin.rglob("__pycache__")) + list(plugin.rglob(".DS_Store")):
        err(junk, "build or OS junk inside a plugin")
    return portable


def check_catalogs(plugins: dict[str, dict]) -> None:
    claude_path = ROOT / ".claude-plugin/marketplace.json"
    claude = load_json(claude_path) or {}
    entries = {e.get("name"): e for e in claude.get("plugins", [])}
    if set(entries) != set(plugins):
        err(claude_path, f"plugins {sorted(entries)} must equal the folders {sorted(plugins)}")
    for name, entry in entries.items():
        if name not in plugins:
            continue
        if entry.get("source") != f"./plugins/{name}":
            err(claude_path, f"{name}: source must be ./plugins/{name}")
        for field in ("version", "description"):
            if entry.get(field) != plugins[name].get(field):
                err(claude_path, f"{name}: {field} differs from plugins/{name}/plugin.json")

    codex_path = ROOT / ".agents/plugins/marketplace.json"
    codex = load_json(codex_path) or {}
    entries = {e.get("name"): e for e in codex.get("plugins", [])}
    if set(entries) != set(plugins):
        err(codex_path, f"plugins {sorted(entries)} must equal the folders {sorted(plugins)}")
    for name, entry in entries.items():
        if entry.get("source") != {"source": "local", "path": f"./plugins/{name}"}:
            err(codex_path, f"{name}: source must be {{source: local, path: ./plugins/{name}}}")
        if not {"installation", "authentication"} <= set(entry.get("policy", {})) or not entry.get("category"):
            err(codex_path, f"{name}: needs policy.installation, policy.authentication and category")


def main() -> int:
    plugins = {}
    for plugin in sorted(p for p in PLUGINS.iterdir() if p.is_dir()):
        manifest = check_plugin(plugin)
        if manifest is not None:
            plugins[plugin.name] = manifest
    check_catalogs(plugins)
    for line in errors:
        print(f"ERROR {line}")
    summary = ", ".join(f"{n} {m.get('version')}" for n, m in plugins.items())
    print(f"{'FAILED' if errors else 'OK'}: {len(plugins)} plugins ({summary}), {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

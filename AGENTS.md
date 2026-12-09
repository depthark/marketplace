# AGENTS.md

Guidance for agents and people changing this repository.

## What this repo is

A plugin marketplace. Every folder in `plugins/` is one [Agent Plugins 1.0](https://agent-plugins.org/specification)
package that must load in Claude Code, GitHub Copilot (CLI and VS Code), Codex and Antigravity.
Plugin-specific contributor notes live in `docs/` (for example `docs/css-first-contributing.md`), never
inside a plugin folder, because everything in `plugins/<plugin>/` ships to users.

## Rules

- `plugin.json` is a **closed schema**: only `$schema`, `name`, `version`, `description`, `author`
  (`name`/`email`/`url`), `homepage`, `repository`, `license`, `keywords`, `extensions`. Agents,
  commands, hooks and dependencies belong in the client shims.
- Skills are flat: `plugins/<plugin>/skills/<skill>/SKILL.md`, frontmatter `name` = folder name,
  `description` 1–1024 characters saying what the skill does **and when to use it**. Quote or fold
  (`>-`) descriptions; an unquoted `: ` breaks YAML. Reference bundled files relative to the skill folder,
  never through an install path such as `~/.agents/skills/...`.
- An agent exists twice with the **same body**: `com.github.copilot/agents/<name>.agent.md` (Copilot,
  and Claude through the `agents` list in `.claude-plugin/plugin.json`) and `agents/<name>.md`
  (Antigravity, which may add `mainAgent`, `subagent`, `model`). Copilot ignores root `agents/`;
  Antigravity reads only it; Claude reads only the explicit list.
- MCP servers, if a plugin ever needs one: `mcp.json` (portable, `streamable-http`), `.mcp.json`
  (Claude, `http`) and `mcp_config.json` (Antigravity), same server names, no secrets.
- The repo is public. No credentials, internal hostnames, ticket keys or personal data in plugins.

## Changing a plugin

1. Edit the plugin.
2. Bump its version (patch = fix/wording, minor = new skill/agent, major = removed or renamed skill/agent)
   in `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`,
   `.antigravity-plugin/plugin.json`, `.claude-plugin/marketplace.json` and the root README **Plugins** table; a new, renamed or removed
   skill or agent also changes the **Skills and agents** table.
3. Validate:

   ```sh
   python3 scripts/validate.py
   claude plugin validate . && claude plugin validate plugins/<plugin>
   agy plugin validate plugins/<plugin>
   ```

   `agy` warns that the root `plugin.json` is shadowed by `.antigravity-plugin/plugin.json`; that is expected.

A new plugin also needs an entry in both catalogs (`.claude-plugin/marketplace.json`,
`.agents/plugins/marketplace.json`), a row in the root README **Plugins** table and one row per skill/agent
in the **Skills and agents** table.

## Commits

Conventional Commits: `feat(notion): …`, `fix(css): …`, `docs: …`, `chore: …`.

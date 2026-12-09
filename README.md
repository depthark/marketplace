# depthark marketplace

Agent plugins for **Claude Code, GitHub Copilot (CLI and VS Code), Codex and Antigravity** — one
package per plugin, built on [Agent Plugins 1.0](https://agent-plugins.org/specification).

## Plugins

| Plugin | Provides | Version |
|---|---|---|
| [**css**](plugins/css/README.md) | `css-first` skill: modern, accessible CSS-first guidance with 78 demos and live Web Platform Baseline data | `1.0.0` |
| [**notion**](plugins/notion/README.md) | `notion-desktop`, `notion-edit`, `notion-jira-triage` skills + read-only `notion-reader` agent: Notion through the desktop app with Computer Use | `1.0.0` |
| [**general**](plugins/general/README.md) | `show-agentic-setup` skill: inventory of local AI CLIs, apps, plugins, skills, MCP servers and hooks, with duplicate/drift/update findings | `1.0.0` |

## Install

Replace `<plugin>` with `css`, `notion` or `general`.

### Claude Code

```text
/plugin marketplace add depthark/marketplace
/plugin install <plugin>@depthark
```

### GitHub Copilot CLI

```sh
copilot plugin marketplace add depthark/marketplace
copilot plugin install <plugin>@depthark
```

### VS Code (GitHub Copilot)

Add `https://github.com/depthark/marketplace` to the
[`chat.plugins.marketplaces`](vscode://settings/chat.plugins.marketplaces) setting (keep your
existing entries), then open **Chat: Open Customizations → Plugins** and install from the
**Available** list.

### Codex

```sh
codex plugin marketplace add depthark/marketplace
codex plugin add <plugin>@depthark
```

Codex has no plugin agents, so `notion` gives it the three skills only.

### Antigravity

Antigravity installs plugins straight from a repository folder:

```sh
agy plugin install https://github.com/depthark/marketplace/tree/main/plugins/<plugin>
```

### Skills only (skills.sh)

```sh
npx skills add depthark/marketplace --skill css-first
```

## Compatibility

| Component | Claude Code | GitHub Copilot | Codex | Antigravity |
|---|---|---|---|---|
| Skills (`skills/<name>/SKILL.md`) | ✅ | ✅ | ✅ | ✅ |
| Agents (`notion-reader`) | ✅ via shim | ✅ `com.github.copilot/agents/` | — | ✅ `agents/` |
| Marketplace catalog | `.claude-plugin/marketplace.json` | same file | `.agents/plugins/marketplace.json` | install by folder URL |

Verified with Claude Code 2.1.340 (`claude plugin validate`, `claude plugin details`), Copilot CLI
1.0.123 (`--plugin-dir`, agent run), Codex CLI 0.174.0 (`codex plugin add` from the catalog) and
Antigravity CLI 1.5.18 (`agy plugin validate`).

## Layout

```text
.claude-plugin/marketplace.json        # catalog: Claude Code, Copilot CLI, VS Code, Junie
.agents/plugins/marketplace.json       # catalog: Codex
plugins/<plugin>/
├── plugin.json                        # Agent Plugins 1.0 manifest (closed schema; Antigravity reads it too)
├── skills/<skill>/SKILL.md            # portable skills, one level deep
├── com.github.copilot/agents/*.agent.md  # Copilot agents (Claude reads them through the shim)
├── agents/*.md                        # the same agents for Antigravity (identical body)
├── .claude-plugin/plugin.json         # Claude Code shim: metadata + explicit agents list
├── .codex-plugin/plugin.json          # Codex shim: skills path + interface
├── .antigravity-plugin/plugin.json    # Antigravity: display name, starter prompts
└── README.md
scripts/validate.py                    # repo validator (stdlib Python)
```

## Contributing

See [AGENTS.md](AGENTS.md). In short: change a plugin, bump its version in all four manifests
and both catalogs, then run `python3 scripts/validate.py`.

## License

[MIT](LICENSE)

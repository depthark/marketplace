# depthark marketplace

Agent plugins for **Claude Code, GitHub Copilot (CLI and VS Code), Codex and Antigravity** — one
package per plugin, built on [Agent Plugins 1.0](https://agent-plugins.org/specification).

## Plugins

| Plugin | What it does | Skills | Agents | Version |
|---|---|---|---|---|
| [**css**](plugins/css/README.md) | Modern, accessible CSS-first guidance with 78 demos and live Web Platform Baseline data | 1 | — | `1.0.2` |
| [**notion**](plugins/notion/README.md) | Read and edit Notion through the desktop app with Computer Use, plus the Notion → Jira → MR triage flow | 3 | 1 | `1.0.0` |
| [**general**](plugins/general/README.md) | General agent tooling: audit of your local agentic setup on macOS, Linux and Windows | 1 | — | `1.1.1` |
| [**mkv-tools**](plugins/mkv-tools/README.md) | Inspect and remux MKV tracks, pack subtitles in, translate subtitles like a subtitler; no re-encode | 2 | — | `1.0.0` |
| [**blender**](plugins/blender/README.md) | Exact-size custom furniture for SketchUp and carpenters, large scenes built and checked by scripts, walkthroughs for the browser, fast GPU renders and bakes | 5 | — | `1.4.0` |

### Skills and agents

| Plugin | Type | Name | Use it for | Claude Code | Copilot | Codex | Antigravity |
|---|---|---|---|:-:|:-:|:-:|:-:|
| css | Skill | `css-first` | CSS implementations, modern CSS features, browser support and Baseline status, progressive enhancement | ✅ | ✅ | ✅ | ✅ |
| notion | Skill | `notion-desktop` | Find pages and databases, read rows and the page body behind each row; safety rules for every Notion action | ✅ | ✅ | ✅ | ✅ |
| notion | Skill | `notion-edit` | Change status/select, person, URL and text properties, one row or in bulk, with undo and verification | ✅ | ✅ | ✅ | ✅ |
| notion | Skill | `notion-jira-triage` | Notion rows → Jira stories → links and status back in Notion → MR link → worklogs | ✅ | ✅ | ✅ | ✅ |
| notion | Agent | `notion-reader` | Read-only subagent that reads a board and returns a compact table, keeping Notion's huge accessibility tree out of the main context | ✅ | ✅ | — | ✅ |
| general | Skill | `show-agentic-setup` | Inventory of AI CLIs, desktop apps, plugins, skills, MCP servers and hooks, with duplicate, drift and update findings | ✅ | ✅ | ✅ | ✅ |
| mkv-tools | Skill | `mkv-tracks` | Show MKV tracks, remove unwanted audio/subtitles, pack external subtitles in, fix default/forced flags | ✅ | ✅ | ✅ | ✅ |
| mkv-tools | Skill | `mkv-subtitle-translate` | Translate English subtitles into Czech, Slovak and other languages as a subtitler would, then pack them in | ✅ | ✅ | ✅ | ✅ |
| blender | Skill | `furniture-to-sketchup` | Furniture modelled to the millimetre in Blender, exported as DAE/FBX/OBJ/GLB for SketchUp or a carpenter, verified by re-import | ✅ | ✅ | ✅ | ✅ |
| blender | Skill | `blender-scene-scripts` | Large scenes built by Python scripts: trial builds, contact sheets, a checker for flickering faces, missing textures and unlinked objects, known Blender 5 traps | ✅ | ✅ | ✅ | ✅ |
| blender | Skill | `blender-web-walkthrough` | Blender house or garden as a smooth first-person walkthrough in the browser: baked light, visibility, moving doors, game controller | ✅ | ✅ | ✅ | ✅ |
| blender | Skill | `blender-gpu-performance` | Slow Blender renders, bakes and exports: find out why the graphics card idles, fix it, prove the result is the same | ✅ | ✅ | ✅ | ✅ |
| blender | Skill | `blender-web-realism` | More realistic web walkthroughs at almost no cost per frame: clean light in dark rooms, blades of grass, reflections, effects chosen by measured gain | ✅ | ✅ | ✅ | ✅ |

In Claude Code and Copilot, plugin skills and agents are namespaced by plugin, for example
`css:css-first` or `notion:notion-reader`. Codex has no plugin agents.

## Install

Replace `<plugin>` with `css`, `notion`, `general`, `mkv-tools` or `blender`.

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
npx skills add depthark/marketplace --skill mkv-tracks --skill mkv-subtitle-translate
npx skills add depthark/marketplace --skill furniture-to-sketchup --skill blender-scene-scripts --skill blender-web-walkthrough --skill blender-gpu-performance --skill blender-web-realism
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

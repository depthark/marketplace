# general

Plugin `general` of the [depthark marketplace](../../README.md): general-purpose agent tooling.

| Client | Install |
|---|---|
| Claude Code | `/plugin marketplace add depthark/marketplace` → `/plugin install general@depthark` |
| GitHub Copilot CLI | `copilot plugin marketplace add depthark/marketplace` → `copilot plugin install general@depthark` |
| Codex | `codex plugin marketplace add depthark/marketplace` → `codex plugin add general@depthark` |
| Antigravity | `agy plugin install https://github.com/depthark/marketplace/tree/main/plugins/general` |

## What's inside

| Kind | Name | Use it for |
|---|---|---|
| Skill | `show-agentic-setup` | Read-only inventory of every local AI CLI, desktop app, plugin, skill, MCP server and hook, then findings: duplicate skills, lockfile drift, unresolved MCP env vars, orphaned config, outdated Homebrew packages and available updates |

Ask "show my agentic setup", "which skills do I have twice?" or "which MCP servers are configured?".

**Requires:** `bash` and `python3` (standard library only). The scan reads known config paths and
never installs, edits or deletes anything. Network checks (`brew outdated`, release manifests,
`git ls-remote`, `npm outdated`) are read-only; `--no-net` skips them all. Written for macOS; on
Linux the desktop-app and Homebrew sections come back empty.

## Run it without an agent

```sh
bash skills/show-agentic-setup/scripts/scan.sh --markdown --no-sizes
```

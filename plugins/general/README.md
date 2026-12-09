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

**Requires:** Python 3.8+ (standard library only); no shell needed. Works on macOS, Linux and
Windows: paths come from the home folder and each OS's own config locations. The scan reads known
config paths and never installs, edits or deletes anything. Network checks (`brew outdated`, release
manifests, `git ls-remote`, `npm outdated`) are read-only; `--no-net` skips them all. Homebrew is
reported where `brew` exists (macOS, Linux).

## Run it without an agent

```sh
python3 skills/show-agentic-setup/scripts/scan.py --markdown --no-sizes   # `python` on Windows
bash skills/show-agentic-setup/scripts/scan.sh --markdown --no-sizes      # any bash
```

# notion

Plugin `notion` of the [depthark marketplace](../../README.md). It reads and edits a Notion
workspace through the **Notion desktop app with Computer Use**, for when no Notion MCP server is
available (for example the plan does not include it).

| Client | Install |
|---|---|
| Claude Code | `/plugin marketplace add depthark/marketplace` → `/plugin install notion@depthark` |
| GitHub Copilot CLI | `copilot plugin marketplace add depthark/marketplace` → `copilot plugin install notion@depthark` |
| Codex | `codex plugin marketplace add depthark/marketplace` → `codex plugin add notion@depthark` (skills only) |
| Antigravity | `agy plugin install https://github.com/depthark/marketplace/tree/main/plugins/notion` |

**Requires:** the Notion desktop app and a Computer Use tool in your agent (written against the
`computer-use` `exec_js` / `cua` API of GitHub Copilot CLI on macOS). Other clients' Computer Use
tools work too; adapt the calls.

## What's inside

| Kind | Name | Use it for |
|---|---|---|
| Skill | `notion-desktop` | Bind the Notion window, find pages and databases, read rows and the page body behind each row, safety rules |
| Skill | `notion-edit` | Change status/select, person, URL and text properties, one row or in bulk, undo, verification |
| Skill | `notion-jira-triage` | Notion rows → Jira stories → links and status back in Notion → MR link → worklogs |
| Agent | `notion-reader` | Read-only subagent that reads a board and returns a compact table, so Notion's huge accessibility tree stays out of the main conversation |

Ask in plain language — "read the open rows of my Notion board", "set these rows to in progress",
"turn these Notion tasks into Jira stories". Every write is previewed and needs your yes; the
plugin never deletes pages, rows or blocks.

## Layout

```text
plugins/notion/
├── plugin.json                         # Agent Plugins 1.0 manifest (portable)
├── skills/                             # notion-desktop, notion-edit, notion-jira-triage
├── com.github.copilot/agents/          # notion-reader.agent.md (Copilot; Claude via the shim)
├── agents/notion-reader.md             # same agent for Antigravity (same body, own frontmatter)
├── .claude-plugin/plugin.json          # Claude Code shim, lists the agent explicitly
├── .codex-plugin/plugin.json           # Codex shim
└── .antigravity-plugin/plugin.json     # Antigravity manifest (display name, starter prompts)
```

Codex has no plugin agents; it gets the three skills.

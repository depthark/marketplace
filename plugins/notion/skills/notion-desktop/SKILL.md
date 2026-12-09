---
name: notion-desktop
description: >-
  Read a Notion workspace through the Notion desktop app with Computer Use, for when no Notion
  MCP server is available (for example the plan does not include it). Covers binding the Notion
  window, finding pages and databases anywhere in the workspace (sidebar, search, tabs, views),
  reading database rows and the full page body behind each row (comments, screenshots, embeds),
  and the safety rules every Notion action follows. Use whenever the user mentions Notion, a
  notion.so / app.notion.com link, a Notion board, database or agenda, "pozri do notionu", or
  pastes a Notion link while calling it Confluence. For edits load notion-edit; for turning rows
  into Jira stories load notion-jira-triage.
compatibility: >-
  Requires the Notion desktop app and a Computer Use tool (for example the computer-use exec_js /
  cua API in GitHub Copilot CLI). Written against macOS accessibility trees.
---

# Notion desktop via Computer Use

When the Notion MCP is not available, every Notion read and write goes through the **Notion
desktop app** with Computer Use. This skill captures what actually works in that app and the
traps that cost time, so you can work anywhere in the workspace — not just one page.

Related skills in this plugin:

| Need | Load |
|---|---|
| Change a status, person, URL or text property, one row or in bulk | `notion-edit` |
| Notion rows → Jira stories → links/status back in Notion → MR link | `notion-jira-triage` |
| Read a large board without flooding the main context | delegate to the `notion-reader` agent |

Before the first Computer Use call, follow the Computer Use tool's own bootstrap (first call is
`var apps = cua.listApps();` and read the returned documentation). Everything below assumes you have it.

## 1. Bind the Notion window

1. `cua.listApps()` → pick the app `notion.id` and its window by title.
2. `var nt = cua.getApp({windowId: <id>, app: "notion.id"}, {maxDepth: 3});`
   Keep `maxDepth` small for the first look — Notion's accessibility tree is huge (thousands of nodes)
   and a full dump is slow and gets truncated.
3. Take one `nt.getScreenshot({maxDepth: 1})` to see the layout. Screenshot pixels are what you click.

If the target page is not open, navigate (section 2). Never use AppleScript, `open notion://…` or
other shell tricks to drive the UI — Computer Use rules forbid it.

## 2. Find anything in the workspace

The workspace is not one page. Use whichever is fastest:

| Need | How |
|---|---|
| A page by name | `nt.pressKey("cmd+p")` (Quick Find / search) → `typeText("name")` → read results → `Return` |
| A link the user pasted (`app.notion.com/p/<workspace>/<id>?v=<view>`) | Quick Find with the page title if you know it; otherwise search keywords from the context. The `v=` part is a **database view** — after opening the page, switch to that view tab |
| Sidebar items (Favorites, Shared, Teamspaces, Private) | Rows in the sidebar `Outline` — click the row, or expand with its disclosure button |
| Child pages / linked databases inside a page | Scroll the page body (`nt.scroll(<scrollAreaIndex>, "down", 10)`), click the page link |
| Another view of a database (Open / Done / Postponed / Board / Calendar …) | Click the view tab (`RadioButton` in the `TabGroup` above the table) |
| Back / forward | `Button Back` / `Button Forward` in the tab bar, or `cmd+[` / `cmd+]` |

Database views can be **filtered and sorted** — a row "missing" from a view may just be filtered out
(e.g. done items live in a "Done" tab). Check other view tabs before concluding something doesn't exist.

## 3. Read a database

- Pull text from the tree instead of screenshots when possible:
  ```js
  var s = nt.getAXState({emit:false, disableDiffing:true, maxDepth:40, maxChildren:1000});
  var L = s.split("\n");
  // search L for row titles / cell Buttons and print only the slices you need
  ```
  Each row renders its cells as `Button <value>` nodes in column order; column headers are
  `PopUpButton <column name>`. Columns can sit off-screen — scroll horizontally or read them from the
  row's page (section 4).
- Wide tables: one screenshot of the visible area is enough to map columns → x positions.
- Record what you learn (row title, ID, status, assignee, existing links) in the SQL session DB so
  you don't re-read the tree.

## 4. Read the full detail behind a row (don't skip this)

Row cells are only a summary. The row's **page body** often holds the real spec: comments, Storybook
screenshots, Figma links, "verify also variant X". The user expects you to read it.

1. Hover the row title cell → an **`OPEN`** button appears at the right end of the title cell. Click it
   → the row opens in **side peek**.
   - Clicking the title text itself puts it in **edit mode** (rename risk!). Clicking the small icon
     left of the title opens the **emoji/icon picker**. Both are traps — press `Escape` if it happens.
2. In side peek, the body is a node `TextArea … Value: Add icon Add cover … Discussions <body text>`.
   Read the text from that node; for images take a screenshot and scroll the peek
   (`nt.scroll(<peekTextAreaIndex>, "down", 10)`).
3. Go to the next row with the peek's **`Button Next page`** (`Previous page` back) — much faster than
   reopening each row. Re-read the index each time (`getAXState` → regex `(\d+) Button Next page`).
4. Close with **`Button Close`** in the peek header.

## 5. Safety and the user's hands

- **Ask before writing.** Show the planned edits (rows → property → new value) and get a yes; edits are
  visible to the whole team. Reading never needs confirmation. Edits themselves: `notion-edit`.
- **Never delete** pages, rows or blocks, never change sharing/permissions, never move pages between
  teamspaces unless the user asked for exactly that.
- If an action returns **`interrupted`**, the user is using Notion. Re-read with `getAXState` (this
  clears the block) and retry the same step. If it keeps happening, ask the user to leave Notion alone
  for a few minutes, and prefer keyboard steps, which need fewer pointer actions.
- A coordinate click needs a **fresh screenshot of the same window** in an earlier evaluation; a
  text-only observation in between invalidates it.
- The session has an image budget. Prefer AX text; take screenshots for layout, picker options and the
  final verification.

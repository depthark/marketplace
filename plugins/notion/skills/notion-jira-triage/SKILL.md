---
name: notion-jira-triage
description: >-
  End-to-end triage flow from a Notion board to shipped work - pick Notion task rows, skip what
  GitLab or GitHub already covers, create Jira stories under the right epics, write the Jira links,
  status and assignee back to Notion, add the MR/PR link when the fix ships, and log worklogs. Use
  when the user wants Notion tasks turned into Jira stories, synced with Jira or GitLab, or closed
  out after a merge request ("sprav z toho story v Jire", "zapis link do notionu", "uzavri to v
  notione"). Reads and edits Notion through notion-desktop and notion-edit.
compatibility: >-
  Requires the notion-desktop and notion-edit skills (Notion desktop app + Computer Use) and
  whatever Jira and GitLab/GitHub access the session has (MCP server, CLI or plugin).
---

# Notion ↔ Jira ↔ GitLab triage workflow

End-to-end flow for turning Notion task rows (for example a team's agenda board) into tracked,
shipped work. Adapt names, epics and columns to the board you are on — the
[example board conventions](#example-board-conventions) at the end show how to map them.

Do the read-only phases freely. Every write (Jira, Notion, GitLab, worklogs) needs a preview and the
user's yes first.

Placeholders used below: `<jira-host>` (your Jira base URL), `<REQ-KEY>` (the requirement or
initiative that parents the component epics), `<KEY>` (a story key), `<mr-url>` (merge request URL).

## Phase 1 — Pick the rows

1. Open the board (`notion-desktop` §2) and read all rows (§3). The user often attaches a screenshot of
   the rows they mean. Match exactly those, by title.
2. Read every row's **page detail** (§4): comments, screenshots and Figma links refine the task.
   Example: "toast not responsive" also said to verify the stacking variant. "White text in
   ChatTextArea" was really an invisible third action link.
3. Note per row: component, type (fix / question / new feature), title, assignee, existing
   resolution note and Jira link values.

## Phase 2 — Skip what is already done or in progress

- GitLab/GitHub: list open MRs and recently merged MRs (`glab mr list`, `glab mr list --merged`,
  `gh pr list --state all`, or the session's MCP/plugin equivalent) and grep titles and branches for
  the component names. Open the diff of any suspicious match. A branch named after the bug doesn't
  prove the bug was fixed.
- `git log origin/<default-branch> --since=… -i --grep=<component>`.
- Jira: search existing stories under the candidate epics, created in the last ~60 days, to avoid
  duplicates.
- Report "done / in progress / open" per row. Only open rows continue.

## Phase 3 — Jira stories under component epics

- The requirement `<REQ-KEY>` is the parent. Each component has its own **Epic** linked through
  `"Parent Link" = <REQ-KEY>`. List them with the JQL
  `"Parent Link" = <REQ-KEY> AND issuetype = Epic ORDER BY key`.
- Map row → epic by component name. Cross-cutting items (themes, fonts, tokens) go to the general
  design-system epic. Check where similar existing stories live.
- Preview all stories in one form (`ask_user` or the client's equivalent): epic, summary in the team's
  language, assignee, label, Jira component. After the yes, create them with the session's Jira tool
  (Jira wiki markup).
  Pattern: a type label (e.g. `Refactoring`), Jira component = the component (it must exist in the
  project's component list), description with `h3. Source` (Notion row quote), `h3. Description`,
  `h3. Acceptance criteria`.
- If asked, transition them to "In Progress".

## Phase 4 — Write back to Notion

With the keyboard patterns from `notion-edit` §1:
- Jira link column (URL): `https://<jira-host>/browse/<KEY>` per row.
- Status: set the board's "in progress" option.
- Assignee: replace the designer with the developer doing the work, if asked. Rows blocked on
  someone else (e.g. a missing font cut) go to that person, with a note in the resolution column.
- Verify with one screenshot.

## Phase 5 — Implement and ship (repo workflow)

Use the repository's own workflow (its contributing guide, skills or slash commands). For every fix:
- Ask the user about design decisions where Figma and code disagree.
- Take before/after Storybook screenshots (Playwright with `channel: "chrome"`). Combine each pair
  side by side for the MR "visual PR".
- Run review → version bumps → guideline sync → lint → commit through the review gate →
  push → MR with the visual-PR description and the `Closes <KEYS>` line.
- Watch the pipeline. Rerun infrastructure failures (DNS, runner workspace). Fix review threads, reply
  in the thread in the team's language, resolve it, and push.

## Phase 6 — Close the loop in Notion

- Fixed rows: status → the board's "done, waiting for merge / closing" option. Bulk edit via
  checkboxes and the toolbar (`notion-edit` §2).
- Resolution column (bulk text): `Fixed in MR !<id>: <mr-url>`.
- Rows not in the MR (blocked, or "no change needed") stay in progress. Tell the user why.

## Phase 7 — Worklogs

- The user decides date and duration. Example: "30 min per story, tomorrow". Log one entry per story
  with the session's Jira tool (start time + duration + comment in the language the user wants),
  spreading start times back to back from 09:00.
- Never delete worklogs. If one must go, give the user the direct link to remove it by hand.

## Example board conventions

Map the real board's columns to these roles before Phase 1; names differ per team and language.

| Role | Example column | Typical values |
|---|---|---|
| Component | Where | component name |
| Type | What | Fix / Question / New feature / Change |
| Title | About | title, plus the row page with the details |
| Assignee | Owner | person(s) |
| Resolution note | Resolution | free text, links |
| Last status note | Latest update | free text |
| Status | Status | In progress · Waiting to close · Closed · To check · Postponed |
| Jira link | Jira story | URL to the Jira story |
| Views | — | Open · Done · Postponed |

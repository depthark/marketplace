---
name: notion-edit
description: >-
  Edit Notion database properties through the Notion desktop app with Computer Use — status and
  select, person, URL and text — on one row or many rows at once (bulk edit via row checkboxes),
  with undo and an end-of-edit verification. Use when the user asks to change, set or fill
  something in Notion ("v notione nastav stav", "pridaj link do notionu", "assign this row to",
  "mark these as done"). Navigation and reading come from notion-desktop; load it first.
compatibility: >-
  Requires the Notion desktop app and a Computer Use tool (for example the computer-use exec_js /
  cua API in GitHub Copilot CLI). Written against macOS accessibility trees.
---

# Edit Notion properties

Bind the Notion window and open the right database view with `notion-desktop` §1–2 first. Its
safety rules (§5) apply to every step here: **preview the edits and get the user's yes before
writing**, never delete, never change sharing.

## 1. Keyboard first

Pointer clicks on Notion cells are fragile: sorted views re-order rows after every edit and positions
shift. The reliable pattern is **select a cell, then drive it with the keyboard**:

| Property type | Steps |
|---|---|
| Select / Status | Click the cell (or `Return` on a selected cell) → picker opens → `typeText("<exact option name>")` → `Return` → `Escape`. Plain `Return` without typing does **not** pick the highlighted option. Read the option list from a screenshot first and use only existing options — a typo creates a new option |
| Person | Open cell → `BackSpace` removes the current person → `typeText("<name prefix>")` → `Return` → `Escape` |
| URL / text | Click the empty cell → `typeText(value)` → `Return` (saves **and moves to the next row's same cell**, still in edit mode) |
| Same edit down a column | Chain `Down` → `Return` → edit → `Return`/`Escape`. Verify with one screenshot at the end |

## 2. Bulk edits

The best choice in sorted views, because the first single edit re-sorts rows:

1. Hover a row → its **checkbox** appears left of the title. Click each row's checkbox. Verify the
   "`N selected`" count and the highlighted rows in a screenshot.
2. The table header turns into a toolbar with the database's properties (`<column> · <column> · … ·
   ⋯`). Click a property → the same picker/text editor opens and applies to **all** selected rows.
3. `Escape` to clear the selection; make sure no unrelated row stayed checked (a stray `Escape` can
   check the focused row).

## 3. Undo

`cmd+z` undoes the last Notion edit — use it immediately if something was overwritten (e.g. a stray
`space` replaced a title). Verify the restored text.

## Verification checklist (end of any Notion edit)

- One screenshot showing every edited row with its new values.
- Unrelated rows untouched (compare with the first screenshot).
- Selection cleared, no cell left in edit mode, side peek closed.
- Report: which rows changed (old → new) and anything you could not do.

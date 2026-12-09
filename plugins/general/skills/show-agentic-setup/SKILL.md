---
name: show-agentic-setup
description: Report every agentic tool installed on this machine and how it is wired — CLI and desktop apps with versions, plugins, skills, MCP servers, and hooks — then flag duplication, drift, and available updates. Use when the user asks what AI tooling is installed, which MCP servers or hooks are configured, where a skill comes from, why a skill or plugin behaves unexpectedly, or asks to audit / clean up / update their agent setup — including whether Herdr (hc) or the RondoFlow checkout and its dependencies have updates. Triggers include "show my agentic setup", "what AI tools do I have", "which MCP servers are configured", "what hooks are installed", "audit my skills", "am I running duplicates", "is herdr up to date", "does rondoflow need updating".
---

# show-agentic-setup

Deterministic inventory of the local agentic toolchain. It reads known config
paths and reports what is actually on disk — no guessing. It runs on **macOS,
Linux and Windows** with Python 3.8+ (standard library only): every path is
built from the home folder and the OS's own config locations (`~/Library/Application
Support`, `%APPDATA%` / `%LOCALAPPDATA%`, `$XDG_CONFIG_HOME` / `$XDG_DATA_HOME`),
never hard-coded. The only network
lookups are read-only update checks (`brew outdated`, Herdr's release
manifests, the azd extension registry, `git ls-remote` and `npm outdated` for
RondoFlow); `--no-net`
skips all of them.

## Running it

`scripts/` is relative to this skill's directory (the folder that holds this
`SKILL.md`), wherever the plugin is installed. Run the Python script directly; it
needs no shell:

```sh
python3 <skill-dir>/scripts/scan.py        # macOS / Linux
python <skill-dir>/scripts/scan.py         # Windows (or: py -3 <skill-dir>/scripts/scan.py)
bash <skill-dir>/scripts/scan.sh           # any bash; picks python3, python or py -3 itself
```

Flags:

| Flag | Effect |
|---|---|
| `--markdown` / `-m` | emit markdown tables instead of ANSI — **use this when reporting to a user** |
| `--no-sizes` | skip measuring config dirs (much faster) |
| `--no-net` | skip every network check (`brew outdated`, Herdr releases, azd registry, RondoFlow upstream + `npm outdated`) |

Run it from the project the user cares about — project-scoped skills, MCP
servers and hooks are read relative to the current working directory.

**The script is read-only.** It never installs, edits, or deletes. Every
suggested change is printed for the user to approve.

## What it reports

1. **CLI tools** — Claude Code, Codex, Copilot CLI, gh, Gemini, Antigravity CLI
   (`agy`), Cursor Agent, OpenCode, Aider, Goose, Droid, CodeRabbit, Spec Kit
   (`specify`, version read from `uv tool list`), RTK, Agent Browser, Agent
   Desktop, Herdr Core (`hc`), Herdr CLI (`herdr`), llama.cpp, Azure Developer CLI (`azd`), plus
   node/bun/pnpm, with resolved version and path
2. **Desktop apps** — Claude, ChatGPT, Codex, Cursor, Windsurf, VS Code, GitHub
   Copilot, Zed, Warp, Antigravity, Ollama, LM Studio, Herdr. macOS: `Info.plist`
   of each `.app`; Windows: the Uninstall registry keys plus MSIX/Store packages
   (`Get-AppxPackage`); Linux: `.desktop` launchers (system, user, Flatpak, Snap)
3. **AI editor extensions** — Copilot/Claude/Cline/Continue-style extensions in
   VS Code, Cursor, Windsurf
4. **Config directories** — `~/.claude`, `~/.agents`, `~/.codex`, `~/.copilot`,
   `~/.cursor`, `~/.gemini`, `~/.antigravity`, `~/.coderabbit`, `~/.pi`,
   `~/.agent-browser`, `~/.azd`, Herdr's folders under the XDG data/config
   homes, … with size, and a warning when a directory exists but none of its
   owning binaries is on PATH and no desktop app that shares it is installed
   (`~/.codex` belongs to the Codex app too) — orphaned data. `~/.gemini` is
   shared: Antigravity CLI stores `antigravity-cli/` and `config/` there, so it
   is only orphaned when both `gemini` and `agy` are gone — never delete it
   while `agy` is installed
5. **`~/.agents`** — entry-by-entry, plus skill count
6. **Plugins** — Claude Code (marketplace, cached versions, enabled or not),
   Codex, Copilot CLI, and azd extensions (read from `~/.azd/config.json`;
   `microsoft.foundry` is a meta-package with no binary, its `azure.ai.*`
   dependencies carry the binaries)
7. **Skills** — every scope: `~/.agents`, `~/.claude`, `~/.pi/agent`, project
   `.agents` and `.claude` (skipped when run from the home folder, where they are
   the global ones), and each plugin's bundled skills, with a one-sentence
   description (first sentence of the SKILL.md `description:`) and source
   repo from the lockfile. One row per skill: COPILOT shows ☑ enabled / ☐
   disabled (Copilot CLI `disabledSkills` in `~/.copilot/settings.json`);
   CLAUDE shows ☑ when Claude Code can see it. Claude Code only reads
   `~/.claude/skills`, so `~/.agents` skills reach it through symlinks
   (`~/.claude/skills/<name> -> ~/.agents/skills/<name>`), or both folders
   link to one checkout; those links (symlinks, or junctions on Windows) are
   folded into the CLAUDE column, not listed as rows. A PROVIDER
   column (Cloudflare, Blender, Azure, Figma, Neuron — `SKILL_PROVIDERS` in
   `scan.py`, matched on name + first description sentence only) groups a provider's skills
   together; providers with more than one skill are painted in their brand
   colour (`BRANDS`: ANSI background, or an emoji square in markdown).
   Plugins and MCP servers paint the HOST cell the same way (azd = Azure blue)
8. **MCP servers** — Claude Code (user scope, per-project scope, `.mcp.json`
   files), Claude Desktop and VS Code (their config folder on each OS), Copilot
   CLI, Cursor, Codex, each with a one-line
   description (the server's own `description` field, else `MCP_DESCRIPTIONS`
   in `scan.py`, else remote/local). Add new servers to `MCP_DESCRIPTIONS`
9. **Hooks** — Claude Code hooks per scope with matcher and command, plus git
   hook managers (lefthook / husky / pre-commit)
10. **Homebrew** (macOS and Linux; empty where there is no `brew`) — installed
    version and up-to-date state for packages relevant to agent tooling, plus any
    outdated package regardless of relevance
11. **Updates** — Claude Code self-update state, skill lockfile age, Herdr Core
    and Herdr app vs `releases.herdr.dev/{core,app}/latest.json` (also flags an
    app that needs a newer core than `hc` provides), azd vs its own
    `~/.azd/update-check.json`, and each azd extension vs the azd registry
    (`aka.ms/azd/extensions/registry`)
12. **RondoFlow** — found from the cwd (or any parent), else
    `~/Projects/rondoflow`. Version, branch @ commit, uncommitted paths,
    upstream state via `git ls-remote` (never fetches or writes refs), and
    whether the Prisma client is generated
    (`packages/server/src/generated/prisma`). Then an **outdated dependencies**
    table from `npm outdated -ws`, filtered to the deps that matter
    (Prisma, better-auth, Fastify, Socket.IO, Next, React, React Flow, Turbo,
    TypeScript, Zod), each marked `minor/patch`, `MAJOR`, or
    `latest tag is a prerelease, stay`

## Findings

The script ends with a findings table and two action lists: **Run to fix**
(ready-to-paste commands) and **Needs a decision** (judgement required).

It detects:

- **Duplicate skills** — the same skill as an independent real copy in more than
  one scope. A stale `~/.agents` copy shadowing a plugin's newer one is the
  common case and causes hard-to-debug wrong behavior.
- **Links are not duplicates** — `npx skills` links `~/.claude/skills/<name>`
  to `~/.agents/skills/<name>` (a junction on Windows). Those are shown with `-> target` and never
  reported as duplication.
- **Broken skills** — a skill directory with no `SKILL.md` and no nested skills.
  Containers such as Claude Desktop's `~/.claude/skills/synced/<bucket>/<skill>/`
  are listed as `container: N nested skills` and never flagged.
- **claude.ai-synced skills** — `~/.claude/skills/synced/<bucket>/<skill>/` is
  Claude Desktop's copy of the skills on the user's claude.ai accounts (one
  bucket per account/org). The app manages it, so never `rm` it — it re-syncs.
  Each synced skill is listed once (scope `claude.ai sync`, NOTE "in N sync
  buckets"); one that is also installed via skills.sh is flagged
  `duplicate of ~/.agents (identical | DIFFERENT version)` with LINK `copy`.
  Fix by keeping one: `npx skills remove <name>`, or turn it off at claude.ai →
  Settings → Capabilities → Skills
- **LINK column** — `🔗 symlink` when Claude Code reaches the `~/.agents` copy
  through a symlink, `copy` for an independent duplicate, `-` otherwise
- **Lockfile drift** — entries in `~/.agents/.skill-lock.json` with no directory,
  or local skills the lockfile does not track (so `npx skills update` skips them).
  Lockfile keys are display names (`SVG Logo Designer`), so entries are matched
  to folders by key, slugified key, or `skillPath` folder — do not rename keys
- **Duplicate MCP servers** — the same server defined in both user and project
  scope for one host
- **Unresolved MCP env vars** — a config referencing `${SOME_TOKEN}` that is not
  set in the environment, which surfaces later as an auth failure
- **Plugin issues** — several cached versions of one plugin, plugins cached but
  not enabled, plugins enabled with no cache, marketplaces with nothing installed

- **Empty hook stubs** — e.g. `"PostToolUse": []`
- **RTK installed but not hooked** into Claude Code
- **Orphaned config dirs** — data for a tool that is no longer installed
- **Herdr behind** — `hc` or the Herdr app older than the latest release
- **RondoFlow upstream** — new commits on the tracked branch
- **RondoFlow Prisma client missing** — the server will not start until
  `npm run generate`
- **RondoFlow deps** — minor/patch updates (safe command offered), major
  updates (needs a decision), and **prerelease `latest` tags**: npm's `latest`
  can point at an RC (it did for `prisma` → `8.0.0-rc.30` while
  `@prisma/client` was `7.10.1`). Never `npm i <pkg>@latest` for those; pin the
  stable version that matches its sibling packages

## How to present the results

**Run it in markdown mode and paste the entire output into your reply, verbatim.**

```sh
python3 <skill-dir>/scripts/scan.py --markdown    # `python` on Windows
```

The script's stdout is shown to *you*, not reliably to the user. If you only
summarise it, the user sees nothing. So the output is emitted as ready-made
markdown tables specifically so you can reproduce them without retyping.

**Every one of these tables MUST appear in your reply, in this order, even when
a table is empty** — an empty table is information too:

1. CLI tools
2. Desktop apps
3. AI editor extensions
4. Config directories
5. `~/.agents`
6. Plugins
7. Skills
8. MCP servers
9. Hooks
10. Homebrew packages
11. Updates available
12. RondoFlow + RondoFlow dependencies (outdated)
13. Findings (+ "Run to fix" / "Needs a decision")

### Rules

- **Never** replace the tables with a bulleted summary such as
  "CLIs: Claude Code 2.1.258, Codex 0.149.1, …". The user asked for an
  inventory; a prose digest of it is not the deliverable.
- **Never** drop a section because it looks uninteresting or unchanged. Do not
  truncate long tables (Skills and Homebrew are the long ones — show them
  whole).
- Do not re-sort, re-word, or "tidy" rows. The script's ordering is the report.
- You may add a short lead-in above the tables and commentary below them, but
  the tables themselves are the response.

After the tables:

1. Call out anything in **Findings**, most severe first, saying what it will
   actually cause.
2. For duplication, name which copy should win and why (a plugin's copy is
   normally newer than a hand-installed one).
3. Offer the fixes. **Ask before running anything destructive**, and prefer the
   managed command over a raw `rm` when one exists:
   - skills: `npx skills update --global --yes`, `npx skills remove <name>`
   - homebrew: `brew upgrade <pkg>` (casks may prompt for a password, so leave
     `--cask` upgrades to the user or warn first)
   - Claude Code: `claude update`
   - RTK hook: `rtk init --global --agent claude` (restart Claude Code after)
   - azd extensions: `azd extension update --all`; azd itself:
     `curl -fsSL https://aka.ms/install-azd.sh | bash` (Homebrew's `azure/azd`
     tap also works when ghcr.io is reachable; on Windows `winget upgrade microsoft.azd`)
   - Herdr Core: `hc update` (terminals keep running). The Herdr app updates
     from inside the app or by re-installing; do not try to script it
   - RondoFlow upstream: `git pull && npm install && npm run db:migrate` — only
     with a clean working tree; otherwise ask first
   - RondoFlow minor/patch deps: the printed `npm update -ws …` command, then
     run the server tests (`npm test -w @rondoflow/server`)
   - RondoFlow major deps (Prisma, Next, React, Zod, TypeScript, …): read the
     upgrade guide first and install into the owning workspace
     (`npm i -w @rondoflow/server <pkg>@<exact-version>`), never at the
     repo root — a root install creates a second, mismatched copy
4. **Toggle skills.** Offer an `ask_user` multi-select of the `~/.agents`
   skills (titles `<emoji> <skill> — <description>`), default = every skill not
   in `disabledSkills`. Write the unticked names to `disabledSkills` in
   `~/.copilot/settings.json` (keep other entries), then re-run the scan. Takes
   effect in new Copilot CLI sessions.
5. If the user asks to install or update something, do it, then re-run the
   script so they can see the new state rather than taking your word for it.

## Caveats

- `npx skills remove` deletes the skill directory but may leave its entry in
  `~/.agents/.skill-lock.json`. Check for lockfile drift after removing.
- Config-directory sizes are summed file by file (links not followed, at most
  20 s per folder, then shown with `+`) and can take seconds on large trees; pass
  `--no-sizes` when speed matters.
- "Run to fix" commands are written for the shell of the OS the scan ran on:
  PowerShell on Windows, POSIX sh elsewhere.
- A hook registered in `settings.json` only takes effect after the host restarts.

#!/usr/bin/env python3
"""
show-agentic-setup — deterministic, read-only inventory of local agentic tooling.

Walks known config paths and reports: CLI tools, desktop apps, editor extensions,
config directories, plugins, skills, MCP servers, hooks, and drift/duplication.
Runs on macOS, Linux and Windows with the standard library only; every path is
derived from the home folder and the OS's own config locations, never hard-coded.

This script NEVER writes, installs, or deletes anything.
"""
import json
import os
import platform
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

H = Path.home()
NO_SIZES = "--no-sizes" in sys.argv
NO_NET = "--no-net" in sys.argv
MD = ("--markdown" in sys.argv) or ("-m" in sys.argv)
findings = []          # (severity, area, message, fix)

SYSTEM = platform.system()          # "Darwin", "Linux", "Windows"
IS_MAC, IS_WIN = SYSTEM == "Darwin", SYSTEM == "Windows"

# Tables use box-drawing characters and emoji: never let a legacy console code page crash the run.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if IS_WIN and not MD:
    os.system("")                   # turns on ANSI colours in the classic Windows console


def _env_dir(var, default):
    value = os.environ.get(var)
    return Path(value) if value else default


CONFIG_HOME = _env_dir("XDG_CONFIG_HOME", H / ".config")
DATA_HOME = _env_dir("XDG_DATA_HOME", H / ".local" / "share")
APPDATA = _env_dir("APPDATA", H / "AppData" / "Roaming")
LOCALAPPDATA = _env_dir("LOCALAPPDATA", H / "AppData" / "Local")


def app_config_dir(name):
    """Where a desktop app keeps its settings on this OS."""
    if IS_MAC:
        return H / "Library" / "Application Support" / name
    if IS_WIN:
        return APPDATA / name
    return CONFIG_HOME / name


def tilde(p):
    """A path for display and comparison: `~` for the home folder, forward slashes on every OS."""
    s = str(p)
    if s.startswith("\\\\?\\"):
        s = s[4:]
    home = str(H)
    if (s.lower().startswith(home.lower()) if IS_WIN else s.startswith(home)):
        s = "~" + s[len(home):]
    return s.replace("\\", "/")


def is_link(p):
    """Symlink, or a Windows junction (what `npx skills` and mklink /J create there)."""
    try:
        if Path(p).is_symlink():
            return True
        if IS_WIN:
            attrs = getattr(os.lstat(p), "st_file_attributes", 0)
            return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        pass
    return False


def link_target(p):
    target = os.readlink(p)
    if target.startswith("\\\\?\\"):
        target = target[4:]
    return os.path.normpath(os.path.join(os.path.dirname(p), target))


# Fix commands in the shell the user actually has: PowerShell on Windows, POSIX sh elsewhere.
SHELL_LANG = "powershell" if IS_WIN else "sh"


def rm_cmd(path):
    return f'Remove-Item -Recurse -Force "{path}"' if IS_WIN else f"rm -rf {path}"


def link_cmds(names, src="~/.agents/skills", dst="~/.claude/skills"):
    if IS_WIN:
        quoted = ",".join(f"'{n}'" for n in names)
        return (f"foreach ($s in {quoted}) {{ New-Item -ItemType Junction "
                f'-Path "{dst}/$s" -Target "{src}/$s" }}').replace("~", "$HOME")
    return f"for s in {' '.join(names)}; do ln -s {src}/$s {dst}/$s; done"


def env_cmd(var):
    return f'setx {var} "..."   # then restart the agent' if IS_WIN else f"export {var}=..."


def chain(*cmds):
    """Commands that must run in order; PowerShell 5.1 has no `&&`."""
    return "; ".join(cmds) if IS_WIN else " && ".join(cmds)


def run(cmd, timeout=10, stdout_only=False):
    """Run a tool and return its output. The binary is resolved through PATH first, so
    Windows `.cmd` / `.ps1` shims (npm, code, claude, …) start like `.exe` files do."""
    exe = shutil.which(cmd[0]) or cmd[0]
    try:
        r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
        if stdout_only:
            return (r.stdout or "").strip()
        return (r.stdout or r.stderr).strip()
    except Exception:
        return None


def first_line(s, maxlen=40):
    if not s:
        return None
    line = s.splitlines()[0].strip()
    return line[:maxlen]


def read_text(p):
    return Path(p).read_text(encoding="utf-8-sig", errors="replace")


def load_json(p, strip_comments=False):
    try:
        text = read_text(p)
        if strip_comments:
            text = re.sub(r"^\s*//.*$", "", text, flags=re.M)
        return json.loads(text)
    except Exception:
        return None


def _human(n):
    for unit in ("B", "K", "M", "G"):
        if n < 1024 or unit == "G":
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024


def dir_size(p, budget=20):
    """Like `du -sh`, in Python so it works everywhere; links are not followed.
    Gives up after `budget` seconds and prints the partial sum with a `+`."""
    if NO_SIZES:
        return "-"
    total, deadline = 0, time.monotonic() + budget
    for root, dirs, files in os.walk(p):
        dirs[:] = [d for d in dirs if not is_link(os.path.join(root, d))]
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
        if time.monotonic() > deadline:
            return _human(total) + "+"
    return _human(total)


# Brand colours (logo / theme main colour) and the emoji used for them in markdown,
# where table cells cannot have a background.
BRANDS = {
    "Cloudflare":  ("#F38020", "🟧"),
    "Blender":     ("#E87D0D", "🟠"),
    "Azure":       ("#0078D4", "🟦"),
    "Figma":       ("#A259FF", "🟪"),
    "Claude Code": ("#D97757", "🟫"),
    "Codex CLI":   ("#10A37F", "🟩"),
    "Copilot CLI": ("#24292F", "⬛"),
    "Neuron":      ("#E4002B", "🟥"),
}
HOST_BRAND = {"azd": "Azure"}

# First match wins; matched against the skill name + its frontmatter description only.
SKILL_PROVIDERS = [
    ("Blender", r"blender"),
    ("Cloudflare", r"cloudflare|wrangler"),
    ("Azure", r"azure"),
    ("Figma", r"figma"),
    ("Neuron", r"\bneuron\b"),
]


class Cell(str):
    """A table cell painted in a brand colour (ANSI background / markdown emoji)."""
    def __new__(cls, text, brand=None):
        obj = super().__new__(cls, text)
        obj.brand = brand
        return obj


def brand_cells(rows, col, brand_of=lambda v: v):
    """Paint column `col` with its brand colour when that value occurs in more than one row."""
    counts = {}
    for r in rows:
        counts[r[col]] = counts.get(r[col], 0) + 1
    for r in rows:
        b = brand_of(r[col])
        if b in BRANDS and counts[r[col]] > 1:
            r[col] = Cell(r[col], b)


def _paint(text, brand):
    h = BRANDS[brand][0].lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    fg = "0;0;0" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "255;255;255"
    return f"\033[48;2;{r};{g};{b}m\033[38;2;{fg}m{text}\033[0m"


def table(headers, rows, title=None):
    cols = len(headers)
    rows = [[(c if isinstance(c, Cell) else "" if c is None else str(c)) for c in r]
            + [""] * (cols - len(r)) for r in rows]
    if MD:
        if title:
            print(f"\n**{title}**\n")
        if not rows:
            print("_(none found)_")
            return
        def esc(c):
            mark = BRANDS[c.brand][1] + " " if isinstance(c, Cell) and c.brand else ""
            return mark + c.replace("|", "\\|")
        print("| " + " | ".join(headers) + " |")
        print("|" + "|".join("---" for _ in headers) + "|")
        for r in rows:
            print("| " + " | ".join(esc(c) for c in r) + " |")
        return
    if title:
        print(f"\n\033[1m{title}\033[0m")
    if not rows:
        print("  (none found)")
        return
    w = [max(len(headers[i]), max((len(r[i]) for r in rows), default=0)) for i in range(cols)]
    w = [min(x, 62) for x in w]
    def fmt(cells):
        out = []
        for i, c in enumerate(cells):
            text = c[: w[i]].ljust(w[i])
            out.append(_paint(text, c.brand) if isinstance(c, Cell) and c.brand else text)
        return "  " + "  ".join(out)
    print("\033[2m" + fmt(headers) + "\033[0m")
    print("\033[2m" + "  " + "  ".join("─" * x for x in w) + "\033[0m")
    for r in rows:
        print(fmt(r))


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3])


def fetch_json(url, timeout=6):
    """Read-only GET of a JSON document; None on any failure or with --no-net.
    Prefers curl (it uses the OS trust store, which survives TLS-inspecting proxies);
    falls back to urllib where there is no curl."""
    if NO_NET:
        return None
    try:
        if shutil.which("curl"):
            return json.loads(run(["curl", "-fsSL", "-m", str(timeout), "-A", "show-agentic-setup", url],
                                  timeout=timeout + 2) or "")
        req = urllib.request.Request(url, headers={"User-Agent": "show-agentic-setup"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def header(txt):
    if MD:
        print(f"\n## {txt}")
    else:
        print(f"\n\033[1m\033[4m{txt}\033[0m")


# ─────────────────────────── 1. CLI tools ───────────────────────────
CLI_TOOLS = [
    ("Claude Code",     "claude",    ["--version"]),
    ("Codex CLI",       "codex",     ["--version"]),
    ("Copilot CLI",     "copilot",   ["--version"]),
    ("GitHub CLI",      "gh",        ["--version"]),
    ("Gemini CLI",      "gemini",    ["--version"]),
    ("Antigravity CLI", "agy",       ["--version"]),
    ("Cursor Agent",    "cursor-agent", ["--version"]),
    ("OpenCode",        "opencode",  ["--version"]),
    ("Pi",              "pi",        ["--version"]),
    ("Aider",           "aider",     ["--version"]),
    ("Goose",           "goose",     ["--version"]),
    ("Droid (Factory)", "droid",     ["--version"]),
    ("Warp",            "warp-cli",  ["--version"]),
    ("CodeRabbit",      "coderabbit", ["--version"]),
    ("Spec Kit",        "specify",   None),
    ("RTK",             "rtk",       ["--version"]),
    ("Agent Browser",   "agent-browser", ["--version"]),
    ("Agent Desktop",   "agent-desktop", ["--version"]),
    ("Herdr Core",      "hc",        ["--version"]),
    ("Herdr CLI",       "herdr",     ["--version"]),
    ("llama.cpp",       "llama-cli", ["--version"]),
    ("Azure Dev CLI",   "azd",       ["version"]),
    ("Node",            "node",      ["--version"]),
    ("Bun",             "bun",       ["--version"]),
    ("pnpm",            "pnpm",      ["--version"]),
]


def uv_tool_version(binary):
    """Version of a uv-installed tool with no --version flag (e.g. Spec Kit's `specify`)."""
    out = run(["uv", "tool", "list"], timeout=15) if shutil.which("uv") else None
    pkg = None
    for line in (out or "").splitlines():
        if not line.startswith("-"):
            pkg = line.split()
        elif pkg and line.strip("- ").strip() == binary:
            return pkg[1] if len(pkg) > 1 else None
    return None


def scan_clis():
    rows = []
    for name, binary, args in CLI_TOOLS:
        path = shutil.which(binary)
        if not path:
            continue
        if args is None:
            ver = uv_tool_version(binary) or "?"
        else:
            ver = first_line(run([binary] + args, timeout=15)) or "?"
            if re.search(r"\bnot (found|installed)\b", ver, re.I):
                continue    # an installer shim, e.g. VS Code's `copilot` before the CLI is installed
        ver = re.sub(r"^(" + re.escape(binary) + r"|version:)\s+", "", ver, flags=re.I)
        ver = re.sub(r"^version\s+(?=\d)", "", ver, flags=re.I)
        ver = re.sub(r"\s*\((build|commit) .*$", "", ver)
        rows.append([name, ver, path])
    table(["TOOL", "VERSION", "PATH"], rows, "CLI tools")
    return {r[0] for r in rows}


# ─────────────────────────── 2. desktop apps ───────────────────────────
APPS = [
    "Claude", "ChatGPT", "Codex", "Cursor", "Windsurf", "Visual Studio Code",
    "GitHub Copilot", "Zed", "Warp", "Antigravity", "Ollama", "LM Studio", "Herdr",
]


def app_version(app_path):
    try:
        with open(Path(app_path) / "Contents" / "Info.plist", "rb") as fh:
            pl = plistlib.load(fh)
        return pl.get("CFBundleShortVersionString") or pl.get("CFBundleVersion") or "?"
    except Exception:
        return "?"


def _app_pattern(name):
    """'Visual Studio Code' matches 'Microsoft Visual Studio Code (User)', 'Claude' matches
    'Claude' or 'AnthropicPBC.Claude' but not 'Claude Code'."""
    words = r"[\s._-]*".join(re.escape(w) for w in name.split())
    return re.compile(rf"(^|[\s.]){words}(\s*\(.*\))?$", re.I)


def _mac_apps():
    for root in (Path("/Applications"), H / "Applications"):
        for name in APPS:
            p = root / f"{name}.app"
            if p.is_dir():
                yield name, app_version(p), str(p)


def _windows_installed():
    """(display name, version, location) of installed programs: the Uninstall registry keys
    (per user and per machine) plus MSIX/Store packages, which are not listed there."""
    try:
        import winreg
    except ImportError:
        return
    keys = [(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")]
    for hive, path in keys:
        try:
            root = winreg.OpenKey(hive, path)
        except OSError:
            continue
        for i in range(winreg.QueryInfoKey(root)[0]):
            try:
                sub = winreg.OpenKey(root, winreg.EnumKey(root, i))
                values = {}
                for field in ("DisplayName", "DisplayVersion", "InstallLocation", "DisplayIcon"):
                    try:
                        values[field] = str(winreg.QueryValueEx(sub, field)[0])
                    except OSError:
                        values[field] = ""
                if values["DisplayName"]:
                    where = values["InstallLocation"] or values["DisplayIcon"].split(",")[0].strip('"')
                    yield values["DisplayName"], values["DisplayVersion"] or "?", where
            except OSError:
                continue
    if shutil.which("powershell"):
        out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                   "Get-AppxPackage | Select-Object Name,Version,InstallLocation | ConvertTo-Json -Compress"],
                  timeout=30, stdout_only=True)
        try:
            pkgs = json.loads(out or "[]")
        except Exception:
            pkgs = []
        for pkg in pkgs if isinstance(pkgs, list) else [pkgs]:
            yield pkg.get("Name") or "", pkg.get("Version") or "?", pkg.get("InstallLocation") or ""


def _linux_desktop_entries():
    """Name, version and file of every .desktop launcher (system, user, Flatpak, Snap)."""
    roots = [Path("/usr/share/applications"), Path("/usr/local/share/applications"),
             DATA_HOME / "applications", Path("/var/lib/flatpak/exports/share/applications"),
             DATA_HOME / "flatpak" / "exports" / "share" / "applications",
             Path("/var/lib/snapd/desktop/applications")]
    for root in roots:
        if not root.is_dir():
            continue
        for f in sorted(root.glob("*.desktop")):
            try:
                text = read_text(f)
            except Exception:
                continue
            name = re.search(r"^Name=(.+)$", text, re.M)
            ver = re.search(r"^X-AppImage-Version=(.+)$", text, re.M)
            if name:
                yield name.group(1).strip(), ver.group(1).strip() if ver else "?", str(f)


def scan_apps():
    rows, found = [], set()
    if IS_MAC:
        candidates = _mac_apps()
    else:
        entries = list(_windows_installed() if IS_WIN else _linux_desktop_entries())
        candidates = ((name, ver, where) for name in APPS
                      for label, ver, where in entries if _app_pattern(name).search(label))
    for name, ver, where in candidates:
        if name not in found:
            found.add(name)
            rows.append([name, ver, tilde(where) if where else "-"])
    table(["DESKTOP APP", "VERSION", "PATH"], rows, "Desktop apps")
    return found


# ─────────────────────────── 3. editor extensions ───────────────────────────
def scan_extensions():
    rows = []
    for label, binary in (("VS Code", "code"), ("Cursor", "cursor"), ("Windsurf", "windsurf")):
        if not shutil.which(binary):
            continue
        out = run([binary, "--list-extensions", "--show-versions"], timeout=25)
        if not out:
            continue
        for line in out.splitlines():
            if re.search(r"copilot|claude|codeium|continue|cline|roo|kilo|tabnine|augment", line, re.I):
                ext, _, ver = line.rpartition("@")
                rows.append([label, ext or line, ver])
    table(["EDITOR", "EXTENSION", "VERSION"], rows, "AI editor extensions")


# ─────────────────────────── 4. config dirs ───────────────────────────
CONFIG_DIRS = [
    (H / ".claude",  "Claude Code",   "claude"),
    (H / ".agents",  "Agent skills",  None),
    (H / ".codex",   "Codex CLI / Codex app", "codex"),
    (H / ".copilot", "Copilot CLI",   "copilot"),
    (H / ".cursor",  "Cursor",        None),
    (H / ".gemini",  "Gemini / Antigravity CLI", ("gemini", "agy")),
    (H / ".antigravity", "Antigravity", ("agy", "antigravity")),
    (H / ".coderabbit", "CodeRabbit", "coderabbit"),
    (H / ".aider",   "Aider",         "aider"),
    (H / ".opencode", "OpenCode",     "opencode"),
    (H / ".pi",      "Pi",            "pi"),
    (H / ".agent-browser", "Agent Browser", "agent-browser"),
    (DATA_HOME / "herdr-core", "Herdr Core", "hc"),
    (CONFIG_HOME / "herdr-core", "Herdr Core", "hc"),
    (CONFIG_HOME / "herdr", "Herdr CLI", "herdr"),
    (H / ".azd",     "Azure Dev CLI (azd)", "azd"),
    (CONFIG_HOME / "github-copilot", "Copilot (editor)", None),
    (LOCALAPPDATA / "github-copilot", "Copilot (editor)", None),
]


# Desktop apps that keep their data in a CLI's config directory.
CONFIG_DIR_APPS = {".codex": ("Codex",), ".gemini": ("Antigravity",), ".antigravity": ("Antigravity",)}


def scan_config_dirs(apps=frozenset()):
    rows = []
    for p, owner, binary in CONFIG_DIRS:
        if not p.exists():
            continue
        shown = tilde(p)
        orphan = ""
        binaries = (binary,) if isinstance(binary, str) else (binary or ())
        app_owned = any(a in apps for a in CONFIG_DIR_APPS.get(p.name, ()))
        if binaries and not app_owned and not any(shutil.which(b) for b in binaries):
            orphan = "no binary on PATH"
            names = " / ".join(binaries)
            findings.append(("WARN", "config", f"{shown} exists ({dir_size(p)}) but '{names}' is not installed",
                             f"{rm_cmd(shown)}   # if you no longer use {owner}"))
        rows.append([shown, owner, dir_size(p), orphan])
    table(["DIRECTORY", "OWNER", "SIZE", "NOTE"], rows, "Config directories")


# ─────────────────────────── 5. plugins ───────────────────────────
def scan_plugins():
    rows = []
    # Claude Code
    settings = load_json(H / ".claude" / "settings.json") or {}
    enabled = settings.get("enabledPlugins", {}) or {}
    cache = H / ".claude" / "plugins" / "cache"
    cached = {}
    if cache.is_dir():
        for mkt in sorted(p for p in cache.iterdir() if p.is_dir()):
            for plug in sorted(p for p in mkt.iterdir() if p.is_dir()):
                vers = sorted(v.name for v in plug.iterdir() if v.is_dir())
                cached[f"{plug.name}@{mkt.name}"] = vers
                is_on = enabled.get(f"{plug.name}@{mkt.name}", False)
                rows.append(["Claude Code", plug.name, mkt.name, ", ".join(vers),
                             "enabled" if is_on else "NOT enabled"])
                if len(vers) > 1:
                    findings.append(("INFO", "plugins",
                                     f"{plug.name} has {len(vers)} cached versions: {', '.join(vers)}",
                                     rm_cmd(f"~/.claude/plugins/cache/{mkt.name}/{plug.name}/<old-version>")))
                if not is_on:
                    findings.append(("INFO", "plugins", f"plugin '{plug.name}' is cached but not enabled",
                                     rm_cmd(f"~/.claude/plugins/cache/{mkt.name}/{plug.name}") + "   # or enable it"))
    for key in enabled:
        if key not in cached:
            findings.append(("WARN", "plugins", f"plugin '{key}' is enabled but has no cache directory",
                             "re-install it, or remove it from ~/.claude/settings.json enabledPlugins"))
    # marketplaces with nothing installed
    for mk in (settings.get("extraKnownMarketplaces", {}) or {}):
        if not any(k.endswith(f"@{mk}") for k in enabled):
            findings.append(("INFO", "plugins", f"marketplace '{mk}' is registered but nothing is installed from it",
                             f"remove '{mk}' from extraKnownMarketplaces in ~/.claude/settings.json"))
    # Codex
    ccache = H / ".codex" / "plugins" / "cache"
    if ccache.is_dir():
        for plug in sorted(p for p in ccache.iterdir() if p.is_dir()):
            rows.append(["Codex CLI", plug.name, "-", "-", dir_size(plug)])
    # Copilot
    cop = H / ".copilot" / "installed-plugins"
    if cop.is_dir():
        for mkt in sorted(p for p in cop.iterdir() if p.is_dir()):
            for plug in sorted(p for p in mkt.iterdir() if p.is_dir()):
                rows.append(["Copilot CLI", plug.name, mkt.name, "-", ""])
    # Azure Developer CLI extensions (e.g. microsoft.foundry and its azure.ai.* deps)
    for ext_id, ext in sorted(azd_installed_extensions().items()):
        rel = ext.get("path") or ""
        if rel and not (H / ".azd" / rel).exists():
            state = "binary missing"
            findings.append(("WARN", "plugins", f"azd extension '{ext_id}' is registered but its binary is missing",
                             f"azd extension uninstall {ext_id} && azd extension install {ext_id}"))
        else:
            state = "meta-package" if not rel else "installed"
        rows.append(["azd", ext_id, ext.get("source", "-"), ext.get("version", "?"), state])
    brand_cells(rows, 0, lambda h: HOST_BRAND.get(h, h))
    table(["HOST", "PLUGIN", "MARKETPLACE", "VERSIONS", "STATE"], rows, "Plugins")


# ─────────────────────────── 6. skills ───────────────────────────
def skill_dirs_in(root):
    if not root.is_dir():
        return []
    out = []
    for d in sorted(root.iterdir()):
        if d.name.startswith(".") or not d.is_dir():
            continue
        out.append(d)
    return out


def short_desc(text, maxlen=110):
    """First sentence of a description, trimmed to fit a table cell."""
    text = re.sub(r"\s+", " ", (text or "")).replace("**", "").strip().strip("\"'")
    if not text:
        return "-"
    text = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
    return text if len(text) <= maxlen else text[: maxlen - 1].rstrip() + "…"


def skill_description(skill_dir, full=False):
    """Read `description:` from SKILL.md frontmatter (plain, quoted, or `>`/`|` block)."""
    try:
        text = read_text(skill_dir / "SKILL.md").replace("\r\n", "\n")
    except Exception:
        return "-"
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return "-"
    lines = m.group(1).splitlines()
    for i, line in enumerate(lines):
        dm = re.match(r"^description:\s*(.*)$", line)
        if not dm:
            continue
        val = dm.group(1).strip()
        if val in ("", ">", ">-", "|", "|-"):
            block = []
            for nxt in lines[i + 1:]:
                if nxt and not nxt[0].isspace():
                    break
                block.append(nxt.strip())
            val = " ".join(block)
        return val if full else short_desc(val)
    return "-"


def skill_provider(name, skill_dir, scope):
    if scope.startswith("plugin "):
        plug = scope.split(" ", 1)[1].title()
        if plug in BRANDS:
            return plug
    text = f"{name} {short_desc(skill_description(skill_dir, full=True), maxlen=10**4)}".lower()
    return next((p for p, rx in SKILL_PROVIDERS if re.search(rx, text)), "-")


def copilot_disabled_skills():
    s = load_json(H / ".copilot" / "settings.json") or {}
    return set(s.get("disabledSkills", []) or [])


def scan_skills(cwd):
    rows = []
    disabled = copilot_disabled_skills()
    synced = {}        # claude.ai-synced skill name -> [paths across buckets]
    seen = {}          # name -> list of (scope, realpath)
    locations = [
        ("global ~/.agents", H / ".agents" / "skills"),
        ("global ~/.claude", H / ".claude" / "skills"),
        ("global ~/.pi", H / ".pi" / "agent" / "skills"),
    ]
    if cwd.resolve() != H.resolve():    # run from home, the "project" folders are the global ones
        locations += [(f"project {cwd.name}", cwd / ".agents" / "skills"),
                      (f"project {cwd.name}", cwd / ".claude" / "skills")]
    cache = H / ".claude" / "plugins" / "cache"
    if cache.is_dir():
        for mkt in sorted(p for p in cache.iterdir() if p.is_dir()):
            for plug in sorted(p for p in mkt.iterdir() if p.is_dir()):
                vers = sorted((v for v in plug.iterdir() if v.is_dir()), key=lambda x: x.name)
                if vers:
                    locations.append((f"plugin {plug.name}", vers[-1] / "skills"))

    lock = load_json(H / ".agents" / ".skill-lock.json") or {}
    locked_raw = lock.get("skills", {}) or {}
    # Lockfile keys are the skill's display name ("SVG Logo Designer"); the folder on disk
    # is its slug or the skillPath folder ("svg-logo-designer"). Re-key by folder name.
    agents_dirs = {d.name for d in skill_dirs_in(H / ".agents" / "skills")}
    locked = {}
    for key, val in locked_raw.items():
        val = val or {}
        cands = [key, re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-"),
                 Path(val.get("skillPath", "")).parent.name]
        locked[next((c for c in cands if c in agents_dirs), key)] = val

    for scope, root in locations:
        for d in skill_dirs_in(root):
            try:
                real = d.resolve()
            except Exception:
                real = d
            link = ""
            if is_link(d):
                try:
                    link = "-> " + tilde(link_target(d))
                except Exception:
                    link = "-> (link)"
            has_md = (real / "SKILL.md").is_file()
            # Folders like Claude Desktop's `synced/<bucket>/<skill>/SKILL.md` hold skills
            # one or two levels down; they are containers, not broken skills.
            nested = 0 if has_md else sum(
                1 for pat in ("*/SKILL.md", "*/*/SKILL.md") for _ in real.glob(pat))
            src_repo = (locked.get(d.name, {}) or {}).get("source", "") if ".agents" in str(root) else ""
            if link or has_md:
                note = link
            elif nested:
                note = f"container: {nested} nested skills"
            else:
                note = "NO SKILL.md"
            desc = skill_description(real) if has_md else "-"
            prov = skill_provider(d.name, real, scope) if has_md else "-"
            on = "-" if nested else ("☐" if d.name in disabled else "☑")
            if nested and d.name == "synced" and scope == "global ~/.claude":
                # Claude Desktop syncs claude.ai account skills into synced/<bucket>/<skill>/.
                for md in sorted(real.glob("*/*/SKILL.md")):
                    synced.setdefault(md.parent.name, []).append(md.parent)
                continue
            rows.append([on, scope, prov, d.name, desc, src_repo or "-", note])
            if nested:
                continue
            seen.setdefault(d.name, []).append((scope, real))
            if not has_md and not link:
                findings.append(("WARN", "skills", f"skill '{d.name}' in {scope} has no SKILL.md",
                                 rm_cmd(tilde(d))))

    agents_root = H / ".agents" / "skills"
    sync_dupes = []
    for name, paths in sorted(synced.items()):
        p = paths[0]
        note = f"in {len(paths)} sync buckets" if len(paths) > 1 else ""
        own = agents_root / name / "SKILL.md"
        if own.is_file() and own.resolve().parent in {x.resolve() for x in paths}:
            note = f"{note}; source of ~/.agents/{name} (symlink)" if note else f"source of ~/.agents/{name} (symlink)"
        elif own.is_file():
            same = own.read_bytes() == (p / "SKILL.md").read_bytes()
            dup = "duplicate of ~/.agents (" + ("identical" if same else "DIFFERENT version") + ")"
            note = f"{note}; {dup}" if note else dup
            sync_dupes.append(f"{name} ({'identical' if same else 'different'})")
        rows.append(["-", "claude.ai sync", skill_provider(name, p, "claude.ai sync"), name,
                     skill_description(p), "claude.ai", note])
    if sync_dupes:
        findings.append(("INFO", "skills",
                         f"claude.ai-synced skills also installed via skills.sh: {', '.join(sync_dupes)}. "
                         "Claude Desktop uses the synced copy, Claude Code and Copilot use ~/.agents",
                         "review: keep one - npx skills remove <name>, or turn the skill off at "
                         "claude.ai -> Settings -> Capabilities -> Skills"))

    # `npx skills` links ~/.claude/skills/<name> -> ~/.agents/skills/<name> so Claude Code
    # (which only reads ~/.claude/skills) sees the same single copy. Show those as a
    # CLAUDE column on the ~/.agents row instead of a second row.
    # Linked when ~/.claude/skills/<name> ends up at the same folder as ~/.agents/skills/<name>,
    # directly or because both point at one checkout (a plugin repo, a dev clone).
    def same_as_agents(name):
        a, c = H / ".agents" / "skills" / name, H / ".claude" / "skills" / name
        try:
            return a.is_dir() and c.is_dir() and a.resolve() == c.resolve()
        except OSError:
            return False
    is_agents_link = lambda r: r[1] == "global ~/.claude" and r[6].startswith("->") and same_as_agents(r[3])
    linked = {r[3] for r in rows if is_agents_link(r)}
    rows = [r for r in rows if not is_agents_link(r)]
    for r in rows:
        if r[1] == "global ~/.agents":
            claude = "☑" if r[3] in linked else "☐"
            if r[6].startswith("-> ~/.claude/skills/synced/"):
                lnk, r[6] = "🔗 claude.ai", "-> claude.ai sync (auto-updated by Claude Desktop)"
            else:
                lnk = "🔗 symlink" if r[3] in linked else "-"
        elif r[1] == "claude.ai sync":
            claude = "☑ Desktop"
            lnk = "copy" if "duplicate" in r[6] else ("🔗 source" if "source of" in r[6] else "-")
        else:
            claude = "☑" if ".claude" in r[1] or r[1].startswith("plugin ") else "-"
            lnk = "🔗 symlink" if r[6].startswith("->") else "-"
        r.insert(1, claude)
        r.insert(2, lnk)
    # columns: 0 COPILOT, 1 CLAUDE, 2 LINK, 3 SCOPE, 4 PROVIDER, 5 SKILL, 6 DESC, 7 SOURCE, 8 NOTE

    # Group a provider's skills together (Cloudflare under Cloudflare, …) and paint the
    # provider cell in its brand colour when it has more than one skill.
    sizes = {}
    for r in rows:
        if r[4] != "-":
            sizes.setdefault(r[4], set()).add(r[5])
    scope_order = {s: i for i, s in enumerate(dict.fromkeys(r[3] for r in rows))}
    grouped = lambda p: p != "-" and len(sizes.get(p, ())) > 1
    rows.sort(key=lambda r: (scope_order[r[3]], 0 if grouped(r[4]) else 1,
                             r[4] if grouped(r[4]) else "", r[5]))
    for r in rows:
        if grouped(r[4]):
            r[4] = Cell(r[4], r[4])
    table(["COPILOT", "CLAUDE", "LINK", "SCOPE", "PROVIDER", "SKILL", "DESCRIPTION", "SOURCE", "NOTE"],
          rows, "Skills")
    off = sorted(disabled & {r[5] for r in rows})
    if off:
        findings.append(("INFO", "skills", f"{len(off)} skill(s) disabled in Copilot CLI: {', '.join(off)}",
                         None))
    unlinked = sorted(r[5] for r in rows if r[3] == "global ~/.agents" and r[1] == "☐")
    if unlinked:
        findings.append(("INFO", "skills",
                         f"{len(unlinked)} ~/.agents skill(s) not visible to Claude Code: {', '.join(unlinked)}",
                         link_cmds(unlinked)))

    # A name in several scopes is only a DUPLICATE when the real paths differ.
    # Symlinks (how `npx skills` wires ~/.agents into ~/.claude) are not duplicates.
    for name, entries in sorted(seen.items()):
        reals = {str(r) for _, r in entries}
        if len(reals) < 2:
            continue
        scopes = [s for s, _ in entries]
        plugin_copy = next((r for s, r in entries if s.startswith("plugin")), None)
        if plugin_copy:
            others = [r for s, r in entries if not s.startswith("plugin")]
            drop = next((r for r in others if ".agents" in str(r)), others[0] if others else None)
            fix = f"{rm_cmd(tilde(drop))}   # plugin already provides it" if drop else None
            findings.append(("WARN", "skills",
                             f"'{name}' exists as a real copy in {len(reals)} places ({', '.join(scopes)}) "
                             f"- the plugin copy should win", fix))
        else:
            findings.append(("WARN", "skills",
                             f"'{name}' has {len(reals)} independent copies: {', '.join(scopes)}", None))

    if locked:
        on_disk = {d.name for d in skill_dirs_in(H / ".agents" / "skills")}
        ghosts = sorted(set(locked) - on_disk)
        # skills symlinked to a claude.ai-synced copy are updated by Claude Desktop, not skills.sh
        untracked = sorted(n for n in on_disk - set(locked)
                           if "/skills/synced/" not in tilde((H / ".agents" / "skills" / n).resolve()))
        if ghosts:
            findings.append(("WARN", "skills",
                             f"lockfile lists {len(ghosts)} skill(s) not on disk: {', '.join(ghosts)}",
                             "prune them from ~/.agents/.skill-lock.json"))
        if untracked:
            findings.append(("INFO", "skills",
                             f"{len(untracked)} local skill(s) not in the lockfile (not auto-updated): "
                             f"{', '.join(untracked)}", None))


# ─────────────────────────── 7. MCP servers ───────────────────────────
def mcp_target(v):
    if not isinstance(v, dict):
        return "?"
    return v.get("url") or v.get("command") or v.get("type") or "?"


# One-line purpose of well-known MCP servers, keyed by lowercase server name.
MCP_DESCRIPTIONS = {
    "figma": "Reads and edits Figma files: design context, screenshots, variables, Code Connect.",
    "context7": "Fetches current, version-specific library documentation and code examples.",
    "chrome-devtools": "Drives a Chrome browser via DevTools: navigate, click, screenshot, trace, audit.",
    "rive": "Local Rive editor bridge for building and inspecting Rive animations.",
    "guidelines": "Design-system guidelines gateway (MCP).",
    "computer-use": "Controls desktop apps through the macOS accessibility API.",
    "node_repl": "Persistent Node.js REPL the agent can run JavaScript in.",
    "playwright": "Browser automation through Playwright.",
    "github": "GitHub API: repos, issues, pull requests, Actions.",
    "sonarqube": "SonarQube code-quality issues and quality gates.",
    "sonarqube-cli": "SonarQube code-quality issues and quality gates.",
}


def mcp_description(name, v):
    if isinstance(v, dict) and v.get("description"):
        return short_desc(v["description"])
    known = MCP_DESCRIPTIONS.get(name.lower())
    if known:
        return known
    if isinstance(v, dict):
        return "Remote MCP server (HTTP)." if v.get("url") else "Local MCP server (stdio)."
    return "-"


def scan_mcp(cwd):
    rows = []
    by_name = {}

    def add(host, scope, name, target, v=None):
        rows.append([host, scope, name, mcp_description(name, v), str(target)[:58]])
        by_name.setdefault(name, []).append(f"{host}/{scope}")

    cj = load_json(H / ".claude.json") or {}
    for name, v in (cj.get("mcpServers", {}) or {}).items():
        add("Claude Code", "user", name, mcp_target(v), v)
    for proj, pv in (cj.get("projects", {}) or {}).items():
        for name, v in ((pv or {}).get("mcpServers", {}) or {}).items():
            add("Claude Code", f"project:{Path(proj).name}", name, mcp_target(v), v)
    for label, p in (("user-file", H / ".claude" / ".mcp.json"), ("project-file", cwd / ".mcp.json")):
        d = load_json(p) or {}
        for name, v in (d.get("mcpServers", d) or {}).items():
            if isinstance(v, dict):
                add("Claude Code", label, name, mcp_target(v), v)

    d = load_json(app_config_dir("Claude") / "claude_desktop_config.json") or {}
    for name, v in (d.get("mcpServers", {}) or {}).items():
        add("Claude Desktop", "user", name, mcp_target(v), v)

    for host, folder in (("VS Code", "Code"), ("VS Code Insiders", "Code - Insiders")):
        d = load_json(app_config_dir(folder) / "User" / "mcp.json", strip_comments=True) or {}
        for name, v in (d.get("servers", {}) or {}).items():
            add(host, "user", name, mcp_target(v), v)

    d = load_json(H / ".copilot" / "mcp-config.json", strip_comments=True) or {}
    for name, v in (d.get("mcpServers", d) or {}).items():
        if isinstance(v, dict):
            add("Copilot CLI", "user", name, mcp_target(v), v)

    d = load_json(H / ".cursor" / "mcp.json") or {}
    for name, v in (d.get("mcpServers", {}) or {}).items():
        add("Cursor", "user", name, mcp_target(v), v)

    toml = H / ".codex" / "config.toml"
    if toml.is_file():
        try:
            for m in re.finditer(r"^\[mcp_servers\.([^.\]]+)\]\s*$", read_text(toml), re.M):
                add("Codex CLI", "user", m.group(1), "(config.toml)")
        except Exception:
            pass

    brand_cells(rows, 0)
    table(["HOST", "SCOPE", "SERVER", "DESCRIPTION", "TARGET"], rows, "MCP servers")

    for name, scopes in by_name.items():
        cc = [s for s in scopes if s.startswith("Claude Code")]
        if len(cc) > 1:
            findings.append(("WARN", "mcp", f"MCP server '{name}' is defined {len(cc)}x for Claude Code: {', '.join(cc)}",
                             "keep user scope; drop the project-scope copy"))
    # unresolved env vars in MCP definitions
    for p in (H / ".claude.json", H / ".claude" / ".mcp.json", cwd / ".mcp.json",
              H / ".copilot" / "mcp-config.json"):
        try:
            raw = read_text(p)
        except Exception:
            continue
        for var in set(re.findall(r"\$\{([A-Z_][A-Z0-9_]*)\}", raw)):
            if not os.environ.get(var):
                findings.append(("WARN", "mcp", f"{Path(p).name} references ${{{var}}} but it is unset in this shell",
                                 f"{env_cmd(var)}   (that server will fail to authenticate)"))



# ─────────────────────────── 8. hooks ───────────────────────────
def scan_hooks(cwd):
    rows = []
    files = [
        ("Claude Code", "user", H / ".claude" / "settings.json"),
        ("Claude Code", "user-local", H / ".claude" / "settings.local.json"),
        ("Claude Code", "project", cwd / ".claude" / "settings.json"),
        ("Claude Code", "project-local", cwd / ".claude" / "settings.local.json"),
    ]
    any_hook = False
    for host, scope, p in files:
        d = load_json(p)
        if not d:
            continue
        hooks = d.get("hooks", {}) or {}
        for event, entries in hooks.items():
            if not entries:
                findings.append(("INFO", "hooks", f"{scope} settings has an empty '{event}' hook array",
                                 f"remove the empty '{event}' key from {p}"))
                continue
            for e in entries:
                for h in (e.get("hooks", []) or []):
                    any_hook = True
                    rows.append([host, scope, event, e.get("matcher", "*"),
                                 (h.get("command", "") or h.get("type", ""))[:52]])
    # git hooks managers
    for mgr, f in (("lefthook", cwd / "lefthook.yml"), ("husky", cwd / ".husky"),
                   ("pre-commit", cwd / ".pre-commit-config.yaml")):
        if f.exists():
            rows.append(["git", f"project:{cwd.name}", "pre-commit", mgr, str(f.name)])
    table(["HOST", "SCOPE", "EVENT", "MATCHER", "COMMAND"], rows, "Hooks")

    if shutil.which("rtk") and not any(("rtk" in r[4]) for r in rows):
        findings.append(("WARN", "hooks", "rtk is installed but no rtk hook is registered for Claude Code",
                         "rtk init --global --agent claude   (then restart Claude Code)"))


# ─────────────────────────── 9. ~/.agents detail ───────────────────────────
def scan_agents_dir():
    root = H / ".agents"
    if not root.is_dir():
        print("\n  ~/.agents does not exist")
        return
    rows = []
    for item in sorted(root.iterdir()):
        if item.name == "skills":
            n = len(skill_dirs_in(item))
            rows.append([item.name, "dir", f"{n} skills", dir_size(item)])
        elif item.is_dir():
            rows.append([item.name, "dir", "", dir_size(item)])
        else:
            rows.append([item.name, "file", f"{item.stat().st_size} B", ""])
    table(["ENTRY", "KIND", "CONTENTS", "SIZE"], rows, "~/.agents")


# ─────────────────────────── 9b. homebrew ───────────────────────────
# Packages worth surfacing in an agentic-tooling report.
BREW_RELEVANT = {
    "rtk", "agent-browser", "agent-desktop", "gh", "glab", "copilot", "copilot-cli", "node", "bun", "pnpm", "git", "ripgrep",
    "fd", "jq", "uv", "python", "deno", "ollama", "llama.cpp", "ggml",
    "azure-cli", "azd", "awscli", "gcloud", "maestro", "cmake", "openjdk", "ruby",
}


def scan_brew():
    if not shutil.which("brew"):
        return
    installed = run(["brew", "list", "--versions"], timeout=60)
    if not installed:
        return
    versions = {}
    for line in installed.splitlines():
        parts = line.split()
        if parts:
            versions[parts[0]] = " ".join(parts[1:])
    outdated = set()
    if not NO_NET:
        # stdout only: with nothing outdated, stderr holds warnings ("taps are not trusted")
        # that would otherwise be counted as package names.
        out = run(["brew", "outdated", "--quiet"], timeout=90, stdout_only=True)
        installed_short = {n.split("/")[-1] for n in versions}
        if out:
            outdated = {x.strip().split("/")[-1] for x in out.splitlines() if x.strip()} & installed_short

    rows = []
    for name in sorted(versions):
        short = name.split("/")[-1]
        if short not in BREW_RELEVANT and short not in outdated:
            continue
        rows.append([short, versions[name], "OUTDATED" if short in outdated else "current"])
    n_out = len(outdated)
    title = f"Homebrew packages  ({len(versions)} installed, {n_out} outdated)"
    table(["PACKAGE", "INSTALLED", "STATE"], rows, title)
    if n_out:
        findings.append(("INFO", "homebrew", f"{n_out} homebrew package(s) are outdated",
                         "brew upgrade   # all, or: brew upgrade <pkg>"))


# ─────────────────────────── 10. updates ───────────────────────────
def scan_updates():
    rows = []
    upd = load_json(H / ".claude" / ".last-update-result.json")
    if isinstance(upd, dict):
        rows.append(["Claude Code", "self-update", str(upd.get("status", upd))[:30], "claude update"])
    lock = load_json(H / ".agents" / ".skill-lock.json") or {}
    if lock.get("skills"):
        dates = sorted({(v or {}).get("updatedAt", "")[:10] for v in lock["skills"].values()})
        rows.append(["agent skills", f"{len(lock['skills'])} tracked",
                     f"last updated {dates[-1] if dates else '?'}", "npx skills update --global --yes"])
    rows.extend(herdr_update_rows())
    rows.extend(azd_update_rows())
    table(["SCOPE", "ITEM", "STATE", "COMMAND"], rows, "Updates available")


AZD_REGISTRY = "https://aka.ms/azd/extensions/registry"


def azd_installed_extensions():
    cfg = load_json(H / ".azd" / "config.json") or {}
    return ((cfg.get("extension") or {}).get("installed")) or {}


def azd_update_rows():
    """azd itself (its own update-check cache) and each installed extension vs the azd registry."""
    if not shutil.which("azd"):
        return []
    rows = []
    installed = re.search(r"(\d+\.\d+\.\d+)", run(["azd", "version"], timeout=15) or "")
    cached = load_json(H / ".azd" / "update-check.json") or {}
    if installed:
        rows.append(["azd", "Azure Dev CLI", _update_state(installed.group(1), cached.get("version")),
                     "winget upgrade microsoft.azd" if IS_WIN
                     else "curl -fsSL https://aka.ms/install-azd.sh | bash"])
    exts = azd_installed_extensions()
    if not exts:
        return rows
    latest = {}
    if not NO_NET:
        reg = fetch_json(AZD_REGISTRY, timeout=15) or {}
        for e in reg.get("extensions", []) or []:
            vers = [v.get("version") for v in e.get("versions", []) or [] if v.get("version")]
            if vers:
                latest[e.get("id")] = max(vers, key=vtuple)
    behind = []
    for ext_id, ext in sorted(exts.items()):
        state = _update_state(ext.get("version", "0"), latest.get(ext_id))
        if "->" in state:
            behind.append(ext_id)
        rows.append(["azd extension", ext_id, state, f"azd extension update {ext_id}"])
    if behind:
        findings.append(("INFO", "updates", f"{len(behind)} azd extension(s) behind: {', '.join(behind)}",
                         "azd extension update --all"))
    return rows


HERDR_RELEASES = "https://releases.herdr.dev"


def _update_state(installed, latest):
    if not latest:
        return "latest unknown" + (" (--no-net)" if NO_NET else "")
    if vtuple(installed) >= vtuple(latest):
        return f"current ({installed})"
    return f"{installed} -> {latest}"


def herdr_update_rows():
    """Herdr Core (hc) and the Herdr desktop app, checked against releases.herdr.dev."""
    rows = []
    if shutil.which("hc"):
        installed = re.sub(r"^hc\s+", "", first_line(run(["hc", "--version"])) or "?")
        latest = (fetch_json(f"{HERDR_RELEASES}/core/latest.json") or {}).get("version")
        rows.append(["Herdr Core", "hc", _update_state(installed, latest), "hc update"])
        if latest and vtuple(installed) < vtuple(latest):
            findings.append(("INFO", "herdr", f"Herdr Core {installed} is behind {latest}",
                             "hc update   # terminals keep running"))
    app = next((r / "Herdr.app" for r in (Path("/Applications"), H / "Applications")
                if (r / "Herdr.app").is_dir()), None)
    if app:
        installed = app_version(app)
        manifest = fetch_json(f"{HERDR_RELEASES}/app/latest.json") or {}
        latest = manifest.get("version")
        rows.append(["Herdr app", "desktop", _update_state(installed, latest), "update from inside Herdr"])
        if latest and vtuple(installed) < vtuple(latest):
            findings.append(("INFO", "herdr", f"Herdr app {installed} is behind {latest}",
                             "re-install Herdr.app or accept its in-app update (casks/apps may need a restart)"))
        core_min = manifest.get("core_min")
        hc_ver = re.sub(r"^hc\s+", "", first_line(run(["hc", "--version"])) or "") if shutil.which("hc") else ""
        if core_min and hc_ver and vtuple(hc_ver) < vtuple(core_min):
            findings.append(("WARN", "herdr", f"Herdr app needs core >= {core_min}, installed hc is {hc_ver}",
                             "hc update"))
    return rows


# ─────────────────────────── 11. RondoFlow ───────────────────────────
RONDOFLOW_KEY_DEPS = {
    "prisma", "@prisma/client", "@prisma/adapter-pg", "better-auth", "fastify",
    "socket.io", "next", "react", "@xyflow/react", "turbo", "typescript", "zod",
}


def find_rondoflow(cwd):
    """The RondoFlow checkout: cwd or a parent of it, else ~/Projects/rondoflow."""
    for d in [cwd, *cwd.parents, H / "Projects" / "rondoflow"]:
        pkg = load_json(d / "package.json") or {}
        if pkg.get("name") == "rondoflow" and (d / "packages" / "server").is_dir():
            return d, pkg
    return None, None


def git(root, *args, timeout=10):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def rondoflow_remote_state(root, head):
    """Compare HEAD with the upstream branch tip via `git ls-remote` (no fetch, no ref writes)."""
    upstream = git(root, "rev-parse", "--abbrev-ref", "@{u}")
    if not upstream or "/" not in upstream:
        return "no upstream branch", None
    if NO_NET:
        return f"{upstream}: not checked (--no-net)", None
    remote, branch = upstream.split("/", 1)
    out = git(root, "ls-remote", remote, f"refs/heads/{branch}", timeout=15)
    if not out:
        return f"{upstream}: unreachable", None
    tip = out.split()[0]
    if tip == head:
        return f"{upstream}: up to date", None
    known = git(root, "cat-file", "-e", f"{tip}^{{commit}}") is not None
    if known and git(root, "merge-base", "--is-ancestor", tip, head) is not None:
        return f"{upstream}: local is ahead", None
    return f"{upstream}: new commits ({tip[:7]})", chain("git pull", "npm install", "npm run db:migrate")


def rondoflow_outdated(root):
    """`npm outdated` across all workspaces, filtered to deps that matter for RondoFlow."""
    if NO_NET or not shutil.which("npm"):
        return []
    raw = run(["npm", "outdated", "--json", "-ws", "--include-workspace-root", "--prefix", str(root)], timeout=90)
    try:
        data = json.loads(raw or "{}")
    except Exception:
        return []
    rows = []
    for name, info in sorted(data.items()):
        for entry in (info if isinstance(info, list) else [info]):
            cur, latest = entry.get("current") or "-", entry.get("latest") or "?"
            if name not in RONDOFLOW_KEY_DEPS:
                continue
            if "-" in latest:
                state = "latest tag is a prerelease, stay"
            elif vtuple(latest)[:1] > vtuple(cur)[:1]:
                state = "MAJOR"
            else:
                state = "minor/patch"
            rows.append([name, cur, entry.get("wanted", "?"), latest,
                         (entry.get("dependent") or "").replace("@rondoflow/", ""), state])
    return rows


def scan_rondoflow(cwd):
    root, pkg = find_rondoflow(cwd)
    if not root:
        print(("\n_RondoFlow checkout not found_" if MD else "\n  RondoFlow checkout not found"))
        return
    head = git(root, "rev-parse", "HEAD") or ""
    dirty = git(root, "status", "--porcelain")
    remote, pull = rondoflow_remote_state(root, head)
    gen = root / "packages" / "server" / "src" / "generated" / "prisma" / "client.ts"
    rows = [
        ["checkout", str(root)],
        ["version", pkg.get("version", "?")],
        ["branch", f"{git(root, 'rev-parse', '--abbrev-ref', 'HEAD') or '?'} @ {head[:7]}"],
        ["working tree", f"{len(dirty.splitlines())} uncommitted path(s)" if dirty else "clean"],
        ["upstream", remote],
        ["prisma client", "generated" if gen.exists() else "MISSING"],
    ]
    table(["ITEM", "STATE"], rows, "RondoFlow")
    if pull:
        findings.append(("INFO", "rondoflow", "RondoFlow has new upstream commits", pull))
    if not gen.exists():
        findings.append(("WARN", "rondoflow", "Prisma client is not generated, the server will not start",
                         f"npm --prefix {root} run generate"))

    deps = rondoflow_outdated(root)
    title = "RondoFlow dependencies (outdated)" + ("  — skipped (--no-net)" if NO_NET else "")
    table(["PACKAGE", "CURRENT", "WANTED", "LATEST", "WORKSPACE", "STATE"], deps, title)
    majors = sorted({r[0] for r in deps if r[5] == "MAJOR"})
    minors = sorted({r[0] for r in deps if r[5] == "minor/patch"})
    if minors:
        findings.append(("INFO", "rondoflow", f"{len(minors)} RondoFlow dep(s) have minor/patch updates",
                         chain(f'cd "{root}"', f"npm update -ws --include-workspace-root {' '.join(minors)}")))
    if majors:
        findings.append(("INFO", "rondoflow", f"major updates for {', '.join(majors)}",
                         "review the upgrade guide first, then bump in the owning workspace (npm i -w <ws> <pkg>@<ver>)"))
    for r in deps:
        if r[5].startswith("latest tag is a prerelease"):
            findings.append(("WARN", "rondoflow", f"npm 'latest' for {r[0]} is a prerelease ({r[3]})",
                             f"keep {r[0]} pinned to a stable release, do not install @latest"))


# ─────────────────────────── main ───────────────────────────
def main():
    cwd = Path.cwd()
    host = platform.node() or "?"
    os_name = {"Darwin": "macOS"}.get(SYSTEM, SYSTEM) + f" {platform.release()}"
    if MD:
        print(f"# Agentic setup\n\n**host:** `{host}` \u00b7 **os:** {os_name} \u00b7 **cwd:** `{cwd}`")
    else:
        print("\033[1m" + "═" * 78 + "\033[0m")
        print("\033[1m  AGENTIC SETUP" + " " * 20 + f"host: {host}  ({os_name})\033[0m")
        print(f"\033[2m  cwd: {cwd}\033[0m")
        print("\033[1m" + "═" * 78 + "\033[0m")

    header("TOOLS")
    scan_clis()
    apps = scan_apps()
    scan_extensions()

    header("CONFIGURATION")
    scan_config_dirs(apps)
    scan_agents_dir()

    header("EXTENSIONS")
    scan_plugins()
    scan_skills(cwd)

    header("WIRING")
    scan_mcp(cwd)
    scan_hooks(cwd)

    header("MAINTENANCE")
    scan_brew()
    scan_updates()

    header("PROJECTS")
    scan_rondoflow(cwd)

    print()
    order = {"WARN": 0, "INFO": 1}
    findings.sort(key=lambda f: order.get(f[0], 9))
    if findings:
        rows = [[sev, area, msg] for sev, area, msg, _ in findings]
        table(["LEVEL", "AREA", "FINDING"], rows, f"Findings ({len(findings)})")
        cmds = [(msg, fix) for _, _, msg, fix in findings
                if fix and not fix.startswith(("keep ", "they ", "prune ", "re-install", "remove ", "export ", "setx ", "review "))]
        manual = [(msg, fix) for _, _, msg, fix in findings
                  if fix and fix.startswith(("keep ", "they ", "prune ", "re-install", "remove ", "export ", "setx ", "review "))]
        if cmds:
            if MD:
                print("\n**Run to fix**\n")
                print(f"```{SHELL_LANG}")
                for msg, fix in cmds:
                    print(f"# {msg[:72]}\n{fix}")
                print("```")
            else:
                print("\n\033[1mRun to fix\033[0m")
                for msg, fix in cmds:
                    print(f"  \033[2m# {msg[:72]}\033[0m\n  {fix}")
        if manual:
            if MD:
                print("\n**Needs a decision**\n")
                for msg, fix in manual:
                    print(f"- {msg} -> {fix}")
            else:
                print("\n\033[1mNeeds a decision\033[0m")
                for msg, fix in manual:
                    print(f"  \033[2m# {msg[:72]}\033[0m\n  {fix}")
    else:
        print(("**Findings**\n\n" if MD else "\033[1mFindings\033[0m\n  ") + "Nothing to flag — no duplication, drift, or orphaned config found.")
    print()


if __name__ == "__main__":
    main()

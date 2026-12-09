# mkv-tools

Plugin `mkv-tools` of the [depthark marketplace](../../README.md): work with MKV files without
re-encoding.

| Client | Install |
|---|---|
| Claude Code | `/plugin marketplace add depthark/marketplace` → `/plugin install mkv-tools@depthark` |
| GitHub Copilot CLI | `copilot plugin marketplace add depthark/marketplace` → `copilot plugin install mkv-tools@depthark` |
| Codex | `codex plugin marketplace add depthark/marketplace` → `codex plugin add mkv-tools@depthark` |
| Antigravity | `agy plugin install https://github.com/depthark/marketplace/tree/main/plugins/mkv-tools` |
| Skills only | `npx skills add depthark/marketplace --skill mkv-tracks --skill mkv-subtitle-translate` |

## What's inside

| Kind | Name | Use it for |
|---|---|---|
| Skill | `mkv-tracks` | Show the tracks in an MKV, remove the ones you don't want, pack external subtitles in, fix default/forced flags |
| Skill | `mkv-subtitle-translate` | Translate the English subtitles into Czech, Slovak or any other language **as a subtitler would**, then pack them back in, next to or instead of the English track |

Ask "what tracks does this mkv have?", "pack the subtitles into H:\Movies\Some Movie" or "translate the
subtitles of this episode into Czech".

`mkv-subtitle-translate` packs through `mkv-tracks`, so install the whole plugin rather than one skill.

**Requires:** Python 3.9+ (standard library only) and [MKVToolNix](https://mkvtoolnix.download/):

```sh
winget install MoritzBunkus.MKVToolNix   # Windows
sudo apt install mkvtoolnix              # Debian/Ubuntu
brew install mkvtoolnix                  # macOS
```

Streams are copied, never re-encoded. The original file is replaced only after the output has been checked.

## Your own defaults

Put house rules in `~/.config/mkv-tools/defaults.md` (plain Markdown, it stays on your computer), for
example "keep only the original-language audio", "always add Czech subtitles and make them default" or
"finished films go to `H:\Movies`". Both skills read it first; its rules replace the questions they answer.

## Run it without an agent

```sh
python skills/mkv-tracks/scripts/mkvtracks.py analyze "Movie.mkv"          # or a folder; --json for machine output
python skills/mkv-tracks/scripts/mkvtracks.py pack "Movie.mkv" \
  --drop 3,4 \
  --add "Movie.cz.srt::lang=cze;name=Czech;default" \
  --set "1::default=1" \
  --replace
python skills/mkv-subtitle-translate/scripts/subtrans.py extract "Movie.mkv"
```

`mkvtracks.py --help` and `subtrans.py --help` list every option.

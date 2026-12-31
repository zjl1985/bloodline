# bloodline

A modern line-editing layer for zsh, written in [Blood](https://github.com/anomalyco/blood).

One native binary and a zsh integration script provide syntax highlighting, inline
completion, selection, fuzzy history search, an asynchronous prompt and a plugin manager that reads
sheldon's `plugins.toml`.

It is inspired by [flyline](https://github.com/HalFrgrd/flyline), which does the same
for Bash by replacing readline. Bloodline keeps zsh's line editor (ZLE) and its
keymaps. One Blood worker serves highlighting and suggestions for each editing session.

> **Status:** early (0.1.0). Everything described below works, but the rough edges are
> still rough. See [Limitations](#limitations).

## Features

| Feature | What you get |
| --- | --- |
| Syntax highlighting | commands, builtins, aliases, reserved words, precommands, options, strings, expansions, globs, history expansion, redirections, comments and existing paths; a command word that is none of builtin, alias, function or PATH executable is marked as unknown; recomputed only when the buffer changes |
| Suggestions | the newest matching history entry, then shell names or literal arguments seen with the same command |
| Completion | Alt+/ opens zsh completion with case-insensitive and fuzzy matching, leaving normal Tab settings intact |
| Editing | paired brackets and quotes, selection wrapping and path-aware cursor movement |
| Fuzzy history | `^R` opens a full-screen picker over the shell history with fzf-style query syntax |
| Prompt | directory (with `~` and shortening), git branch and status counts, exit status, command duration and a clock |
| Plugin manager | sheldon-compatible `plugins.toml`: `github` / `gist` / `git` / `local` sources, `rev` / `tag` / `branch`, `dir`, `use`, `apply`, profiles and a lock file |

## Requirements

- zsh 5.3 or newer (developed against 5.9 on macOS)
- the Blood toolchain 0.0.28 to build from source
- `git`, for plugins that come from a repository

## Build

```sh
blood build --release --opt z -o ./bin/bloodline
```

Put the resulting binary on your `PATH`.

## Install

Add to `~/.zshrc`:

```zsh
eval "$(bloodline init zsh)"
eval "$(bloodline plugin source)"   # optional: loads the plugins from plugins.toml
```

The first line enables editing widgets, the `^R` picker and the prompt. Each
feature can be left out by setting `BLOODLINE_HIGHLIGHT`, `BLOODLINE_SUGGEST`,
`BLOODLINE_HISTORY` or `BLOODLINE_PROMPT` to `0` before the `eval`. `BLOODLINE_BIN` names
the binary if it is not called `bloodline`.

Bloodline uses `region_highlight` and `POSTDISPLAY`. Disable overlapping highlighters
and suggestion plugins. To keep Starship or another prompt, set
`BLOODLINE_PROMPT=0` before initialization. The built-in prompt then leaves
`PROMPT` and `RPROMPT` alone.

### Keys

| Key | Action |
| --- | --- |
| `→`, `^F` | accept the whole suggestion (plain forward-char without one) |
| `ctrl-→`, `alt-→`, `alt-f` | accept the next word of the suggestion |
| `Alt+/` | fuzzy completion with compinit, standard completion otherwise |
| `Alt+←`, `Alt+→` | move by path component or slash when no suggestion is being accepted |
| `Shift+←/→`, `Alt+Shift+←/→` | extend a selection by character or path component |
| `(`, `[`, `{`, single or double quote | pair at a word boundary or wrap a selection. Type the closer to step over it. Backspace removes an empty pair |
| `^R` | fuzzy history search: type to filter, `^N` / `^P` or the arrows to move, `Enter` to pick, `Esc` to cancel |

## Configuration

| Variable | Meaning |
| --- | --- |
| `BLOODLINE_HL_<KIND>` | colour of one token kind, e.g. `BLOODLINE_HL_COMMAND=fg=green,bold`. Kinds: `COMMAND BUILTIN ALIAS RESERVED PRECOMMAND ASSIGN OPTION LONG_OPTION QUOTED SUBST GLOB HISTORY PATH REDIR COMMENT UNKNOWN`. Set `BLOODLINE_HL_UNKNOWN` to an empty value to stop marking unknown commands |
| `BLOODLINE_COMPLETE` | set to `0` to disable token fallback and the Alt+/ widget |
| `BLOODLINE_PAIRS`, `BLOODLINE_SELECTION`, `BLOODLINE_MOVEMENT` | set individually to `0` before initialization to disable pairing, selection bindings or path navigation |
| `BLOODLINE_TRANSIENT` | set to `1` to replace the built-in prompt on submission with `BLOODLINE_FINAL_PROMPT` (default `❯ `) |
| `BLOODLINE_PROMPT_SYMBOL` | prompt symbol (default `❯`) |
| `BLOODLINE_PROMPT_DEPTH` | path components the prompt keeps (default `4`) |
| `BLOODLINE_PROMPT_GIT` | set to `0` to leave git state out of the prompt |
| `BLOODLINE_SUGGEST_TAIL` | how many in-memory history entries suggestions search (default `100`) |
| `BLOODLINE_HISTORY_TAIL` | how many in-memory history entries the picker takes (default `2000`) |
| `BLOODLINE_CONFIG_FILE`, `BLOODLINE_DATA_DIR`, `BLOODLINE_PROFILE` | plugin manager locations and profile |

## Plugin manager

The configuration is a sheldon `plugins.toml`:

```toml
shell = "zsh"

[plugins.zsh-autosuggestions]
github = "zsh-users/zsh-autosuggestions"

[plugins.zsh-completions]
github = "zsh-users/zsh-completions"
apply = ["fpath"]

[plugins.my-theme]
git = "https://example.com/theme.git"
tag = "v1.2.0"
use = ["*.zsh-theme"]
profiles = ["work"]
```

```sh
bloodline plugin init                 # create ~/.config/bloodline/plugins.toml
bloodline plugin add NAME --github OWNER/REPO [--apply source --apply fpath]
bloodline plugin remove NAME
bloodline plugin list
bloodline plugin info NAME
bloodline plugin lock                 # install what is missing, write the lock file
bloodline plugin update [NAME...]     # fetch the latest
bloodline plugin source               # print the zsh script
```

Plugins are cloned into `~/.local/share/bloodline/repos/<host>/<path>`; the lock file
lives next to them. `add` and `remove` edit the config in place and keep its comments.

If `~/.config/bloodline/plugins.toml` does not exist, bloodline reads
`~/.config/sheldon/plugins.toml` instead, so an existing sheldon setup keeps working
after `bloodline plugin lock`. `add` and `remove` then edit that file.

Supported: `github`, `gist`, `git` and `local` sources, `inline` plugins (shell code that
is evaluated as it is), `proto`, `rev` / `tag` / `branch`, `dir`, `use`, `apply` (`source`,
`PATH`, `path`, `fpath`, `defer`), `profiles`, the global `match` and `apply` defaults.

`defer` sources each file with `zsh-defer -m -p -r`, so the
[zsh-defer](https://github.com/romkatv/zsh-defer) plugin has to be loaded first.

Not supported yet: `remote` sources, `hooks`, and custom templates. A plugin that uses
one of them is reported and skipped, or its template is, and everything else still loads.

## Commands

```
bloodline init zsh              print the zsh integration script
bloodline highlight [text]      print region_highlight entries for a command line
bloodline suggest [text]        print the best history continuation for a prefix
bloodline history               fuzzy history search; prints the selected command
bloodline prompt left|right|both  print either prompt or a NUL-delimited pair
bloodline plugin <subcommand>   manage zsh plugins
bloodline version               print the version
bloodline help                  print this list
```

Every command takes `--help`.

## How it works

- **Highlighting and suggestions** share one worker per ZLE line. At line start,
  zsh sends recent commands once and the worker reads a snapshot of the history
  file. Each changed buffer makes one round trip over pipes. The reply contains
  both the suggestion and highlight spans. Cursor motion reuses the last reply.
  The worker exits at line finish or EOF. A new line picks up changes to the
  directory, environment and shell names. If another coprocess owns the pipes
  or `zsh/stat` is unavailable, ZLE keeps editing without these two features.
- **The picker** is a full-screen terminal UI. The widget hands it the shell's in-memory
  history (so commands from the current session are searchable) in front of `$HISTFILE`.
- **Completion** learns up to 512 plain words from recent commands. For example,
  after `git diff --stat`, typing `git show --st` can suggest `at`. This fallback
  skips quoted or compound expressions. The separate Alt+/ widget calls zsh's
  completion system only on request. It never initializes compinit itself.
- **The prompt** shows a short directory prompt immediately. A single background
  `bloodline prompt both` process computes both sides and ZLE refreshes them when
  ready. Closing the descriptor at line finish discards late responses. Git
  gets 400 ms per attempt, with one retry excluding untracked files.
- **The highlighter** is a lexer for the command line, not a full zsh parser. It knows
  quotes, expansions, globs, history expansion, redirections, assignments, reserved
  words, precommands, builtins and aliases (passed in from the shell). To tell a typo from
  a command it also gets the shell's builtin and function names and looks the rest up
  on `PATH`.

## Resource limits

- Suggestions and the picker read up to the last 512 KiB of a regular history
  file. Older commands remain in the file. The picker takes up to 8,192 entries
  each from disk and the current shell, with a 512 KiB limit on the shell input.
  Standalone highlight and suggest commands accept up to 512 KiB on stdin.
- The editor accepts up to 1,024 recent commands (128 KiB total, 16 KiB per
  command). It skips highlighting and suggestions on buffers above 16 KiB or
  containing NUL, and suppresses suggestions longer than 4 KiB. ZLE still
  accepts the full input.
- Run `python3 tests/interactive.py` after the release build. It checks the
  complete binary against 2 MiB and the worker against 16 MiB peak RSS with
  a 128 MiB sparse history file, then measures PTY latency across three lines.
  These are regression budgets for the tested workload, not OS memory limits.
  RSS excludes zsh, the picker, plugins and external commands.
- To time a trusted local configuration, use
  `python3 tests/interactive.py --zshrc ~/.zshrc ./bin/bloodline`. This mode
  sources the specified file inside a PTY and cancels each test line with Ctrl+C.
  It expects bracketed paste and highlighting to be enabled. The timer starts
  after ZLE signals readiness and stops at the last output byte for each key.

## Limitations

- The picker shows one line per entry and does not highlight matched characters.
- Here-documents, `case` patterns and `for` loops are only approximated by the highlighter.
- Two plugins that point at the same repository share one clone (keyed by host and
  path), so pinning them to different revisions does not work.
- flyline features that bloodline does not have yet: agent mode, completion synthesis,
  tooltips, mouse support in the line editor, and prompt animations.

## Development

```sh
blood check
blood test
blood lint
blood build --release --opt z -o ./bin/bloodline
python3 tests/interactive.py
python3 tests/widgets.py
```

The package is `main.blood` plus one module per feature in `src/`, each with a
`*_tests.blood` sibling. `blood guide` and `blood guide std` document the language and
its standard library.

## Credits

Inspired by [flyline](https://github.com/HalFrgrd/flyline) by HalFrgrd. Built on Blood's
`tui`, `terminal`, `fuzzy` and `toml` packages.

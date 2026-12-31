# bloodline

A modern line-editing layer for zsh, written in [Blood](https://github.com/anomalyco/blood).

One native binary plus a thin zsh script gives you syntax highlighting, history
suggestions, fuzzy history search, a prompt, and a plugin manager that reads
sheldon's `plugins.toml`.

It is inspired by [flyline](https://github.com/HalFrgrd/flyline), which does the same
for Bash by replacing readline. zsh's line editor (ZLE) has no equivalent hook, so
bloodline runs out of process: zsh widgets call the binary for the heavy lifting.

> **Status:** early (0.1.0). Everything described below works, but the rough edges are
> still rough. See [Limitations](#limitations).

## Features

| Feature | What you get |
| --- | --- |
| Syntax highlighting | commands, builtins, aliases, reserved words, precommands, options, strings, expansions, globs, history expansion, redirections, comments and existing paths; a command word that is none of builtin, alias, function or PATH executable is marked as unknown; recomputed only when the buffer changes |
| Suggestions | the most recent history entry that starts with what you typed, shown after the cursor |
| Fuzzy history | `^R` opens a full-screen picker over the shell history with fzf-style query syntax |
| Prompt | directory (with `~` and shortening), git branch and status counts, exit status, command duration and a clock |
| Plugin manager | sheldon-compatible `plugins.toml`: `github` / `gist` / `git` / `local` sources, `rev` / `tag` / `branch`, `dir`, `use`, `apply`, profiles and a lock file |

## Requirements

- zsh 5.3 or newer (developed against 5.9 on macOS)
- the Blood toolchain 0.0.28 to build from source
- `git`, for plugins that come from a repository

## Build

```sh
blood build -o ./bin/bloodline
```

Put the resulting binary on your `PATH`.

## Install

Add to `~/.zshrc`:

```zsh
eval "$(bloodline init zsh)"
eval "$(bloodline plugin source)"   # optional: loads the plugins from plugins.toml
```

The first line turns on highlighting, suggestions, the `^R` picker and the prompt. Each
feature can be left out by setting `BLOODLINE_HIGHLIGHT`, `BLOODLINE_SUGGEST`,
`BLOODLINE_HISTORY` or `BLOODLINE_PROMPT` to `0` before the `eval`. `BLOODLINE_BIN` names
the binary if it is not called `bloodline`.

bloodline owns `region_highlight`, `POSTDISPLAY`, `PROMPT` and `RPROMPT`, so do not load
zsh-syntax-highlighting, zsh-autosuggestions or another prompt alongside it.

### Keys

| Key | Action |
| --- | --- |
| `→`, `^F` | accept the whole suggestion (plain forward-char without one) |
| `ctrl-→`, `alt-→`, `alt-f` | accept the next word of the suggestion |
| `^R` | fuzzy history search: type to filter, `^N` / `^P` or the arrows to move, `Enter` to pick, `Esc` to cancel |

## Configuration

| Variable | Meaning |
| --- | --- |
| `BLOODLINE_HL_<KIND>` | colour of one token kind, e.g. `BLOODLINE_HL_COMMAND=fg=green,bold`. Kinds: `COMMAND BUILTIN ALIAS RESERVED PRECOMMAND ASSIGN OPTION LONG_OPTION QUOTED SUBST GLOB HISTORY PATH REDIR COMMENT UNKNOWN`. Set `BLOODLINE_HL_UNKNOWN` to an empty value to stop marking unknown commands |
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
bloodline prompt left|right     print the left or right prompt
bloodline plugin <subcommand>   manage zsh plugins
bloodline version               print the version
bloodline help                  print this list
```

Every command takes `--help`.

## How it works

- **Highlighting and suggestions** run in a `zle-line-pre-redraw` widget. When the buffer
  changes, zsh calls the binary once for the highlight spans and once for a suggestion;
  a call takes a couple of milliseconds.
- **The picker** is a full-screen terminal UI. The widget hands it the shell's in-memory
  history (so commands from the current session are searchable) in front of `$HISTFILE`.
- **The prompt** is computed by `bloodline prompt` from a `precmd` hook. Git state comes
  from `git status --porcelain=v2` with a 400 ms timeout; if that is too slow, the prompt
  falls back to a status without untracked files.
- **The highlighter** is a lexer for the command line, not a full zsh parser. It knows
  quotes, expansions, globs, history expansion, redirections, assignments, reserved
  words, precommands, builtins and aliases (passed in from the shell). To tell a typo from
  a command it also gets the shell's builtin and function names and looks the rest up
  on `PATH`.

## Limitations

- The picker shows one line per entry and does not highlight matched characters.
- Here-documents, `case` patterns and `for` loops are only approximated by the highlighter.
- The prompt runs `git status` synchronously.
- Two plugins that point at the same repository share one clone (keyed by host and
  path), so pinning them to different revisions does not work.
- flyline features that bloodline does not have yet: agent mode, completion synthesis,
  tooltips, mouse support in the line editor, prompt animations and transient prompts.

## Development

```sh
blood check
blood test
blood lint
```

The package is `main.blood` plus one module per feature in `src/`, each with a
`*_tests.blood` sibling. `blood guide` and `blood guide std` document the language and
its standard library.

## Credits

Inspired by [flyline](https://github.com/HalFrgrd/flyline) by HalFrgrd. Built on Blood's
`tui`, `terminal`, `fuzzy` and `toml` packages.

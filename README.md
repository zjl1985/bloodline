# bloodline

[Editor settings](docs/editor.md) · [Example .zshrc](examples/bloodline.zsh)

A line editor for zsh inspired by [Flyline](https://github.com/HalFrgrd/flyline).
One native [Blood](https://github.com/anomalyco/blood) binary provides a ZLE
integration, history picker, completion engine, asynchronous prompt and plugin
manager for sheldon's `plugins.toml`. It uses zsh's parser and keymaps and has no
agent or model dependency.

## Build and enable

Use zsh 5.3 or newer and Blood 0.0.28. This checkout was tested with zsh 5.9 on
macOS. Git plugins require `git`, remote file plugins require `curl`, and Atuin
import uses `sqlite3`. [Flycomp](https://github.com/HalFrgrd/flycomp) is optional.

```sh
blood build --release --opt z -o ./bin/bloodline
```

Try the integration from this checkout in a clean interactive shell.

```zsh
zsh -f
eval "$(./bin/bloodline init zsh)"
bloodline run-tutorial
```

For regular use, put `bin/bloodline` on `PATH` and add the following to `~/.zshrc`.
Load `compinit` first if you already use it.

```zsh
eval "$(bloodline init zsh)"
# Faster startup (writes and zcompiles a hashed cache file):
# eval "$(bloodline init zsh --cache)"
# Optional, after bloodline plugin lock
# eval "$(bloodline plugin source)"
```

**Mouse capture defaults to smart mode.** Scroll or click above the input to
release capture. Typing or returning focus resumes it. Use `bloodline mouse
--mode disabled` to leave selection to the terminal.

Run `bloodline settings --all` to see the active configuration. Add your
configuration commands after the `eval` to keep them across sessions. Set
`BLOODLINE_TAB=0` **before** initialization to keep zsh's own Tab binding,
or `BLOODLINE_PROMPT=0` to keep an existing prompt.

## Everyday controls

| Input | Result |
| --- | --- |
| Right, End, Ctrl+F | Accept an inline suggestion at the end of a line |
| Ctrl+Right, Alt+F | Accept a whitespace-delimited word |
| Alt+Right, Alt+Left | Accept part of a suggestion or move across a path component |
| Tab, Shift+Tab | Browse candidates forward and back. Shift+Tab on a closed menu requests synthesis |
| Enter, Escape | Accept a selected preview for editing or discard it |
| Ctrl+Enter, Alt+A | Insert all displayed candidates |
| Alt+/ | Use the separate native fuzzy completion widget |
| Ctrl+R, Alt+R | Search command history or drafts cancelled with Ctrl+C |
| Up, Down | Recall prefix matches, move within a multiline buffer or navigate a menu |
| Shift+arrows, Ctrl+Shift+arrows, Alt+Shift+arrows | Extend selection by character, word or path component |
| Brackets and quotes | Insert a pair, wrap the selection or step over an automatically inserted closer |
| Backspace | Delete the selection or an empty pair |
| Left at column zero | Select a directory. Use Left/Right, Home/End, Enter or Escape |
| Shift+Enter | Insert a newline |
| Alt+T | Describe a command, parameter, option or file under the cursor |
| Click, drag, double or triple click | Place the cursor, select a range, a word or a line |
| Right click | Copy, cut, paste, select all, undo, redo or open the tutorial |
| Escape with no overlay | Toggle mouse capture |

Terminal support determines which modified keys reach zsh. Use `bloodline key
--debug` and `bloodline key list Right` to inspect the current bindings.

## Features

- **Suggestions and completion.** Recent history takes precedence over learned
  literal arguments and ghost text. Completions include registered shell
  functions, nested commands, aliases, parameters, local hosts, usernames, paths
  and Git references. The menu supports fuzzy path segments, glob and extglob
  previews, `LS_COLORS`, file ages, Git timestamps and animated descriptions.
- **Completion synthesis.** For commands without a registered completion, Tab
  can offer to generate a JSON cache. Confirm only for programs you trust.
  Generation can invoke the program's `--help`. To avoid running the program,
  use `bloodline complete generate --stdin NAME < help.txt` or
  `--engine builtin --strategy man-page`.
- **History.** The fuzzy picker highlights matches, previews multiline
  commands and shows optional metadata. The default backend reads zsh history.
  A shared JSONL journal supports directory-aware suggestions, synchronization
  across terminals and import from zsh, Bash, JSONL and Atuin.
- **Prompts.** The default prompt shows the working directory, Git state,
  exit status, command duration and a clock. Customize left, right, fill,
  ruler, continuation and final prompts. Widgets include background commands,
  animations, copy buttons, mouse and leader indicators and command duration.
- **Editing and appearance.** Highlight commands, typos, assignments, paths,
  quoted text, substitutions, parameters, options, redirections, comments,
  matching brackets and compound shell constructs. Choose from six colour themes,
  native or animated cursors, and optional Matrix rain. Bind actions to
  contexts, chain them into macros or hand the buffer to a third-party widget.
- **Terminal integration.** Configure SGR mouse events, focus tracking, CSI-u
  keys and OSC 133/633 shell markers. Clipboard copy uses OSC 52 and needs
  terminal permission. Paste uses `pbpaste`, `wl-paste`, `xclip` or the cut buffer.

See [the editor reference](docs/editor.md) for switches, shortcut syntax,
prompt examples and shell integration details.

## Commands

```text
bloodline init zsh                  print the integration script
bloodline highlight [text]          print ZLE highlighting spans
bloodline suggest [text]            print a history continuation
bloodline complete <subcommand>     inspect or generate completions
bloodline history                   search history in a terminal
bloodline history import PATH       import commands into the JSONL journal
bloodline history list --json       print recent journal entries
bloodline prompt left|right|both    print a prompt or two NUL-delimited halves
bloodline plugin <subcommand>       manage plugins
bloodline time [--format FORMAT]    print epoch nanoseconds or local time
bloodline changelog                 show changes in this build
bloodline upgrade                   show the source upgrade steps
bloodline version                   print the version
bloodline help [COMMAND]            print general or command-specific help
```

The function installed by `init zsh` handles `editor`, `suggestions`, `key`,
`create-prompt-widget`, `set-style`, `set-cursor`, `mouse`, `settings`, `perf`,
`log` and `run-tutorial`. Other commands delegate to the binary.

## Plugin manager

The manager reads a [sheldon configuration](https://sheldon.cli.rs/Configuration.html).

```toml
shell = "zsh"

[plugins.zsh-completions]
github = "zsh-users/zsh-completions"
apply = ["fpath"]

[plugins.my-theme]
git = "https://example.org/theme.git"
tag = "v1.2.0"
use = ["*.zsh-theme"]
profiles = ["work"]
```

```sh
bloodline plugin init
bloodline plugin add NAME --github OWNER/REPO --apply source
bloodline plugin remove NAME
bloodline plugin list
bloodline plugin info NAME
bloodline plugin lock
bloodline plugin update [NAME...]
bloodline plugin source
```

Bloodline reads `~/.config/bloodline/plugins.toml` or, if absent,
`~/.config/sheldon/plugins.toml`. Add and remove edit that same file and retain
its comments. Unpinned repositories live under
`~/.local/share/bloodline/repos/<host>/<path>`.

Sources include `github`, `gist`, `git`, `local`, `inline` and `remote`. Options include
`proto`, `rev` / `tag` / `branch`, `dir`, `use`, `apply`, `profiles`, hooks and global
`match` and `apply` defaults. Built-in templates are `source`, `PATH`, `path`,
`fpath` and `defer`. The last one requires [zsh-defer](https://github.com/romkatv/zsh-defer)
to be loaded first.


Pinned branches, tags and revisions use separate directories under `pinned/`.
Run `bloodline plugin lock` after upgrading an older pinned checkout. Remote
files are downloaded only by lock/update and kept under `remotes/`. Source
checks each remote file against the SHA-256 recorded in the active profile's
lock file. Review plugin URLs, hook code and templates before sourcing them.

```toml
[plugins.example]
remote = "https://example.org/example.zsh"
apply = ["load"]

[plugins.example.hooks]
pre = "export EXAMPLE_LOADING=1"
post = "unset EXAMPLE_LOADING"

[templates]
load = '''{{ hooks?.pre | nl }}{% for file in files %}source "{{ file }}"
{% endfor %}{{ hooks?.post | nl }}'''
```

Source and defer apply `pre` and `post` automatically. A custom template can
override a built-in or use its own name. It can reference `name`, `dir`,
`files`, `inline` and `hooks.KEY`. It supports file loops, `loop.index` and
`loop.index0`, `if`/`else` on hooks, files and `loop.first`/`loop.last`, plus
the `nl`, `quote`, `trim` and `lower` filters. Shell filenames are quoted in
their template context. Invalid expressions stop script generation.

Set `BLOODLINE_CONFIG_FILE`, `BLOODLINE_DATA_DIR` or `BLOODLINE_PROFILE` to
override the plugin config, data directory or profile.

## How the editor works

One Blood worker per ZLE line handles highlighting and history suggestions.
Recent entries are sent once, with only shell names sent for command and
variable recognition. Cursor movement reuses cached spans and bracket offsets.
The worker checks whether a shared journal changed before each new query.
If another program owns the coprocess pipes or `zsh/stat` is missing, ZLE
continues without that worker.

Automatic suggestions start after 120 ms without a buffer change. Native
completion runs in a subshell with its completion parameters in scope. Menu
results, Git status and custom widgets use separate file descriptors. ZLE
unregisters them when a query becomes obsolete or a line ends. Animation
ticks pause while ZLE waits for the rest of a key sequence. The built-in
prompt starts with a short path while Git runs, with a 400 ms budget per
attempt and one retry excluding untracked files.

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
  RSS excludes zsh, the picker, plugins and external commands. The benchmark
  also reports first prompt time and measures hover updates over 210 files.
- If the editing worker stops responding, Bloodline retries on the next
  nonempty edit, at most once per line. A new prompt resets this allowance.
- To time a trusted local configuration, use
  `python3 tests/interactive.py --zshrc ~/.zshrc ./bin/bloodline`. This mode
  sources the specified file inside a PTY and cancels each test line with Ctrl+C.
  It expects bracketed paste and highlighting to be enabled. The timer starts
  after ZLE signals readiness and stops at the last output byte for each key.


- The menu shows up to 256 choices. One path search examines up to 256
  directories and 32,768 entries. Synthetic caches are limited to 2 MiB each.
  Remote plugins are limited to 8 MiB of UTF-8 text. Bulk history import takes
  up to 64 MiB of source text or SQLite query output and an existing journal
  of up to 64 MiB.

## Compatibility notes

- The highlighter is a lexer. It understands common here-documents, loop
  headers, case patterns, globs and substitutions. Zsh decides whether to
  run the line or prompt for a continuation.
- ZLE owns terminal input. Animated previews use standard ZLE highlighting
  when a token would wrap across terminal rows. Matrix rain occupies the
  message area below the prompt to protect previous output.
- Mouse positioning uses terminal cursor reports. In a terminal that omits
  reports, the first click anchors the input row. `Alt+T` and keyboard folder
  navigation work without mouse capture.
- The template interpreter implements the source-generation constructs
  listed above. Arbitrary external template functions are unsupported.
- Bloodline deliberately omits Flyline's agent commands and model integration.

## Development

```sh
blood check
blood test
blood lint
blood build --release --opt z -o ./bin/bloodline
python3 tests/commands.py
python3 tests/widgets.py
python3 tests/features.py
python3 tests/interactive.py
python3 tests/plugins.py
```

The PTY tests use isolated zsh sessions. The plugin suite uses a temporary
Git repository and a loopback HTTP server. No test needs an external service.
`main.blood` and the modules in `src/` build into the binary. The `zsh_*.blood`
modules contain the script sections emitted by `init zsh`. Use `blood guide`,
`blood guide std` and `blood guide list` to explore the language and libraries.

## Credits

Inspired by [Flyline](https://github.com/HalFrgrd/flyline) by HalFrgrd.
Built with Blood's `tui`, `terminal`, `fuzzy` and `toml` packages.

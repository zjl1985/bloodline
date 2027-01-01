# Editor reference

Use `eval "$(bloodline init zsh)"` once from interactive zsh. The generated
script uses the executable that printed it. Use `BLOODLINE_BIN` to override
that path. Run `bloodline help COMMAND` or press Tab after `bloodline `
to explore session commands.

## Before initialization

| Variable | Default | Effect |
| --- | --- | --- |
| `BLOODLINE_HIGHLIGHT` | 1 | Syntax colours, parameter lookup and matching delimiters |
| `BLOODLINE_SUGGEST` | 1 | Worker history and learned-word suggestions |
| `BLOODLINE_COMPLETE` | 1 | Automatic candidates, Tab, Shift+Tab, Alt+/ and word fallback |
| `BLOODLINE_TAB` | 1 | Set to 0 to keep the existing Tab binding and disable automatic menus |
| `BLOODLINE_HISTORY` | 1 | History bindings, prefix recall and optional journal recording |
| `BLOODLINE_PROMPT` | 1 | Prompt and custom prompt widgets. Set to 0 for Starship or another theme |
| `BLOODLINE_SELECTION`, `BLOODLINE_PAIRS`, `BLOODLINE_MOVEMENT` | 1 | Selection, paired insertion and component movement respectively |
| `BLOODLINE_COMMAND` | 1 | Install the `bloodline` session function |
| `BLOODLINE_HOVER` | 1 | Set to 0 to track clicks and drags only. Alt+T still shows tooltips |
| `BLOODLINE_MOUSE` | smart | `smart`, `simple`, `disabled` or `0` |
| `BLOODLINE_AUTO_SUGGEST`, `BLOODLINE_AUTO_INLINE` | 1 | Automatic popup and automatic ghost completion |
| `BLOODLINE_ANIMATIONS`, `BLOODLINE_EXTENDED_KEYS` | 1 | Animation and keyboard protocol negotiation |
| `BLOODLINE_SHELL_INTEGRATION` | full | `full`, `only-prompt-pos` or `none` |
| `BLOODLINE_SUGGEST_TAIL`, `BLOODLINE_HISTORY_TAIL` | 100, 2000 | In-memory entries used for suggestions and history |
| `BLOODLINE_HISTORY_BACKEND` | zsh | `zsh` or `jsonl` |
| `BLOODLINE_HISTORY_JSONL` | `$XDG_DATA_HOME/bloodline/history.jsonl` | Journal location |
| `BLOODLINE_COMPLETION_DIR` | `$XDG_CACHE_HOME/bloodline/completions` | Generated JSON completion caches |

The data and cache base directories default to `~/.local/share` and `~/.cache`.
On zsh 5.9 and later Bloodline tags its own highlights with `memo=bloodline`.
Only one plugin should own `POSTDISPLAY`.

## Suggestions and completion

```zsh
bloodline suggestions --auto-suggest true --auto-suggest-inline true
bloodline suggestions --inline-preview true --num-suggestion-rows 8
bloodline suggestions set-fuzzy-mode folder-prefixes
bloodline suggestions --sort-order mtime --git-ref-mtime true
bloodline editor --auto-close-chars true --select-with-mouse true
bloodline editor --show-inline-history true --show-inline-history-metadata true
```

- For ghost text alone set `--auto-suggest false --auto-suggest-inline true`.
  Set both to false for explicit Tab completion only. History is separate.
- `all` enables fuzzy matches everywhere. `folder-prefixes` restricts folders
  to prefixes. `none` uses case-insensitive prefixes. `alphabetical` and `mtime`
  break ties between equal match scores.
- The default `--sort-order adaptive` remembers up to 64 individual menu
  picks in this shell. For the same command context it favors prefix matches
  you use often, recent picks and picks made in the current directory.
  Exact matches stay first. Bulk inserts and variable names are excluded.
  Set `--sort-order mtime` or `--sort-order alphabetical` to bypass learning.
- The automatic popup sizes its columns to the results, aligns descriptions
  on the right and reduces its height near the bottom of the terminal.
  It stays below the input to keep previous command output intact.
  Hover updates only the changed rows when the geometry is stable.
  Wrapped input and animated descriptions use a full redraw.
- Typing within a path dropdown starts a new lookup without a debounce.
  While it runs, the old frame can remain visible for up to about 100 ms.
  Its entries cannot be accepted. Long paths keep both ends visible.
- An executable, alias, function or builtin already recognized by zsh
  keeps the command line quiet. Press Tab to see alternatives. Incomplete
  command names use prefix matching first and fuzzy search as a fallback.
- After `cd `, `pushd ` or `rmdir `, the dropdown lists only directories.
  After `ls ` or `eza `, it lists files and directories. For `cat `, type
  a path prefix or press Tab. Flags supplied by aliases do not request
  option values. Alt+/ invokes native zsh completion.
- Tab keeps an open dropdown in place. Keyboard and mouse navigation
  update only changed rows when the layout stays stable.
- An automatic list starts without a selected row. Tab promotes a candidate.
  With exactly one result already displayed, Tab accepts it. Escape restores
  the exact query. Enter on a selected preview edits the line without running it.
  Arrows, Tab, Shift+Tab and Page Up/Down navigate. Alt+A accepts the menu.
- The path matcher understands `*`, `?`, `[a-z]`, `[[:digit:]]`, `{a,b}`, `**` and
  `@(…)`, `!(…)`, `?(…)`, `*(…)`, `+(…)`, including directory components.
  It respects `GLOB_DOTS` and `CASE_GLOB`. Bloodline quotes inserted filenames.
  The glob preview does not change zsh's pattern syntax or enable `KSH_GLOB`.
- Host and username suggestions use local account files, `/etc/hosts` and
  plain host entries in the user's SSH configuration. Hashed known hosts
  and wildcard patterns are skipped. Variable completion inserts names.
- A zsh completion function can return tab-separated description frames with
  SGR styling. Bloodline also uses display descriptions supplied by `compadd -d`.
  Load only trusted completion functions. Automatic completion can invoke
  registered functions in a background subshell.

### Generate options for a command

If Tab on a bare argument or a dash prefix finds no registered completion, it
can offer to generate a spec. Choose Yes, No or Never using the mouse, arrows
and Enter, or Y, N and B. Never adds the program to this shell's blacklist.
Shift+Tab requests generation explicitly when no preview is selected.

```zsh
bloodline suggestions flycomp --engine auto --strategy man-page-or-run-help
bloodline suggestions flycomp --timeout-ms 3000 --recurse-limit 3
bloodline suggestions flycomp --blacklist sudo doas rm mv cp dd
bloodline suggestions flycomp --enabled false
```

The last command disables automatic offers. Engines are `auto`, `builtin`
and `flycomp`. Auto prefers Flycomp when available. The built-in engine
parses option and command declarations, descriptions and enumerated values.
Strategies are `man-page`, `run-help`, `man-page-or-run-help` and
`man-page-then-run-help`. The recursion limit applies to Flycomp.
`--sandbox true` delegates the request to Flycomp and disables the built-in
fallback. Isolation depends on the installed helper and platform.

Generating a cache may execute the named program. Only do that for trusted
programs. Neither discovery nor cache loading sources generated shell code.
For an offline cache, supply a help file directly.

```sh
bloodline complete generate --stdin mytool < mytool-help.txt
bloodline complete generate --stdin mytool build < build-help.txt
bloodline complete list mytool build --query --ver
bloodline complete paths --query 'src/@(cli|edit)*.blood'
bloodline complete git --query feat
bloodline complete hosts --query 'me@dev'
bloodline complete users --query '~al'
printf 'status\tShow changes\nstash\tSave changes\n' | bloodline complete rank --query st
```

## History

```zsh
bloodline history --backend jsonl --jsonl-path "$HOME/.local/share/bloodline/history.jsonl"
bloodline editor --inline-history-prefer cwd --inline-history-prefer-window 1000
bloodline history import ~/.zsh_history
bloodline history list --limit 10 --json
```

The journal is opt-in. It records start and end events with an ID, UTC
nanosecond timestamps, command text, cwd, host, session UUID, exit status and
pipeline statuses. New files are owner-only. A leading space suppresses journal
recording. Zsh continues to apply its own `HISTFILE` policy. Do not put secrets
in commands. Switch back with `bloodline history --backend zsh`.

The worker refreshes its bounded snapshot when a new query sees a changed
journal. `cwd` prefers commands from this directory within the configured
window. `global` chooses the newest match. `bloodline --load-zsh-history PATH`
adds a second history file. Imports deduplicate by timestamp in seconds and
command text. Atuin SQLite import ignores deleted rows.

Ctrl+R opens the full-screen picker with the current line as query. Alt+R
searches cancelled drafts from this shell only. The picker supports fuzzy
terms, negation and anchors. Ctrl+N/P, arrows, Tab, Shift+Tab and Page Up/Down
move the selection. Alt+Up/Down filters movement to the current session when
metadata is available. Enter returns the selection for editing. **Alt+Enter or
Ctrl+Enter runs the selected command** in the ZLE picker. Escape cancels.
The standalone picker only prints text.

## Prompt templates

```zsh
BLOODLINE_PS1='%F{cyan}%~%f SPIN MOUSE LEADER ❯ '
BLOODLINE_RPS1='COPY ELAPSED %D{%H:%M:%S}'
BLOODLINE_PS2='line BLOODLINE_PROMPT_LINE_NUMBER> '
PS1_FILL='·'
PROMPT_RULER='─'
BLOODLINE_TRANSIENT=1
BLOODLINE_FINAL_PROMPT='❯ '
bloodline create-prompt-widget animation --name SPIN --fps 6 --ping-pong '⠁' '⠂' '⠄'
bloodline create-prompt-widget mouse-mode --name MOUSE 'M' '-'
bloodline create-prompt-widget leader-mode --name LEADER 'leader' ''
bloodline create-prompt-widget copy-buffer --name COPY '[copy]'
bloodline create-prompt-widget last-command-duration --name ELAPSED
bloodline create-prompt-widget custom --name BRANCH --command 'git branch --show-current' --placeholder prev
```

Add `BRANCH` to a template to show that command's output. Custom command
strings are **trusted zsh code**. They run once per prompt. By default
Bloodline shows the previous result while a new one is pending. A numeric
placeholder reserves that many spaces. `--block 100` waits up to 100 ms before
continuing in the background. `--block` without a value waits until completion.

Native prompt escapes work, including `%~`, `%n`, `%m` and `%D{…}`. Shell-style
`\u`, `\h`, `\w`, `\W`, `\t`, `\T`, `\@`, `\A`, `\D{…}`, `\e` and `\n` are also accepted.
Time escapes refresh on redraw. Use `bloodline time --format '%F %T%.3f %:z'`
for a local timestamp. The plain `time` subcommand prints Unix nanoseconds.

| Prompt setting | Meaning |
| --- | --- |
| `BLOODLINE_PROMPT_SYMBOL`, `BLOODLINE_PROMPT_DEPTH`, `BLOODLINE_PROMPT_GIT` | Built-in symbol, path depth and Git toggle. Defaults are `❯`, `4` and `1` |
| `BLOODLINE_PS1`, `BLOODLINE_RPS1` | Left and right templates. You can also set `PS1` and `RPROMPT` after initialization |
| `PS1_FILL`, `PROMPT_RULER` or `PS1_RULER` | Gap fill and separator. Use `empty-line` for a blank separator |
| `BLOODLINE_PS2` | Continuation prompt with `BLOODLINE_PROMPT_LINE_NUMBER` |
| `PS1_FINAL`, `RPS1_FINAL`, `PS1_FILL_FINAL`, `PROMPT_RULER_FINAL` | Transient templates used on submission |
| `BLOODLINE_FINAL_PROMPT`, `BLOODLINE_FINAL_RPROMPT`, `BLOODLINE_FINAL_FILL`, `BLOODLINE_FINAL_RULER` | Overrides for the corresponding final templates |
| `BLOODLINE_CWD`, `BLOODLINE_STATUS`, `BLOODLINE_PIPESTATUS` | Placeholders for cwd, last exit status and the pipeline |

Use unique widget names. The default placeholders for unnamed widgets are
`BLOODLINE_MOUSE_MODE`, `BLOODLINE_COPY_BUFFER`, `BLOODLINE_LEADER_MODE` and
`BLOODLINE_LAST_COMMAND_DURATION`. The corresponding `FLYLINE_` aliases work too.

## Keys and external programs

```zsh
bloodline key list
bloodline key list Ctrl+r
bloodline key bind Ctrl+x always=setLeaderKey
bloodline key bind g 'leaderKeyActive=clearBuffer+insertString(git status)+unsetLeaderKey'
bloodline key bind Ctrl+g 'inlineSuggestionAvailable+cursorAtEnd=inlineSuggestionAccept'
bloodline key bind Alt+Left always=moveLeftOneWordPartStrict
bloodline key bind Alt+Right always=moveRightOneWordPartFarSide
bloodline key remap Ctrl+p Up
```

A rule combines contexts with `+` and negates a context with `!`. The last
matching rule wins. A leader is active for one second. The example inserts
`git status` without executing it. The explicit `submitOrNewline` action
accepts the command and stops the chain. `bloodline key --clear-defaults true`
bypasses Bloodline's default actions and falls back to the original ZLE
bindings. You can remap full events or swap modifiers with two remaps.

Use Tab after `bloodline key bind KEY ` to browse contexts, and after
`always=` to browse actions. Useful contexts include `textSelected`,
`bufferIsEmpty`, `cursorOnFirstLine`, `tabCompletionAvailable`,
`tabCompletionOneResult`, `promptDirSelection`, `fuzzyHistorySearch` and
`fuzzyHistorySearchCancelledCommands`. Picker-specific rules can bind
`fuzzyHistorySelectNext`, `fuzzyHistorySelectPrevCurrentSession`,
`fuzzyHistoryAcceptAndEdit` and `fuzzyHistoryAcceptAndRun`.

| Word-part action suffix | Rightward stops |
| --- | --- |
| `OneWordPart` | `nvidia¦/¦cuda:13.4¦` |
| `OneWordPartStrict` | `nvidia¦/¦cuda¦:¦13¦.¦4¦` |
| `OneWordPartFarSide` | `nvidia¦/cuda¦:13¦.4¦` |

Append `ExtendSelection` to a movement action to keep the selection anchor.

For trusted external widgets use `runZshCommand`. The `runBashCommand` spelling
is a compatibility alias and executes the same zsh function. Mouse capture,
extended keyboard mode and the animation timer pause while the program runs.
The adapter also accepts a registered ZLE widget name.

```zsh
pick_path() {
  local file
  file=$(fzf) || return
  READLINE_LINE="cat ${(q)file}"
  READLINE_POINT=$#READLINE_LINE
  READLINE_MARK=$READLINE_POINT
}
bloodline key bind Ctrl+g 'always=runZshCommand(pick_path)'
```

## Style, mouse and cursor

```zsh
bloodline set-style --default-theme light 'matching-char=bold blue'
bloodline set-style 'inline-suggestion=dim italic' 'selected-text=reverse'
bloodline set-style 'recognised-command=green' 'unrecognised-command=bold red'
bloodline set-cursor --backend bloodline --style '#33ccff' --effect fade \
  --effect-easing in-out-sine --interpolate-easing out-elastic --interpolate 2
bloodline mouse --mode smart --change-shape true
bloodline --show-animations true --set-frame-rate 24 --set-idle-frame-rate 0.2
bloodline --matrix-animation 60
```

For terminal-native colours use `dark` or `light`. Four optional true-colour
presets coordinate the prompt input, selection, popup borders and matches.
Choose one after initialization. A preset leaves external prompts alone.

```zsh
bloodline set-style --default-theme catppuccin
# Other options: tokyo-night, nord, gruvbox
```

Use Tab to see palette names. Named colours, `bright_red` and its siblings,
`color(196)`, `#ff5500`, `rgb(255,85,0)` and `on COLOR` are supported. The
ZLE renderer supports colours, bold, underline and standout. The terminal
overlay also supports dim, italic, blink and strike when available.

Export `BLOODLINE_HL_KIND` to override a worker colour with a ZLE specification,
for example `export BLOODLINE_HL_COMMAND=fg=green,bold`. Kinds are `COMMAND`,
`BUILTIN`, `ALIAS`, `RESERVED`, `PRECOMMAND`, `ASSIGN`, `OPTION`, `LONG_OPTION`,
`QUOTED`, `SINGLE`, `DOUBLE`, `SUBST`, `UNSET`, `GLOB`, `HISTORY`, `PATH`,
`REDIR`, `COMMENT`, `UNKNOWN` and `BRACKET_1` through `BRACKET_4`.

The default cursor is `terminal`. The `bloodline` backend (also accepted as
`flyline`) draws a cell, supports `none`, `fade` and `blink` effects, and takes
`--effect-speed`. Disable motion with `--interpolate none`. Tab after an easing
option previews all 31 curves. Matrix animation accepts `on`, `off` or idle
seconds. `--enable-easter-eggs false` disables animated command names.

Smart mouse mode releases on scroll or a click above the input. Simple mode
keeps capture until Escape. Disabled mode leaves mouse input to the terminal.
Use `--set-delayed-startup-ms` to change the initial delay for cursor reports.
When an emulator handles shortcuts itself, map it to send standard escape
sequences or use a key that reaches the shell.

```zsh
bloodline --enable-extended-key-codes false
bloodline --send-shell-integration-codes only-prompt-pos
bloodline --set-newline-marker '↵'
```

Shell integration levels are `full`, `only-prompt-pos` and `none`. Full mode
adds command start, exit status and directory updates to prompt markers.
`--set-resize-logic` accepts `default`, `auto-cleared`, `reflowed-all`,
`reflowed-apart-from-cursor`, `reflowed-all-whitespace-trimmed` and
`dont-move-cursor`. Leave it at `default` unless automatic tracking fails.

## Diagnostics

- `bloodline run-tutorial` starts the walkthrough. Alt+P and Alt+N move
  between steps. Escape or `bloodline run-tutorial false` closes it.
- `bloodline settings` shows changes. `--all` includes defaults.
- `bloodline key --debug true` and `bloodline mouse --debug true` display
  event details. Disable debugging before entering private text.
- `bloodline log set-level trace` enables detailed logs. Use `log dump --last 5s`,
  `log copy --last 2m`, `log stream terminal`, `log stream stderr`,
  `log stream FILE` or `log stream off`. The memory log holds 512 entries.
- `bloodline perf start` resets timing counters, `perf dump` reports them
  and `perf stop` stops sampling. Times are milliseconds.

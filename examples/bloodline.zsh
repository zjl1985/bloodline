# Source this example in an interactive zsh. Set BLOODLINE_BIN first if
# bloodline is not on PATH. Run compinit first if you use it.
eval "$("${BLOODLINE_BIN:-bloodline}" init zsh)"

bloodline suggestions --auto-suggest true --auto-suggest-inline true --num-suggestion-rows 8
bloodline suggestions set-fuzzy-mode folder-prefixes
bloodline mouse --mode smart
bloodline set-style --default-theme dark 'matching-char=bold cyan'
bloodline --set-frame-rate 24

BLOODLINE_PS1='%B%F{cyan}%~%f%b BL_FRAME BL_LEADER%F{green}❯%f '
BLOODLINE_RPS1='BL_COPY BL_ELAPSED %D{%H:%M:%S}'
BLOODLINE_PS2='line BLOODLINE_PROMPT_LINE_NUMBER> '
BLOODLINE_TRANSIENT=1
BLOODLINE_FINAL_PROMPT='❯ '
PROMPT_RULER='─'
bloodline create-prompt-widget animation --name BL_FRAME --fps 4 --ping-pong '⠁' '⠂' '⠄'
bloodline create-prompt-widget leader-mode --name BL_LEADER 'leader ' ''
bloodline create-prompt-widget copy-buffer --name BL_COPY '[copy]'
bloodline create-prompt-widget last-command-duration --name BL_ELAPSED

# Ctrl+x then g inserts the command for you to review.
bloodline key bind Ctrl+x always=setLeaderKey
bloodline key bind g 'leaderKeyActive=clearBuffer+insertString(git status)+unsetLeaderKey'

# Optional choices
# bloodline history --backend jsonl
# bloodline set-cursor --backend bloodline --style '#33ccff' --effect fade --interpolate 12
# bloodline --matrix-animation 120
# bloodline run-tutorial

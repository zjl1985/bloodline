"""Interactive regression cases. Uses a private HOME, history and controlling tty."""
import json
import os
import re
import unicodedata
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from terminal_session import READY, Session


binary = str(Path(sys.argv[1] if len(sys.argv) > 1 else "bin/bloodline").resolve())
manual = "bloodline suggestions --auto-suggest false --auto-suggest-inline false"
checks = 0


def check(state, **expected):
    global checks
    for k, want in expected.items():
        assert state[k] == str(want), (k, state[k], want, state)
    checks += 1


def wait_for(s, keys="", timeout=3, **expected):
    stop = time.monotonic() + timeout
    state = s.probe(keys, .035)
    while not all(state[k] == str(v) for k, v in expected.items()):
        if time.monotonic() > stop:
            raise AssertionError((keys, expected, state, s.trace[-400:]))
        state = s.probe()
    check(state, **expected)
    return state


def run_line(s, line):
    s.send(line + "\r")
    return s.until(READY)


files = {
    "alpha.txt": "", "alpha beta.md": "", "p/price $5": "", "p/file[2]": "",
    "src/AppComponent/main.txt": "", "src/Application/readme.md": "",
    "word": """#!/bin/sh
echo "$*" >> ran
printf 'Options:\\n  -v, --verbose   Be loud\\n  -q, --quiet     Be quiet\\n'
""",
}

with Session(binary, before="BLOODLINE_HOVER=0\nalias ls='eza --icons'\nalias lscheck='true'\nalias blsolo5214='true'") as s:
    check(s.probe("ls", .32), buffer="ls", menu="", mouse=1)
    d = wait_for(s, "\t", menu="menu", index=1)
    assert "lscheck" in d["choices"] and all(v.startswith("ls") for v in d["choices"].splitlines())
    assert b"\x1b[?1002h" in s.trace and b"\x1b[?1003h" not in s.trace
    check(s.probe("\x1b[<35;10;8M"), buffer="ls", tip="")
    check(s.probe("\x1b", .1), buffer="ls", menu="")
    check(s.probe("\x15blsolo5214", .4), buffer="blsolo5214", menu="")

with Session(binary, before="docker() { :; }; dockertest() { :; }") as s:
    for cmd in ("docker", "echo", "git", "echo hi | ls"):
        check(s.probe("\x15" + cmd, .28), menu="", buffer=cmd)
    d = wait_for(s, "\x15docke", menu="menu")
    assert "docker" in d["choices"].splitlines()
    check(s.probe("r", .3), buffer="docker", menu="")
    d = wait_for(s, "\x15git ", menu="menu", index=0)
    assert "status" in d["choices"].splitlines()
    s.read()
    s.send("\t")
    frame = s.read(.15)
    assert b"\x1b[J" not in frame and frame.count(b"?2026h") == frame.count(b"?2026l") == 1, frame
    assert "╭" in s.probe()["message"]
    check(s.probe("\x1b", .1), buffer="git ", menu="")
    d = wait_for(s, "--", menu="menu")
    assert "--version" in d["choices"].splitlines()


with Session(binary, before="short_prompt='> '; PROMPT='${short_prompt}'",
             after="bloodline --set-delayed-startup-ms 0", files={"doc.md": "", "docs.txt": ""}) as s:
    d = wait_for(s, "\x1b[7;3Rcat do", menu="menu", index=0)
    assert d["message"].startswith("      "), d["message"]
    assert len(d["message"].splitlines()) == 4, d["message"]
    assert "╭" in d["message"] and "╯" in d["message"] and d["ghost"]
    s.read()
    s.send("\x1b[<35;16;10M")
    frame = s.read(.12)
    assert b"$'\\e[" not in frame and b"\x1b[7m" in frame, frame
    assert b"\x1b[J" not in frame and "╭".encode() not in frame, frame
    assert frame.count(b"\x1b[?2026h") == frame.count(b"\x1b[?2026l") == 1, frame
    s.send("".join(f"\x1b[<35;{x};10M" for x in range(17, 24)))
    assert not s.read(.12), "same-row motion repainted the menu"
    check(s.probe(), index=2)
    check(s.probe("\x1b[<35;16;9M"), index=1)
    check(s.probe("\x1b[<0;16;10M"), buffer="cat " + d["choices"].splitlines()[1] + " ", menu="")

# An unexpected EOF should cost one redraw, not the rest of the line.
with Session(binary, after=manual + r"""
end_worker() { print -rNp -- ''; }
zle -N end_worker
bindkey '^Y' end_worker
""") as s:
    check(s.probe("e"), editing=1)
    s.probe("\x19", .1)
    check(s.probe("c"), editing=0, buffer="ec")
    recovered = s.probe("ho")
    check(recovered, editing=1, buffer="echo")
    assert "0 4 " in recovered["spans"]

# The same prefix can have different preferences across programs and directories.
with Session(binary, files={"alpha": "", "alpine": "", "sub/alpha": "", "sub/alpine": ""},
             after=manual + "\nbloodline suggestions --sort-order adaptive") as s:
    wait_for(s, "cat al\t", index=1)
    check(s.probe("\t\r"), buffer="cat alpine ")
    wait_for(s, "\x15cat al\t", index=1, choices="alpine\nalpha")
    wait_for(s, "\x15echo al\t", index=1, choices="alpha\nalpine")
    s.send("\x03")
    s.until(READY)
    run_line(s, "cd sub")
    wait_for(s, "cat al\t", index=1, choices="alpine\nalpha")
    check(s.probe("\t\r"), buffer="cat alpha ")
    wait_for(s, "\x15cat al\t", index=1, choices="alpha\nalpine")
    s.send("\x03")
    s.until(READY)
    run_line(s, "cd ..")
    wait_for(s, "cat al\t", index=1, choices="alpine\nalpha")

with Session(binary, width=28, height=14, after="bloodline --set-delayed-startup-ms 0",
             files={f"entry-{i:02}-日本語-document.txt": "" for i in range(18)}) as s:
    d = wait_for(s, "\x1b[13;8Rcat ent", menu="menu")
    lines = re.sub(r"\x1b\[[0-9;:]*m", "", d["message"]).splitlines()
    assert len(lines) == 6 and "…" in lines[1] and ".txt" in lines[1], lines
    widths = [sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in line) for line in lines]
    assert len(set(widths)) == 1 and widths[0] < 28, (widths, lines)


with Session(binary, files=files, env={"LS_COLORS": "*.txt=01;35:di=34"}) as s:
    d = wait_for(s, "cat al", menu="menu", index=0)
    assert "alpha.txt" in d["choices"] and "\x1b[01;35m" in d["message"], d
    assert b"^[[0m" not in s.trace and b"$'\\e[" not in s.trace, s.trace[-500:]
    d = wait_for(s, "\t", index=1)
    check(s.probe("\t"), index=2)
    check(s.probe("\x1b", .1), buffer="cat al", menu="")
    d = wait_for(s, "\x15cat aptx\t", menu="menu", index=1)
    check(d, buffer="cat alpha.txt")
    check(s.probe("t"), buffer="cat aptxt")
    check(wait_for(s, "\x7f\t", index=1), buffer="cat alpha.txt")
    check(s.probe("\r"), buffer="cat alpha.txt ", menu="")
    check(wait_for(s, "\x15cat sc/ac/mt\t", index=1), buffer="cat src/AppComponent/main.txt")
    check(s.probe("\r"), buffer="cat src/AppComponent/main.txt ")
    wait_for(s, "\x15cat p/pri\t", index=1)
    check(s.probe("\r"), buffer=r"cat p/price\ \$5 ")
    wait_for(s, "\x15cat 'p/pri\t", index=1)
    check(s.probe("\r"), buffer="cat 'p/price $5' ")
    wait_for(s, "\x15cat src/*/*.md\t", index=1)
    check(s.probe("\r"), buffer="cat src/Application/readme.md ")
    wait_for(s, "\x15bloodline set-cursor --effect-easing \t", index=1)
    d = s.probe()
    assert len(d["choices"].splitlines()) == 31 and "●" in d["descriptions"], d
    check(s.probe("\x1b", .1), menu="")
    assert not (s.root / "ran").exists()

with Session(binary, files=files, after=manual + """
bloodline suggestions flycomp --engine builtin --strategy run-help
""") as s:
    check(s.probe("word --\t"), menu="ask")
    assert not (s.root / "ran").exists()
    check(s.probe("n"), menu="", buffer="word --")
    assert not (s.root / "ran").exists()
    check(s.probe("\x1b[Z"), menu="ask")
    wait_for(s, "y", menu="result")
    assert (s.root / "ran").read_text() == "--help\n"
    d = wait_for(s, "\r", index=1)
    check(d, choices="--quiet\n--verbose", descriptions="Be quiet\nBe loud", ghost="quiet")
    check(s.probe("\t"), index=2, ghost="verbose")
    check(s.probe("\r"), buffer="word --verbose ")
    check(s.probe("\x1bt"), tip="--verbose Be loud")
    assert (s.root / "ran").read_text() == "--help\n"

native_setup = r"""
autoload -Uz compinit
compinit -D -i
alias gc='demo commit'
_demo() { compadd -- --verbose --view; }
_delay() { sleep .6; compadd -- --slow; }
compdef _demo demo
compdef _delay delay
"""
# Alias flags and native file completions used to leak into path menus.
folders = {f"dir {i:02}/leaf": "" for i in range(18)}
with Session(binary, width=160, files={**folders, "ordinary": ""}, before=native_setup + """
alias ls='eza --icons'
alias c='cd'
_icons() { compadd -- always auto automatic never }
_duplicate() { compadd -- dir ordinary }
compdef _icons eza ls
compdef _duplicate cd
""") as s:
    d = wait_for(s, "ls ", menu="menu", buffer="ls ", index=0)
    assert "╭" in d["message"]
    check(s.probe("\t"), menu="menu", index=1, choices=d["choices"])
    assert set(d["choices"].splitlines()) == {"state", "ordinary", *(f"dir {i:02}/" for i in range(18))}, d
    check(s.probe("\x1b", .1), buffer="ls ")
    d = wait_for(s, "\x15cd ", menu="menu", index=0)
    assert len(d["choices"].splitlines()) == 18 and all(v.endswith("/") for v in d["choices"].splitlines())
    assert "╭" in d["message"] and "╯" in d["message"]
    check(s.probe("\t"), index=1, choices=d["choices"])
    selected = s.probe()["message"]
    rows = re.sub(r"\x1b\[[0-9;:]*m", "", selected).splitlines()
    assert "╭" in selected and "›" in selected and len(set(map(len, rows))) == 1, rows
    check(s.probe("\x1b", .1), buffer="cd ", menu="")
    d = wait_for(s, "\x15c dir\\ 03\t", menu="menu", choices="dir 03/")
    check(s.probe("\r"), buffer="c dir\\ 03/")
    wait_for(s, "\x15ls --icons ", menu="menu", choices="always\nauto\nautomatic\nnever")

with Session(binary, before=native_setup) as s:
    d = wait_for(s, "gc --\t", menu="menu")
    check(d, choices="--verbose\n--view", index=1)
    check(s.probe("\r"), buffer="gc --verbose ")
    d = wait_for(s, "\x15echo $(demo --\t", index=1)
    check(d, buffer="echo $(demo --verbose)")
    check(s.probe("\x1b", .09), buffer="echo $(demo --)")
    d = wait_for(s, "\x03", buffer="")
    check(wait_for(s, "demo --", index=0, menu="menu"), choices="--verbose\n--view")
    check(s.probe("\x15delay --\t"), menu="waiting")
    start = time.monotonic()
    check(s.probe("oth"), buffer="delay --oth")
    assert time.monotonic() - start < .45
    check(s.probe(delay=.88), buffer="delay --oth", choices="")
    check(s.probe("\x15echo \x1b[200~$(touch should-not-exist)\x1b[201~", .3),
          buffer="echo $(touch should-not-exist)")
    assert not (s.root / "should-not-exist").exists()

with Session(binary, after=manual + r"""
bloodline key bind Ctrl+x always=setLeaderKey
bloodline key bind g 'leaderKeyActive=clearBuffer+insertString(git checkout -b )+unsetLeaderKey'
bloodline key bind Ctrl+a always=selectAll
bloodline key bind Ctrl+r 'always=runBashCommand(external_test)'
bloodline key bind Ctrl+b 'always=insertString(+hello+)'
bloodline key bind Ctrl+b 'bufferIsEmpty=insertString(first)'
bloodline key bind Alt+Left always=moveLeftOneWordPartStrict
bloodline key bind Alt+Right always=moveRightOneWordPartFarSide
bloodline key remap Ctrl+p Ctrl+a
external_test() { READLINE_LINE="from app"; READLINE_POINT=3; READLINE_MARK=1 }
""") as s:
    check(s.probe("\x02\x02"), buffer="first+hello+")
    check(s.probe("\x10"), selected=1)
    check(s.probe("y"), buffer="y")
    check(s.probe("\x18g"), buffer="git checkout -b ")
    check(s.probe("\x01nvidia/cuda:13.4"), buffer="nvidia/cuda:13.4")
    check(s.probe("\x1b[1;3D\x1b[1;3D"), cursor=14)
    check(s.probe("\x1b[1;3C"), cursor=16)
    check(s.probe("\x12"), buffer="from app", cursor=3, mark=1, selected=1)
    assert float(s.probe("\x18", .25)["leader"]) > 0
    wait_for(s, timeout=1.5, leader="0.000000")
    check(s.probe("g"), buffer="fgm app")

with Session(binary, after=manual + "\nbloodline --set-delayed-startup-ms 0") as s:
    check(s.probe("\x1b[8;8R"), origin=8, mouse=1)
    check(s.probe("echo 你好xy"), cursor=9)
    check(s.probe("\x1b[<0;13;8M\x1b[<32;17;8M\x1b[<0;17;8m"), cursor=7, mark=5, selected=1)
    check(s.probe("\x1b[<35;10;8M"), tip="echo · zsh builtin")
    check(s.probe("\x1b[<2;11;8M"), popup=1)
    check(s.probe("\x1b[<0;31;9M"), popup=0, selected=1, mark=0, cursor=9)
    check(s.probe("\x1b[<64;2;2M"), mouse=0)
    check(s.probe("abc"), mouse=1, buffer="abc")
    check(s.probe("\x1b", .1), mouse=0)
    check(s.probe("\x1b", .1), mouse=1)
    check(s.probe("\x1b[<0;22;4M"), mouse=0)
    check(s.probe("\x1b[I"), mouse=1)
    out = run_line(s, "\x15true")
    assert b"\x1b[?1003l" in out and b"\x1b[<u" in out, out


with Session(binary, after=manual + r"""
bloodline history --backend jsonl --jsonl-path "$ZDOTDIR/journal"
bloodline key bind Ctrl+j fuzzyHistorySearch=fuzzyHistorySelectNext
""") as s:
    run_line(s, "echo first")
    run_line(s, "false | true")
    run_line(s, "true | false")
    run_line(s, "echo third")
    entries = [json.loads(line) for line in (s.root / "journal").read_text().splitlines()]
    assert len(entries) == 8 and len({e["sesh"] for e in entries[::2]}) == 1, entries
    assert entries[3]["ps"] == "1 0" and entries[5]["es"] == 1 and entries[5]["ps"] == "0 1"
    assert all(a["id"] == b["id"] and b["ts"] >= a["ts"] for a, b in zip(entries[::2], entries[1::2]))
    check(s.probe("echo \x1b[A"), buffer="echo third")
    check(s.probe("\x1b[A"), buffer="echo first")
    check(s.probe("\x1b[B\x1b[B"), buffer="echo ")
    d = s.probe("\x15ech")
    check(d, ghost="o third")
    assert "exit 0" in d["history_info"], d
    # A different process appends without opening a new line in this shell.
    subprocess.run([binary, "history", "start", "--jsonl-path", s.root / "journal",
                    "--cwd", str(s.root.resolve())], input=b"echo other session", check=True,
                   stdout=subprocess.DEVNULL)
    check(s.probe("o"), ghost=" other session")
    s.send("\x15echo not submitted")
    s.read()
    s.send("\x03")
    s.until(READY)
    check(s.probe(), cancelled="echo not submitted")
    s.send("\x1br")
    s.until(b"cancelled")
    s.send("\r")
    check(s.probe(delay=.24), buffer="echo not submitted")
    assert "not submitted" not in (s.root / "journal").read_text()
    s.send("\x15\x12")
    s.until(b"alt-enter")
    s.send("\x0a\r")
    check(s.probe(delay=.24), buffer="echo third")

with Session(binary, before=r"""
BLOODLINE_PROMPT=1
BLOODLINE_PS1='BOUNCE %~ STATE LEADER WIDGET > '
BLOODLINE_RPS1='DUR'
BLOODLINE_TRANSIENT=1
BLOODLINE_FINAL_PROMPT='final> '
BLOODLINE_FINAL_RPROMPT='done'
BLOODLINE_PS2='line BLOODLINE_PROMPT_LINE_NUMBER> '
PROMPT_RULER='─'
PS1_FILL='·'
""", after=manual + r"""
bloodline create-prompt-widget animation --name BOUNCE --fps 10 --ping-pong A B C
bloodline create-prompt-widget mouse-mode --name STATE ON OFF
bloodline create-prompt-widget leader-mode --name LEADER X N
bloodline create-prompt-widget last-command-duration --name DUR
bloodline create-prompt-widget custom --name WIDGET --command 'sleep 0.08; print TESTED' --block 5 --placeholder 4
bloodline key bind Ctrl+x always=setLeaderKey
""") as s:
    d = s.probe("echo draft", .28)
    check(d, buffer="echo draft")
    assert "ON N TESTED" in d["lhs"] and "─" in d["lhs"] and "·" in d["rhs"], d
    assert all(letter + b" " in s.trace for letter in (b"A", b"B")), s.trace[-650:]
    d = s.probe("\x01\x1b[D")
    check(d, directory=1, buffer="echo draft")
    check(s.probe("\x1b[D"), directory=2)
    check(s.probe("\x1b", .1), directory=0)
    d = s.probe("\x18", .18)
    assert "ON X" in d["lhs"], d
    check(s.probe("\x05"), cursor=10)
    out = run_line(s, "")
    assert b"final>" in out and b"done" in out and b"\x1b]133;D;0" in out, out[-1200:]

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory).resolve()
    cwd = root / "a %' $(touch BAD)" / "b"
    cwd.mkdir(parents=True)
    with Session(binary, root=root, cwd=cwd, before="BLOODLINE_PROMPT=1", after=manual) as s:
        check(s.probe("\x1b[D\x1b[D"), directory=2)
        d = s.probe("\r", .22)
        check(d, directory=0, buffer="")
        run_line(s, 'pwd > "$ZDOTDIR/current"')
        assert (root / "current").read_text().strip() == str(cwd.parent)
        assert not list(root.rglob("BAD"))

with Session(binary, files={"alpha": "", "alpine": ""}) as s:
    for theme, accent in [("catppuccin", "137;220;235"), ("tokyo-night", "125;207;255"),
                          ("nord", "136;192;208"), ("gruvbox", "142;192;124")]:
        run_line(s, "bloodline set-style --default-theme " + theme)
        d = wait_for(s, "cat al", menu="menu")
        assert f"38;2;{accent}m" in d["message"], d["message"]
        s.send("\x03")
        s.until(READY)


with Session(binary, after=manual + r"""
bloodline mouse --mode disabled
bloodline --send-shell-integration-codes none --enable-extended-key-codes false
bloodline set-cursor --backend bloodline --style '#3399ff' --effect fade --interpolate 2 --interpolate-easing out-elastic
bloodline set-style --default-theme light 'single-quoted-text=bold red' 'double-quoted-text=underline blue'
""") as s:
    d = s.probe("echo 'single' \"double\"", .25)
    check(d, mouse=0)
    # ZLE can turn palette numbers into names and reorder attributes.
    spans = d["spans"].replace("fg=red", "fg=1").replace("fg=blue", "fg=4").splitlines()
    assert any(x.startswith("5 13 ") and "fg=1" in x and "bold" in x for x in spans), d
    assert any(x.startswith("14 22 ") and "fg=4" in x and "underline" in x for x in spans), d
    assert b"\x1b[?25l" in s.trace and b"\x1b[?1003h" not in s.trace and b"\x1b]133;" not in s.trace
    check(s.probe("\x1b[C"), buffer="echo 'single' \"double\"")
    out = run_line(s, "")
    assert b"\x1b[?25h" in out and b"\x1b[>1u" not in out


with Session(binary, before=native_setup + r"""
_annotated() { _arguments '--alpha[Choose alpha]' '--beta[Second]' '--url=[Server URL]:url:(aa ab)' }
compdef _annotated annotated
""", files={".ssh/config": "Host bltest-only-host bltest-other\nHost bltest-*\n"},
             env={"USER": "bltestuser"}) as s:
    d = wait_for(s, "annotated --\t", index=1)
    check(d, choices="--alpha\n--beta\n--url=", descriptions="Choose alpha\nSecond\nServer URL")
    check(wait_for(s, "\x1b", menu=""), buffer="annotated --")
    check(wait_for(s, "\x15ssh bob@bltest-only\t", index=1), choices="bob@bltest-only-host")
    check(s.probe("\r"), buffer="ssh bob@bltest-only-host ")
    d = wait_for(s, "\x15cat ~bltestuser\t", index=1)
    assert str(s.root) in d["buffer"]
    check(s.probe("\r"), buffer="cat " + str(s.root) + "/")
    wait_for(s, "\x15echo $HOM\t", index=1)
    check(s.probe("\r"), buffer="echo $HOME ")
    check(s.probe("\x15echo $SECRET_TOKEN\x1bt"), tip="SECRET_TOKEN · hidden")

with Session(binary, before="""
BLOODLINE_PROMPT=1
BLOODLINE_PS1='123456789012345678901234567890123456789012345 > '
BLOODLINE_RPS1=''
BLOODLINE_PS2='line BLOODLINE_PROMPT_LINE_NUMBER> '
""", after=manual + "\nbloodline --set-delayed-startup-ms 0", width=75, height=20) as s:
    check(s.probe("\x1b[5;49Recho 你好tt"), cursor=9, origin=5)
    s.resize(40, 10)
    check(s.probe("\x1b[6;20R\x1b[<0;14;6M\x1b[<0;14;6m"), cursor=5, origin=6)
    s.send("\x05\x15echo yes |\r")
    s.until(b"line 2>")
    s.send("cat\r")
    s.until(READY)

with Session(binary, before="KEYTIMEOUT=40\nBLOODLINE_PROMPT=1\nBLOODLINE_PS1='FRAME > '", after=r"""
bloodline create-prompt-widget animation --name FRAME --fps 9 A B C
bloodline --set-frame-rate 60 --set-delayed-startup-ms 0
bloodline mouse --mode simple
""") as s:
    s.read(.25)
    s.send("\x1b")
    # No later key is allowed to complete this Esc prefix.
    s.until(b"\x1b[?1003l", timeout=1.2)
    check(s.probe("abc"), mouse=0, buffer="abc")

with Session(binary, before=r"""
foreign_redraw() { region_highlight=('0 1 bold memo=foreign'); }
autoload -Uz is-at-least
if is-at-least 5.9; then zle -N zle-line-pre-redraw foreign_redraw; fi
""", after=manual + r"""
bloodline --set-delayed-startup-ms 0
bloodline log set-level trace
bloodline log stream "$ZDOTDIR/test.log"
bloodline perf start
bloodline key remap Ctrl+p Up
bloodline suggestions flycomp --enabled true --strategy run-help --no-sandbox --timeout-ms 200 --recurse-limit 2 --blacklist fake-a fake-b
bloodline settings > "$ZDOTDIR/settings"
bloodline run-tutorial
""") as s:
    assert "1/14" in s.probe()["message"]
    assert "2/14" in s.probe("\x1bn")["message"]
    assert "3/14" in s.probe("\x1b[8;8R\x1b[<0;16;10M")["message"]
    check(s.probe("\x1b", .1), message="")
    d = s.probe("echo (x)\x1b[D")
    if "memo=bloodline" in d["spans"]:
        assert "memo=foreign" in d["spans"]
    assert d["spans"].count("underline") >= 2
    check(s.probe("\x1b[97;5u"), cursor=0)
    run_line(s, '\x05\x15bloodline perf dump > "$ZDOTDIR/stats"')
    run_line(s, 'bloodline log dump --last 5s > "$ZDOTDIR/recent"')
    assert "redraw" in (s.root / "stats").read_text()
    assert "editor started" in (s.root / "recent").read_text()
    assert "editor finished" in (s.root / "test.log").read_text()
    assert "fake-a fake-b" in (s.root / "settings").read_text()
    assert "echo (x)" not in (s.root / "test.log").read_text()

with Session(binary, before="""
BLOODLINE_PROMPT=0
BLOODLINE_HIGHLIGHT=0
BLOODLINE_SUGGEST=0
BLOODLINE_COMPLETE=0
BLOODLINE_SELECTION=0
BLOODLINE_PAIRS=0
BLOODLINE_HISTORY=0
BLOODLINE_MOVEMENT=0
BLOODLINE_MOUSE=0
BLOODLINE_EXTENDED_KEYS=0
BLOODLINE_SHELL_INTEGRATION=0
""") as s:
    check(s.probe("echo (", .25), buffer="echo (", spans="", editing=0, menu="", ghost="", mouse=0)
    assert b"READY> " in s.trace and b"\x1b]133;" not in s.trace and b"\x1b[>1u" not in s.trace


with Session(binary, files={"alpha.txt": "", "alpine.txt": ""}, after=manual) as s:
    wait_for(s, "cat al\t", menu="menu", index=1)
    check(wait_for(s, "ph", menu="menu", choices="alpha.txt"), buffer="cat alph", index=0)
    check(s.probe("\r"), buffer="cat alpha.txt ", menu="")
    original = "cat alphZZ --tail"
    d = wait_for(s, "\x15" + original + "\x1b[D" * 9 + "\t", index=1)
    check(d, buffer="cat alpha.txt --tail")
    check(s.probe("\x1b", .1), buffer=original, cursor=8)
    wait_for(s, "\t", index=1)
    check(s.probe("\r"), buffer="cat alpha.txt --tail", cursor=13)
    s.send("\x03")
    s.until(READY)
    wait_for(s, "cat al\t", menu="menu", index=1)
    d = s.probe("\x1b[13;5u")
    assert sorted(d["buffer"].split()) == ["alpha.txt", "alpine.txt", "cat"], d

with Session(binary, after=manual + r"""
bloodline mouse --mode simple
bloodline --set-delayed-startup-ms 0
""", files={"doc.md": "", "docs.txt": ""}) as s:
    d = wait_for(s, "\x1b[7;8Rcat do\t", menu="menu", index=1)
    words = d["choices"].splitlines()
    assert len(words) == 2, d
    check(s.probe("\x1b[<0;16;10M\x1b[<0;16;10m"), buffer=f"cat {words[1]} ", menu="")
    check(s.probe("\x1b[<64;1;2M"), mouse=1)
    check(s.probe("\x1b", .1), mouse=0)
    check(s.probe("a"), mouse=0)

with Session(binary, before="""
BLOODLINE_PROMPT=1
BLOODLINE_PS1='BL_COPY %~ > '
BLOODLINE_RPS1=''
""", after=manual + r"""
bloodline create-prompt-widget copy-buffer --name BL_COPY '[copy]'
bloodline --set-delayed-startup-ms 0
""") as s:
    check(s.probe("\x1b[6;12Recho ok"), origin=6)
    s.send("\x1b[<0;2;6M")
    s.until(b"\x1b]52;c;ZWNobyBvaw==\x07")
    check(s.probe(), buffer="echo ok")

with Session(binary, before="BLOODLINE_TAB=0\nbindkey '^I' end-of-line", files={"alpha": ""}) as s:
    check(s.probe("cat al\x01\t", .3), cursor=6, menu="", ghost="")


with Session(binary, before="bindkey -v", after=manual + "\nbindkey -M vicmd '^]' _bl_probe_test") as s:
    check(s.probe("echo ab\x1b", .25), keymap="vicmd", buffer="echo ab", mouse=0)
    check(s.probe("0"), cursor=0)
    check(s.probe("iX"), buffer="Xecho ab", keymap="main")

print(f"{checks} interactive feature checks passed")

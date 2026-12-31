"""Exercise ZLE widgets in a clean interactive shell, without running typed input."""
import fcntl
import os
from pathlib import Path
import pty
import select
import struct
import sys
import tempfile
import termios
import time

binary = Path(sys.argv[1] if len(sys.argv) > 1 else "bin/bloodline").resolve()
ready = b"\x1b[?2004h"


def until(fd, marker):
    deadline = time.monotonic() + 4
    output = bytearray()
    while marker not in output:
        remaining = deadline - time.monotonic()
        assert remaining > 0 and select.select([fd], [], [], remaining)[0], output[-400:]
        chunk = os.read(fd, 65536)
        assert chunk, output[-400:]
        output.extend(chunk)
    assert b"bad file descriptor" not in output and b"command not found" not in output, output
    return output


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root / "history").write_text("git diff --stat\n")
    (root / "ExampleDocument.md").touch()
    git = root / "git"
    git.write_text("""#!/bin/sh
while [ ! -e "$ZDOTDIR/release" ]; do sleep 0.01; done
printf '# branch.head test-branch\\n'
""")
    git.chmod(0o700)
    (root / ".zshrc").write_text("""
HISTFILE=$ZDOTDIR/history
setopt promptsubst
BLOODLINE_PROMPT=1
BLOODLINE_TRANSIENT=1
BLOODLINE_FINAL_PROMPT='SUBMITTED> '
autoload -Uz compinit
compinit -D -i
eval "$("$BLOODLINE_BIN" init zsh)"
probe() {
  print -r -- "$BUFFER|$CURSOR|$POSTDISPLAY" > "$ZDOTDIR/result"
  BUFFER=''
  zle accept-line
}
zle -N probe
bindkey '^G' probe
large_reply() {
  BUFFER=echo
  repeat 1200; do BUFFER+=' --flag'; done
  _bloodline_redraw
  BUFFER="spans=$#region_highlight"
  CURSOR=$#BUFFER
}
zle -N large_reply
bindkey '^T' large_reply
""")
    pid, fd = pty.fork()
    if not pid:
        os.chdir(root)
        os.environ.update(ZDOTDIR=directory, TERM="xterm-256color", BLOODLINE_BIN=str(binary),
                          PATH=directory + os.pathsep + os.environ["PATH"])
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 160, 0, 0))
        os.execlp("zsh", "zsh", "-i")
    try:
        until(fd, ready)
        os.write(fd, b"echo typed")
        until(fd, b"typed")
        (root / "release").touch()
        until(fd, b"test-branch")
        cases = [
            ("", "echo typed|10|"),
            ("\x14", "spans=1201|10|"),
            ("echo ([", "echo ([])|7|"),
            ("echo ()", "echo ()|7|"),
            ("echo [\x7f", "echo |5|"),
            ("echo '你好'", "echo '你好'|9|"),
            ("echo \\(", "echo \\(|7|"),
            ('echo test\x1b[1;2D\x1b[1;2D"', 'echo te"st"|11|'),
            ("echo \x1b[200~(abc\x1b[201~", "echo (abc|9|"),
            ("git show --st", "git show --st|13|at"),
            ("echo ExDoc\x1b/", "echo ExampleDocument.md |24|"),
            ("echo path/dir\x1b[1;3D\x1b[1;3D", "echo path/dir|9|"),
            ('echo path/dir\x1b[1;4D"', 'echo path/"dir"|15|'),
        ]
        for keys, expected in cases:
            if keys:
                os.write(fd, keys.encode())
                # Let ZLE redraw and publish POSTDISPLAY before reading it.
                until(fd, b"\x1b[")
                time.sleep(0.04)
            os.write(fd, b"\x07")
            output = until(fd, ready)
            assert b"SUBMITTED>" in output, output
            actual = (root / "result").read_text().rstrip("\n")
            assert actual == expected, (keys, actual, expected)
            if b"test-branch" not in output:
                until(fd, b"test-branch")
        print(f"{len(cases)} editor checks passed")
    finally:
        os.close(fd)
        os.waitpid(pid, 0)

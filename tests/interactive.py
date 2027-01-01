"""Check the release binary, then time a real ZLE session with isolated history."""
import argparse
import fcntl
import os
from pathlib import Path
import pty
import resource
import select
import statistics
import struct
import subprocess
import sys
import tempfile
import termios
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("binary", nargs="?", default="bin/bloodline", type=Path)
parser.add_argument("--zshrc", type=Path, help="benchmark only, sourcing this trusted zshrc")
options = parser.parse_args()
binary = options.binary.resolve()
if not options.zshrc:
    mib = 1024**2
    size = binary.stat().st_size
    assert size <= 2 * mib, size
    with tempfile.NamedTemporaryFile() as history:
        history.seek(128 * mib)
        history.write(b"\ngit status\n")
        history.flush()
        # Exercise a split record, a large batch, cache hits and a long paste.
        requests = b"Hother --verbose --release\0" * 1024 + b"Bgit\0" + b"Bgit status2\0" * 2000 + b"B" + b"a " * 8192 + b"\0"
        replies = subprocess.check_output(
            [binary, "edit", "--highlight", "--suggest", "--complete", "--histfile", history.name],
            input=requests, timeout=10)
        assert replies.startswith(b" status\n0 3 ") and replies.count(b"\0") == 2002
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        if sys.platform != "darwin":
            rss *= 1024
        print(f"binary {size:,} bytes, edit peak RSS {rss / mib:.2f} MiB")
        assert rss <= 16 * mib, rss


def receive(fd):
    """Wait for quiet but timestamp the last byte, excluding that wait."""
    assert select.select([fd], [], [], 3)[0], "ZLE timed out"
    data = bytearray()
    while True:
        chunk = os.read(fd, 65536)
        assert chunk, "shell closed"
        data.extend(chunk)
        last = time.perf_counter()
        if not select.select([fd], [], [], 0.012)[0]:
            return last, data


with tempfile.TemporaryDirectory() as root:
    Path(root, ".zshrc").write_text("""
HISTFILE=$ZDOTDIR/history
PROMPT='READY> '
BLOODLINE_PROMPT=0
check_accept() {
  [[ $BUFFER == "git commit -m 'fix bug' later" ]] && print -r -- ok > "$ZDOTDIR/accepted"
  BUFFER=''
  zle accept-line
}
zle -N check_accept
bindkey '^X' check_accept
eval "$("$BLOODLINE_BIN" init zsh)"
""")
    Path(root, "history").write_text("git commit -m 'fix bug' later\n")
    if options.zshrc:
        Path(root, ".zshrc").write_text("""
function bloodline { "$BLOODLINE_BIN" "$@" }
source "$BLOODLINE_BENCH_RC"
""")
    launched = time.perf_counter()
    pid, fd = pty.fork()
    if not pid:
        if options.zshrc:
            os.environ["BLOODLINE_BENCH_RC"] = str(options.zshrc.resolve())
        os.environ.update(ZDOTDIR=root, TERM="xterm-256color", BLOODLINE_BIN=str(binary))
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 160, 0, 0))
        os.execlp("zsh", "zsh", "-i")
    try:
        times = []
        endings = [b"\x03"] * 5 if options.zshrc else [b"\x06\x18", b"\x03", b"\x15\n"]
        for end in endings:
            prompt = bytearray()
            while b"\x1b[?2004h" not in prompt:
                prompt.extend(receive(fd)[1])
            if not times:
                print(f"first ZLE prompt observed after {(time.perf_counter() - launched) * 1000:.1f} ms")
            if options.zshrc:
                time.sleep(.1)
                while select.select([fd], [], [], 0.01)[0]:
                    receive(fd)
            else:
                assert b"READY> " in prompt and b" done " not in prompt, prompt
            for i, char in enumerate(b"git commit -m 'fix bug'"):
                start = time.perf_counter()
                os.write(fd, bytes([char]))
                last, output = receive(fd)
                times.append((last - start) * 1000)
                if i == 0:
                    assert b"\x1b[" in output, "missing ZLE highlighting"
                    if not options.zshrc:
                        assert b"later" in output, output
            os.write(fd, end)
        if not options.zshrc:
            assert Path(root, "accepted").read_text().strip() == "ok"
        print(f"{len(times)} keys, median {statistics.median(times):.2f} ms, "
              f"p95 {sorted(times)[int(len(times) * .95)]:.2f} ms, max {max(times):.2f} ms")
    finally:
        os.close(fd)
        os.waitpid(pid, 0)

# Exercise the real automatic popup independently of the user's aliases,
# prompt, and terminal dimensions. Check bytes, not host-specific timings.
if not options.zshrc:
    from terminal_session import Session

    files = {f"doc-{i:03}.txt": "" for i in range(210)}
    with Session(binary, files=files, after="bloodline --set-delayed-startup-ms 0") as shell:
        state = shell.probe("\x1b[7;8Rcat do", .4)
        assert state["menu"] == "menu" and state["index"] == "0", state["menu"]
        shell.read()
        frames, ms = [], []
        for i in range(32):
            start = time.perf_counter()
            shell.send(f"\x1b[<35;15;{i%10+9}M")
            frame = shell.until(b"\x1b[?2026l")
            ms.append((time.perf_counter() - start) * 1000)
            frames.append(len(frame))
            assert b"\x1b[J" not in frame and "╭".encode() not in frame, frame
            assert b"$'\\e[" not in frame, frame
            # The old and new selection rows must both erase any stale tail.
            assert frame.count(b"\x1b[0m\x1b[K") == (1 if i == 0 else 2), frame
        print(f"{len(frames)} hover frames, median {statistics.median(frames):.0f} bytes, "
              f"median {statistics.median(ms):.2f} ms, p95 {sorted(ms)[int(len(ms)*.95)]:.2f} ms")

    # Once a dropdown is visible, the response of interest is the completed
    # replacement frame. Clearing the terminal between letters causes flicker.
    files = {f"project-{i:02}/README": "" for i in range(36)}
    with Session(binary, files=files, after="bloodline --set-delayed-startup-ms 0") as shell:
        state = shell.probe("\x1b[5;8Rcd ", .4)
        assert state["menu"] == "menu"
        shell.read()
        elapsed = []
        for char in "project-":
            start = time.perf_counter()
            shell.send(char)
            frame = shell.until(b"\x1b[?2026l")
            elapsed.append((time.perf_counter() - start) * 1000)
            assert b"\x1b[J" not in frame and b"\x1b[?2026h" in frame, frame
        state = shell.probe()
        assert state["buffer"] == "cd project-" and state["menu"] == "menu", state["buffer"]
        print(f"{len(elapsed)} dropdown updates, median {statistics.median(elapsed):.2f} ms, "
              f"max {max(elapsed):.2f} ms, no clears")

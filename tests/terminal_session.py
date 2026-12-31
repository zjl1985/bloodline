"""A private zsh PTY with a read-only widget for inspecting live ZLE state."""

import fcntl
import os
from pathlib import Path
import pty
import re
import select
import signal
import struct
import tempfile
import termios
import time


READY = b"\x1b[?2004h"
ERROR = re.compile(rb"(?:_bl_\w+|_bloodline_\w+|bloodline-\w+):(?:[^:\r\n]+:)?\d+:|bad file descriptor|command not found:|parse error near")
FIELDS = (
    "buffer cursor ghost mark selected menu index choices descriptions mouse origin "
    "tip leader directory lhs rhs history_info cancelled spans keymap message timer editing "
    "auto_fd gen_fd popup metadata"
).split()

RC = r"""
HISTFILE=$ZDOTDIR/history
HISTSIZE=2000 SAVEHIST=1000
KEYTIMEOUT=4
PROMPT='READY> '
BLOODLINE_PROMPT=0
BLOODLINE_PROMPT_GIT=0
setopt promptsubst
__BEFORE__
eval "$("$BLOODLINE_BIN" init zsh)"
__AFTER__
_bl_probe_test() {
  print -rN -- "$BUFFER" "$CURSOR" "$POSTDISPLAY" "$MARK" "$REGION_ACTIVE" \
    "$_bl_menu_mode" "$_bl_selected" "${(F)_bl_values}" "${(F)_bl_desc}" \
    "$_bl_mouse" "$_bl_origin_row" "$_bl_tooltip" "$_bl_leader_until" "$_bl_dir_index" \
    "$_bl_render_left" "$_bl_render_right" "$_bl_history_info" "${(F)_bl_cancelled}" \
    "${(F)region_highlight}" "$KEYMAP" "$_bl_message" "$_bl_timer" "$_bloodline_editing" \
    "$_bl_auto_fd" "$_bl_gen_fd" "$_bl_popup" "$_bl_last_rc|$_bl_last_pipe" > "$ZDOTDIR/state.tmp"
  command mv -- "$ZDOTDIR/state.tmp" "$ZDOTDIR/state"
}
zle -N _bl_probe_test
bindkey '^]' _bl_probe_test
"""


class Session:
    def __init__(self, binary="bin/bloodline", before="", after="", files=None,
                 width=100, height=28, root=None, cwd=None, env=None):
        self.temp = tempfile.TemporaryDirectory() if root is None else None
        self.root = Path(self.temp.name if self.temp else root).resolve()
        self.trace = bytearray()
        for name, value in (files or {}).items():
            dest = self.root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_text(value)
            if value.startswith("#!"):
                dest.chmod(0o700)
        (self.root / ".zshrc").write_text(RC.replace("__BEFORE__", before).replace("__AFTER__", after))
        binary = str(Path(binary).resolve())
        self.pid, self.fd = pty.fork()
        if not self.pid:
            os.chdir(cwd or self.root)
            os.environ.clear()
            os.environ.update(
                HOME=str(self.root), ZDOTDIR=str(self.root), TERM="xterm-256color",
                BLOODLINE_BIN=binary, PATH=str(self.root) + ":/usr/bin:/bin:/usr/sbin:/sbin",
                LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8", TZ="UTC", **(env or {})
            )
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", height, width, 0, 0))
            os.execlp("zsh", "zsh", "-i")
        try:
            self.until(READY)
        except BaseException:
            self.close()
            raise

    def send(self, keys):
        if isinstance(keys, str):
            keys = keys.encode()
        while keys:
            n = os.write(self.fd, keys)
            keys = keys[n:]

    def read(self, seconds=0.08, until=None):
        data = bytearray()
        stop = time.monotonic() + seconds
        while time.monotonic() < stop:
            if not select.select([self.fd], [], [], max(0, stop - time.monotonic()))[0]:
                break
            chunk = os.read(self.fd, 65536)
            if not chunk:
                raise RuntimeError(f"shell exited: {self.trace[-700:]!r}")
            data.extend(chunk)
            self.trace.extend(chunk)
            if ERROR.search(self.trace[-len(chunk)-300:]):
                raise AssertionError(self.trace[-1000:])
            if until and until in data:
                break
        return bytes(data)

    def until(self, marker, timeout=4):
        data = self.read(timeout, marker)
        assert marker in data, (marker, self.trace[-1000:])
        return data

    def probe(self, keys=b"", delay=0.04):
        self.send(keys)
        self.read(delay)
        file = self.root / "state"
        file.unlink(missing_ok=True)
        self.send(b"\x1d")
        stop = time.monotonic() + 3
        while not file.exists():
            self.read(0.01)
            assert time.monotonic() < stop, self.trace[-1000:]
        parts = file.read_bytes().decode().split("\0")
        assert len(parts) == len(FIELDS) + 1, parts
        return dict(zip(FIELDS, parts))

    def resize(self, width, height):
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", height, width, 0, 0))
        self.read(.08)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
            deadline = time.monotonic() + 1
            while not os.waitpid(self.pid, os.WNOHANG)[0]:
                if time.monotonic() > deadline:
                    os.kill(self.pid, signal.SIGKILL)
                    os.waitpid(self.pid, 0)
                    break
                time.sleep(0.01)
        if self.temp:
            self.temp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

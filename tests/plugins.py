"""Exercise plugin locking and emitted shell code in an isolated local fixture."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading


binary = Path(sys.argv[1] if len(sys.argv) > 1 else "bin/bloodline").resolve()


class PluginServer(BaseHTTPRequestHandler):
    payload = b"print -r -- remote-one\n"
    requests = 0

    def do_GET(self):
        PluginServer.requests += 1
        if self.path != "/scripts/test.zsh?raw=1" or self.payload is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(self.payload)))
        self.end_headers()
        self.wfile.write(self.payload)

    def log_message(self, *args):
        pass


def plugin(*args, ok=True):
    result = subprocess.run([binary, "plugin", *args], cwd=root, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    assert (result.returncode == 0) == ok, (args, result.stderr, result.stdout)
    return result.stdout.decode()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=repo, env=env, timeout=8).decode().strip()


def source():
    text = plugin("source")
    return subprocess.check_output(["zsh", "-f"], input=text.encode(), cwd=root,
                                   env=env, timeout=5).decode().splitlines()


with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), PluginServer) as server:
    root = Path(tmp).resolve()
    config = root / "plugins.toml"
    data = root / "plugin data"
    repo = root / "local git"
    repo.mkdir()
    env = dict(PATH=os.environ["PATH"], HOME=str(root), BLOODLINE_DATA_DIR=str(data),
               BLOODLINE_CONFIG_FILE=str(config), TZ="UTC", LC_ALL="C",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/scripts/test.zsh?raw=1"
    plugin("init")
    plugin("lock")
    assert json.loads((data / "bloodline.lock").read_text())["plugins"] == []
    plugin("add", "remote-one", "--remote", url, "--hook", "pre=print pre", "--hook", "post=print post")
    plugin("add", "bad", "--remote", "file:///etc/passwd", ok=False)
    plugin("add", "bad", "--remote", url, "--tag", "v1", ok=False)
    plugin("source", ok=False)
    assert PluginServer.requests == 0
    plugin("lock")
    plugin("lock")
    assert source() == ["pre", "remote-one", "post"]
    assert PluginServer.requests == 1
    PluginServer.payload = b"print -r -- remote-two\n"
    plugin("update", "remote-one")
    assert source() == ["pre", "remote-two", "post"]
    PluginServer.payload = None
    plugin("update", "remote-one", ok=False)
    assert source() == ["pre", "remote-two", "post"]
    cached = list((data / "remotes").rglob("test.zsh"))
    assert len(cached) == 1
    cached[0].write_text("touch BAD\n")
    assert plugin("source", ok=False) == ""
    assert not (root / "BAD").exists()
    PluginServer.payload = b"print -r -- remote-two\n"
    plugin("update", "remote-one")
    server.shutdown()
    thread.join(timeout=2)

    git("init", "-q")
    git("config", "user.name", "test")
    git("config", "user.email", "test@example.invalid")
    script = repo / "plugin.zsh"
    for rev in ("v1", "v2"):
        script.write_text("print -r -- " + rev + "\n")
        git("add", "plugin.zsh")
        git("commit", "-qm", rev)
        git("tag", rev)
    plugin("add", "old", "--git", repo.as_uri(), "--tag", "v1")
    plugin("add", "new", "--git", repo.as_uri(), "--tag", "v2")
    plugin("lock")
    locked = json.loads((data / "bloodline.lock").read_text())["plugins"]
    by_name = {item["name"]: item for item in locked}
    assert by_name["old"]["dir"] != by_name["new"]["dir"]
    assert by_name["old"]["commit"] == git("rev-parse", "v1")
    assert by_name["new"]["commit"] == git("rev-parse", "v2")
    assert source() == ["pre", "remote-two", "post", "v1", "v2"]
    plugin("update", "new")
    assert source()[-2:] == ["v1", "v2"]

    local = root / """literal $(touch BAD) $HOME ' " {{ name }}"""
    local.mkdir()
    (local / "quoted $(touch BAD) ' file.zsh").write_text("print custom\n")
    with config.open("a") as file:
        file.write("""
[templates]
demo = '''{{ hooks?.pre | nl }}{% for file in files %}source "{{ file }}"
{% endfor %}{{ hooks?.post | nl }}'''
""")
    plugin("add", "literal", "--local", str(local), "--apply", "demo",
           "--hook", "pre=print before", "--hook", "post=print after")
    assert source()[-3:] == ["before", "custom", "after"]
    assert not (root / "BAD").exists()
    with config.open("a") as file:
        file.write('\n[plugins.inline]\ninline = "print hi"\n[plugins.inline.hooks]\npre = "print before"\n')
    assert source()[-2:] == ["before", "hi"]
    plugin("remove", "literal")
    assert "custom" not in source()
    assert "templates" in config.read_text()

print("Plugin HTTP, cache integrity, independent revisions, hooks and templates passed")

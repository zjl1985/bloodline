"""Exercise the release binary's history and completion data formats offline."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile


binary = Path(sys.argv[1] if len(sys.argv) > 1 else "bin/bloodline").resolve()


def run(*args, data=b"", ok=True):
    result = subprocess.run([binary, *args], input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=env, cwd=root, timeout=8)
    assert (result.returncode == 0) == ok, (args, result.returncode, result.stderr)
    return result.stdout.decode()


def git(*args):
    subprocess.run(["git", *args], cwd=root, env=env, check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory).resolve()
    env = dict(HOME=str(root), TZ="UTC", PATH=str(root) + os.pathsep + os.environ["PATH"],
               LC_ALL="C", XDG_DATA_HOME=str(root / "data"), XDG_CACHE_HOME=str(root / "cache"),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    for name in ("history", "help", "suggest", "time", "settings", "editor", "mouse", "log", "key",
                 "set-style", "set-cursor", "suggestions", "perf", "create-prompt-widget",
                 "run-tutorial", "complete", "init", "plugin", "prompt", "highlight"):
        assert name in run(name, "--help"), name
    assert "inlineSuggestionAccept" in run("key", "list", "Right")
    assert "inline-preview" in run("settings", "--all")
    now = int(run("time"))
    assert now > 0
    assert run("time", "--format", "%F %H").strip() == datetime.fromtimestamp(
        now / 10**9, timezone.utc).strftime("%Y-%m-%d %H")
    subprocess.run(["zsh", "-n"], input=run("init", "zsh").encode(), check=True)
    loader = run("init", "zsh", "--cache")
    subprocess.run(["zsh", "-n"], input=loader.encode(), check=True)
    cached_scripts = list((root / "cache/bloodline").glob("init-*.zsh"))
    assert len(cached_scripts) == 1, cached_scripts
    check_loaded = subprocess.run(
        ["zsh", "-ic", 'eval "$($0 init zsh --cache)" && print -r -- "$_bloodline_loaded"', str(binary)],
        env=env, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=8,
    )
    assert check_loaded.returncode == 0 and check_loaded.stdout.decode().strip().endswith("1"), check_loaded
    assert Path(str(cached_scripts[0]) + ".zwc").exists()

    journal = root / "data/bloodline/history.jsonl"
    (root / "shell").write_text(": 1700000000:3;echo 你好\\\nagain\n: 1700000008:0;git log\n")
    assert "imported 2" in run("history", "import", "shell")
    assert "imported 0" in run("history", "import", "shell")
    assert stat.S_IMODE(journal.stat().st_mode) == 0o600
    assert run("history", "list", "--null") == "git log\0echo 你好\nagain\0"
    if shutil.which("sqlite3"):
        with sqlite3.connect(root / "atuin.db") as db:
            db.execute("""CREATE TABLE history (id, timestamp, duration, exit, command, cwd,
                          session, hostname, deleted_at)""")
            db.executemany("INSERT INTO history VALUES (?,?,?,?,?,?,?,?,?)", [
                ("a", 1700000020000000000, 17000000, 3, "echo 'ok'", "/a", "A", "host", None),
                ("b", 1700000022000000000, 5000000, 0, "deleted", "/b", "B", "host", 1)])
        assert "imported 1" in run("history", "import", "atuin.db")
        latest = json.loads(run("history", "list", "--limit", "1", "--json"))
        assert latest["es"] == 3 and latest["duration"] == 17000000 and latest["cmd"] == "echo 'ok'"
        assert "deleted" not in journal.read_text()

    def append(n):
        cmd = f"echo value {n} 文"
        uid = run("history", "start", "--cwd", f"/dir/{n % 2}", "--session", str(n),
                  "--host", "node", data=cmd.encode()).strip()
        run("history", "end", "--id", uid, "--status", str(n), "--pipestatus", f"0 {n}")
        return uid, cmd

    with ThreadPoolExecutor(max_workers=6) as pool:
        appended = dict(pool.map(append, range(30)))
    events = [json.loads(line) for line in journal.read_text().splitlines()]
    rows = [json.loads(line) for line in run("history", "list", "--json").splitlines()]
    assert len(appended) == 30 and len(events) >= 63
    for row in rows[:30]:
        assert row["cmd"] == appended[row["id"]] and row["es"] == int(row["sesh"])
        assert row["host"] == "node" and row["ps"] == "0 " + row["sesh"]
    local = next(r["cmd"] for r in rows if r["cwd"] == "/dir/0")
    assert "echo" + run("suggest", "--backend", "jsonl", "--cwd", "/dir/0", "--", "echo") == local
    assert "echo" + run("suggest", "--backend", "jsonl", "--prefer", "global", "echo") == rows[0]["cmd"]
    with journal.open("ab") as stream:
        stream.write(b'{"cmd":')
    run("history", "start", data=b"echo recovered")
    assert run("history", "list", "--limit", "1").strip() == "echo recovered"
    (root / "target").write_text("unchanged")
    (root / "link").symlink_to(root / "target")
    run("history", "start", "--jsonl-path", "link", data=b"ls", ok=False)
    assert (root / "target").read_text() == "unchanged"

    (root / "src/App").mkdir(parents=True)
    (root / "src/Other").mkdir()
    for name in ("App/f1.md", "App/f9.md", "App/fX.md", "Other/f3.md", "Other/README", "Other/.hidden"):
        (root / "src" / name).touch()
    def paths(q, *extra):
        return set(run("complete", "paths", "--query", q, "--words", *extra).splitlines())
    assert paths("src/@(App|Other)/f[[:digit:]].md") == {"src/App/f1.md", "src/App/f9.md", "src/Other/f3.md"}
    assert paths("src/+(App)/f{1,9}.md") == {"src/App/f1.md", "src/App/f9.md"}
    assert paths("src/!(Other)/*.md") == {"src/App/f1.md", "src/App/f9.md", "src/App/fX.md"}
    assert paths("sc/Ohr/rme") == {"src/Other/README"}
    assert not paths("sc/Ohr/rme", "--fuzzy-mode", "folder-prefixes")
    assert paths("src/Other/*", "--dotglob") - paths("src/Other/*") == {"src/Other/.hidden"}
    assert not paths("$(touch BAD)")
    assert run("complete", "rank", "--query", "ac", "--words",
               data=b"AbC\nacd\nAbC\ndummy\n") == "acd\nAbC\n"
    assert run("complete", "rank", "--query", "ac", "--fuzzy-mode", "none", "--words",
               data=b"AbC\nacme\n") == "acme\n"
    assert "\x1b]52;" not in run("complete", "rank", data=b"safe\t\x1b]52;c;data\x07\n")
    assert "\x1b[32m" in run("complete", "rank", data=b"safe\t\x1b[32mgreen\x1b[0m\tframe2\n")

    help_text = b"Commands:\n  build   Build now\nOptions:\n  -o, --output <PATH>   File\n  --color    Choose [possible values: red, blue]\n"
    run("complete", "generate", "--stdin", "demo", data=help_text)
    run("complete", "generate", "--stdin", "demo", "build", data=b"  --fast  Run $(touch BAD)\n")
    assert "build" in run("complete", "list", "demo")
    assert "--fast" not in run("complete", "list", "demo")
    assert "--fast" in run("complete", "list", "demo", "build")
    assert run("complete", "list", "demo", "--previous", "--color", "--words") == "blue\nred\n"
    run("complete", "generate", "--stdin", "../escaped", data=help_text, ok=False)
    run("complete", "generate", "--stdin", "demo", data=b"no useful input", ok=False)
    assert "--output" in run("complete", "list", "demo")
    assert not (root / "BAD").exists()
    exe = root / "demo"
    exe.write_text("#!/bin/sh\nexec sleep 2\n")
    exe.chmod(0o700)
    run("complete", "generate", "--engine", "builtin", "--strategy", "run-help", "--timeout-ms", "25", "demo", ok=False)
    exe.write_text("#!/bin/sh\necho called >> ran\n")
    man = root / "man"
    man.write_text("#!/bin/sh\nprintf 'OPTIONS\\n   --manual\\n     Parsed the manual\\n'\n")
    man.chmod(0o700)
    run("complete", "generate", "--engine", "builtin", "--strategy", "man-page", "demo")
    assert "--manual\tParsed the manual" in run("complete", "list", "demo")
    assert not (root / "ran").exists()
    helper = root / "flycomp"
    helper.write_text("""#!/bin/sh
printf '%s\\n' "$@" > flyargs
echo '{"command":{"args":[{"long":"--synth","description":"Generated"}]}}'
""")
    helper.chmod(0o700)
    run("complete", "generate", "--engine", "flycomp", "--sandbox", "demo")
    assert "--synth\tGenerated" in run("complete", "list", "demo")
    assert "--sandbox" in (root / "flyargs").read_text().splitlines()
    assert not (root / "ran").exists()

    git("init", "-q")
    git("config", "user.email", "test@example.invalid")
    git("config", "user.name", "test")
    git("add", "src")
    git("commit", "-qm", "fixture")
    git("branch", "topic-data")
    git("tag", "v0.1")
    (root / "src/Other/README").write_text("something")
    git("stash", "push", "-q", "-m", "example")
    refs = run("complete", "git", "--records")
    assert "ref\ttopic-data\t" in refs and "ref\tv0.1\t" in refs and "stash\tstash@{0}\t" in refs, refs
    assert run("complete", "git", "--query", "topi", "--no-mtime") == "topic-data\n"

print("CLI, cache, concurrent history, import, glob and Git checks passed")

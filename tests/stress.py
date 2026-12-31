"""Test arbitrary unfinished lines against the release ZLE worker."""
import argparse
import os
from pathlib import Path
import random
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("binary", nargs="?", type=Path, default=Path("bin/bloodline"))
parser.add_argument("--seed", type=int, default=39089)
parser.add_argument("--count", type=int, default=2400)
opts = parser.parse_args()

rng = random.Random(opts.seed)
atoms = [
    "echo", "foo", " ", "  ", ">", "<<<", "<<-", "|", "$", "\\", "\n", ";;",
    '"', "case ", "in ", "esac", "do", "for ", "echo ", "A=", "''", "\x1b",
    "#", "&&", "✔︎", "🌐", "微", "\u0301", "δ", "\t", "()", "[]", "((", "(a)",
    "ir", "!", ":", "*", "@", "{", "}", " +", "$(", "${", "\x7f", "(", ")",
    chr(96), "'", "<", "?", "end", "[[", "]]",
]
lines = ["".join(rng.choices(atoms, k=rng.randint(1, 74))) for _ in range(opts.count)]
lines.extend([
    "()" * 8192, 'x "' * 3400, "()[]{}" * 2730, "中" * 5400, "a " * 8192,
    '$(a "x")' * 2000, "\n" * 16000, "cat <<EOF\n" + "$HOME" * 2860 + "\nEOF\n",
])
requests = b"".join(b"B" + line.encode() + b"\0" for line in lines)
with tempfile.TemporaryDirectory() as root:
    try:
        result = subprocess.run(
            [opts.binary.resolve(), "edit", "--highlight", "--pairs", "--variables", "HOME"],
            cwd=root, env={"PATH": os.defpath, "HOME": root, "TZ": "UTC", "LC_ALL": "C"},
            input=requests, capture_output=True, timeout=12,
        )
    except subprocess.TimeoutExpired as exc:
        index = (exc.stdout or b"").count(b"\0")
        raise AssertionError((opts.seed, index, lines[index][:240])) from exc
    records = result.stdout.split(b"\0")
    if result.returncode or len(records) != len(lines) + 1:
        raise AssertionError((opts.seed, len(records), result.returncode, result.stderr[-400:]))
    for line, record in zip(lines, records):
        fields = record.decode().split("\n")
        pairs = [int(i) for i in fields[1].split()]
        assert len(pairs) % 4 == 0 and all(0 <= i < len(line) for i in pairs)
        for span in fields[2:]:
            if not span:
                continue
            start, end, attrs = span.split(" ", 2)
            assert 0 <= int(start) < int(end) <= len(line), (line[:240], span)
            assert attrs
    print(f"Verified {len(lines)} buffers (seed {opts.seed}), largest reply {max(map(len, records)):,} bytes")

"""Freeze contiguous ordinary shell activity before training."""

import hashlib
import json
import re
import zipfile
from pathlib import Path


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(path, rows):
    b = "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in rows).encode()
    file = Path(path)
    if file.exists() and file.read_bytes() != b:
        raise ValueError(f"{file} differs from frozen data")
    file.write_bytes(b)
    print(path, len(rows), sha(b))


def read(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines()]


# Only portable shell basics and non-identifying path components.
ordinary = re.compile(
    r"(?:ls|cd|pwd|clear|whoami|id|uname|date|tree|du|df|which|wc|file|head|tail|less|more|cat|history|help|exit|logout|man|ps|top|bash|zsh|mkdir|touch)(?: +[./A-Za-z0-9_-]+)*"
)
words = set(
    "ls cd pwd clear whoami id uname date tree du df which wc file head tail less more cat history help exit logout man ps top bash zsh mkdir touch home personal root tmp usr var log bin opt dev etc Desktop Downloads Documents public share src test data files README README.md local work lib media backup user ubuntu kali student folder dir".split()
)


def benign(c):
    return ordinary.fullmatch(c) and all(
        t.startswith("-") or all(w in words or w in ("", ".", "..") for w in t.split("/")) for t in c.split()
    )


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    assert (
        sha(Path("real.zip").read_bytes())
        == "f1922981d9e96f8b02ac4e1a4608468189d8fe59a28228c3e0e6be27f4d6f176"
    )
    z = zipfile.ZipFile("real.zip")
    parts = {"test": [], "train": []}
    for name in sorted(z.namelist()):
        if not name.endswith(".json"):
            continue
        sid = sha(name.encode())[:12]
        dest = parts["test" if int(sid, 16) % 5 == 0 else "train"]
        hist = []
        last = None
        for line in z.read(name).splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            c = r.get("cmd", "").strip()
            key = (r.get("hostname"), r.get("username"))
            if key != last:
                hist = []
            last = key
            if r["cmd_type"] != "bash-command" or not benign(c):
                hist = []
                continue
            folder = Path(r.get("wd") or "").name
            if hist:
                dest.append(
                    dict(
                        session=sid,
                        history=hist[-8:],
                        folder=folder if folder in words else "?",
                        branch="?",
                        target=c,
                    )
                )
            hist = [] if c in ("exit", "logout") else hist + [[c, None]]
    assert not {x["session"] for x in parts["test"]} & {x["session"] for x in parts["train"]}
    for part, rows in parts.items():
        write(f"data/{part}.jsonl", rows)
        print(len(set(x["session"] for x in rows)), sum(x["target"].split()[0] in ("cd", "ls") for x in rows))

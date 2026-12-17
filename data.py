from pathlib import Path
import os
import re
from freeze import benign, sha, read, write

assert sha(Path("nl.cm").read_bytes()) == "3a72eaced7fa14a0938354cefc42b2dcafb2d47297102f1279086e18c3abe57e"
real = [dict(r, source="zenodo") for r in read("data/train.jsonl")]
nl = [
    dict(session=f"nl{i}", history=[], target=c, folder="?", branch="?", source="nl2bash")
    for i, c in enumerate(sorted(set(Path("nl.cm").read_text().splitlines())))
    if benign(c) and re.fullmatch(r"(?:ls|pwd|date|du|df|wc|uname|ps|tree|whoami|id)(?: -[a-zA-Z]+)*", c)
]
sessions = []
for line in Path("workflows.txt").read_text().splitlines():
    sessions.append(
        ("authored", [(s.split("!")[0], int(s.split("!")[1]) if "!" in s else 0) for s in line.split("|")])
    )
if os.getenv("REGENERATE"):
    for i in range(10):
        for section in Path(f".hf/teacher-{i}.txt").read_text().split("\n\n"):
            pairs = []
            for line in section.splitlines():
                m = re.fullmatch(r"(\d{1,3}) ([a-zA-Z0-9._ /-]{1,72})", line)
                if not m:
                    continue
                c = m[2].strip()
                if not re.match(
                    r"^(cd|ls|gti|git (status|diff|checkout|branch|log)|docker (build|ps|images|logs)|docker-compose (ps|logs)|pip|pytest|npm|bun|cargo (test|build|run|check)|go (test|build|run)|brew (info|search|list|update)|ssh|ffprobe|kubectl (get|logs|describe))\b",
                    c,
                ):
                    continue
                if re.search(
                    r"\b(rm|clean|delete|push|reset|sudo|dd|chmod|sh|exec|uninstall|destroy|remove|mkfs)\b|\d+\.\d+\.|--force| -[fD]\b",
                    c,
                ):
                    continue
                e = int(m[1])
                if c.startswith("cd ") and e:
                    break
                if not pairs or pairs[-1] != (c, e):
                    pairs.append((c, e))
            if len(pairs) >= 3:
                sessions.append(("qwen", pairs))
synth = []
for i, (source, pairs) in enumerate(sessions):
    folder, branch = "project", "main"
    for j, (c, e) in enumerate(pairs):
        if j:
            synth.append(
                dict(
                    session=f"s{i}",
                    history=pairs[max(0, j - 8) : j],
                    target=c,
                    folder=folder,
                    branch=branch,
                    source=source,
                )
            )
        if not e and c.startswith("cd "):
            folder = c.split()[-1]
        if not e and c.startswith(("git switch ", "git checkout ")):
            branch = c.split()[-1]
if not os.getenv("REGENERATE"):
    synth.extend(read("qwen.jsonl"))
rows = real + nl + synth
cmds = sorted(
    {
        r["target"]
        for r in rows
        if r["target"].split()[0]
        not in ("exit", "logout", "gti", "py.test", "uvicorn", "history", "bash", "zsh")
        and r["target"]
        not in (
            "npm ci",
            "cargo fmt",
            "cd ls -la",
            "cd -la",
            "cat",
            "cat /root",
            "man",
            "man ls -la",
            "npm tset",
            "git dif",
            "ffmpeg -i clips.mov out.mp4",
        )
    }
)
assert 0 < len(cmds) <= 724 and all(re.fullmatch("[a-zA-Z0-9._ /-]+", c) for c in cmds)
print(len(real), len(nl), len(synth), len({r["session"] for r in synth}), len(cmds))
if cmds != Path("commands.txt").read_text().splitlines():
    raise ValueError("Output vocabulary changed. Review it before training.")
write("data/public.jsonl", rows)

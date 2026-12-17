"""Generate public examples on a local Qwen server. Never read shell history here."""

import json
import urllib.request
import time
from pathlib import Path

topics = [
    "git branches diffs tests",
    "docker containers logs builds",
    "uv and pip python tests",
    "npm and bun scripts",
    "cargo rust builds",
    "go modules tests",
    "brew packages",
    "ssh aliases and ssh config checks",
    "ffmpeg video conversion",
    "kubectl deployments logs",
]
for i, topic in enumerate(topics):
    file = Path(f".hf/teacher-{i}.txt")
    if file.exists():
        continue
    prompt = f"""Write four distinct realistic terminal histories for developers working with {topic}. For each, output 9 lines, each in format: numeric_exit_code space actual_command. Blank lines between sessions. No comments, prose, prompts or markdown. Include ls, cd, typos followed by correction, failures followed by diagnosis then retries, and successes followed by a logical next step. Use short commands, ordinary project names, no personal data, no secrets, no IP addresses, no destructive commands, redirects, shell scripts or pipelines. Example format:
0 cd app
0 ls
127 gti status
0 git status"""
    body = dict(messages=[dict(role="user", content=prompt)], max_tokens=520, temperature=0.72, seed=51 + i)
    for retry in range(120):
        try:
            req = urllib.request.Request(
                "http://127.0.0.1:18519/v1/chat/completions",
                json.dumps(body).encode(),
                {"Content-Type": "application/json"},
            )
            ans = json.load(urllib.request.urlopen(req, timeout=180))["choices"][0]["message"]["content"]
            file.write_text(ans)
            print(topic, len(ans), flush=True)
            break
        except OSError:
            time.sleep(3)
    else:
        raise RuntimeError("teacher unavailable")

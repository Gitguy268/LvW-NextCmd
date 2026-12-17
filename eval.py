"""Exact matches. Abstentions and commands outside the vocabulary count as misses."""

from collections import Counter, defaultdict
import json
import sys
from freeze import read


def frequency(rows):
    counts = defaultdict(Counter)
    for r in rows:
        counts[r["history"][-1][0]][r["target"]] += 1
        counts[None][r["target"]] += 1

    def predict(r, p):
        for k in (r["history"][-1][0], None):
            choices = [c for c, n in counts[k].most_common() if c.startswith(p) and len(c) > len(p)]
            if choices:
                return choices[:3]
        return []

    return predict


def score(rows, predict):
    hits = Counter()
    for r in rows:
        c = r["target"]
        choices = predict(r, "")
        hits["top1"] += c in choices[:1]
        hits["top3"] += c in choices[:3]
        hits["prefix"] += c in predict(r, c[: len(c) // 2])[:1]
    return {k: round(100 * v / len(rows), 3) for k, v in hits.items()}


if __name__ == "__main__":
    test = read("data/test.jsonl")
    base = score(test, frequency(read("data/train.jsonl")))
    print("baseline", len(test), base)
    for name in sys.argv[1:]:
        from train import predictor

        s = score(test, predictor(name, test))
        s["gain"] = round(s["top1"] - base["top1"], 3)
        s["accuracy_pass"] = s["top1"] >= 35 and s["top3"] >= 50 and s["prefix"] >= 60 and s["gain"] >= 10
        print(name, s)
        open(f"runs/{name}/scores.json", "w").write(json.dumps(s))

import unittest
from pathlib import Path
from eval import frequency, score
from freeze import benign, read, sha


class Checks(unittest.TestCase):
    def test_safety(self):
        cmds = Path("commands.txt").read_text().splitlines()
        self.assertEqual(len(cmds), 223)
        self.assertEqual(cmds, sorted(set(cmds)))
        for c in cmds:
            self.assertRegex(c, r"^[a-zA-Z0-9._ /-]+$")
            self.assertNotRegex(c, r"\b(rm|dd|mkfs|sudo|chmod|curl|push|delete|reset|eval|sh|bash)\b")
        for c in (
            "ls; rm -rf /",
            "ls $TOKEN",
            "cat /etc/passwd",
            "cd alice@example.com",
            "ls https://a:b@host",
            "echo password",
        ):
            self.assertFalse(benign(c))

    def test_frequency(self):
        r = dict(history=[["pwd", 0]], target="ls")
        self.assertEqual(score([r], frequency([r])), dict(top1=100, top3=100, prefix=100))

    @unittest.skipUnless(Path("data/test.jsonl").exists(), "run ./run.sh data first")
    def test_frozen(self):
        self.assertEqual(
            sha(Path("data/test.jsonl").read_bytes()),
            "bc135f8fd16a79132c132a9d9cdc8831715fbef52fecb8b728e756feab438850",
        )
        test, train = [read("data/" + p + ".jsonl") for p in ["test", "public"]]
        self.assertFalse({r["session"] for r in test} & {r["session"] for r in train})
        self.assertTrue(all(len(r["history"]) <= 8 for r in test + train))

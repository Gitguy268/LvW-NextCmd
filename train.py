"""One causal pass ranks a fixed vocabulary of audited complete commands."""

from pathlib import Path
import math
import sys
import random
import torch
from torch import nn
import torch.nn.functional as F
from safetensors.torch import load_file, save_file
from freeze import read


def token(s):
    v = 2166136261
    for b in s.encode():
        v = ((v ^ b) * 16777619) & 0xFFFFFFFF
    return 1024 + v % 7168


def encode(row, prefix):
    h = row["history"][-8:]
    x = [0] * (16 - 2 * len(h))
    x.extend((token(row["folder"]), token(row["branch"])))
    for c, e in h:
        x.extend((1 if e is None else 2 + e % 256, token(c)))
    return x + [token(prefix)]


def catalog():
    return Path("commands.txt").read_text().splitlines()


class Block(nn.Module):
    def __init__(self, d, h, k):
        super().__init__()
        self.k = k
        self.n1 = nn.RMSNorm(d, eps=1e-5)
        self.n2 = nn.RMSNorm(d, eps=1e-5)
        self.qkv = nn.Linear(d, d + 128 * k, bias=False)
        self.o = nn.Linear(d, d, bias=False)
        self.gate_up = nn.Linear(d, h * 2, bias=False)
        self.down = nn.Linear(h, d, bias=False)

    def forward(self, x, cos, sin):
        b, t, d = x.shape

        def rope(a):
            p, q = a.chunk(2, -1)
            return torch.cat((p * cos - q * sin, q * cos + p * sin), -1)

        q, k, v = self.qkv(self.n1(x)).view(b, t, -1, 64).transpose(1, 2).split((d // 64, self.k, self.k), 1)
        if self.k != d // 64:
            k, v = (z.repeat_interleave(d // 64 // self.k, dim=1) for z in (k, v))
        y = F.scaled_dot_product_attention(rope(q), rope(k), v, is_causal=True)
        x = x + self.o(y.transpose(1, 2).reshape(b, t, d))
        a, b = self.gate_up(self.n2(x)).chunk(2, -1)
        return x + self.down(F.silu(a) * b)


class Ranker(nn.Module):
    def __init__(self, name):
        super().__init__()
        d, h, k, n, v, self.theta = (
            (448, 1216, 7, 11, 8192, 10000) if name == "tiny" else (576, 1536, 3, 30, 49152, 100000)
        )
        self.emb = nn.Embedding(v, d)
        self.blocks = nn.ModuleList(Block(d, h, k) for _ in range(n))
        self.norm = nn.RMSNorm(d, eps=1e-5)
        self.size = len(catalog())
        pos = torch.outer(torch.arange(64), self.theta ** (-torch.arange(32) / 32))
        self.register_buffer("cos", pos.cos(), persistent=False)
        self.register_buffer("sin", pos.sin(), persistent=False)
        for p in self.parameters():
            if p.ndim > 1:
                nn.init.normal_(p, std=0.02)

    def forward(self, ids):
        x = self.emb(ids)
        for block in self.blocks:
            x = block(x, self.cos[: ids.shape[1]], self.sin[: ids.shape[1]])
        return F.linear(self.norm(x[:, 18]), self.emb.weight[300 : 300 + self.size])

    @torch.no_grad()
    def smol(self):
        from huggingface_hub import hf_hub_download

        weights = load_file(
            hf_hub_download(
                "HuggingFaceTB/SmolLM2-135M",
                "model.safetensors",
                revision="93efa2f097d58c2a74874c7e644dbc9b0cee75a2",
            )
        )
        self.emb.weight.copy_(weights["model.embed_tokens.weight"])
        self.norm.weight.copy_(weights["model.norm.weight"])
        for i, b in enumerate(self.blocks):

            def get(n):
                return weights[f"model.layers.{i}.{n}.weight"]

            b.n1.weight.copy_(get("input_layernorm"))
            b.n2.weight.copy_(get("post_attention_layernorm"))
            b.qkv.weight.copy_(torch.cat([get(f"self_attn.{j}_proj") for j in "qkv"]))
            b.o.weight.copy_(get("self_attn.o_proj"))
            b.gate_up.weight.copy_(torch.cat([get(f"mlp.{j}_proj") for j in ["gate", "up"]]))
            b.down.weight.copy_(get("mlp.down_proj"))


def load(name):
    model = Ranker(name)
    model.load_state_dict(load_file(f"runs/{name}/model.safetensors"))
    return model.eval()


device = "mps" if torch.backends.mps.is_available() else "cpu"


def padded(x):
    return F.pad(torch.tensor(x, device=device), (0, 45))


@torch.no_grad()
def predictor(name, test):
    model = load(name).to(device)
    inputs = list(
        dict.fromkeys(tuple(encode(r, p)) for r in test for p in ("", r["target"][: len(r["target"]) // 2]))
    )
    scores = {}
    for i in range(0, len(inputs), 64):
        batch = inputs[i : i + 64]
        scores.update(zip(batch, model(padded(batch)).cpu().tolist()))
    cmds = catalog()

    def predict(r, p):
        logits = scores[tuple(encode(r, p))]
        return [
            cmds[i]
            for i in sorted(range(len(cmds)), key=logits.__getitem__, reverse=True)
            if cmds[i].startswith(p) and len(cmds[i]) > len(p)
        ][:3]

    return predict


def train(name):
    torch.manual_seed(42)
    random.seed(42)
    dest = Path("runs") / name
    dest.mkdir(exist_ok=True, parents=True)
    model = Ranker(name)
    if name == "smol":
        model.smol()
    model.to(device)
    print(name, sum(p.numel() for p in model.parameters()), device)
    cmds = catalog()
    examples = []
    for r in read("data/public.jsonl"):
        c = r["target"]
        if c not in cmds:
            continue
        for p in ([""] * 2 if r["history"] else []) + [c[: len(c) // 2]]:
            examples.append((encode(r, p), cmds.index(c)))
    print("examples", len(examples))
    opt = torch.optim.AdamW(model.parameters(), lr=0.0004 if name == "tiny" else 0.00005)
    bs = 32 if name == "tiny" else 16
    steps = 450 if name == "tiny" else 350
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    for step in range(steps):
        x, y = zip(*random.choices(examples, k=bs))
        opt.zero_grad(set_to_none=True)
        loss = F.cross_entropy(model(padded(x)), torch.tensor(y, device=device))
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        schedule.step()
        if step % 25 == 0:
            print(step, loss.item())
    assert math.isfinite(loss.item())
    save_file(model.cpu().state_dict(), dest / "model.safetensors")
    print("final", steps, loss.item())


if __name__ == "__main__":
    train(sys.argv[1])

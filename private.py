"""Local only. Reject the entire line unless it exactly matches a reviewed public command."""

import os
import re
from pathlib import Path
import torch
from torch.nn import functional as F
from safetensors.torch import save_file
from train import load, encode, padded, device, catalog


def examples(lines, cmds):
    h = []
    for raw in lines:
        c = re.sub(r"^: [0-9]+:[0-9]+;", "", raw.rstrip("\n"))
        if c not in cmds:
            h = []
            continue
        yield encode(dict(history=h, folder="?", branch="?"), ""), cmds.index(c)
        h = h[-7:] + [(c, None)]


if __name__ == "__main__":
    os.umask(0o077)
    # Keep the adapter on a permissioned local filesystem outside the publishing tree.
    dest = Path.home() / ".local/share/lvw-nextcmd"
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (Path.home() / ".zsh_history").open(errors="replace") as f:
        rows = list(examples(f, catalog()))
    if not rows:
        raise SystemExit("No eligible commands")
    model = load("tiny").requires_grad_(False).to(device)
    model.norm.weight.requires_grad_(True)
    opt = torch.optim.Adam([model.norm.weight], lr=0.01)
    torch.manual_seed(7)
    for step in range(60):
        x, y = zip(*(rows[i] for i in torch.randint(len(rows), (32,)).tolist()))
        opt.zero_grad()
        loss = F.cross_entropy(model(padded(x)), torch.tensor(y, device=device))
        loss.backward()
        opt.step()
    assert torch.isfinite(loss)
    save_file({"norm.weight": model.norm.weight.detach().cpu()}, dest / "adapter.safetensors")
    from export import gguf_model

    gguf_model(model.cpu(), dest / "nextcmd.gguf")
    print("Local adapter fitted", len(rows), "matches, 60 steps")

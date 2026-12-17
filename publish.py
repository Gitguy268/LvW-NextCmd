"""Publish only the named public exports and reconstructed public dataset."""

import json
import os
from pathlib import Path
from huggingface_hub import HfApi, CommitOperationAdd
from freeze import read, sha

api = HfApi(token=os.getenv("HF_TOKEN") or (Path.home() / ".cache/huggingface/token").read_text().strip())
repo = "Lucasgitguy-co/LvW-NextCmd"
if api.whoami()["name"] != repo.split("/")[0]:
    raise ValueError("Wrong publishing account")


def upload(kind, files):
    api.create_repo(repo, repo_type=kind, exist_ok=True, private=False)
    ops = [CommitOperationAdd(path_in_repo=name, path_or_fileobj=path) for name, path in files.items()]
    print(
        api.create_commit(
            repo,
            repo_type=kind,
            operations=ops,
            commit_message="Publish frozen evaluation and public LvW-NextCmd release",
        )
    )
    sizes = {f.rfilename: f.size for f in api.repo_info(repo, repo_type=kind, files_metadata=True).siblings}
    for name, path in files.items():
        assert sizes[name] == Path(path).stat().st_size, name
    print(kind, "verified", len(files), "file sizes")


common = {n: n for n in ("NOTICE", "NL2Bash-LICENSE")}
dataset = dict(common, **{"README.md": "DATASET.md"})
for split, source, digest in [
    ("train", "public", "da69263ff454a7a6612632f041adfcb5bf508418956cd44d1b51853481143900"),
    ("test", "test", "bc135f8fd16a79132c132a9d9cdc8831715fbef52fecb8b728e756feab438850"),
]:
    path = Path(f"data/{source}.jsonl")
    if sha(path.read_bytes()) != digest:
        raise ValueError(f"Unexpected data in {path}")
    with open(f"data/hf-{split}.jsonl", "w") as f:
        for r in read(path):
            r.setdefault("source", "zenodo")
            r["history"] = [dict(command=c, exit_code=e) for c, e in r["history"]]
            print(json.dumps(r), file=f)
    dataset[f"{split}.jsonl"] = f.name
files = {
    n: "out/" + n
    for n in [
        "nextcmd.gguf",
        "nextcmd-int8.onnx",
        "nextcmd-fp16.onnx",
        "mlx.safetensors",
        "model.safetensors",
        "commands.txt",
        "mlx_infer.py",
    ]
}
for name, path in files.items():
    p = Path(path)
    if (
        p.is_symlink()
        or p.resolve().parent != Path("out").resolve()
        or sha(p.read_bytes()) != json.loads(Path("release.json").read_text())[name]
    ):
        raise ValueError(f"Unexpected file {name}")
upload("dataset", dataset)
upload("model", dict(common, **files, **{"README.md": "README.md", "LICENSE": "LICENSE"}))

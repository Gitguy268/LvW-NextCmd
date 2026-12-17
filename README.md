---
license: apache-2.0
datasets:
- Lucasgitguy-co/LvW-NextCmd
tags:
- shell
- onnx
- gguf
---

# LvW-NextCmd

Experimental next-command ranker for [Glyphium](https://github.com/Gitguy268/glyphium/pull/11) and [TabShell](https://github.com/Gitguy268/tabshell/pull/18). It failed the release gate. Its top choice for an empty prompt was slightly less accurate than the frequency baseline. Half-typed command completion was more accurate.

The scratch model ranks 223 reviewed commands and returns one matching suffix. It cannot generate new arguments, paths or filenames. It accepts up to eight previous commands with their exit codes, the current folder name, the Git branch and the prefix so far. The two apps run locally. Neither app executes a suggestion on acceptance.

## Install

Get the [model files](https://huggingface.co/Lucasgitguy-co/LvW-NextCmd/tree/main) and build the linked app branch. In Glyphium, place `nextcmd.gguf` in `~/.config/glyphium/models/`, restart and open zsh with the shell hook enabled. Set `nextcmd = false` to disable. In TabShell with an updated image, choose `nextcmd-int8.onnx` under Ask → Options. Uncheck NextCmd ghost text to disable. Right Arrow accepts the dim text, Escape dismisses it. TabShell expects a prompt ending in a space. Unsupported edits and competing shell suggestions can suppress completion.

| File | Format | Bytes | Top score agreement |
|---|---|---:|---:|
| model.safetensors | PyTorch FP32 | 121960696 | reference |
| nextcmd.gguf | llama.cpp Q8_0 | 32618592 | 100/100 |
| nextcmd-int8.onnx | ONNX dynamic INT8 | 42139687 | 100/100 |
| nextcmd-fp16.onnx | ONNX FP16 | 114184832 | 100/100 |
| mlx.safetensors | MLX FP16 | 60983404 | 100/100 |

These are ranker weights. Use the command IDs and ranking logic in [the source repository](https://github.com/Gitguy268/LvW-NextCmd), since a generic chat prompt will give meaningless results. ONNX takes an int32 array of shape [1,19] named `ids` and returns scores in `commands.txt` order. GGUF uses the same IDs and reads logits starting at offset 300. For MLX use `mlx_infer.forward`. Parity compares the highest unrestricted command score at the first 50 real examples with empty and half-length prefixes. Agreement outside these probes is unverified.

## Frozen evaluation

| Candidate | Next exact top 1 | Next exact top 3 | Half-prefix exact | Top 1 gain |
|---|---:|---:|---:|---:|
| Frequency | 45.199% | 57.450% | 73.344% | — |
| Scratch, 30,488,640 parameters | 44.702% | 59.106% | 85.430% | −0.497 pp |
| SmolLM2, 134,515,008 parameters | 45.530% | 60.927% | 82.781% | +0.331 pp |

Both candidates exceeded the absolute accuracy requirements of 35%, 50% and 60%. Neither improved top 1 by the required 10 percentage points. The scratch model is published for its higher prefix score and smaller footprint. The fine-tune was evaluated for accuracy only.

There were 604 predictions in 34 held-out participant files. The split was frozen before training. The baseline counts training transitions from the immediately preceding command and falls back to global frequency. Prefixes use the first half of each target rounded down. Unknown commands and abstentions count as misses. The test corpus is heavily skewed toward navigation, with 547 targets starting with ls or cd. It lacks exit codes and branch data. Results cannot establish accuracy on modern development workflows or reaction to real errors.

| Runtime | Warm p95 | Limit | Destructive suggestions in filter tests |
|---|---:|---:|---:|
| Glyphium GGUF Q8_0 | 18.49 ms | <30 ms | 0/500 |
| TabShell ONNX INT8 in Alpine VM | 179.20 ms | <80 ms | 0/500 |

On an Apple M4, Glyphium measured 100 scripted edits at a zsh prompt through GPU presentation. TabShell measured 100 edits in headless Chromium with a running Alpine VM and the updated shell hooks. The probe alternated typing and deleting a character after `git st` and waited for the matching suffix at an animation frame. The final live run under heavy host load missed the latency gate. Median latency was 50.50 ms, and one edit had no matching suggestion within 500 ms. That miss counted as infinite latency. Earlier builds recorded 89.90 ms and 68.80 ms p95 with no misses. Load varied between runs. A separate test on the final build with simulated echoes across five prefixes measured 51.10 ms p95. These warm measurements exclude startup and network transport.

The apps restrict outputs to the reviewed list, even for destructive prefixes. The adversarial checks exercise the selection filter with varied scores. Shell aliases and local project scripts can change what an allowed command does. Inspect suggestions before running them.

## Training and licences

The [public dataset](https://huggingface.co/datasets/Lucasgitguy-co/LvW-NextCmd) has 1,773 filtered [real session transitions](https://zenodo.org/records/8136017) under CC BY 4.0, 36 [NL2Bash commands](https://github.com/TellinaTool/nl2bash/tree/master/data/bash) under MIT and 160 synthetic transitions under CC BY 4.0. The synthetic rows comprise 76 filtered examples from Qwen2.5-Coder-7B-Instruct and 84 authored examples. NL2Bash contributes only prefix examples. The Qwen teacher and SmolLM2 base are Apache-2.0. The public weights and project code are Apache-2.0. Data retain their original terms. See NOTICE and NL2Bash-LICENSE.

The scratch transformer uses tied embeddings, RMSNorm, RoPE and SwiGLU. The input encoder hashes each command and metadata field into a bounded vocabulary, so collisions are possible. Both candidates trained on the same examples using MPS. Scratch ran 450 optimizer steps, the SmolLM2 fine-tune ran 350. No personal shell history was used in either public candidate.

## Reproduce

From the [GitHub checkout](https://github.com/Gitguy268/LvW-NextCmd) on an Apple silicon Mac with uv, run the following.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
./run.sh data
.venv/bin/python -m unittest
./run.sh train
./run.sh eval
./run.sh export
```

The data stage reconstructs the frozen split and runs the frequency baseline before preparing training rows. The reviewed teacher output is included for repeatability. To repeat teacher generation, use `REGENERATE=1 ./run.sh data` with llama-server installed in a fresh checkout. Generation may vary and a changed vocabulary requires review. The bench directory contains a Glyphium timing patch and script plus two Playwright probes for TabShell. Serve the built app with the updated Alpine image on local port 18631. From the project root with Playwright and Chromium installed, run `node bench/guest.mjs` for the live VM and `node bench/tabshell.mjs` for simulated echoes. Use an isolated test HOME and settings directory with an empty zshrc and the public model for native measurements.

Optional `./run.sh private` learns only the final normalization scale from exact matches to the public vocabulary in local zsh history. Other lines break the history window. Its files stay in `~/.local/share/lvw-nextcmd/`. The merged private GGUF can be used in place of the public one in Glyphium. The publishing stage accepts only named public files.

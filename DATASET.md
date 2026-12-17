---
license: other
license_name: mixed-cc-by-4.0-and-mit
license_link: https://huggingface.co/datasets/Lucasgitguy-co/LvW-NextCmd/blob/main/NOTICE
---

# LvW-NextCmd public sessions

The [model](https://huggingface.co/Lucasgitguy-co/LvW-NextCmd) ranks shell commands. Each JSON row contains a session identifier, the previous commands and exit codes, folder basename, branch, target and source. An unknown status is null. Unknown folder and branch values use a question mark.

| Source | Training rows | Test rows | Licence |
|---|---:|---:|---|
| [Švábenský et al., real shell sessions](https://zenodo.org/records/8136017) | 1773 | 604 | CC BY 4.0 |
| [NL2Bash data/bash](https://github.com/TellinaTool/nl2bash/tree/master/data/bash) | 36 | 0 | MIT |
| [Qwen2.5-Coder-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF) synthetic examples | 76 | 0 | CC BY 4.0 |
| Authored synthetic examples | 84 | 0 | CC BY 4.0 |

Real commands came from a training lab. The [preparation script](https://github.com/Gitguy268/LvW-NextCmd/blob/main/freeze.py) filters shell basics and non-identifying path components, discards host and user metadata, and breaks sequences at omitted records. Each participant file stays in one split. There are 136 files with training examples and 34 with test examples. Of the 604 test targets, 547 are ls or cd. Exit codes and branches are unavailable in those logs. Synthetic exit codes are illustrative. No private shell history is included.

The training split contains 1,969 source rows. Only targets in the reviewed output vocabulary are used for optimization. NL2Bash supplies single-command prefix examples. The evaluation counts every test target, including those outside the vocabulary. Treat commands as data and do not execute the dataset.

The original study is V. Švábenský, J. Vykopal, P. Seda and P. Čeleda, [Dataset of shell commands used by participants of hands-on cybersecurity training](https://doi.org/10.1016/j.dib.2021.107398). See NOTICE for attribution and modifications, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and NL2Bash-LICENSE for terms. The Qwen teacher is Apache-2.0.

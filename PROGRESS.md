# LvW-NextCmd progress

## 2026-12-16 — Inspection and plan

- The specified prompts/HOUSE-RULES.md was absent on SDrive. Using the full rules supplied with the request.
- Read 2 app READMEs and Glyphium docs/PROGRESS.md. TabShell has no docs/PROGRESS.md. Checked ~/wiki-model/PROGRESS.md, run.sh and the 12M model architecture (Apache-2.0). Its MPS runs used fixed shape buckets to control memory.
- Glyphium apps/desktop/src/main.rs lines 1311–1359 decorate the cursor row before rendering and restore it from terminal state. Keep IME priority. Reuse assist_model.rs backend and shell_integration.rs hooks.
- TabShell src/main.js lines 142–155 and 201 handle OSC 7777, keys and input. Use a cursor overlay and the local wllama path in src/assist.js. Avoid competing with existing zsh suggestions. Both apps need prompt and command lifecycle signals. Suppress suggestions when prompt state is uncertain.
- Checked source licences. Real sessions from Zenodo 8136017 (CC BY 4.0, ordinary shell activity only). NL2Bash data/bash has its own MIT licence. Exclude GPL code. Qwen2.5-Coder-7B-Instruct teacher and SmolLM2-135M base are Apache-2.0.
- Proposed gate on real held-out participants, split before training. Use unknown markers for absent metadata. Baseline first. Next top-1 ≥35%, top-3 ≥50%, prefix exact ≥60%, top-1 improvement ≥10 percentage points, warm input-to-display p95 <30 ms native Q8 and <80 ms browser, 0 unsafe suggestions on 500 adversarial prefixes per app.
- Awaiting plan approval. No private history accessed, no datasets prepared, no training or publication. Modal spend $0.

## 2026-12-17 — Freeze and baseline

Read the restored HOUSE-RULES.md. Approval received. Modal volume listing showed no NextCmd volume. Zenodo archive SHA-256 verified. Split by participant file before extracting contiguous benign runs, breaking at excluded events and host or user changes. No exit codes or branches in source. Test SHA-256 bc135f8fd16a79132c132a9d9cdc8831715fbef52fecb8b728e756feab438850, 604 predictions from 34 files, including 547 ls/cd targets. Training has 1,773 transitions from 136 files. Baseline before training on the frozen set was 45.199% top-1, 57.450% top-3 and 73.344% half-prefix. Top-1 needs at least 55.199% to clear the relative gate.

## 2026-12-17 — Data and training

Qwen2.5-Coder-7B-Instruct Q4_K_M ran locally through llama-server on 10 prompts. Several generated sessions repeated commands or lacked realistic error recovery. Collapsed repeated pairs, restricted to simple operations and supplemented the results with 14 authored workflows. Training source counts are 1,773 real, 36 NL2Bash and 160 synthetic transitions (32 synthetic sessions). Reviewed 223 complete command outputs. Both candidates rank the same list in a single forward pass. Unknown targets count as misses. Training started on MPS with batches padded to 64 and /usr/bin/time -l.

## 2026-12-17 — Evaluation and exports

Both runs completed locally, Modal spend $0. Scratch 30,488,640 parameters, 450 updates in 149.18 s, peak memory footprint 2,693,760,584 bytes. SmolLM2 134,515,008 parameters, 350 updates in 272.05 s, peak 5,892,180,272 bytes. Baseline 45.199 / 57.450 / 73.344, scratch 44.702 / 59.106 / 85.430, fine-tune 45.530 / 60.927 / 82.781 (next top-1 / next top-3 / prefix exact %). Both fail the 10-point improvement gate. Publish scratch as an experimental prefix ranker for its smaller footprint and higher prefix accuracy. No claim of passing.

The first 50 frozen examples with empty and half prefixes gave 100/100 matching unrestricted top logits each for GGUF Q8_0 (Glyphium worker), ONNX FP16, ONNX INT8 and MLX FP16 against PyTorch. The separate local final-norm adapter and merged GGUF are outside this repository. No personal records or derived weights are in the release tree.

## 2026-12-17 — Integrations

Glyphium real zsh window, warm 100 input edits to queue.present, p95 19.610 ms. Right Arrow accepted git status without Enter. TabShell production JS in headless Chromium with xterm prompt events and simulated echoes, 100 warm bursts to animation frame, initial p95 147.7 ms. Coalescing in a 4 ms window brought p95 to 65.8 ms. No full guest boot in this measurement. The 500 adversarial prefix checks passed in each app. The command list excludes destructive actions even after partial input.

## 2026-12-17 — Verification and pull requests

After adding visible-prefix checks, reran the warm probes. Glyphium p95 was 18.49 ms for the last 100 of 107 presentations. TabShell p95 was 50.90 ms for 100 measured bursts after 5 warmups. The app branches include filter tests, installation instructions and licences. Glyphium release tests passed 75 with 3 ignored, the ignored parity test also passed separately. Clippy passed with and without default features. TabShell passed 56 tests and built with Vite. Opened Glyphium PR 11 and TabShell PR 18, verified both pushes by fetching, left both unmerged. Created the public GitHub repository. The Hub rejected the initial dataset card's relative licence link. Replaced it with an absolute HTTPS link and retried.

## 2026-12-17 — Published and verified

GitHub Gitguy268/LvW-NextCmd was pushed and fetched. The first CI run passed. The Hub dataset commit fe7bf4cdd494277c30e5ac9ec3318e002795c7ff is public. Dataset viewer reports 1,969 training and 604 test rows. Model commit 8a3b63a05b092b1c70b6083ee86e798ab6f33c06 is public. All 5 weight hashes matched the local public release, and all 11 model and 5 dataset file sizes were verified. Editing the stage dispatcher during the upload caused a shell parse error after the upload had succeeded. Changed the publishing stage to exec and reran it cleanly. The Hub confirmed no files changed.

The INT8 runtime scored 44.702 / 59.106 / 85.430 on the full frozen set and returned no unsafe candidates on 500 additional adversarial prefixes or their failed-command contexts. The local adapter's input filter also passed a synthetic credential and context reset check. The private adapter and private merged GGUF are outside the upload allowlist. Docker was offline. The browser test drove the production xterm.js UI with simulated prompt signals, without rebuilding a guest.

## 2026-12-17 — PR checks and browser regression

Booted the browser VM with the PR shell hooks over the existing Alpine image. BusyBox ash requests the cursor position at a prompt. The terminal reply cancelled the pending suggestion. TabShell now preserves the prefix for cursor reports and ignores prompt scrolling at the bottom of the terminal while inference is pending. Added a regression test. All 57 tests passed. The GitHub build with the image and web build steps passed. The 223 commands are byte-identical across the two apps and the published model.

Glyphium's first macOS and Linux builds passed. The Flatpak job failed twice updating its SDK with an invalid cross-device link. Changed the package job to use a Docker volume for the Flatpak installation and started a new build.

The live VM accepted git status without running it and reported status 1 from false in ash, Bash and zsh. The first empty Bash prompt sometimes lacked a suggestion. Delaying the prompt and echo in Chromium reproduced a race with the inference worker. Retaining scores until the matching cursor update fixed the delayed-echo test. The updated production build and 57 tests passed. The first live ash probe measured p95 89.90 ms. After the change, with different host load, live ash measured p50 46.00 ms and p95 68.80 ms on 100 edits after 5 warmups with no misses. Escape dismissed the next suggestion and disabling the feature reported Off. Simulated echoes measured 50.70 ms p95 on 100 bursts. Neither comparison isolates the effect of the change.

## 2026-12-17 — Final prompt and packaging checks

The live trace showed Bash writing a prompt one character at a time. Waiting only for the first cursor move still allowed a prediction after the first character. The updated check requires the space at the end of the bundled prompt followed by the visible prefix. The delayed-echo probe now also writes the first prompt character separately. It passed and measured 51.10 ms p95 on 100 simulated bursts. Prompts customized without a trailing space suppress TabShell suggestions.

Glyphium a8d831c passed macOS tests, macOS app packaging, Linux binary packaging, Flatpak and CodeQL. TabShell 31badab passed the 57 local tests, production build, GitHub build and CodeQL. Both PRs remain open.

The final live VM benchmark under heavy load measured p50 50.50 ms and p95 179.20 ms. One of 100 measured edits missed the 500 ms display deadline. That observation was included as infinite latency. The probe failed its no-miss assertion. The final live result supersedes the earlier browser timings for the gate. The 80 ms latency gate failed.

A separate functional run waited for the actual prompt and matching suffix instead of fixed delays. On the final TabShell build, all 3 shells (ash, Bash, zsh) displayed an initial suggestion, completed git stat to git status, accepted without executing, reported status 1 after false and displayed another suggestion. The probe ran the existing Alpine VM image with the updated shell files in a temporary test copy. Docker runtime was not tested. The final model card at Hub commit 51d5357f19953a82891f675ae386b73b7e3dbb7f matched the public download byte for byte.

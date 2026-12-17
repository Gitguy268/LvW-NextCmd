#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=/tmp HF_HOME="$PWD/.hf" UV_LINK_MODE=copy
mkdir -p .hf runs
py=.venv/bin/python
case "${1:-}" in
  freeze)
    test -f real.zip || curl -fLSs --retry 3 https://zenodo.org/records/8136017/files/data.zip -o real.zip
    "$py" freeze.py
    "$py" eval.py ;;
  data)
    "$0" freeze
    test -f nl.cm || curl -fsSL https://raw.githubusercontent.com/TellinaTool/nl2bash/d6b9f5bdff45621d190134e31ab63b7bf7002190/data/bash/all.cm -o nl.cm
    if [[ -n "${REGENERATE:-}" && ! -s .hf/teacher-9.txt ]]; then
      test -s .hf/teacher.gguf || curl -fLsS --retry 3 https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/13fb94bfda8c8cf22497dc57b78f391a9acb426a/qwen2.5-coder-7b-instruct-q4_k_m.gguf -o .hf/teacher.gguf
      llama-server -m .hf/teacher.gguf --port 18519 -c 4096 -np 1 &
      server=$!
      trap 'kill "$server" 2>/dev/null || true' EXIT
      "$py" teacher.py
    fi
    "$py" data.py ;;
  train)
    for model in tiny smol; do
      /usr/bin/time -l "$py" -u train.py "$model"
    done ;;
  eval) "$py" eval.py tiny smol ;;
  export) "$py" export.py tiny && "$py" check_release.py ;;
  private) "$py" private.py ;;
  publish) exec "$py" publish.py ;;
  *) echo "usage: ./run.sh freeze|data|train|eval|export|private|publish"; exit 2 ;;
esac

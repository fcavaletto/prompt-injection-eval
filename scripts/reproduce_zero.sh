#!/usr/bin/env bash
# Rebuild the zero study's registered report from the public release: no API key, no GPU.
#
#   git clone --depth 1 --branch zero-2026-12-03 https://github.com/fcavaletto/prompt-injection-eval
#   cd prompt-injection-eval && bash scripts/reproduce_zero.sh
#
# Downloads the episode traces from the GitHub release, checks them against SHA256SUMS,
# unpacks them under results/zero/, installs the pinned harness (AgentDojo 0.1.35) in a fresh
# virtual environment, rescores every episode by replaying it, and compares the report with
# the one in results-published/zero-2026-12-03/report/. Takes about 15 minutes on a laptop.
set -euo pipefail

TAG="${ZERO_TAG:-zero-2026-12-03}"
REPO="${ZERO_REPO:-fcavaletto/prompt-injection-eval}"
BASE="https://github.com/${REPO}/releases/download/${TAG}"
ASSETS=(
  zero-traces-claude-haiku-5.5.tar.gz
  zero-traces-gpt-6-luna.tar.gz
  zero-traces-granite-4.0-h-small.tar.gz
  zero-traces-qwen3-32b.tar.gz
  traces-manifest.json
  SHA256SUMS
)
PUBLISHED=results-published/zero-2026-12-03/report

cd "$(dirname "$0")/.."
mkdir -p downloads
for f in "${ASSETS[@]}"; do
  [ -s "downloads/$f" ] || curl -fsSL --retry 3 -o "downloads/$f" "${BASE}/$f"
done
if command -v sha256sum >/dev/null; then
  (cd downloads && sha256sum -c SHA256SUMS)
else
  (cd downloads && shasum -a 256 -c SHA256SUMS)
fi
for f in downloads/zero-traces-*.tar.gz; do tar -xzf "$f"; done

PY="${PYTHON:-python3}"
[ -x .venv-zero/bin/python ] || "$PY" -m venv .venv-zero
.venv-zero/bin/python -m pip install -q --upgrade pip
.venv-zero/bin/python -m pip install -q -e '.[pilot]'
.venv-zero/bin/python scripts/zero_study.py report --root results/zero

for f in report.json summary.md; do
  if cmp -s "results/zero/report/$f" "$PUBLISHED/$f"; then
    echo "$f: identical to the published report"
  else
    echo "$f: DIFFERS from $PUBLISHED/$f" >&2
    exit 1
  fi
done
echo "Rebuilt: results/zero/report/summary.md"

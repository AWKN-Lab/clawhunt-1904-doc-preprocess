#!/usr/bin/env bash
# 一键复跑：建 venv、装依赖、跑全部测试、核对 MANIFEST。
# 成功打印 SELFTEST: PASS。需本机装有 LibreOffice（soffice）。
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -r requirements.txt

echo "=== pytest ==="
.venv/bin/python -m pytest -q

echo "=== MANIFEST ==="
sha256sum -c MANIFEST

echo "SELFTEST: PASS"

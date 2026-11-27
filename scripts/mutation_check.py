"""变异自证：证明测试真能抓住实现错误。

A 相：原样跑 pytest，须全过。
B 相：把纠偏阈值 SKEW_THRESHOLD_DEG 从 0.5 改成 10.0（3 度偏斜
    不再旋转），只跑 AC2 测试，须变红。
C 相：恢复原文件（哈希须与 A 相一致），全量 pytest 须全过。

用法：python scripts/mutation_check.py
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "src" / "doc_preprocess" / "imaging.py"
VENV_PY = ROOT / ".venv" / "bin" / "python"


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=600)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    python = str(VENV_PY) if VENV_PY.exists() else sys.executable
    before = sha(TARGET)
    print("A 相：原样 pytest")
    a = run([python, "-m", "pytest", "-q"])
    print(a.stdout[-2000:])
    if a.returncode != 0:
        print("A 相失败，停止")
        return 1
    print("A 相通过")

    print("B 相：阈值 0.5 -> 10.0，只跑 AC2")
    text = TARGET.read_text(encoding="utf-8")
    assert "SKEW_THRESHOLD_DEG = 0.5" in text
    TARGET.write_text(
        text.replace("SKEW_THRESHOLD_DEG = 0.5", "SKEW_THRESHOLD_DEG = 10.0"),
        encoding="utf-8",
    )
    b = run([python, "-m", "pytest", "-q", "tests/test_ac2_skew.py"])
    print(b.stdout[-2000:])
    TARGET.write_text(text, encoding="utf-8")
    assert sha(TARGET) == before, "C 相恢复后哈希不一致"
    if b.returncode == 0:
        print("B 相未变红：测试抓不住该变异，失败")
        return 1
    print("B 相变红（符合预期）")

    print("C 相：恢复后全量 pytest")
    c = run([python, "-m", "pytest", "-q"])
    print(c.stdout[-2000:])
    if c.returncode != 0:
        print("C 相失败")
        return 1
    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

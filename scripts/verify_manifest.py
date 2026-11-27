"""核对 MANIFEST：逐文件比对 SHA256，缺失或不符即失败。"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    manifest = ROOT / "MANIFEST"
    if not manifest.exists():
        print("MANIFEST 缺失")
        return 1
    checked = 0
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, _, rel = line.partition("  ")
        path = ROOT / rel
        if not path.exists():
            print("缺失：%s" % rel)
            return 1
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            print("不符：%s" % rel)
            return 1
        checked += 1
    print("MANIFEST OK: %d/%d" % (checked, checked))
    return 0


if __name__ == "__main__":
    sys.exit(main())

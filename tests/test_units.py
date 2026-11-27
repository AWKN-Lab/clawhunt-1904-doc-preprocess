"""通用单测：二值化副本、单页图片、超时失败码、Dockerfile 内容。"""

from pathlib import Path

import pytest

from doc_preprocess import imaging, preprocess as pp
from doc_preprocess import store

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures"


def test_binary_copy_is_binary_and_original_kept(tmp_path):
    report = pp.preprocess(
        "contract-u1", FIXTURES / "skewed-3deg.png",
        tmp_path / "work", tmp_path / "pages.db",
    )
    pages_dir = tmp_path / "work" / "contract-u1" / "pages"
    orig = imaging.load_gray(str(pages_dir / "page-001.png"))
    binary = imaging.load_gray(str(pages_dir / "page-001-bin.png"))
    assert set(__import__("numpy").unique(binary).tolist()) <= {0, 255}
    assert orig.shape == binary.shape
    assert report["binary_keys"] == ["contract-u1/page-001-bin.png"]


def test_jpg_is_single_page_document(tmp_path):
    from PIL import Image
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from generate_fixtures import make_text_page
    jpg = tmp_path / "scan.jpg"
    make_text_page().convert("RGB").save(jpg, quality=90)
    report = pp.preprocess("contract-u2", jpg, tmp_path / "work", tmp_path / "pages.db")
    assert report["pages"] == 1
    assert report["has_text_layer"] == [False]  # 扫描图无文本层
    conn = store.init_db(tmp_path / "pages.db")
    try:
        assert store.count_pages(conn, "contract-u2") == 1
    finally:
        conn.close()


def test_total_timeout_reports_error_code(tmp_path):
    with pytest.raises(pp.PreprocessTimeoutError) as excinfo:
        pp.preprocess(
            "contract-u3", FIXTURES / "contract-5page.docx",
            tmp_path / "work", tmp_path / "pages.db",
            total_timeout_seconds=0.0,
        )
    assert excinfo.value.error_code == "preprocess_timeout"


def test_unsupported_input_rejected(tmp_path):
    with pytest.raises(pp.UnsupportedInputError):
        pp.preprocess(
            "contract-u4", tmp_path / "note.txt",
            tmp_path / "work", tmp_path / "pages.db",
        )


def test_dockerfile_has_libreoffice_and_cjk_fonts():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "libreoffice" in text.lower()
    assert "fonts-noto-cjk" in text


def test_blank_page_skew_zero():
    import numpy as np
    blank = np.full((500, 400), 255, dtype="uint8")
    assert imaging.estimate_skew_deg(blank) == 0.0
    assert imaging.detect_orientation(blank) == 0

"""AC3：旋转 90° 的页面被识别并转正，rotated_deg 记为 90。"""

from pathlib import Path

from doc_preprocess import imaging, preprocess as pp

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_rotated_90_detected_and_corrected(tmp_path):
    gray = imaging.load_gray(str(FIXTURES / "rotated-90.png"))
    assert imaging.detect_orientation(gray) == 90
    report = pp.preprocess(
        "contract-ac3", FIXTURES / "rotated-90.png",
        tmp_path / "work", tmp_path / "pages.db",
    )
    assert report["pages"] == 1
    assert report["rotated_deg"] == [90]
    out_png = tmp_path / "work" / "contract-ac3" / "pages" / "page-001.png"
    corrected = imaging.load_gray(str(out_png))
    # 转正后恢复横排：行结构分数高，且方向检测为 0。
    assert imaging.detect_orientation(corrected) == 0
    assert imaging.line_structure_score(corrected) > 500


def test_orientation_180_and_270(tmp_path):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    from generate_fixtures import make_text_page
    page = make_text_page()
    assert imaging.detect_orientation(
        __import__("numpy").array(page.rotate(180, expand=True, fillcolor=255))) == 180
    assert imaging.detect_orientation(
        __import__("numpy").array(page.rotate(90, expand=True, fillcolor=255))) == 270

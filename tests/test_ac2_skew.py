"""AC2：倾斜 3° 的扫描页处理后残余偏斜小于 0.5°。"""

from pathlib import Path

from doc_preprocess import imaging, preprocess as pp

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_skewed_3deg_residual_under_half_degree(tmp_path):
    gray = imaging.load_gray(str(FIXTURES / "skewed-3deg.png"))
    assert abs(imaging.estimate_skew_deg(gray)) > 2.0  # 输入确实偏了约 3 度
    report = pp.preprocess(
        "contract-ac2", FIXTURES / "skewed-3deg.png",
        tmp_path / "work", tmp_path / "pages.db",
    )
    assert report["pages"] == 1
    assert report["rotated_deg"] == [0]
    assert report["deskew_applied_deg"][0] != 0.0  # 确实执行了旋转
    out_png = tmp_path / "work" / "contract-ac2" / "pages" / "page-001.png"
    residual = imaging.estimate_skew_deg(imaging.load_gray(str(out_png)))
    assert abs(residual) < 0.5


def test_skew_within_threshold_not_rotated(tmp_path):
    from PIL import Image
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    from generate_fixtures import make_text_page
    small = make_text_page().rotate(0.4, expand=False, fillcolor=255)
    path = tmp_path / "skew-0p4.png"
    small.save(path)
    report = pp.preprocess(
        "contract-ac2b", path, tmp_path / "work", tmp_path / "pages.db")
    assert report["deskew_applied_deg"][0] == 0.0  # 0.4 度不旋转
    out_png = tmp_path / "work" / "contract-ac2b" / "pages" / "page-001.png"
    residual = imaging.estimate_skew_deg(imaging.load_gray(str(out_png)))
    assert abs(residual) < 0.5

"""AC1：5 页虚构 DOCX 转换后得到 5 条 page 记录和 5 张 PNG。"""

from pathlib import Path

from doc_preprocess import preprocess as pp
from doc_preprocess import store

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_docx_five_pages_five_records_and_five_pngs(tmp_path):
    report = pp.preprocess(
        "contract-ac1", FIXTURES / "contract-5page.docx",
        tmp_path / "work", tmp_path / "pages.db",
    )
    assert report["pages"] == 5
    assert len(report["page_keys"]) == 5
    assert len(report["binary_keys"]) == 5
    for key in report["page_keys"]:
        assert (tmp_path / "work" / "contract-ac1" / "pages" / Path(key).name).exists()
    for key in report["binary_keys"]:
        assert (tmp_path / "work" / "contract-ac1" / "pages" / Path(key).name).exists()
    conn = store.init_db(tmp_path / "pages.db")
    try:
        assert store.count_pages(conn, "contract-ac1") == 5
        rows = store.list_pages(conn, "contract-ac1")
    finally:
        conn.close()
    assert [r["page_no"] for r in rows] == [1, 2, 3, 4, 5]
    for row in rows:
        assert row["width_px"] > 0 and row["height_px"] > 0
        assert row["image_key"].endswith(".png")
        assert row["rotated_deg"] == 0
        assert row["has_text_layer"] == 1  # DOCX 转出的 PDF 带文本层
    assert report["warnings"] == []


def test_pdf_input_renders_same_pages(tmp_path):
    from doc_preprocess import convert
    pdf = convert.docx_to_pdf(
        FIXTURES / "contract-5page.docx", tmp_path / "pdf")
    assert convert.pdf_page_count(pdf) == 5
    report = pp.preprocess(
        "contract-pdf", pdf, tmp_path / "work", tmp_path / "pages.db")
    assert report["pages"] == 5
    assert all(report["has_text_layer"])

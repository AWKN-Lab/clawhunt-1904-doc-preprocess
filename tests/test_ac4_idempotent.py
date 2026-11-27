"""AC4：对同一合同重复执行 preprocess 后页记录数不变。"""

from pathlib import Path

from doc_preprocess import preprocess as pp
from doc_preprocess import store

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def test_repeat_run_page_count_unchanged(tmp_path):
    db = tmp_path / "pages.db"
    first = pp.preprocess(
        "contract-ac4", FIXTURES / "contract-5page.docx",
        tmp_path / "work", db,
    )
    second = pp.preprocess(
        "contract-ac4", FIXTURES / "contract-5page.docx",
        tmp_path / "work", db,
    )
    assert first["pages"] == 5
    assert second["pages"] == 5
    assert first["page_keys"] == second["page_keys"]
    conn = store.init_db(db)
    try:
        assert store.count_pages(conn, "contract-ac4") == 5
        rows = store.list_pages(conn, "contract-ac4")
    finally:
        conn.close()
    assert [r["page_no"] for r in rows] == [1, 2, 3, 4, 5]


def test_repeat_run_single_image_page_count_unchanged(tmp_path):
    db = tmp_path / "pages.db"
    pp.preprocess("contract-ac4b", FIXTURES / "skewed-3deg.png",
                  tmp_path / "work", db)
    pp.preprocess("contract-ac4b", FIXTURES / "skewed-3deg.png",
                  tmp_path / "work", db)
    conn = store.init_db(db)
    try:
        assert store.count_pages(conn, "contract-ac4b") == 1
    finally:
        conn.close()

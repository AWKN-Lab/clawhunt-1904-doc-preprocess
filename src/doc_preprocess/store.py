"""页记录存储：doc_contract_page（SQLite）。

业务表统一含 id / org_id / site_id / created_at / created_by /
updated_at / deleted_at（软删除）；本样品只写本单字段，
org_id / site_id 默认为空，由集成方回填。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS doc_contract_page (
    contract_id TEXT NOT NULL,
    page_no INTEGER NOT NULL,
    width_px INTEGER NOT NULL,
    height_px INTEGER NOT NULL,
    image_key TEXT NOT NULL,
    rotated_deg REAL NOT NULL,
    has_text_layer INTEGER NOT NULL,
    org_id TEXT,
    site_id TEXT,
    created_by TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    deleted_at TEXT,
    PRIMARY KEY (contract_id, page_no)
)
"""


def init_db(db_path: Path) -> sqlite3.Connection:
    """建库建表，返回连接。"""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(SCHEMA)
    conn.commit()
    return conn


def replace_pages(conn: sqlite3.Connection, contract_id: str, rows: list[dict]) -> None:
    """幂等写入：同一事务内先删该合同旧页记录，再插入新记录。"""
    with conn:
        conn.execute("DELETE FROM doc_contract_page WHERE contract_id = ?", (contract_id,))
        conn.executemany(
            "INSERT INTO doc_contract_page"
            " (contract_id, page_no, width_px, height_px, image_key,"
            "  rotated_deg, has_text_layer)"
            " VALUES (:contract_id, :page_no, :width_px, :height_px,"
            "  :image_key, :rotated_deg, :has_text_layer)",
            rows,
        )


def count_pages(conn: sqlite3.Connection, contract_id: str) -> int:
    """该合同现存页记录数（软删除的不计）。"""
    row = conn.execute(
        "SELECT COUNT(*) FROM doc_contract_page"
        " WHERE contract_id = ? AND deleted_at IS NULL",
        (contract_id,),
    ).fetchone()
    return int(row[0])


def list_pages(conn: sqlite3.Connection, contract_id: str) -> list[dict]:
    """按 page_no 列出该合同页记录。"""
    cursor = conn.execute(
        "SELECT contract_id, page_no, width_px, height_px, image_key,"
        " rotated_deg, has_text_layer FROM doc_contract_page"
        " WHERE contract_id = ? AND deleted_at IS NULL ORDER BY page_no",
        (contract_id,),
    )
    columns = [d[0] for d in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

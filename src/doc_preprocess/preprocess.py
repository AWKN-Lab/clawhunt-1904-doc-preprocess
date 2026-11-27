"""预处理主流程 preprocess(contract_id)。

DOCX 用容器内 LibreOffice headless 转 PDF（不得调用在线转换服务）；
PDF 逐页以 200 DPI 渲染为 PNG（pypdfium2）；JPG / PNG 视为单页文档。
每页做方向检测（0 / 90 / 180 / 270）与纠偏（OpenCV minAreaRect，
偏斜超过 0.5 度才旋转），另生成自适应二值化副本供 OCR 使用，
原图保留给核对页预览。每页写入 doc_contract_page。

时限：单页处理超过 20 秒记 warning；整份超过 5 分钟判失败
（error_code=preprocess_timeout）。重复执行幂等，不产生重复页记录。
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from . import convert, imaging, store

logger = logging.getLogger(__name__)

PAGE_WARN_SECONDS = 20.0
TOTAL_TIMEOUT_SECONDS = 300.0
RENDER_DPI = 200

DOCX_SUFFIXES = {".docx"}
PDF_SUFFIXES = {".pdf"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


class PreprocessTimeoutError(RuntimeError):
    """整份处理超过 5 分钟。error_code=preprocess_timeout。"""

    error_code = "preprocess_timeout"


class UnsupportedInputError(ValueError):
    """不支持的输入格式。"""


def _render_pages(input_path: Path, work_dir: Path, dpi: int) -> tuple[list[Path], list[bool]]:
    """输入转为逐页 PNG。返回（PNG 路径列表，逐页是否有文本层）。"""
    suffix = input_path.suffix.lower()
    if suffix in DOCX_SUFFIXES:
        pdf_path = convert.docx_to_pdf(input_path, work_dir / "pdf")
        pngs = convert.pdf_to_pngs(pdf_path, work_dir / "render", dpi=dpi)
        has_text = [convert.pdf_page_has_text(pdf_path, i) for i in range(len(pngs))]
        return pngs, has_text
    if suffix in PDF_SUFFIXES:
        pngs = convert.pdf_to_pngs(input_path, work_dir / "render", dpi=dpi)
        has_text = [convert.pdf_page_has_text(input_path, i) for i in range(len(pngs))]
        return pngs, has_text
    if suffix in IMAGE_SUFFIXES:
        return [input_path], [False]
    raise UnsupportedInputError("不支持的输入格式：%s" % suffix)


def preprocess(
    contract_id: str,
    input_path: str | Path,
    work_root: str | Path,
    db_path: str | Path,
    dpi: int = RENDER_DPI,
    page_warn_seconds: float = PAGE_WARN_SECONDS,
    total_timeout_seconds: float = TOTAL_TIMEOUT_SECONDS,
) -> dict:
    """对一份合同做预处理，返回处理报告（页数、警告、每页纠偏角等）。

    幂等：重复执行先删该合同旧页记录再插入，页记录数不变。
    """
    input_path = Path(input_path)
    work_root = Path(work_root)
    db_path = Path(db_path)
    started = time.monotonic()
    work_dir = work_root / contract_id
    pages_dir = work_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    rendered, has_text = _render_pages(input_path, work_dir, dpi)
    rows: list[dict] = []
    warnings: list[str] = []
    deskew_applied: list[float] = []

    for index, png_path in enumerate(rendered):
        page_no = index + 1
        page_started = time.monotonic()
        gray = imaging.load_gray(str(png_path))
        rotated_deg = imaging.detect_orientation(gray)
        upright = imaging.correct_orientation(gray, rotated_deg)
        corrected, applied_deg = imaging.deskew(upright)
        deskew_applied.append(applied_deg)
        height, width = corrected.shape[:2]
        image_key = "%s/page-%03d.png" % (contract_id, page_no)
        binary_key = "%s/page-%03d-bin.png" % (contract_id, page_no)
        imaging.save_gray(corrected, str(pages_dir / ("page-%03d.png" % page_no)))
        imaging.save_gray(
            imaging.adaptive_binary(corrected),
            str(pages_dir / ("page-%03d-bin.png" % page_no)),
        )
        rows.append({
            "contract_id": contract_id,
            "page_no": page_no,
            "width_px": int(width),
            "height_px": int(height),
            "image_key": image_key,
            "rotated_deg": float(rotated_deg),
            "has_text_layer": 1 if has_text[index] else 0,
        })
        page_seconds = time.monotonic() - page_started
        if page_seconds > page_warn_seconds:
            warnings.append(
                "page %d 处理 %.1f 秒，超过 %.0f 秒" % (page_no, page_seconds, page_warn_seconds)
            )
            logger.warning(warnings[-1])
        if time.monotonic() - started > total_timeout_seconds:
            raise PreprocessTimeoutError(
                "整份处理超过 %.0f 秒，error_code=preprocess_timeout"
                % total_timeout_seconds
            )

    conn = store.init_db(db_path)
    try:
        store.replace_pages(conn, contract_id, rows)
    finally:
        conn.close()

    return {
        "contract_id": contract_id,
        "pages": len(rows),
        "page_keys": [r["image_key"] for r in rows],
        "binary_keys": ["%s/page-%03d-bin.png" % (contract_id, r["page_no"]) for r in rows],
        "rotated_deg": [r["rotated_deg"] for r in rows],
        "deskew_applied_deg": deskew_applied,
        "has_text_layer": [bool(r["has_text_layer"]) for r in rows],
        "warnings": warnings,
        "elapsed_seconds": round(time.monotonic() - started, 2),
    }

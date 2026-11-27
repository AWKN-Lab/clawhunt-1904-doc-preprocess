"""格式转换：DOCX -> PDF（LibreOffice headless），PDF -> PNG（200 DPI）。

不调用任何在线转换服务。LibreOffice 由 Dockerfile 内置，
本机实测可用 /usr/bin/soffice。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pypdfium2 as pdfium


class ConversionError(RuntimeError):
    """DOCX/PDF 转换失败。"""


def docx_to_pdf(docx_path: Path, out_dir: Path, timeout: int = 120) -> Path:
    """用容器内 LibreOffice headless 把 DOCX 转为 PDF，返回 PDF 路径。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            "soffice", "--headless", "--convert-to", "pdf",
            "--outdir", str(out_dir), str(docx_path),
        ],
        capture_output=True, text=True, timeout=timeout,
    )
    pdf_path = out_dir / (docx_path.stem + ".pdf")
    if proc.returncode != 0 or not pdf_path.exists():
        raise ConversionError(
            "LibreOffice 转换失败 rc=%s: %s" % (proc.returncode, proc.stderr.strip()[-500:])
        )
    return pdf_path


def pdf_page_count(pdf_path: Path) -> int:
    """返回 PDF 页数。"""
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        return len(pdf)
    finally:
        pdf.close()


def pdf_page_has_text(pdf_path: Path, page_index: int) -> bool:
    """该 PDF 页是否带文本层（字符数 > 0）。"""
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        page = pdf[page_index]
        textpage = page.get_textpage()
        try:
            return textpage.count_chars() > 0
        finally:
            textpage.close()
    finally:
        pdf.close()


def pdf_to_pngs(pdf_path: Path, out_dir: Path, dpi: int = 200) -> list[Path]:
    """PDF 逐页以指定 DPI 渲染为 PNG，返回按页序排列的路径列表。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf = pdfium.PdfDocument(str(pdf_path))
    paths: list[Path] = []
    try:
        for index, page in enumerate(pdf):
            image = page.render(scale=dpi / 72).to_pil()
            png_path = out_dir / ("page-%03d.png" % (index + 1))
            image.save(png_path, format="PNG")
            paths.append(png_path)
    finally:
        pdf.close()
    return paths

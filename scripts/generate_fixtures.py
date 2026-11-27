"""生成虚构测试文件（只用虚构数据，无真实个人信息与企业信息）。

- fixtures/contract-5page.docx：5 页虚构合同，每页一个分页符，
  LibreOffice 转 PDF 后恰好 5 页。
- fixtures/skewed-3deg.png：横排文字扫描页，整体逆时针偏 3 度。
- fixtures/rotated-90.png：同一版式顺时针旋转 90 度的扫描页。

页版式：顶部黑色标题条（供方向检测用墨迹重心判断上下），
其下 28 行横排文字条。重新生成是确定性的，可反复运行。
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures"

PAGE_W, PAGE_H = 1654, 2339  # A4 @ 200 DPI


def make_text_page() -> Image.Image:
    """横排文字页：标题条在上，28 行文字条在下。"""
    img = Image.new("L", (PAGE_W, PAGE_H), 255)
    draw = ImageDraw.Draw(img)
    draw.rectangle([120, 90, 700, 150], fill=0)
    y = 260
    for i in range(28):
        width = 900 if i % 3 else 1400
        draw.rectangle([120, y, 120 + width, y + 22], fill=0)
        y += 62
    return img


def make_docx(path: Path, pages: int = 5) -> None:
    """5 页虚构 DOCX：每页一段标题 + 一段正文 + 分页符。"""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(14)
    for page in range(1, pages + 1):
        doc.add_heading("虚构合同第 %d 页（测试用，无真实信息）" % page, level=1)
        doc.add_paragraph(
            "本合同为虚构测试文件，仅用于验证 DOCX 转 PDF 与拆页流程。"
            "甲乙双方、金额、日期均为编造，不对应任何真实企业或个人。"
            "本页内容用于确认转换后页数与文本层完整，第 %d 页。" % page
        )
        if page < pages:
            doc.add_page_break()
    doc.save(path)


def main() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    make_docx(FIXTURES / "contract-5page.docx")
    page = make_text_page()
    # PIL rotate 正值=逆时针：偏 3 度即内容逆时针转 3 度。
    page.rotate(3, expand=False, fillcolor=255).save(FIXTURES / "skewed-3deg.png")
    # 顺时针转 90 度：rotate(-90, expand=True)。
    page.rotate(-90, expand=True, fillcolor=255).save(FIXTURES / "rotated-90.png")
    print("fixtures written to %s" % FIXTURES)


if __name__ == "__main__":
    sys.exit(main())

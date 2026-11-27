# clawhunt-1904-doc-preprocess

ClawHunt #1904（S5-DOC-005）最小可验证样品：会员空间平台 · 合同预处理——
DOCX 转 PDF、拆页与页面图片纠偏。

## 一键复跑

```bash
bash setup.sh
```

成功打印 `SELFTEST: PASS`（建 venv、装依赖、跑全部测试、核对 MANIFEST）。
需本机装有 LibreOffice（`soffice`），Dockerfile 已内置。

## 流程

`preprocess(contract_id)`：

1. DOCX 用容器内 LibreOffice headless 转 PDF（**不得调用在线转换服务**）；
   PDF / JPG / PNG 直接受理，JPG / PNG 视为单页文档。
2. PDF 逐页以 200 DPI 渲染为 PNG（pypdfium2），并记录每页有无文本层。
3. 每页做方向检测（0 / 90 / 180 / 270）与纠偏（OpenCV minAreaRect，
   偏斜超过 0.5° 才旋转），另生成自适应二值化副本供 OCR 使用，
   原图保留给核对页预览。
4. 每页写入 `doc_contract_page`（page_no、width_px、height_px、
   image_key、rotated_deg、has_text_layer），另含统一业务字段
   org_id / site_id / created_at / created_by / updated_at / deleted_at。
5. 单页处理超过 20 秒记 warning；整份超过 5 分钟判失败
  （`error_code=preprocess_timeout`）。重复执行幂等，不产生重复页记录。

## 验收标准对照

| 验收标准 | 样品覆盖 |
|---|---|
| 1. 5 页虚构 DOCX 转换后得到 5 条 page 记录和 5 张 PNG（测试输出） | `tests/test_ac1_docx.py`：5 条记录、5 张原图 + 5 张二值化副本、page_no 1–5、文本层全为真 |
| 2. 倾斜 3° 的扫描页处理后残余偏斜小于 0.5°（测试中断言） | `tests/test_ac2_skew.py`：残余偏斜实测断言 < 0.5°；0.4° 以下不旋转 |
| 3. 旋转 90° 的页面被识别并转正，rotated_deg 记为 90 | `tests/test_ac3_rotation.py`：检测为 90、记录 rotated_deg=90、转正后方向检测为 0；另覆盖 180 / 270 |
| 4. 对同一合同重复执行 preprocess 后页记录数不变（pytest 通过） | `tests/test_ac4_idempotent.py`：5 页 DOCX 与单页图片各跑两遍，计数不变 |

另有通用单测（`tests/test_units.py`）：二值化副本为纯黑白、JPG 单页、
超时失败码 `preprocess_timeout`、不支持格式拒绝、Dockerfile 含
LibreOffice 与 `fonts-noto-cjk`、空白页偏斜为 0。

## 方向检测的边界（已说明，不藏）

方向检测不用 OCR：先用行结构分数判断横竖排，再用墨迹重心
（页眉标题在上）区分 0 与 180、90 与 270。对横排文字页可靠；
对无页眉、纯表格、无文字方向线索的页面可能误判，中标后集成时
须按真实合同版式补测，必要时接 OCR 方向检测。纠偏本身
（minAreaRect）不受该边界影响。

## 虚构测试文件

`fixtures/` 下三份文件由 `scripts/generate_fixtures.py` 生成，
全部虚构，无真实个人信息与企业信息：

- `contract-5page.docx`：5 页虚构合同（每页分页符分隔）。
- `skewed-3deg.png`：横排文字扫描页，逆时针偏 3°。
- `rotated-90.png`：同一版式顺时针旋转 90° 的扫描页。

## 变异自证

```bash
.venv/bin/python scripts/mutation_check.py
```

A 相原样全过；B 相把纠偏阈值从 0.5 改成 10.0 后 AC2 测试变红；
C 相恢复原文件（哈希一致）后全过。打印 `MUTATION CHECK: PASS`。

## 结构

```text
src/doc_preprocess/   convert.py（DOCX->PDF、PDF->PNG）
                      imaging.py（方向检测、纠偏、二值化）
                      preprocess.py（主流程、时限、幂等）
                      store.py（doc_contract_page，SQLite）
scripts/              generate_fixtures.py、mutation_check.py、verify_manifest.py
tests/                test_ac1_docx.py、test_ac2_skew.py、test_ac3_rotation.py、
                      test_ac4_idempotent.py、test_units.py
fixtures/             contract-5page.docx、skewed-3deg.png、rotated-90.png
Dockerfile            LibreOffice + 开源中文字体
MANIFEST              除 MANIFEST 自身与自测输出日志外的全部文件 SHA256
```

MANIFEST 不含 MANIFEST 自身与 `evidence/selftest-setup-sh-20261127.log`
（后者是自测的输出文件，写入即改变自身哈希，无法列入清单自证；
该日志仍在仓内，见上）。

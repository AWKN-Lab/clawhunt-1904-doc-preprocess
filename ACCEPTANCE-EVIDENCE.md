# 验收证据（ClawHunt #1904，S5-DOC-005）

实测环境：Python 3.12.3，pytest 9.2.0，pypdfium2 5.15.2，
opencv-python-headless 5.1.0.95，python-docx 1.2.0，本机 LibreOffice。
全部数字为本机实跑输出原文，日志见 `evidence/`。

## AC1：5 页虚构 DOCX 转换后得到 5 条 page 记录和 5 张 PNG

- `preprocess` 报告：5 pages，5 个 page_key，5 个二值化副本，
  文本层 `[True, True, True, True, True]`，耗时 5.76 秒。
- 库内计数：`store.count_pages` = 5，page_no 1–5，rotated_deg 全为 0。
- 覆盖：`tests/test_ac1_docx.py`（2 项，另含 PDF 直接输入）。

## AC2：倾斜 3° 的扫描页处理后残余偏斜小于 0.5°

- 输入实测偏斜约 3°（`estimate_skew_deg` 绝对值 > 2.0 断言通过）。
- 纠偏执行角 -3.00°，输出页残余偏斜 0.0000°（< 0.5°）。
- 0.4° 偏斜页不旋转（`deskew_applied_deg` 为 0.0），残余仍 < 0.5°。
- 覆盖：`tests/test_ac2_skew.py`（2 项）。

## AC3：旋转 90° 的页面被识别并转正，rotated_deg 记为 90

- 检测 `detect_orientation` = 90；报告 `rotated_deg` = [90.0]。
- 转正后方向检测为 0，行结构分数 > 500（横排恢复）。
- 另覆盖 180 / 270 方向检测。
- 覆盖：`tests/test_ac3_rotation.py`（2 项）。

## AC4：对同一合同重复执行 preprocess 后页记录数不变

- 5 页 DOCX 跑两遍：两遍报告均为 5 页，page_key 相同，
  库内计数仍为 5，page_no 1–5。
- 单页图片跑两遍：计数仍为 1。
- 覆盖：`tests/test_ac4_idempotent.py`（2 项）。

## 全量测试

- `pytest -q`：14 passed in 33.24s（见 `evidence/pytest-20261127.log`）。
- 一键复跑 `bash setup.sh`：SELFTEST: PASS
  （见 `evidence/selftest-setup-sh-20261127.log`）。
- 变异自证 `scripts/mutation_check.py`：MUTATION CHECK: PASS
  （A 相 14 项全过；B 相阈值 0.5 改 10.0 后 AC2 测试 1 failed 变红；
  C 相恢复后 14 passed in 28.92s，文件哈希一致）。
  见 `evidence/mutation-check-20261127.log`。
- 清单核验：`sha256sum -c MANIFEST`，25/25 OK。

## 已知限制

- 方向检测不用 OCR，靠行结构分数与墨迹重心：对横排文字页可靠；
  对无页眉、纯表格、无文字方向线索的页面可能误判，README 已写明，
  中标后须按真实合同版式补测。
- 验证在临时 SQLite 上跑；PostgreSQL 16 实测在中标后集成环境里补。
- 超时失败码 `preprocess_timeout` 已单测覆盖（total_timeout=0 触发）。

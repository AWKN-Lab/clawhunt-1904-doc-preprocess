"""页面图片处理：方向检测、纠偏、自适应二值化。

方向检测（0 / 90 / 180 / 270）不用 OCR：先用行结构分数判断页面
是横排还是竖排，再用墨迹重心（页眉标题在上）区分 0 与 180、
90 与 270。只对横排文字页可靠，README 已写明该边界。

纠偏用 OpenCV minAreaRect：取全部前景像素的最小外接矩，矩形长边
与水平方向的夹角即偏斜；偏斜超过 0.5 度才旋转，否则原样保留。
"""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

SKEW_THRESHOLD_DEG = 0.5
"""偏斜超过该度数才旋转（任务原文：偏斜超过 0.5° 才旋转）。"""


def load_gray(path: str) -> np.ndarray:
    """读图为灰度数组。"""
    image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("无法读取图片：%s" % path)
    return image


def _binary(gray: np.ndarray) -> np.ndarray:
    _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    return binary


def line_structure_score(gray: np.ndarray) -> float:
    """行结构分数：行投影的方差 / 均值。横排文字页该值显著高于竖排。"""
    rows = (_binary(gray) > 0).sum(axis=1).astype(float)
    return float(rows.var() / (rows.mean() + 1e-9))


def _ink_centroid_y(gray: np.ndarray) -> float:
    """墨迹重心纵坐标（0=顶，1=底）。页眉标题在上时重心偏上。"""
    binary = _binary(gray)
    ys, _ = np.nonzero(binary)
    if len(ys) == 0:
        return 0.5
    return float(ys.mean() / gray.shape[0])


def detect_orientation(gray: np.ndarray) -> int:
    """检测源页相对正向顺时针旋转了多少度，返回 0 / 90 / 180 / 270。

    规则：行结构分数判断横竖；墨迹重心判断上下。返回的是源页的
    旋转角，调用方按该角度反向转回即为正向。
    """
    score_upright = line_structure_score(gray)
    score_sideways = line_structure_score(cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE))
    # 阈值 2.0：实测 5 度偏斜页比值最高 1.35，真旋转页比值 4.63。
    if score_sideways > score_upright * 2.0:
        # 竖排：两个候选转回方向中，墨迹重心更靠上的那个是正向。
        cw_back = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
        ccw_back = cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)
        if _ink_centroid_y(ccw_back) <= _ink_centroid_y(cw_back):
            return 90  # 源页顺时针转了 90 度，逆时针转回
        return 270
    if _ink_centroid_y(gray) > 0.5:
        return 180
    return 0


def correct_orientation(gray: np.ndarray, rotated_deg: int) -> np.ndarray:
    """按检测到的旋转角把页面转回正向。"""
    if rotated_deg == 90:
        return cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)
    if rotated_deg == 180:
        return cv2.rotate(gray, cv2.ROTATE_180)
    if rotated_deg == 270:
        return cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
    return gray


def estimate_skew_deg(gray: np.ndarray) -> float:
    """用 OpenCV minAreaRect 估计纠偏角（OpenCV 旋转正值=逆时针）。

    返回把页面转正所需的旋转角：对逆时针偏 3 度的页返回约 -3。
    空白页（无前景像素）返回 0.0。
    """
    binary = _binary(gray)
    points = cv2.findNonZero(binary)
    if points is None:
        return 0.0
    (_, _), (rect_w, rect_h), angle = cv2.minAreaRect(points)
    # minAreaRect 的 angle 在 [-90, 0)；长边朝向决定取 angle 还是 angle+90。
    return float(angle if rect_w < rect_h else angle + 90)


def deskew(gray: np.ndarray, threshold_deg: float = SKEW_THRESHOLD_DEG) -> tuple[np.ndarray, float]:
    """纠偏：偏斜超过阈值才旋转。返回（处理后图像，实际旋转角）。

    实际旋转角为 0 表示未旋转。旋转用双线性插值，白底填充。
    """
    skew = estimate_skew_deg(gray)
    if abs(skew) <= threshold_deg:
        return gray, 0.0
    height, width = gray.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), skew, 1.0)
    corrected = cv2.warpAffine(
        gray, matrix, (width, height),
        flags=cv2.INTER_LINEAR, borderValue=255,
    )
    return corrected, skew


def adaptive_binary(gray: np.ndarray) -> np.ndarray:
    """自适应二值化副本，供 OCR 使用（原图另存，保留给核对页预览）。"""
    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 31, 10,
    )


def save_gray(gray: np.ndarray, path: str) -> None:
    """灰度数组存为 PNG。"""
    Image.fromarray(gray).save(path, format="PNG")

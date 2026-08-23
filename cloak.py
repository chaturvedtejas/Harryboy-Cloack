"""
Cloak engine: powerful red/black detection with skin/head protection.

Powerful mode: CLAHE + dual red passes + Lab black + full-res + temporal smooth.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import time

import cv2
import numpy as np

import config
from utils import draw_centered_banner, draw_text, prepare_frame

_clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
_mask_history: deque[np.ndarray] = deque(maxlen=4)


def _morph_kernel() -> np.ndarray:
    return cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (config.MORPH_KERNEL_SIZE, config.MORPH_KERNEL_SIZE),
    )


def _skin_dilate_kernel() -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))


def _head_guard_kernel() -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, config.HEAD_GUARD_KERNEL)


def refresh_hsv_bounds() -> None:
    """No-op kept for API compatibility; bounds read live from config."""
    global _clahe, _mask_history
    _clahe = cv2.createCLAHE(
        clipLimit=float(getattr(config, "CLAHE_CLIP", 2.5)),
        tileGridSize=(8, 8),
    )
    _mask_history = deque(maxlen=max(1, int(config.TEMPORAL_HISTORY)))


@dataclass
class MaskResult:
    final: np.ndarray
    color_raw: np.ndarray
    red_raw: np.ndarray
    black_raw: np.ndarray
    skin: np.ndarray
    detected: bool
    coverage: float
    color_mode: str


def capture_background(cap: cv2.VideoCapture) -> np.ndarray | None:
    deadline = time.perf_counter() + config.COUNTDOWN_SECONDS

    while True:
        ok, frame = cap.read()
        if not ok or frame is None:
            return None
        frame = prepare_frame(frame)
        remaining = int(np.ceil(deadline - time.perf_counter()))
        if remaining <= 0:
            break
        draw_centered_banner(
            frame,
            [f"{remaining}", "Leave the frame", "Capturing background soon..."],
            accent=config.COLOR_GOLD,
        )
        draw_text(frame, "Press Q to cancel", (20, frame.shape[0] - 24), scale=0.55)
        cv2.imshow(config.WINDOW_NAME, frame)
        if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
            return None

    accumulator: np.ndarray | None = None
    collected = 0
    while collected < config.BACKGROUND_SAMPLE_COUNT:
        ok, frame = cap.read()
        if not ok or frame is None:
            return None
        frame = prepare_frame(frame)
        sample = frame.astype(np.float32)
        accumulator = sample if accumulator is None else accumulator + sample
        collected += 1
        progress = collected / config.BACKGROUND_SAMPLE_COUNT
        draw_centered_banner(
            frame,
            ["Hold still — capturing background", f"{collected} / {config.BACKGROUND_SAMPLE_COUNT}"],
            accent=config.COLOR_CYAN,
        )
        h, w = frame.shape[:2]
        bar_w = int(w * 0.5 * progress)
        x0 = (w - int(w * 0.5)) // 2
        y0 = int(h * 0.62)
        cv2.rectangle(frame, (x0, y0), (x0 + int(w * 0.5), y0 + 10), (40, 40, 40), -1)
        cv2.rectangle(frame, (x0, y0), (x0 + bar_w, y0 + 10), config.COLOR_CYAN, -1)
        cv2.imshow(config.WINDOW_NAME, frame)
        if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
            return None

    assert accumulator is not None
    background = (accumulator / collected).astype(np.uint8)

    success_until = time.perf_counter() + (config.BACKGROUND_SUCCESS_MS / 1000.0)
    while time.perf_counter() < success_until:
        ok, frame = cap.read()
        if not ok or frame is None:
            break
        frame = prepare_frame(frame)
        draw_centered_banner(frame, ["Background Captured Successfully"], accent=config.COLOR_GREEN)
        cv2.imshow(config.WINDOW_NAME, frame)
        if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
            return None

    _mask_history.clear()
    return background


def _prepare_hsv(frame_bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Optional CLAHE on Value channel → more reliable color under uneven lights.
    Returns (hsv, bgr_for_lab).
    """
    if not config.USE_CLAHE:
        return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV), frame_bgr

    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    v = _clahe.apply(v)
    hsv = cv2.merge([h, s, v])
    # Rebuild BGR from equalized HSV for Lab black pass
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return hsv, bgr


def create_skin_mask(hsv: np.ndarray) -> np.ndarray:
    skin = cv2.bitwise_or(
        cv2.inRange(hsv, np.array(config.SKIN_LOWER_1, np.uint8), np.array(config.SKIN_UPPER_1, np.uint8)),
        cv2.inRange(hsv, np.array(config.SKIN_LOWER_2, np.uint8), np.array(config.SKIN_UPPER_2, np.uint8)),
    )
    k = _morph_kernel()
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, k, iterations=1)
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, k, iterations=1)
    if config.SKIN_DILATE_ITERATIONS > 0:
        skin = cv2.dilate(skin, _skin_dilate_kernel(), iterations=config.SKIN_DILATE_ITERATIONS)
    return skin


def create_head_guard(skin: np.ndarray) -> np.ndarray:
    if config.HEAD_GUARD_DILATE_ITERS <= 0:
        return skin
    return cv2.dilate(skin, _head_guard_kernel(), iterations=config.HEAD_GUARD_DILATE_ITERS)


def create_raw_red_mask(hsv: np.ndarray) -> np.ndarray:
    red = cv2.bitwise_or(
        cv2.inRange(hsv, np.array(config.RED_LOWER_1, np.uint8), np.array(config.RED_UPPER_1, np.uint8)),
        cv2.inRange(hsv, np.array(config.RED_LOWER_2, np.uint8), np.array(config.RED_UPPER_2, np.uint8)),
    )
    if config.USE_SOFT_RED_PASS:
        soft = cv2.bitwise_or(
            cv2.inRange(
                hsv,
                np.array(config.RED_SOFT_LOWER_1, np.uint8),
                np.array(config.RED_SOFT_UPPER_1, np.uint8),
            ),
            cv2.inRange(
                hsv,
                np.array(config.RED_SOFT_LOWER_2, np.uint8),
                np.array(config.RED_SOFT_UPPER_2, np.uint8),
            ),
        )
        red = cv2.bitwise_or(red, soft)
    return red


def create_raw_black_mask(hsv: np.ndarray, frame_bgr: np.ndarray) -> np.ndarray:
    black = cv2.inRange(
        hsv,
        np.array(config.BLACK_LOWER, np.uint8),
        np.array(config.BLACK_UPPER, np.uint8),
    )
    if config.USE_LAB_BLACK:
        lab = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB)
        l_ch = lab[:, :, 0]
        lab_dark = np.zeros_like(black)
        lab_dark[l_ch <= int(config.LAB_L_MAX)] = 255
        # Require BOTH low HSV-V and low Lab-L → fewer false hits on shadows
        if config.POWERFUL_DETECT:
            # In powerful mode: OR is more sensitive (catch more black cloth)
            black = cv2.bitwise_or(black, lab_dark)
        else:
            black = cv2.bitwise_and(black, lab_dark)
    return black


def create_color_cloak_mask(
    hsv: np.ndarray, frame_bgr: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mode = (config.CLOAK_COLOR_MODE or "both").lower().strip()
    h, w = hsv.shape[:2]
    red = create_raw_red_mask(hsv) if mode in ("both", "red") else np.zeros((h, w), np.uint8)
    black = (
        create_raw_black_mask(hsv, frame_bgr)
        if mode in ("both", "black")
        else np.zeros((h, w), np.uint8)
    )
    return cv2.bitwise_or(red, black), red, black


def _clean_cloak_mask(mask: np.ndarray, min_area: int) -> np.ndarray:
    k = _morph_kernel()
    mask = cv2.GaussianBlur(mask, config.MASK_BLUR_KERNEL, 0)
    # Open removes speckles; Close fills holes in the cloth
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k, iterations=config.MORPH_ITERATIONS)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=config.MORPH_ITERATIONS + 1)
    # Extra dilate+erode in powerful mode to glue fragmented cloth regions
    if config.POWERFUL_DETECT:
        mask = cv2.dilate(mask, k, iterations=2)
        mask = cv2.erode(mask, k, iterations=1)
    _, mask = cv2.threshold(mask, 80, 255, cv2.THRESH_BINARY)
    return _remove_small_components(mask, min_area)


def _temporal_smooth(mask: np.ndarray) -> np.ndarray:
    if not config.TEMPORAL_SMOOTH:
        return mask
    global _mask_history
    if _mask_history.maxlen != max(1, int(config.TEMPORAL_HISTORY)):
        _mask_history = deque(_mask_history, maxlen=max(1, int(config.TEMPORAL_HISTORY)))
    _mask_history.append(mask)
    if len(_mask_history) == 1:
        return mask
    # Majority vote across recent frames → stable cloak silhouette
    acc = np.zeros(mask.shape, dtype=np.float32)
    for m in _mask_history:
        if m.shape == mask.shape:
            acc += m.astype(np.float32)
    votes = len(_mask_history)
    # Keep pixels present in at least ~40% of recent frames (sensitive)
    thresh = 255.0 * max(1, votes) * 0.4
    out = np.zeros_like(mask)
    out[acc >= thresh] = 255
    return out


def create_cloak_mask(frame_bgr: np.ndarray) -> MaskResult:
    h, w = frame_bgr.shape[:2]
    scale = float(config.MASK_PROCESS_SCALE)
    mode = (config.CLOAK_COLOR_MODE or "both").lower().strip()

    if scale < 0.99:
        small = cv2.resize(
            frame_bgr,
            (max(1, int(w * scale)), max(1, int(h * scale))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        small = frame_bgr

    hsv, bgr_eq = _prepare_hsv(small)
    color_raw, red_raw, black_raw = create_color_cloak_mask(hsv, bgr_eq)
    skin = create_skin_mask(hsv)
    protect = cv2.bitwise_or(skin, create_head_guard(skin))

    cloak = cv2.bitwise_and(color_raw, cv2.bitwise_not(protect))
    min_area_small = max(40, int(config.MIN_CLOAK_AREA * (scale ** 2)))
    cloak = _clean_cloak_mask(cloak, min_area_small)
    cloak = _temporal_smooth(cloak)

    k = _morph_kernel()
    color_view = cv2.morphologyEx(color_raw, cv2.MORPH_OPEN, k, iterations=1)
    red_view = cv2.morphologyEx(red_raw, cv2.MORPH_OPEN, k, iterations=1)
    black_view = cv2.morphologyEx(black_raw, cv2.MORPH_OPEN, k, iterations=1)
    protect_view = protect

    if scale < 0.99:
        def _up(m: np.ndarray) -> np.ndarray:
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
            _, m = cv2.threshold(m, 100, 255, cv2.THRESH_BINARY)
            return m

        color_view, red_view, black_view = _up(color_view), _up(red_view), _up(black_view)
        protect_view, cloak = _up(protect_view), _up(cloak)
        cloak = _remove_small_components(cloak, config.MIN_CLOAK_AREA)

    cloak_pixels = int(cv2.countNonZero(cloak))
    coverage = 100.0 * cloak_pixels / float(h * w)
    detected = cloak_pixels >= config.MIN_CLOAK_AREA

    return MaskResult(
        final=cloak,
        color_raw=color_view,
        red_raw=red_view,
        black_raw=black_view,
        skin=protect_view,
        detected=detected,
        coverage=coverage,
        color_mode=mode,
    )


def _remove_small_components(mask: np.ndarray, min_area: int) -> np.ndarray:
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if num_labels <= 1:
        return np.zeros_like(mask)
    cleaned = np.zeros_like(mask)
    for label in range(1, num_labels):
        if stats[label, cv2.CC_STAT_AREA] >= min_area:
            cleaned[labels == label] = 255
    return cleaned


def mask_to_bgr(mask: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)


def apply_invisibility(
    frame_bgr: np.ndarray,
    background_bgr: np.ndarray,
    cloak_mask: np.ndarray,
) -> np.ndarray:
    if background_bgr.shape[:2] != frame_bgr.shape[:2]:
        background_bgr = cv2.resize(
            background_bgr, (frame_bgr.shape[1], frame_bgr.shape[0]),
            interpolation=cv2.INTER_LINEAR,
        )
    soft = cv2.GaussianBlur(cloak_mask, (7, 7), 0)
    alpha = soft.astype(np.float32) * (1.0 / 255.0)
    alpha = cv2.merge([alpha, alpha, alpha])
    out = background_bgr.astype(np.float32) * alpha + frame_bgr.astype(np.float32) * (1.0 - alpha)
    return out.astype(np.uint8)


def apply_invisibility_fast(
    frame_bgr: np.ndarray,
    background_bgr: np.ndarray,
    cloak_mask: np.ndarray,
) -> np.ndarray:
    if background_bgr.shape[:2] != frame_bgr.shape[:2]:
        background_bgr = cv2.resize(
            background_bgr, (frame_bgr.shape[1], frame_bgr.shape[0]),
            interpolation=cv2.INTER_LINEAR,
        )
    soft = cv2.GaussianBlur(cloak_mask, (5, 5), 0)
    _, hard = cv2.threshold(soft, 120, 255, cv2.THRESH_BINARY)
    result = frame_bgr.copy()
    cv2.copyTo(background_bgr, hard, result)
    return result

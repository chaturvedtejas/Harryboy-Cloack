"""
Shared helpers: FPS, drawing, glassmorphism UI, screenshot, recording, wand cursor.
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

import config

# Optional MediaPipe for wand tip tracking
_mp_hands = None
try:
    import mediapipe as mp

    _mp_hands = mp.solutions.hands
except (ImportError, AttributeError):  # newer MediaPipe versions no longer have "solutions"
    _mp_hands = None


class FPSCounter:
    """Tracks frames per second with a short moving average."""

    def __init__(self, avg_window: int = 30) -> None:
        self._times: list[float] = []
        self._avg_window = avg_window
        self.fps: float = 0.0

    def tick(self) -> float:
        now = time.perf_counter()
        self._times.append(now)
        if len(self._times) > self._avg_window:
            self._times.pop(0)
        if len(self._times) >= 2:
            elapsed = self._times[-1] - self._times[0]
            if elapsed > 0:
                self.fps = (len(self._times) - 1) / elapsed
        return self.fps


def prepare_frame(frame: np.ndarray) -> np.ndarray:
    if config.FLIP_HORIZONTAL:
        return cv2.flip(frame, 1)
    return frame


def draw_text(
    frame: np.ndarray,
    text: str,
    org: tuple[int, int],
    scale: float = 0.6,
    color: tuple[int, int, int] = (255, 255, 255),
    thickness: int = 1,
) -> None:
    x, y = org
    cv2.putText(
        frame, text, (x, y),
        cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 2, cv2.LINE_AA,
    )
    cv2.putText(
        frame, text, (x, y),
        cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA,
    )


def draw_centered_banner(
    frame: np.ndarray,
    lines: list[str],
    accent: tuple[int, int, int] = (255, 255, 255),
) -> None:
    h, w = frame.shape[:2]
    panel_h = min(220, h // 2)
    y0 = (h - panel_h) // 2
    y1 = y0 + panel_h

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, y0), (w, y1), (10, 10, 18), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

    if not lines:
        return

    title = lines[0]
    title_scale = 2.2 if title.isdigit() else 1.05
    (tw, _), _ = cv2.getTextSize(title, cv2.FONT_HERSHEY_SIMPLEX, title_scale, 2)
    tx = (w - tw) // 2
    ty = y0 + panel_h // 2 - 10
    draw_text(frame, title, (tx, ty), scale=title_scale, color=accent, thickness=2)

    for i, line in enumerate(lines[1:]):
        scale = 0.7
        (lw, _), _ = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
        lx = (w - lw) // 2
        ly = ty + 40 + i * 32
        draw_text(frame, line, (lx, ly), scale=scale, color=(230, 230, 230))


def _glass_rect(
    frame: np.ndarray,
    x0: int, y0: int, x1: int, y1: int,
    alpha: float = config.OVERLAY_ALPHA,
) -> None:
    if config.LIGHT_UI:
        # Fast path: solid dark panel, no full-frame copy
        roi = frame[y0:y1, x0:x1]
        if roi.size == 0:
            return
        darkened = (roi.astype(np.uint16) * (1.0 - alpha) + np.array(config.COLOR_GLASS) * alpha)
        frame[y0:y1, x0:x1] = darkened.astype(np.uint8)
        cv2.rectangle(frame, (x0, y0), (x1, y1), (80, 70, 110), 1)
        return

    overlay = frame.copy()
    cv2.rectangle(overlay, (x0, y0), (x1, y1), config.COLOR_GLASS, -1)
    cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, frame)
    cv2.rectangle(frame, (x0, y0), (x1, y1), (80, 70, 110), 1)


def draw_cinematic_ui(
    frame: np.ndarray,
    *,
    fps: float,
    camera_ok: bool,
    cloak_detected: bool,
    magic_on: bool,
    ripple_on: bool,
    show_mask: bool,
    recording: bool,
    spell_alpha: float = 0.0,
    coverage: float = 0.0,
    frame_ms: float = 0.0,
    mode: str = "fast",
    detect_score: float = 0.0,
) -> None:
    """Dark glassmorphism chrome + live performance metrics."""
    h, w = frame.shape[:2]

    _glass_rect(frame, 0, 0, w, config.TOP_BAR_HEIGHT, alpha=0.55)
    draw_text(frame, config.APP_TITLE, (18, 34), scale=0.65, color=config.COLOR_GOLD, thickness=2)
    draw_text(frame, f"Mode:{mode}", (w - 160, 34), scale=0.5, color=config.COLOR_CYAN)
    if recording:
        draw_text(frame, "REC", (w - 70, 34), scale=0.65, color=config.COLOR_RED, thickness=2)
        cv2.circle(frame, (w - 95, 28), 7, config.COLOR_RED, -1)

    panel_bottom = config.TOP_BAR_HEIGHT + 248
    _glass_rect(frame, 10, config.TOP_BAR_HEIGHT + 8, 10 + config.SIDE_PANEL_WIDTH, panel_bottom)
    cam = "ON" if camera_ok else "OFF"
    cam_c = config.COLOR_GREEN if camera_ok else config.COLOR_RED
    cloak = "DETECTED" if cloak_detected else "searching"
    cloak_c = config.COLOR_GREEN if cloak_detected else config.COLOR_CYAN
    y = config.TOP_BAR_HEIGHT + 40
    draw_text(frame, f"FPS  {fps:.0f}", (24, y), 0.6, config.COLOR_GOLD)
    y += 28
    draw_text(frame, f"Frame  {frame_ms:.1f} ms", (24, y), 0.5, config.COLOR_WHITE)
    y += 26
    draw_text(frame, f"Camera  {cam}", (24, y), 0.5, cam_c)
    y += 26
    draw_text(frame, f"Cloak  {cloak}", (24, y), 0.5, cloak_c)
    y += 26
    draw_text(frame, f"Cover  {coverage:.1f}%", (24, y), 0.5, config.COLOR_CYAN)
    y += 26
    draw_text(frame, f"Score  {detect_score:.0f}%", (24, y), 0.5, config.COLOR_GOLD)
    y += 26
    draw_text(
        frame, f"Magic  {'ON' if magic_on else 'OFF'}", (24, y), 0.45,
        config.COLOR_PURPLE if magic_on else (140, 140, 140),
    )
    y += 24
    draw_text(
        frame, f"Ripple  {'ON' if ripple_on else 'OFF'}", (24, y), 0.45,
        config.COLOR_CYAN if ripple_on else (140, 140, 140),
    )

    _glass_rect(frame, 0, h - config.BOTTOM_BAR_HEIGHT, w, h, alpha=0.55)
    hints = "SPACE BG  B Color  P Mode  M Magic  C Debug  R Ripple  S Shot  V Rec  Q Quit"
    if show_mask:
        hints = "[MASK] " + hints
    draw_text(frame, hints, (14, h - 24), scale=0.45, color=config.COLOR_WHITE)

    if spell_alpha > 0.01:
        text = config.SPELL_TEXT
        scale = 1.5
        (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 3)
        color = tuple(int(c * spell_alpha) for c in config.COLOR_CYAN)
        draw_text(frame, text, ((w - tw) // 2, h // 2), scale=scale, color=color, thickness=3)


class SpellOverlay:
    """Shows 'Invisibilis' when the cloak is newly detected."""

    def __init__(self) -> None:
        self._until = 0.0
        self._was = False

    def update(self, detected: bool) -> float:
        if detected and not self._was:
            self._until = time.perf_counter() + config.SPELL_DURATION_SEC
        self._was = detected
        remaining = self._until - time.perf_counter()
        if remaining <= 0:
            return 0.0
        # Fade in then out
        total = config.SPELL_DURATION_SEC
        t = 1.0 - remaining / total
        if t < 0.2:
            return t / 0.2
        if t > 0.7:
            return max(0.0, (1.0 - t) / 0.3)
        return 1.0


class VideoRecorder:
    """Local MP4 recorder toggled with V."""

    def __init__(self) -> None:
        self._writer: cv2.VideoWriter | None = None
        self.path: Path | None = None
        self._size = (0, 0)

    @property
    def active(self) -> bool:
        return self._writer is not None

    def toggle(self, frame: np.ndarray, fps: float = config.RECORD_FPS) -> str:
        if self.active:
            self.stop()
            return f"Stopped recording → {self.path}"
        config.RECORDING_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = config.RECORDING_DIR / f"cloak_{stamp}.mp4"
        h, w = frame.shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*config.RECORD_FOURCC)
        self._writer = cv2.VideoWriter(str(self.path), fourcc, max(5.0, min(fps, 60.0)), (w, h))
        self._size = (w, h)
        if not self._writer.isOpened():
            self._writer = None
            return "Could not start recorder"
        return f"Recording → {self.path}"

    def write(self, frame: np.ndarray) -> None:
        if self._writer is not None:
            # The writer silently drops frames of another size, such as the debug view.
            if (frame.shape[1], frame.shape[0]) != self._size:
                frame = cv2.resize(frame, self._size)
            self._writer.write(frame)

    def stop(self) -> None:
        if self._writer is not None:
            self._writer.release()
            self._writer = None


def save_screenshot(frame: np.ndarray) -> Path:
    config.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = config.SCREENSHOT_DIR / f"cloak_{stamp}.png"
    cv2.imwrite(str(path), frame)
    return path


class WandCursor:
    """
    Magic wand tip from index-finger landmark (MediaPipe Hands).
    Runs every N frames to protect FPS. Off unless ENABLE_WAND_CURSOR.
    """

    def __init__(self) -> None:
        self.enabled = bool(config.ENABLE_WAND_CURSOR and _mp_hands is not None)
        self._hands = None
        self._i = 0
        if self.enabled:
            self._hands = _mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=config.WAND_MAX_HANDS,
                model_complexity=0,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )
        self.tip: tuple[int, int] | None = None

    def update(self, frame_bgr: np.ndarray) -> None:
        if not self.enabled or self._hands is None:
            self.tip = None
            return
        self._i += 1
        if self._i % max(1, config.WAND_EVERY_N_FRAMES) != 0:
            return
        # Downscale for MediaPipe — big speed win
        small = cv2.resize(frame_bgr, (320, 180), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = self._hands.process(rgb)
        if not result.multi_hand_landmarks:
            self.tip = None
            return
        h, w = frame_bgr.shape[:2]
        lm = result.multi_hand_landmarks[0].landmark
        self.tip = (int(lm[8].x * w), int(lm[8].y * h))

    def draw(self, frame: np.ndarray) -> None:
        if self.tip is None:
            return
        x, y = self.tip
        cv2.circle(frame, (x, y), 8, config.COLOR_GOLD, 2)
        cv2.circle(frame, (x, y), 3, config.COLOR_CYAN, -1)

    def close(self) -> None:
        if self._hands is not None:
            self._hands.close()
            self._hands = None

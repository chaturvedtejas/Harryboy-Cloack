"""
Harry Potter Invisibility Cloak AI — main entry point.

Supports RED and BLACK cloaks.
Press B to cycle color mode: red → black → both
Press C for debug masks
Press P to cycle performance modes
"""

from __future__ import annotations

import sys
import time

import cv2
import numpy as np

import config
from cloak import (
    MaskResult,
    apply_invisibility,
    apply_invisibility_fast,
    capture_background,
    create_cloak_mask,
    mask_to_bgr,
)
from effects import MagicEffects
from utils import (
    FPSCounter,
    SpellOverlay,
    VideoRecorder,
    WandCursor,
    draw_cinematic_ui,
    draw_text,
    prepare_frame,
    save_screenshot,
)

_MODE_CYCLE = ("powerful", "quality", "balanced", "fast")
_COLOR_CYCLE = ("red", "black", "both")


def open_camera(index: int = config.CAMERA_INDEX) -> cv2.VideoCapture:
    # DirectShow opens faster, but only exists on Windows.
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(index)
    if not cap.isOpened():
        cap = cv2.VideoCapture(index)

    if not cap.isOpened():
        raise RuntimeError(
            f"Could not open webcam (index={index}). "
            "Check that a camera is connected and not used by another app."
        )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, 60)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*config.CAMERA_FOURCC))
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def _compose_debug_view(
    original: np.ndarray,
    masks: MaskResult,
    invisible: np.ndarray,
) -> np.ndarray:
    """
    Debug strip:
      Row1: Original | Color(R+B) | Skin/Head guard
      Row2: Final cloak | Invisible | legend
    """
    h, w = original.shape[:2]
    pw, ph = w // 3, h // 2

    def panel(img: np.ndarray, label: str) -> np.ndarray:
        p = cv2.resize(img, (pw, ph), interpolation=cv2.INTER_AREA)
        draw_text(p, label, (8, 24), 0.5, config.COLOR_GOLD)
        return p

    mode = masks.color_mode
    row1 = np.hstack([
        panel(original, "1. Original"),
        panel(mask_to_bgr(masks.color_raw), f"2. Color ({mode})"),
        panel(mask_to_bgr(masks.skin), "3. Skin+Head guard"),
    ])
    spacer = np.zeros((ph, pw, 3), dtype=np.uint8)
    draw_text(spacer, "Red + Black cloth", (8, 36), 0.5, config.COLOR_CYAN)
    draw_text(spacer, "Face/hair protected", (8, 66), 0.5, config.COLOR_GREEN)
    draw_text(spacer, f"Mode: {mode}", (8, 96), 0.5, config.COLOR_GOLD)
    draw_text(spacer, "B = cycle color", (8, 136), 0.45, config.COLOR_WHITE)

    row2 = np.hstack([
        panel(mask_to_bgr(masks.final), "4. Final Cloak"),
        panel(invisible, "5. Invisible"),
        spacer,
    ])
    return np.vstack([row1, row2])


def _detection_score(coverage: float, detected: bool) -> float:
    if not detected:
        return 0.0
    if 8.0 <= coverage <= 45.0:
        return min(100.0, 70.0 + coverage)
    if coverage < 8.0:
        return max(20.0, coverage * 8.0)
    return max(40.0, 100.0 - (coverage - 45.0))


def run() -> None:
    mode = config.apply_performance_preset()

    try:
        cap = open_camera()
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)

    fps_counter = FPSCounter()
    effects = MagicEffects()
    effects.sync_from_config()
    spell = SpellOverlay()
    recorder = VideoRecorder()
    wand = WandCursor()

    show_debug = config.SHOW_DEBUG_MASKS
    blend_fn = apply_invisibility if config.SOFT_INVISIBILITY_BLEND else apply_invisibility_fast

    cv2.namedWindow(config.WINDOW_NAME, cv2.WINDOW_NORMAL)
    print(f"Performance: {mode}  |  Cloak color: {config.CLOAK_COLOR_MODE}")
    print("P cycles: powerful (best detect) → quality → balanced → fast")
    print("B = red/black/both   C = debug   Q = quit")
    print("Step aside for background capture.")

    background = capture_background(cap)
    if background is None:
        wand.close()
        cap.release()
        cv2.destroyAllWindows()
        print("Background capture cancelled. Goodbye.")
        return

    print("Ready. Use a bright RED or solid BLACK cloak. Mode starts on POWERFUL.")

    toast = ""
    toast_until = 0.0

    while True:
        t0 = time.perf_counter()
        ok, frame = cap.read()
        if not ok or frame is None:
            print("Failed to read frame from webcam.", file=sys.stderr)
            break

        frame = prepare_frame(frame)
        masks = create_cloak_mask(frame)
        invisible = blend_fn(frame, background, masks.final)
        magic = effects.apply(invisible, frame, masks.final, masks.detected)

        if wand.enabled:
            wand.update(frame)
            wand.draw(magic)

        spell_alpha = spell.update(masks.detected)
        display = _compose_debug_view(frame, masks, magic) if show_debug else magic

        frame_ms = (time.perf_counter() - t0) * 1000.0
        fps = fps_counter.tick()
        score = _detection_score(masks.coverage, masks.detected)

        draw_cinematic_ui(
            display,
            fps=fps,
            camera_ok=True,
            cloak_detected=masks.detected,
            magic_on=effects.glow_enabled,
            ripple_on=effects.ripple_enabled,
            show_mask=show_debug,
            recording=recorder.active,
            spell_alpha=spell_alpha if not show_debug else 0.0,
            coverage=masks.coverage,
            frame_ms=frame_ms,
            mode=f"{mode}|{masks.color_mode}",
            detect_score=score,
        )

        if toast and time.perf_counter() < toast_until:
            draw_text(display, toast, (20, config.TOP_BAR_HEIGHT + 260), 0.5, config.COLOR_GOLD)

        cv2.imshow(config.WINDOW_NAME, display)
        if recorder.active:
            recorder.write(display)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), ord("Q")):
            break
        if key == ord(" "):
            new_bg = capture_background(cap)
            if new_bg is not None:
                background = new_bg
                toast, toast_until = "Background updated", time.perf_counter() + 2.0
        elif key in (ord("m"), ord("M")):
            effects.glow_enabled = not effects.glow_enabled
            toast = f"Magic {'ON' if effects.glow_enabled else 'OFF'}"
            toast_until = time.perf_counter() + 1.5
        elif key in (ord("c"), ord("C")):
            show_debug = not show_debug
            toast = f"Debug masks {'ON' if show_debug else 'OFF'}"
            toast_until = time.perf_counter() + 1.5
        elif key in (ord("b"), ord("B")):
            idx = (
                _COLOR_CYCLE.index(config.CLOAK_COLOR_MODE)
                if config.CLOAK_COLOR_MODE in _COLOR_CYCLE
                else 0
            )
            config.CLOAK_COLOR_MODE = _COLOR_CYCLE[(idx + 1) % len(_COLOR_CYCLE)]
            toast = f"Cloak color: {config.CLOAK_COLOR_MODE}"
            toast_until = time.perf_counter() + 2.0
            print(toast)
        elif key in (ord("r"), ord("R")):
            effects.ripple_enabled = not effects.ripple_enabled
            toast = f"Ripple {'ON' if effects.ripple_enabled else 'OFF'}"
            toast_until = time.perf_counter() + 1.5
        elif key in (ord("p"), ord("P")):
            idx = _MODE_CYCLE.index(mode) if mode in _MODE_CYCLE else 0
            mode = _MODE_CYCLE[(idx + 1) % len(_MODE_CYCLE)]
            old_wh = (config.FRAME_WIDTH, config.FRAME_HEIGHT)
            config.apply_performance_preset(mode)
            from cloak import refresh_hsv_bounds
            refresh_hsv_bounds()
            effects.sync_from_config()
            blend_fn = (
                apply_invisibility if config.SOFT_INVISIBILITY_BLEND else apply_invisibility_fast
            )
            if (config.FRAME_WIDTH, config.FRAME_HEIGHT) != old_wh:
                cap.release()
                cap = open_camera()
                toast = f"{mode.upper()} — press SPACE to recapture BG"
            else:
                toast = f"Mode: {mode.upper()} (detection priority)" if mode == "powerful" else f"Mode: {mode}"
            toast_until = time.perf_counter() + 2.5
            print(f"Switched to mode: {mode}")
        elif key in (ord("s"), ord("S")):
            path = save_screenshot(display)
            toast = f"Saved {path.name}"
            toast_until = time.perf_counter() + 2.0
        elif key in (ord("v"), ord("V")):
            msg = recorder.toggle(display, fps_counter.fps or config.RECORD_FPS)
            toast, toast_until = msg, time.perf_counter() + 2.5

    if recorder.active:
        recorder.stop()
    wand.close()
    cap.release()
    cv2.destroyAllWindows()
    print("Camera closed. Goodbye.")


if __name__ == "__main__":
    run()

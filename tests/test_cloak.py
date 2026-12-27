"""Uses drawn pictures, so no camera or window is needed."""
import cv2
import numpy as np
import pytest

import cloak
import config
from effects import MagicEffects
from utils import SpellOverlay, VideoRecorder, draw_cinematic_ui, save_screenshot

SHAPE = np.array([[500, 250], [800, 250], [900, 700], [420, 700]])


@pytest.fixture(autouse=True)
def fresh():
    config.CLOAK_COLOR_MODE = "red"
    config.apply_performance_preset("powerful")
    cloak.refresh_hsv_bounds()


def room():
    """A grey wall with a gradient, a dark cupboard and a blue door."""
    wall = np.tile(np.linspace(120, 200, 1280, dtype="uint8")[None, :, None], (720, 1, 3))
    wall[200:, 50:250] = 30
    wall[150:, 1000:1200] = (160, 90, 40)
    return wall


def with_cloak(color):
    picture, mask = room(), np.zeros((720, 1280), "uint8")
    cv2.fillPoly(picture, [SHAPE], color)
    cv2.fillPoly(mask, [SHAPE], 255)
    return picture, mask > 0


def test_nothing_is_erased_without_a_cloak():
    result = cloak.create_cloak_mask(room())
    assert not result.detected and not result.final.any()


@pytest.mark.parametrize("preset", ["powerful", "quality", "balanced", "fast"])
@pytest.mark.parametrize("color", [(30, 25, 200), (20, 20, 110)])
def test_red_cloak_is_found(preset, color):
    config.apply_performance_preset(preset)
    cloak.refresh_hsv_bounds()
    if preset == "fast" and color[2] < 150:
        color = (30, 25, 200)  # the fast preset only looks for bright red
    picture, truth = with_cloak(color)
    found = cloak.create_cloak_mask(picture).final > 0
    assert (found & truth).sum() / (found | truth).sum() > 0.85


@pytest.mark.parametrize("blend", [cloak.apply_invisibility, cloak.apply_invisibility_fast])
def test_cloak_is_replaced_by_the_background(blend):
    picture, truth = with_cloak((30, 25, 200))
    result = blend(picture, room(), cloak.create_cloak_mask(picture).final)
    before = np.abs(picture.astype(int) - room())[truth].mean()
    after = np.abs(result.astype(int) - room())[truth].mean()
    assert after < before * 0.05


def test_effects_and_interface_draw():
    picture, _ = with_cloak((30, 25, 200))
    masks = cloak.create_cloak_mask(picture)
    effects = MagicEffects()
    effects.glow_enabled = effects.ripple_enabled = True
    for _ in range(6):
        out = effects.apply(picture.copy(), picture, masks.final, True)
    assert out.shape == picture.shape
    draw_cinematic_ui(out, fps=30, camera_ok=True, cloak_detected=True, magic_on=True, ripple_on=True,
                      show_mask=False, recording=True, spell_alpha=SpellOverlay().update(True))


def test_recording_keeps_frames_of_another_size(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RECORDING_DIR", tmp_path)
    monkeypatch.setattr(config, "SCREENSHOT_DIR", tmp_path)
    recorder = VideoRecorder()
    recorder.toggle(room(), fps=20)
    recorder.write(room())
    recorder.write(room()[:, :1278])  # the debug view is 2 pixels narrower
    recorder.stop()
    video = cv2.VideoCapture(str(recorder.path))
    assert video.get(cv2.CAP_PROP_FRAME_COUNT) == 2 and video.get(cv2.CAP_PROP_FPS) == 20
    assert save_screenshot(room()).exists()

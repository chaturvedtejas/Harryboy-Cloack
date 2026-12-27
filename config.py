"""
Central configuration for Harry Potter Invisibility Cloak AI.
"""

from pathlib import Path

# --- Paths ---
ROOT_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = ROOT_DIR / "screenshots"
RECORDING_DIR = ROOT_DIR / "recordings"
ASSETS_DIR = ROOT_DIR / "assets"

# --- Performance preset ---
# "fast"      → max FPS, weaker detection
# "balanced"  → middle ground
# "quality"   → FX + decent detection
# "powerful"  → BEST cloak detection (FPS may drop)  ← default
PERFORMANCE_MODE = "powerful"

# --- Camera ---
CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FLIP_HORIZONTAL = True
CAMERA_FOURCC = "MJPG"

# --- Window ---
WINDOW_NAME = "Harry Potter Invisibility Cloak AI"
APP_TITLE = "Harry Potter Invisibility Cloak AI"

# --- Colors (BGR) ---
COLOR_WHITE = (255, 255, 255)
COLOR_GOLD = (0, 215, 255)
COLOR_CYAN = (255, 255, 0)
COLOR_PURPLE = (255, 0, 180)
COLOR_GREEN = (80, 220, 100)
COLOR_RED = (60, 60, 255)
COLOR_GLASS = (18, 14, 28)

# --- UI ---
OVERLAY_ALPHA = 0.45
TOP_BAR_HEIGHT = 52
SIDE_PANEL_WIDTH = 260
BOTTOM_BAR_HEIGHT = 64
LIGHT_UI = True

# --- Background capture ---
COUNTDOWN_SECONDS = 5
BACKGROUND_SAMPLE_COUNT = 30
BACKGROUND_SUCCESS_MS = 1200

# --- Cloak colors ---
# red | black | both. Black also removes other dark things, such as hair and dark clothes.
CLOAK_COLOR_MODE = "red"

# --- Red HSV (overridden by presets; powerful = wider) ---
RED_LOWER_1 = (0, 80, 50)
RED_UPPER_1 = (12, 255, 255)
RED_LOWER_2 = (168, 80, 50)
RED_UPPER_2 = (179, 255, 255)
# Extra soft red pass (darker / less saturated cloth)
RED_SOFT_LOWER_1 = (0, 55, 35)
RED_SOFT_UPPER_1 = (14, 255, 255)
RED_SOFT_LOWER_2 = (165, 55, 35)
RED_SOFT_UPPER_2 = (179, 255, 255)
USE_SOFT_RED_PASS = True

# --- Black HSV + Lab ---
BLACK_LOWER = (0, 0, 0)
BLACK_UPPER = (179, 255, 90)   # higher V catches charcoal cloth under lights
USE_LAB_BLACK = True           # also use Lab L channel for black
LAB_L_MAX = 70                 # L below this counts as dark cloth

# --- Skin exclusion ---
SKIN_LOWER_1 = (0, 25, 45)
SKIN_UPPER_1 = (22, 170, 255)
SKIN_LOWER_2 = (165, 25, 45)
SKIN_UPPER_2 = (179, 150, 255)
SKIN_DILATE_ITERATIONS = 2
HEAD_GUARD_KERNEL = (15, 31)
HEAD_GUARD_DILATE_ITERS = 2

MASK_BLUR_KERNEL = (7, 7)
MORPH_KERNEL_SIZE = 7
MORPH_ITERATIONS = 2
MIN_CLOAK_AREA = 2200

SOFT_INVISIBILITY_BLEND = True

# --- Mask pipeline ---
MASK_PROCESS_SCALE = 1.0       # 1.0 = full resolution (best detection)
USE_CLAHE = True               # normalize lighting before HSV
CLAHE_CLIP = 2.5
TEMPORAL_SMOOTH = True         # stabilize mask across frames
TEMPORAL_HISTORY = 3
SHOW_DEBUG_MASKS = False
POWERFUL_DETECT = True

# --- Magical effects ---
MAGIC_GLOW_ENABLED = False
RIPPLE_ENABLED = False
PARTICLE_COUNT = 16
DUST_COUNT = 10
BLOOM_STRENGTH = 0.25
GLOW_THICKNESS = 2
FADE_SPEED = 0.12
FX_EVERY_N_FRAMES = 2

# --- Spell / wand / record ---
SPELL_TEXT = "Invisibilis"
SPELL_DURATION_SEC = 1.6
ENABLE_WAND_CURSOR = False
WAND_EVERY_N_FRAMES = 3
WAND_MAX_HANDS = 1
RECORD_FPS = 30.0
RECORD_FOURCC = "mp4v"


def apply_performance_preset(mode: str | None = None) -> str:
    """
    Apply speed/detection tradeoffs.
    'powerful' prioritizes cloak detection even if FPS drops.
    """
    global PERFORMANCE_MODE
    global FRAME_WIDTH, FRAME_HEIGHT
    global SOFT_INVISIBILITY_BLEND, MASK_PROCESS_SCALE
    global MAGIC_GLOW_ENABLED, RIPPLE_ENABLED, PARTICLE_COUNT, DUST_COUNT
    global ENABLE_WAND_CURSOR, FX_EVERY_N_FRAMES, LIGHT_UI, BLOOM_STRENGTH
    global RED_LOWER_1, RED_UPPER_1, RED_LOWER_2, RED_UPPER_2
    global RED_SOFT_LOWER_1, RED_SOFT_UPPER_1, RED_SOFT_LOWER_2, RED_SOFT_UPPER_2
    global USE_SOFT_RED_PASS, BLACK_LOWER, BLACK_UPPER, USE_LAB_BLACK, LAB_L_MAX
    global MASK_BLUR_KERNEL, MORPH_KERNEL_SIZE, MORPH_ITERATIONS, MIN_CLOAK_AREA
    global USE_CLAHE, TEMPORAL_SMOOTH, TEMPORAL_HISTORY, POWERFUL_DETECT
    global HEAD_GUARD_DILATE_ITERS, SKIN_DILATE_ITERATIONS

    mode = (mode or PERFORMANCE_MODE or "powerful").lower().strip()
    PERFORMANCE_MODE = mode

    if mode == "powerful":
        # Best detection — expect ~15–35 FPS depending on CPU
        FRAME_WIDTH, FRAME_HEIGHT = 1280, 720
        SOFT_INVISIBILITY_BLEND = True
        MASK_PROCESS_SCALE = 1.0
        USE_CLAHE = True
        TEMPORAL_SMOOTH = True
        TEMPORAL_HISTORY = 4
        POWERFUL_DETECT = True
        USE_SOFT_RED_PASS = True
        USE_LAB_BLACK = True
        LAB_L_MAX = 75
        RED_LOWER_1, RED_UPPER_1 = (0, 70, 40), (14, 255, 255)
        RED_LOWER_2, RED_UPPER_2 = (165, 70, 40), (179, 255, 255)
        RED_SOFT_LOWER_1, RED_SOFT_UPPER_1 = (0, 45, 25), (16, 255, 255)
        RED_SOFT_LOWER_2, RED_SOFT_UPPER_2 = (162, 45, 25), (179, 255, 255)
        BLACK_LOWER, BLACK_UPPER = (0, 0, 0), (179, 255, 100)
        MASK_BLUR_KERNEL = (9, 9)
        MORPH_KERNEL_SIZE = 9
        MORPH_ITERATIONS = 3
        MIN_CLOAK_AREA = 1800
        HEAD_GUARD_DILATE_ITERS = 2
        SKIN_DILATE_ITERATIONS = 2
        MAGIC_GLOW_ENABLED = False
        RIPPLE_ENABLED = False
        PARTICLE_COUNT = 12
        DUST_COUNT = 8
        FX_EVERY_N_FRAMES = 3
        LIGHT_UI = True
        ENABLE_WAND_CURSOR = False

    elif mode == "quality":
        FRAME_WIDTH, FRAME_HEIGHT = 1280, 720
        SOFT_INVISIBILITY_BLEND = True
        MASK_PROCESS_SCALE = 0.75
        USE_CLAHE = True
        TEMPORAL_SMOOTH = True
        TEMPORAL_HISTORY = 3
        POWERFUL_DETECT = True
        USE_SOFT_RED_PASS = True
        USE_LAB_BLACK = True
        LAB_L_MAX = 70
        RED_LOWER_1, RED_UPPER_1 = (0, 90, 50), (12, 255, 255)
        RED_LOWER_2, RED_UPPER_2 = (168, 90, 50), (179, 255, 255)
        BLACK_LOWER, BLACK_UPPER = (0, 0, 0), (179, 255, 85)
        MASK_BLUR_KERNEL = (7, 7)
        MORPH_KERNEL_SIZE = 7
        MORPH_ITERATIONS = 2
        MIN_CLOAK_AREA = 2200
        MAGIC_GLOW_ENABLED = True
        RIPPLE_ENABLED = False
        PARTICLE_COUNT = 28
        DUST_COUNT = 16
        FX_EVERY_N_FRAMES = 2
        LIGHT_UI = False
        ENABLE_WAND_CURSOR = False

    elif mode == "balanced":
        FRAME_WIDTH, FRAME_HEIGHT = 960, 540
        SOFT_INVISIBILITY_BLEND = False
        MASK_PROCESS_SCALE = 0.6
        USE_CLAHE = True
        TEMPORAL_SMOOTH = True
        TEMPORAL_HISTORY = 2
        POWERFUL_DETECT = False
        USE_SOFT_RED_PASS = True
        USE_LAB_BLACK = True
        LAB_L_MAX = 65
        RED_LOWER_1, RED_UPPER_1 = (0, 100, 55), (10, 255, 255)
        RED_LOWER_2, RED_UPPER_2 = (170, 100, 55), (179, 255, 255)
        BLACK_LOWER, BLACK_UPPER = (0, 0, 0), (179, 255, 70)
        MASK_BLUR_KERNEL = (5, 5)
        MORPH_KERNEL_SIZE = 5
        MORPH_ITERATIONS = 2
        MIN_CLOAK_AREA = 2500
        MAGIC_GLOW_ENABLED = True
        RIPPLE_ENABLED = False
        PARTICLE_COUNT = 20
        DUST_COUNT = 12
        FX_EVERY_N_FRAMES = 2
        LIGHT_UI = True
        ENABLE_WAND_CURSOR = False

    else:  # fast
        mode = "fast"
        PERFORMANCE_MODE = "fast"
        FRAME_WIDTH, FRAME_HEIGHT = 960, 540
        SOFT_INVISIBILITY_BLEND = False
        MASK_PROCESS_SCALE = 0.4
        USE_CLAHE = False
        TEMPORAL_SMOOTH = False
        TEMPORAL_HISTORY = 1
        POWERFUL_DETECT = False
        USE_SOFT_RED_PASS = False
        USE_LAB_BLACK = False
        RED_LOWER_1, RED_UPPER_1 = (0, 120, 70), (10, 255, 255)
        RED_LOWER_2, RED_UPPER_2 = (170, 120, 70), (179, 255, 255)
        BLACK_LOWER, BLACK_UPPER = (0, 0, 0), (179, 255, 55)
        MASK_BLUR_KERNEL = (5, 5)
        MORPH_KERNEL_SIZE = 5
        MORPH_ITERATIONS = 1
        MIN_CLOAK_AREA = 3000
        MAGIC_GLOW_ENABLED = False
        RIPPLE_ENABLED = False
        PARTICLE_COUNT = 10
        DUST_COUNT = 6
        FX_EVERY_N_FRAMES = 3
        LIGHT_UI = True
        ENABLE_WAND_CURSOR = False

    return PERFORMANCE_MODE


# Default = powerful detection
apply_performance_preset()

# Harry Potter Invisibility Cloak AI

Real-time **Harry Potter–style invisibility cloak** using your laptop webcam.  
Runs **fully offline** with OpenCV + NumPy — no API keys, no cloud services.

![Red cloth, the mask, and the result](docs/how-it-works.png)

*A drawn test scene: the red cloth, the area the app finds, and the result.*

---

## Project overview

1. Capture a clean background while you leave the frame.  
2. Detect a bright **red** cloak with HSV color segmentation.  
3. Replace cloak pixels with the stored background so that area looks invisible.  
4. Layer magical glow, sparkles, bloom, ripple, and dust for a cinematic feel.  
5. Control everything with simple keyboard shortcuts.

---

## Features

- Webcam at **1280×720**, mirrored view, live **FPS**
- **5→1 countdown** background capture (averaged frames)
- Dual-range **HSV red** cloak mask + morphology cleanup
- Soft-edge **invisibility blend**
- Magical FX: purple glow edges, cyan sparkles, bloom, ripple, floating dust, fade-in
- **Glassmorphism** UI (title bar, status panel, shortcut bar)
- Spell overlay: **Invisibilis**
- Optional **magic wand cursor** (MediaPipe Hands — index fingertip)
- Sparkling cloak **activation burst**
- **Screenshot** (`S`) → `screenshots/`
- **MP4 recording** (`V`) → `recordings/`
- Performance: downscaled mask detection, reusable kernels, low-latency camera buffer

---

## Requirements

- Python **3.10+**
- Webcam
- Windows / macOS / Linux

---

## Installation

```powershell
git clone https://github.com/chaturvedtejas/Harryboy-Cloack.git
cd Harryboy-Cloack
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
git clone https://github.com/chaturvedtejas/Harryboy-Cloack.git
cd Harryboy-Cloack
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Then start it:

```bash
python main.py
```

---

## How it works

### HSV (simple explanation)

| Channel | Meaning |
|---------|---------|
| **H** Hue | Which color (red, green, blue…) |
| **S** Saturation | How vivid the color is |
| **V** Value | How bright it is |

Red sits at **both ends** of OpenCV’s hue wheel (0–179), so the app uses **two** red ranges and combines them.

### Pipeline

```
Webcam → Flip → HSV red mask → Blur + Open/Close → Soft blend with background
      → Magic FX → Cinematic UI → Display
```

1. **Background** — leave the scene; many frames are averaged into one clean plate.  
2. **Mask** — bright red pixels become the “cloak” region.  
3. **Invisible** — cloak pixels are replaced by the stored background.  
4. **Magic** — glow, particles, bloom, ripple, and dust decorate the result.

---

## Keyboard shortcuts

| Key | Action |
|-----|--------|
| `SPACE` | Re-capture background |
| `B` | Cloak color: red → black → both |
| `P` | Mode: powerful → quality → balanced → fast |
| `M` | Toggle magic glow / sparkles / bloom |
| `C` | Toggle Original \| Mask \| Invisible debug view |
| `R` | Toggle ripple effect |
| `S` | Save screenshot to `screenshots/` |
| `V` | Start / stop MP4 recording to `recordings/` |
| `Q` | Exit |

---

## Project structure

```
Harryboy-Cloack/
├── main.py            # Entry point: loop, hotkeys, composition
├── cloak.py           # Background capture, mask, invisibility blend
├── effects.py         # Glow, particles, bloom, ripple, dust, fade
├── utils.py           # FPS, UI, spell, wand, screenshot, recorder
├── config.py          # Resolution, HSV ranges, toggles, paths
├── requirements.txt
├── README.md
├── assets/
│   ├── sounds/
│   └── icons/
├── screenshots/       # Saved with S
└── recordings/        # Saved with V (created on first record)
```

| File | Role |
|------|------|
| `main.py` | Opens camera, runs the live loop, handles keys |
| `cloak.py` | Captures background, builds red mask, blends invisibility |
| `effects.py` | Real-time magical visual effects |
| `utils.py` | Shared helpers + cinematic UI + extras |
| `config.py` | All settings in one place |

---

## Tips for a strong effect

- Keep the color on **red**, the default. Black mode also removes other dark things, such as hair and dark clothes.
- Use a **bright, solid red** cloth (avoid pink/orange under weird lights).  
- Capture background with **nobody** in frame and similar lighting.  
- Stand where you stood during capture; don’t move the camera.  
- If red isn’t detected well, tweak `RED_LOWER_*` / `RED_UPPER_*` in `config.py`.  
- For more FPS: set `SOFT_INVISIBILITY_BLEND = False` or lower `PARTICLE_COUNT`.  
- The wand cursor is off. To use it, `pip install "mediapipe<0.10.30"` and set `ENABLE_WAND_CURSOR = True`.

---

## Performance techniques used

- Every mode except `powerful` finds the cloak on a smaller picture, then enlarges the mask  
- Camera `BUFFERSIZE = 1` + MJPG fourcc for smoother USB streaming  
- Uses OpenCV / NumPy operations — no per-pixel Python loops

---

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests use drawn pictures, so they need no camera. They check that a red cloak is found in every mode, that nothing is erased when there is no cloak, and that recordings keep every frame. The live webcam window was not tested.

---

## Technologies used

- Python  
- OpenCV (`opencv-python`)  
- NumPy  
- MediaPipe Hands *(optional — wand cursor)*

---

## License

Educational / personal use. Harry Potter is a trademark of its respective owners; this is an unofficial fan project.

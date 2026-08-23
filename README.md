# Harry Potter Invisibility Cloak AI

Real-time **Harry Potter–style invisibility cloak** using your laptop webcam.  
Runs **fully offline** with OpenCV + NumPy — no API keys, no cloud services.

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

- Python **3.12+**
- Webcam
- Windows / macOS / Linux

---

## Installation

```powershell
cd HarryPotterCloak
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
cd HarryPotterCloak
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### VS Code

1. Open the `HarryPotterCloak` folder.  
2. `Ctrl+Shift+P` → **Python: Select Interpreter** → `.venv`.  
3. Run `main.py` with **F5** or:

```powershell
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
| `M` | Toggle magic glow / sparkles / bloom |
| `C` | Toggle Original \| Mask \| Invisible debug view |
| `R` | Toggle ripple effect |
| `S` | Save screenshot to `screenshots/` |
| `V` | Start / stop MP4 recording to `recordings/` |
| `Q` | Exit |

---

## Project structure

```
HarryPotterCloak/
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

- Use a **bright, solid red** cloth (avoid pink/orange under weird lights).  
- Capture background with **nobody** in frame and similar lighting.  
- Stand where you stood during capture; don’t move the camera.  
- If red isn’t detected well, tweak `RED_LOWER_*` / `RED_UPPER_*` in `config.py`.  
- For more FPS: set `SOFT_INVISIBILITY_BLEND = False` or lower `PARTICLE_COUNT`.  
- For less CPU: set `ENABLE_WAND_CURSOR = False` or uninstall MediaPipe.

---

## Performance techniques used

- Detect cloak on a **half-resolution** frame, then upscale the mask  
- Reuse morphology kernels and pre-cast HSV arrays  
- Run connected-component cleanup every **N** frames  
- Camera `BUFFERSIZE = 1` + MJPG fourcc for smoother USB streaming  
- Ripple displacement maps computed at 1/4 scale  
- Prefer OpenCV / NumPy vector ops — no per-pixel Python loops

---

## Screenshots

Press **S** while running — images land in `screenshots/`.  
You can also drop demo images into that folder for the repo.

---

## Technologies used

- Python 3.12+  
- OpenCV (`opencv-python`)  
- NumPy  
- MediaPipe Hands *(optional — wand cursor)*

---

## License

Educational / personal use. Harry Potter is a trademark of its respective owners; this is an unofficial fan project.

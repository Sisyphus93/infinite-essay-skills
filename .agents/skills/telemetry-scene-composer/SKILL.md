---
name: telemetry-scene-composer
description: Builds a deterministic Python or WebGL procedural graphics renderer with a live 4-corner Telemetry-Noir HUD, real mathematical simulations, manifold camera transforms, and per-frame telemetry logging. Use when turning a script into computed frames and simulation telemetry.
---

# Telemetry Scene Composer

Implement a pure, deterministic renderer (`render_frames.py`, using Python + `numpy` + `cairo`/`pillow`/`moderngl`, or headless Chromium + WebGL2) where every pixel and HUD number at frame `i` is a deterministic function of `t = i / fps` driven by `03_timeline.json`.

## Step 1: Build Initial `03_timeline.json`

Convert `02_script.json` into exact frame spans. Compute initial VO estimates (`est_vo_sec = max(1.2, word_count / 2.2)` when `vo_text` is non-empty, else `0.0`). Downstream `code-film-assembler` will overwrite `vo_end_frame`, `end_frame`, and shift subsequent frames once real TTS audio durations are measured.

```json
{
  "fps": 60,
  "width": 1920,
  "height": 1080,
  "total_frames": 18000,
  "acts": [
    {
      "act_id": "act_0",
      "hud_chapter_label": "00 : THE POINT",
      "chord_root": "D2",
      "start_frame": 0,
      "end_frame": 720
    }
  ],
  "beats": [
    {
      "beat_id": "act_0_beat_01",
      "act_id": "act_0",
      "simulation_model": "origin_point",
      "start_frame": 0,
      "end_frame": 300,
      "vo_start_frame": 108,
      "vo_end_frame": 204,
      "vo_active": true,
      "footnote": "",
      "epistemic_tag": "verified",
      "transition_in": "fade_from_black"
    }
  ]
}
```

## Step 2: Visual Design Token System

```json
{
  "palette": {
    "bg_void": "#07080B",
    "focal_core": "#FFF4DC",
    "focal_amber": "#D49B54",
    "ink_primary": "#E8EAEE",
    "ink_muted": "#72798A",
    "hud_rule": [232, 234, 238, 42],
    "accent_cyan": "#6CE5E8",
    "accent_violet": "#B689FF",
    "accent_rose": "#FF7AA8"
  },
  "typography": {
    "hud_mono": ["JetBrains Mono", "IBM Plex Mono", "DejaVu Sans Mono", "monospace"],
    "display_sans": ["Space Grotesk", "Inter", "DejaVu Sans", "sans-serif"],
    "poetic_serif": ["Cormorant Garamond Italic", "Georgia", "DejaVu Serif", "serif"]
  }
}
```

Always implement automatic font fallback discovery across the lists above so missing fonts never throw exceptions.

## Step 3: 4-Corner Telemetry HUD & Citation Rail Specification

Reserve `48px` outer safe margins (at 1080p, scaled proportionally for 720p/4K). Keep HUD opacity crisp (`~0.75` primary, `~0.45` muted) so central simulations dominate:
1. **Top-Left:** Line 1: `<ESSAY TITLE>` (`11px` mono, uppercase). Line 2: `<hud_chapter_label>` (`11px` mono muted).
2. **Top-Right:** Tiny SVG/vector loop ring filled proportionally to `frame / total_frames`, next to `FRAME {frame:06d} / {total_frames:06d}` and `TC {hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}`.
3. **Bottom-Left (Live Telemetry):** `2–4` live variables read straight from the active simulation state (e.g., `SIDES = 786,432`, `ERROR = 2.5e-11`, `MAGNIFICATION = 1.24e+07x`, `PARTICLES = 65,536`).
4. **Bottom-Right (Scale Anchor):** Active coordinate frame label (e.g., `r = 300.000 px`, `4D ROT xw = 41.8°`, `x -> THIS POINT`).
5. **Bottom-Center (Citation Rail):** Centered `11px` muted text showing `beat.footnote` (faded in over `0.4s` and faded out over `0.4s`), constrained within `60%` viewport width.

## Step 4: Simulation, Glow & Transition Architecture

1. **Genuine Numerical Solvers:** Code actual solvers in NumPy/GLSL per `simulation_model` (limit bounds, DFT epicycles, coupled oscillators, Collatz/ODE trajectories, escape-time fractals with smooth log coloring, stereographic sphere wrapping, 4D Hopf rotation matrices, particle advection).
2. **HDR Bloom Compositor:** Render crisp `1px` geometry into a float32 buffer, extract bright strokes/cores, apply dual-radius Gaussian bloom (`sigma = 5, 18`), and composite additively over `bg_void`.
3. **Signature Manifold Transitions:**
   - `ortho_tilt`: Interpolate 3D camera pitch smoothly from `90°` to `0°`.
   - `inset_magnifier`: Render simultaneous circular zoom lens with hairline connector.
   - `stereographic_lift`: Interpolate plane `(x, y)` onto unit sphere via `P(x, y) = (2x, 2y, x^2 + y^2 - 1) / (x^2 + y^2 + 1)`.
   - `four_d_rotate`: Apply `4x4` rotation in `(x, w)` before stereographic projection to 3D.
   - `mosaic_dissolve`: Brief `0.4–0.8s` quantized spatial block displacement bridging scale jumps.

## Step 5: Emit Per-Frame Telemetry (`04_telemetry.jsonl`)

Emit one JSON object per frame using this exact schema (consumed by `procedural-sonifier`):

```json
{"frame": 1420, "t": 23.6667, "act_id": "act_1", "beat_id": "act_1_beat_02", "energy": 0.64, "density": 0.42, "pitch_hint": 0.78, "centroid_x": 0.12, "events": ["iteration_tick"]}
```

- `energy`, `density`, `pitch_hint`: normalized floats in `[0.0, 1.0]`.
- `centroid_x`: normalized horizontal focal center in `[-1.0, 1.0]` for stereo panning.
- `events`: zero or more canonical event strings from:
  `loop_close`, `iteration_tick`, `limit_converge`, `zoom_descent`, `manifold_flip`, `mosaic_dissolve`, `bang_expansion`, `whiteout_peak`.

## Required CLI Interface for `render_frames.py`

`render_frames.py` MUST support these flags so Skills 1 and 5 can automate it:
- `--timeline <path>` (default `03_timeline.json`)
- `--out-dir <path>` (default `frames`)
- `--telemetry-out <path>` (default `04_telemetry.jsonl`)
- `--telemetry-only` (computes all simulation states and writes `04_telemetry.jsonl` without rendering PNGs—must run fast!)
- `--preview-keyframes <dir>` (renders 1 PNG per beat midpoint + transition frames into `preview/`)
- `--workers <int>` (parallel frame rendering across CPU cores)
- `--draft` (overrides output to `1280x720` at `30 fps`)
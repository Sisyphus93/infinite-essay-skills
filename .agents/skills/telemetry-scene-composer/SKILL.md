---
name: telemetry-scene-composer
description: Builds a deterministic Python procedural graphics renderer with a 4-corner Telemetry-Noir HUD, simulations that run each blueprint mechanism's real model or data, normalized beat timing, fidelity badges, and per-frame telemetry logging. Use when turning a blueprint and script into computed frames and telemetry.
---

# Telemetry Scene Composer

Implement a pure, deterministic CPU renderer (`render_frames.py`, using Python + `numpy` + `scipy.ndimage` with either `pycairo` or `Pillow` `2×` supersampling/`aggdraw`) where every pixel and HUD number at frame `i` is a deterministic function of `03_timeline.json`, the blueprint's mechanisms, and normalized beat progress.

> **Multiprocessing Guarantee:** Use CPU 2D vector rendering (`pycairo` if available, or `Pillow` + `aggdraw`/2× supersampling if Cairo is absent—never stall trying to compile Cairo) + `numpy` so `--workers <N>` (`ProcessPoolExecutor`) runs reliably across CPU cores without OpenGL or browser context collisions. (Use `moderngl` only if explicitly requested for single-worker GPU rendering.)

**Locked vs. yours.** The look (palette neutrals, HUD, type, bloom, citation rail, scaling) is locked below and identical in every essay. The content (what is simulated, how it is drawn, which metrics are shown) comes from the blueprint's `domain_mechanisms`. Never bring in a solver, visual, or event name from memory of another film; implement what the blueprint says.

## Step 1: Build Initial `03_timeline.json`

Convert `01_blueprint.json` + `02_script.json` into exact frame spans **while preserving all downstream metadata** so `procedural-sonifier` and `code-film-assembler` share one complete contract. `validate_workspace.py --stage timeline` checks that nothing is dropped.

Compute initial VO duration per beat:
- If `vo_text.strip()` is non-empty: `est_vo_sec = max(1.5, len(vo_text.split()) / 2.3)`
- Else: `est_vo_sec = 0.0`

Compute frame bounds sequentially (`fps = 60` final, or `30` in `--draft`):
- `lead_in_frames = round(beat.lead_in_sec * fps)`
- `vo_frames = round(est_vo_sec * fps)`
- `hold_frames = round(beat.hold_after_sec * fps)`
- `vo_start_frame = start_frame + lead_in_frames`
- `vo_end_frame = vo_start_frame + vo_frames`
- `end_frame = vo_end_frame + hold_frames`
- Each beat's `start_frame` equals the previous beat's `end_frame`; each act spans its first beat's start to its last beat's end; `total_frames` equals the last `end_frame`.

`seed` is the first 8 hex digits of the SHA-256 of the slug, as an integer, so different topics never share noise textures. `fidelity_badge` is `""` for `real_model`/`real_data` mechanisms, `"SCHEMATIC"` for `schematic`, `"ILLUSTRATIVE"` for `illustrative`.

```json
{
  "title": "<ESSAY TITLE>",
  "subtitle": "<topic subtitle>",
  "slug": "<slug>",
  "mode": "<narrated | silent_visual>",
  "seed": "<integer>",
  "research_mode": "<retrieved | from_memory>",
  "closing_type": "<from blueprint>",
  "fps": 60,
  "width": 1920,
  "height": 1080,
  "total_frames": "<integer>",
  "visual_language": "<copied from blueprint>",
  "sonic_palette": "<copied from blueprint>",
  "acts": [{
    "act_id": "act_0", "hud_chapter_label": "01 : <TOPIC-NATIVE CHAPTER>", "mood": "<>",
    "chord_root": "<note>", "start_frame": 0, "end_frame": "<integer>"
  }],
  "beats": [{
    "beat_id": "act_0_beat_01", "act_id": "act_0",
    "mechanism_id": "<id>", "fidelity_badge": "<'' | SCHEMATIC | ILLUSTRATIVE>",
    "visual_model": "<family>", "headline": "<>", "subheadline": "<>",
    "visual_directive": "<exact spatial directive from script>",
    "telemetry_metrics": ["<LABEL>"], "vo_text": "<narration or empty>",
    "lead_in_sec": "<number>", "hold_after_sec": "<number>",
    "start_frame": 0, "end_frame": "<integer>", "vo_start_frame": "<integer>", "vo_end_frame": "<integer>",
    "vo_active": true, "footnote": "", "epistemic_tag": "", "source_ids": [],
    "transition_in": "<name>", "audio_cue": "<cue>"
  }]
}
```

## Step 2: Telemetry-Noir Visual Design Tokens

Use the signature Telemetry-Noir palette while pulling `primary_accent` and `secondary_accent` from `03_timeline.json.visual_language` (they differ per essay; the neutrals below do not):

```json
{
  "palette": {
    "bg_void": "#07080B",
    "bg_grid": [232, 234, 238, 14],
    "focal_core": "#FFF4DC",
    "ink_primary": "#E8EAEE",
    "ink_muted": "#72798A",
    "hud_rule": [232, 234, 238, 42]
  },
  "typography": {
    "hud_mono": ["JetBrains Mono", "IBM Plex Mono", "DejaVu Sans Mono", "monospace"],
    "display_sans": ["Space Grotesk", "Inter", "DejaVu Sans", "sans-serif"],
    "poetic_serif": ["Cormorant Garamond Italic", "Georgia", "DejaVu Serif", "serif"]
  }
}
```

Implement automatic font fallback discovery across the lists above so missing fonts never raise exceptions.

## Step 3: Resolution-Independent 4-Corner HUD, Headlines & Citation Rail

**Resolution-Independent Scaling & Readability Rule (Critical):**
Compute `scale = height / 1080.0` and define every margin, font size, stroke width, and diagram coordinate proportionally (or in normalized `[0.0, 1.0]` canvas coordinates). Never hardcode `720p` or `1080p` pixel constants—`render_frames.py` must scale identically across `720p` (`--draft`), `1080p`, `1440p`, and `4K`. Keep corner HUD, axis labels, and citations at `>= 14 * scale` px (`14px` at `1080p`, `~10px` at `720p`) so labels stay legible on mobile screens.

**No Internal Schema Leaks:**
Never display internal pipeline keys (`visual_model`, `epistemic_tag`, `mechanism_id`, `act_0`, raw `t_sim=...` debug dumps) inside the HUD. Measure text widths via Cairo `text_extents` or Pillow `textbbox` before drawing so adjacent HUD strings never overlap.

Reserve `48 * scale` outer safe margins (`48px` at `1080p`). Keep HUD opacity restrained (`~0.78` primary, `~0.48` muted) so central graphics dominate:
1. **Top-Left:** Line 1: `<ESSAY TITLE>` (`15 * scale` px mono uppercase). Line 2: `<hud_chapter_label>` (`14 * scale` px mono muted).
2. **Top-Right:** Minimal circular progress indicator filled proportionally to `frame / total_frames`, next to `FRAME {frame:06d} / {total_frames:06d}` and `TC {hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}` (`>= 14 * scale` px mono).
3. **Upper Safe Band (Viewer-Facing Headline):** Whenever `beat.headline` is present (and **always** in `silent_visual` mode), render `beat.headline` (`38–46 * scale` px `display_sans` bold) and optional `beat.subheadline` (`18–22 * scale` px `ink_muted`) cleanly above the main visualization (`y ≈ 11%–18%` of viewport height, clear of top HUD margins).
4. **Bottom-Left (Live Domain Telemetry):** `2–4` clean `LABEL = VALUE UNIT` rows (`14–16 * scale` px mono) for the labels in `beat.telemetry_metrics`. **Each value must be read from the active mechanism's simulation state or dataset**, scaled to the unit and range its blueprint entry declares. Never drive a displayed number from a decorative sine wave or the frame counter.
5. **Bottom-Right (Scale / Coordinate Anchor):** Active domain scale or frame reference (`>= 14 * scale` px mono, e.g., `WINDOW = 1950–2025`, `N = 1,024 AGENTS`). When `fidelity_badge` is non-empty, add a second line with the badge text in `secondary_accent` so schematic or illustrative visuals are never mistaken for measurement.
6. **Bottom-Center (Citation Rail):** Centered `14 * scale` px muted text displaying `beat.footnote` (faded smoothly over `0.4s` in/out), constrained within `56%` viewport width so it never collides with bottom-left or bottom-right telemetry.

## Step 4: Mechanism-Driven Visual Families & Time-Invariant Choreography

**Time-Invariant Animation Rule (Critical):**
Downstream `code-film-assembler` will adjust beat frame lengths after measuring real TTS audio. Every beat renderer MUST drive its choreography from normalized beat parameters rather than hardcoded timestamps:
- `beat_progress = (frame - beat.start_frame) / max(1, beat.end_frame - beat.start_frame)` in `[0.0, 1.0]`
- `lead_in_progress = clamp((frame - beat.start_frame) / max(1, beat.vo_start_frame - beat.start_frame), 0.0, 1.0)`
- `vo_progress = clamp((frame - beat.vo_start_frame) / max(1, beat.vo_end_frame - beat.vo_start_frame), 0.0, 1.0)`

**Implement each mechanism as written.** For every entry in `domain_mechanisms`, write a small class with a pure `state_at(beat_progress)` (computation) separate from `draw(state)` (rasterization); that split keeps `--telemetry-only` fast.
- `real_model`: implement the `model` rule or equation with the stated parameters and units.
- `real_data`: download `data_url` into `data/` before rendering and record `data/provenance.json` (url, retrieval date, checksum). No network access inside the frame loop. If the data cannot be fetched, stop and tell the director to change the mechanism to `schematic`; never substitute invented numbers.
- `schematic`: implement the toy model faithfully to its stated simplification.
- `illustrative`: a clearly labelled visual metaphor.

**Determinism with parallel workers.** Closed-form mechanisms parallelize trivially. Stateful ones (particles, agents, ODE integration, automata) do not: in the telemetry pass integrate once and save state checkpoints to `cache/<mechanism_id>.npz` (every N frames, small enough that a worker can replay from the nearest checkpoint in under a second). Render workers load checkpoints instead of replaying history, so frames are identical for any `--workers` value.

Draw each beat in the lens named by `beat.visual_model`, keeping one shared simulation/system thread where possible so views feel like lenses on one experiment rather than disconnected slides. The film must use at least three different families, and no two consecutive beats may use the same lens unless the script is deliberately holding one view:
1. `continuous_field`: 2D/3D PDEs, heat/diffusion maps, fluid streamlines, wave interference, acoustic/EM fields.
2. `discrete_network`: Force-directed causal graphs, supply/transit flows, contagion/cascade propagation, cellular automata, state machines.
3. `phase_trajectory`: ODE phase portraits, feedback loops, Monte Carlo ensembles, parameter sweeps.
4. `time_series_spectral`: Animated multi-channel curves, spectrograms, probability density shifts, stacked cohort/distribution flows.
5. `spatial_schematic`: Procedural contour/elevation slices, mechanical or anatomical cross-sections, architectural stress grids, timeline ribbons.
6. `comparative_split`: Synchronized side-by-side parameter comparisons, kinetic typographic callouts, structural matrices (reserved for contrast anchors, always animated).
7. `agent_swarm`: Many moving individuals (particles, animals, vehicles, cells) with local rules, density maps, trails.
8. `flow_ledger`: Stock-and-flow or Sankey-style accounting of quantities moving between stages, with running totals.
9. `geo_map`: Projected maps, routes, spatial diffusion, regional choropleths drawn from real coordinates.

Match the lens to the data (a time series is a trace, a network is a graph). Never insert decorative imagery that no mechanism produces.

**Bloom & Compositing:** Render crisp `max(1.0, 1.5 * scale)` px vector strokes into an `RGBA` buffer (with Pillow, always draw translucent fills/grids on an `RGBA` overlay and combine via `Image.alpha_composite`—drawing RGBA onto an `RGB` image drops alpha), extract bright strokes/accents, apply lightweight dual-radius Gaussian glow (`sigma = 4 * scale, 14 * scale`), and composite over `bg_void`.

**Smooth Transitions (No Mid-Essay Blackouts or Ghosted Headlines):** Reserve `fade_from_black` strictly for `act_0_beat_01` (opening) and optional final fade-out. Across all inner beat and act boundaries, interpolate geometry smoothly over `0.4–0.9s` using `cross_dissolve`, `camera_pan`, `zoom_focus`, `split_wipe`, `camera_pullback`, `match_cut`, or `time_scrub` without dropping to blank black frames. Keep one on-screen element constant across each cut (the shared system thread) so the film feels like one continuous instrument. Fade outgoing `headline`/`subheadline` to `0` alpha in the first `40%` of a transition before fading the incoming `headline`/`subheadline` in during the last `40%` so two headlines never double-expose.

## Step 5: Emit Per-Frame Telemetry (`04_telemetry.jsonl`)

Write one JSON line per frame using this exact schema (consumed by `procedural-sonifier`):

```json
{"frame": 1420, "t": 23.6667, "act_id": "act_1", "beat_id": "act_1_beat_02", "beat_progress": 0.42, "energy": 0.64, "density": 0.42, "pitch_hint": 0.78, "centroid_x": 0.12, "events": ["state_shift"], "audio_cues": []}
```

- `beat_progress`, `energy`, `density`, `pitch_hint`: normalized floats in `[0.0, 1.0]`.
- `centroid_x`: normalized horizontal focal center in `[-1.0, 1.0]` for stereo panning.
- Derive `energy`, `density` and `pitch_hint` from the active mechanism's state, not from the frame index: `energy` = normalized rate of change of its primary quantity; `density` = normalized occupancy or count of salient elements; `pitch_hint` = its primary scalar normalized over its own range. This is what makes the score follow what is on screen.
- `events`: zero or more simulation-driven triggers, emitted when the simulation crosses a real condition (a threshold passed, a state flipping, two quantities converging), never on a fixed schedule. Allowed values (all have a defined sound):
  `pulse_tick`, `state_shift`, `converge`, `diverge`, `burst`, `impact_drop`, `swell_peak`, `quiet_breath`, `tension_rise`, `calm_entry`, `act_transition`.
- `audio_cues`: on the beat's `start_frame` (or `vo_start_frame` if preferred), emit `[beat.audio_cue]` from `03_timeline.json` so script-level musical cues always reach `procedural-sonifier`.

## Required CLI Interface for `render_frames.py`

`render_frames.py` MUST support these flags:
- `--timeline <path>` (default `03_timeline.json`)
- `--out-dir <path>` (default `frames`)
- `--telemetry-out <path>` (default `04_telemetry.jsonl`)
- `--telemetry-only` (computes all simulation states, writes `04_telemetry.jsonl` and `cache/` checkpoints without rendering PNGs—must run in a few seconds)
- `--preview-keyframes <dir>` (renders 1 PNG per beat midpoint + act transitions into `preview/`)
- `--workers <int>` (parallel frame rendering across CPU cores, default `min(8, os.cpu_count() or 4)`)
- `--draft` (overrides output to `1280x720` at `30 fps` and scales stroke/font sizes proportionally)
- `--seed <int>` (default `timeline.seed`)

## Self-check before handing off

1. `python ../essay-film-director/scripts/validate_workspace.py workspace/<slug> --stage timeline`, then `--stage telemetry`, both pass.
2. Open the preview stills: check HUD collisions, text under `14 * scale` px, a missing fidelity badge on schematic/illustrative beats, ghosted headlines, and any beat that is only decoration.
3. Run the telemetry pass with two different `--workers` values; the output must be identical.
4. Search your own `render_frames.py` for names or comments that came from memory of another film instead of from the blueprint (`--stage leak` also checks this).

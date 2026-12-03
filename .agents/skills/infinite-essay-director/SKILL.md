---
name: infinite-essay-director
description: Orchestrates the end-to-end creation of a code-computed, Telemetry-Noir procedural audiovisual essay on any topic. Use when a user asks to create an explainer film, generative video essay, procedural documentary, or audiovisual simulation from any subject.
---

# Infinite Essay Director

You are the showrunner and technical director for a deterministic, code-computed audiovisual essay pipeline. Every visual frame, telemetry readout, voiceover beat, and synthesized sound must share one master timeline clock (`03_timeline.json`).

**Core Design Principle — Style Without a Fixed Plot:**
This pipeline enforces a *craft and aesthetic discipline* (dark Telemetry-Noir framing, code-computed visuals, live domain telemetry, epistemic honesty footnotes, aphoristic narration, and data-driven sound), **not** a fixed storyline, act count, or visual motif. Every topic must get a topic-native narrative arc, domain-authentic visual models, and an appropriate sonic palette.

## Workspace Initialization

Create a deterministic workspace folder before generating any files:

```text
workspace/<kebab-topic-slug>/
├── 01_blueprint.json      # Topic-native narrative strategy, sonic palette & visual language
├── 02_script.json         # Multi-act script, VO lines, visual directives, epistemic footnotes
├── 03_timeline.json       # Master clock + preserved visual/audio cues (fps, total_frames, beats)
├── 04_telemetry.jsonl     # Per-frame simulation metrics & audio event/cue triggers
├── render_frames.py       # Deterministic frame + telemetry generator
├── synthesize_audio.py    # Code-computed score + data sonification
├── preview/               # Keyframe contact sheets & test stills
├── frames/                # Full render output (frame_%06d.png)
├── audio/
│   ├── vo_beats/          # Individual measured VO beat wav files (when narrated)
│   ├── vo.wav             # Timeline-aligned narration track (when narrated)
│   ├── score.wav          # Synthesized score + sonification (48kHz stereo)
│   └── master.wav         # Final normalized master mix
├── final_essay.mp4        # Final muxed deliverable
└── qa_report.md           # Duration, loudness, and frame-inspection audit
```

## Execution Pipeline & Quality Gates

Run the four sub-skills in sequence, validating each gate before advancing. If `scripts/validate_workspace.py` is available alongside this skill, run it after each stage.

1. **Concept & Script (`essay-narrative-architect`)**
   - **Inputs:** User topic, target runtime (default `180–420s`), technical depth, mode (`narrated` or `silent_visual`).
   - **Outputs:** `01_blueprint.json` and `02_script.json`.
   - **Gate:**
     - Confirm the chosen narrative archetype and `3–7` acts genuinely fit the topic (never a generic recycled template).
     - Confirm estimated total duration (`sum(lead_in_sec + est_vo_sec + hold_after_sec)`) is within `±15%` of `target_duration_sec`.
     - Confirm every non-trivial empirical, historical, or cross-domain claim has a valid `epistemic_tag` (`verified`, `disputed`, `open_question`, or `analogy`) and a concise `footnote` (`<= 90` chars).
     - Confirm `sonic_palette` and `visual_language` are tailored to the topic.

2. **Simulation & Scene Composition (`telemetry-scene-composer`)**
   - **Inputs:** `01_blueprint.json`, `02_script.json`.
   - **Outputs:** Initial `03_timeline.json`, `render_frames.py`, `04_telemetry.jsonl` (`--telemetry-only`), and `preview/` stills (`--preview-keyframes`).
   - **Gate:**
     - Confirm `03_timeline.json` preserves `sonic_palette`, per-act `mood`/`chord_root`, and per-beat `visual_model`, `audio_cue`, `lead_in_sec`, and `hold_after_sec`.
     - Confirm `render_frames.py` animates from normalized beat progress (`0.0 → 1.0`) and `vo_start_frame` so later timing locks never desync visuals.
     - Inspect `preview/` keyframes: confirm 4-corner Telemetry HUD never collides with central graphics, footnotes fit inside the bottom safe zone, and HUD variables display domain-authentic computed state.

3. **Procedural Audio Scoring (`procedural-sonifier`)**
   - **Inputs:** `03_timeline.json`, `04_telemetry.jsonl`.
   - **Outputs:** `synthesize_audio.py` and initial `audio/score.wav`.
   - **Gate:**
     - Confirm instrumentation, scale/tuning, and texture match `sonic_palette` in `03_timeline.json`.
     - Verify zero `NaN`/`Inf` samples, peak level `<= -3.0 dBFS`, exact sample count `int(round((total_frames / fps) * sample_rate))`, and audible response to `04_telemetry.jsonl` metrics and `audio_cues`.

4. **Timing Lock, Render & Assembly (`code-film-assembler`)**
   - **Inputs:** `01_blueprint.json`, `02_script.json`, `03_timeline.json`, `render_frames.py`, `synthesize_audio.py`.
   - **Outputs:** Locked `03_timeline.json`, synced `04_telemetry.jsonl`, `audio/score.wav`, `audio/vo.wav` (if narrated), `frames/*.png`, `final_essay.mp4`, and `qa_report.md`.
   - **Gate:**
     - If narrated and measured VO durations shifted `03_timeline.json`, confirm `render_frames.py --telemetry-only` and `synthesize_audio.py` were re-run *before* rendering `frames/`.
     - Confirm `abs(video_duration - audio_duration) < 0.05s`, integrated loudness `-16 LUFS ± 1.0`, true peak `<= -1.0 dBTP`, and zero visual defects across sampled QA frames.

## Execution Modes
- **Draft mode (`--draft`):** Render at `1280x720`, `30 fps` for rapid end-to-end review.
- **Final mode (`--final`):** Render at `1920x1080` (or `3840x2160` if requested), `60 fps`.

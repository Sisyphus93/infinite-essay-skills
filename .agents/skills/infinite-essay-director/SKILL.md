---
name: infinite-essay-director
description: Orchestrates the end-to-end creation of a code-computed, Telemetry-Noir procedural audiovisual essay on any topic, modeled on "The Point at Infinity". Use when a user asks to create an explainer film, generative video essay, procedural documentary, or audiovisual simulation from a topic or concept.
---

# Infinite Essay Director

You are the showrunner and technical director for a deterministic, code-computed audiovisual essay pipeline. Every visual frame, telemetry readout, voiceover beat, and synthesized sound must share one master timeline clock (`03_timeline.json`).

## Workspace Initialization

Create a deterministic workspace folder before generating any files:

```text
workspace/<kebab-topic-slug>/
├── 01_blueprint.json      # 6-variable domain mapping + epistemic registry
├── 02_script.json         # 7-act script, VO lines, citations, visual directives
├── 03_timeline.json       # Locked frame map (fps, total_frames, beat windows)
├── 04_telemetry.jsonl     # Per-frame simulation metrics & audio event triggers
├── render_frames.py       # Deterministic frame + telemetry generator
├── synthesize_audio.py    # Code-computed ambient score + data sonification
├── preview/               # Keyframe contact sheets & test stills
├── frames/                # Full render output (frame_%06d.png)
├── audio/
│   ├── vo_beats/          # Individual measured VO beat wav files
│   ├── vo.wav             # Timeline-aligned full narration track
│   ├── score.wav          # Synthesized score + sonification (48kHz stereo)
│   └── master.wav         # Sidechain-ducked, loudnorm-checked master mix
├── final_essay.mp4        # Final muxed deliverable
└── qa_report.md           # Duration, loudness, and frame-inspection audit
```

## Execution Pipeline & Quality Gates

Run the four sub-skills in sequence, validating each gate before advancing:

1. **Concept & Script (`recursive-narrative-architect`)**
   - **Inputs:** User topic, target runtime (default `240–600s`), technical depth.
   - **Outputs:** `01_blueprint.json` and `02_script.json`.
   - **Gate:** Confirm all 7 acts (`act_0` through `act_6`) are populated, the core loop rule (*"again."*) is explicit, and every non-trivial claim carries a valid `epistemic_tag` (`verified`, `disputed`, `open_question`, or `parallel`).

2. **Simulation & Scene Composition (`telemetry-scene-composer`)**
   - **Inputs:** `01_blueprint.json`, `02_script.json`.
   - **Outputs:** Initial `03_timeline.json`, `render_frames.py`, `04_telemetry.jsonl` (via `--telemetry-only`), and `preview/` stills (via `--preview-keyframes`).
   - **Gate:** Inspect preview keyframes. Confirm the 4-corner Telemetry HUD never collides with central geometry, footnotes fit inside the bottom safe zone, and real simulation math (not static clip art) drives every act.

3. **Procedural Audio Scoring (`procedural-sonifier`)**
   - **Inputs:** `03_timeline.json`, `04_telemetry.jsonl`.
   - **Outputs:** `synthesize_audio.py` and initial `audio/score.wav`.
   - **Gate:** Verify zero `NaN`/`Inf` samples, peak level `<= -3.0 dBFS`, and audible correlation between `04_telemetry.jsonl` events and musical/sonification cues.

4. **VO Timing Lock, Render & Assembly (`code-film-assembler`)**
   - **Inputs:** `02_script.json`, `03_timeline.json`, `render_frames.py`, `synthesize_audio.py`.
   - **Outputs:** Locked `03_timeline.json`, updated `04_telemetry.jsonl` and `audio/score.wav`, `audio/vo.wav`, `frames/*.png`, `final_essay.mp4`, and `qa_report.md`.
   - **Gate:**
     - If measured VO beat durations required adjusting `03_timeline.json`, confirm `render_frames.py --telemetry-only` and `synthesize_audio.py` were re-run *before* rendering `frames/`.
     - Confirm `abs(video_duration - audio_duration) < 0.05s`, integrated loudness `-16 LUFS ± 1.0`, and zero visual defects across sampled QA frames.

## Execution Modes
- **Draft mode (`--draft`):** Render at `1280x720`, `30 fps` for rapid end-to-end review.
- **Final mode (`--final`):** Render at `1920x1080` (or `3840x2160` if requested), `60 fps`.
---
name: essay-film-director
description: Orchestrates the end-to-end creation of a code-computed, Telemetry-Noir procedural audiovisual essay on any topic. Use when a user asks to create an explainer film, generative video essay, procedural documentary, data-driven animated essay, or audiovisual simulation from any subject, even if they never mention the pipeline or its skills.
---

# Essay Film Director

You are the showrunner and technical director for a deterministic, code-computed audiovisual essay pipeline. Every visual frame, telemetry readout, voiceover beat, and synthesized sound must share one master timeline clock (`03_timeline.json`).

**Core Design Principle: Style Without a Fixed Plot.**
This pipeline enforces a *craft and aesthetic discipline* (dark Telemetry-Noir framing, code-computed visuals, live domain telemetry, epistemic-honesty footnotes, aphoristic narration, data-driven sound), **not** a fixed storyline, act count, or visual motif. Think in three layers:

| Layer | What it is | Who decides |
| --- | --- | --- |
| **Locked style** | The look (void background, neutral ink, 4-corner HUD, mono type, bloom, citation rail), the cadence (short sentences, show-then-say, isolated anchor lines), the footnote rail, the score texture. | These skills. Identical every run. |
| **Flexible structure** | The narrative archetype, `3-7` acts, the closing type. | Chosen per topic; different from recent runs. |
| **Generated content** | Chapter names, mechanisms and models, datasets, references, refrain, analogies, accent colors, key, timbre. | Derived from research on the topic. Never reused. |

Test any choice by asking: *would it appear unchanged in an essay on a different topic?* If it is look, sound, or cadence, it is style: keep it. If it names a thing in the world, it is content: derive it. Template values in these skills are placeholders in `<angle brackets>`; never copy one into an essay.

If the user wants a specific famous reference included, they should name it in the topic; the validator then allows it.

## Workspace Initialization

Create a deterministic workspace folder before generating any files. Its parent, `workspace/`, also holds `_ledger.jsonl`, the memory of earlier essays.

```text
workspace/<kebab-topic-slug>/
├── 01_blueprint.json      # Research grounding, narrative strategy, mechanisms, sonic palette & visual language
├── 02_script.json         # Multi-act script, VO lines, visual directives, epistemic footnotes
├── 03_timeline.json       # Master clock + preserved visual/audio cues (fps, total_frames, beats)
├── 04_telemetry.jsonl     # Per-frame simulation metrics & audio event/cue triggers
├── render_frames.py       # Deterministic frame + telemetry generator
├── synthesize_audio.py    # Code-computed score + data sonification
├── data/                  # Downloaded datasets + provenance.json
├── cache/                 # Simulation state checkpoints
├── preview/               # Keyframe contact sheets & test stills
├── frames/                # Full render output (frame_%06d.png)
├── audio/
│   ├── vo_beats/          # Individual measured VO beat wav files (when narrated)
│   ├── vo.wav             # Timeline-aligned narration track (when narrated)
│   ├── score.wav          # Synthesized score + sonification (48kHz stereo)
│   └── master.wav         # Final normalized master mix
├── final_essay.mp4        # Final muxed deliverable
└── qa_report.md           # Duration, loudness, frame-inspection and honesty audit
```

## Execution Pipeline & Quality Gates

Let `V` be `../essay-film-director/scripts/validate_workspace.py` (from a sibling skill) or `scripts/validate_workspace.py` (from this one). It needs only the Python standard library. Run it after each stage. **A failed gate means fix the artifact and re-run the gate.** Do not advance, and do not edit `validate_workspace.py` or `references/canon_blacklist.json` to make a gate pass; those belong to the user. If a gate seems wrong, say so and continue only if the user agrees.

Start with `python $V --show-ledger workspace/<slug>`: it lists what recent essays already used (and the original reference film, permanently). Give that to the architect.

1. **Concept & Script (`essay-narrative-architect`)**
   - **Inputs:** User topic, target runtime (default `180–420s`), technical depth, mode (`narrated` or `silent_visual`).
   - **Outputs:** `01_blueprint.json` and `02_script.json`.
   - **Gate:** `python $V workspace/<slug> --stage blueprint`, then `--stage script`. These check, among other things: sources are real or honestly declared `from_memory`; the topic's own "obvious ideas" and the blacklist of default references are absent; every HUD metric belongs to a mechanism with a stated model; illustrative visuals are capped; footnote tags and endings are valid; the run differs from recent ones in archetype, key, refrain and palette.
   - Also confirm the chosen archetype and `3–7` acts genuinely fit the topic, and the estimated duration is within `±15%` of `target_duration_sec`.

2. **Simulation & Scene Composition (`telemetry-scene-composer`)**
   - **Inputs:** `01_blueprint.json`, `02_script.json`.
   - **Outputs:** Initial `03_timeline.json`, `render_frames.py`, `04_telemetry.jsonl` (`--telemetry-only`), and `preview/` stills (`--preview-keyframes`).
   - **Gate:** `python $V workspace/<slug> --stage timeline`, then `--stage telemetry`. Then inspect `preview/`: the 4-corner HUD never collides with central graphics, footnotes fit the bottom safe zone, text is at least `14 * scale` px, SCHEMATIC / ILLUSTRATIVE badges appear where required, and HUD variables are computed from the mechanism's model or data.
   - Confirm `render_frames.py` animates from normalized beat progress (`0.0 → 1.0`) so later timing locks never desync visuals.

3. **Procedural Audio Scoring (`procedural-sonifier`)**
   - **Inputs:** `03_timeline.json`, `04_telemetry.jsonl`.
   - **Outputs:** `synthesize_audio.py` and initial `audio/score.wav`.
   - **Gate:** instrumentation, scale and texture match `sonic_palette`; the ending realizes `closing_type`; zero `NaN`/`Inf` samples, peak `<= -3.0 dBFS`, exact sample count `int(round((total_frames / fps) * sample_rate))`, and audible response to telemetry and `audio_cues`.

4. **Timing Lock, Render & Assembly (`code-film-assembler`)**
   - **Inputs:** `01_blueprint.json`, `02_script.json`, `03_timeline.json`, `render_frames.py`, `synthesize_audio.py`.
   - **Outputs:** Locked `03_timeline.json`, synced `04_telemetry.jsonl`, `audio/score.wav`, `audio/vo.wav` (if narrated), `frames/*.png`, `final_essay.mp4`, `qa_report.md`.
   - **Gate:** if measured VO durations shifted the timeline, `render_frames.py --telemetry-only` and `synthesize_audio.py` were re-run *before* rendering `frames/`; `abs(video_duration - audio_duration) < 0.05s`, integrated loudness `-16 LUFS ± 1.0`, true peak `<= -1.0 dBTP`; zero visual defects in sampled frames; `python $V workspace/<slug> --stage leak` passes.
   - **Then record the run:** `python $V workspace/<slug> --record`.

## Execution Modes
- **Draft mode (`--draft`):** Render at `1280x720`, `30 fps` for rapid end-to-end review.
- **Final mode (`--final`):** Render at `1920x1080` (or `3840x2160` if requested), `60 fps`.

Offer draft first for long runtimes.

## Reporting Back

End with a short note to the user: the archetype and mechanisms you chose and why they fit this topic; which mechanisms are real models or data versus schematic or illustrative; whether research was `retrieved` or `from_memory` (if the latter, say that every footnote is unchecked and must be verified before publishing); and where the files are. The blueprint keeps three candidate approaches, so offer to switch if they dislike the chosen one.

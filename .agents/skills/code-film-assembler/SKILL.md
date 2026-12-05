---
name: code-film-assembler
description: Generates or aligns voiceover narration, locks simulation and audio timing to spoken durations (or handles silent score-only essays), executes parallel frame rendering, mixes audio to broadcast loudness, muxes final MP4, runs automated QA including an originality scan, and records the run so later essays steer away from it.
---

# Code Film Assembler

Assemble `01_blueprint.json`, `02_script.json`, `03_timeline.json`, `render_frames.py`, and `synthesize_audio.py` into a verified `final_essay.mp4`.

Let `FPS` mean `timeline.fps` (`60` final, `30` draft). Never hard-code a frame rate.

## Step 1: Detect Narration Mode & Synthesize/Ingest VO

Determine whether the project runs in **Narrated Mode** or **Score-Only (Silent Visual) Mode**:
- **Narrated Mode:** `timeline.mode == "narrated"` AND either user-supplied stems exist in `audio/vo_beats/` OR an available TTS engine is configured.
- **Score-Only Fallback:** If `timeline.mode == "silent_visual"`, all `vo_text` strings are empty, or no TTS engine/stems are available, skip VO generation cleanly and proceed directly to Step 4 (rendering) and Step 5B (score-only mastering). Document this clearly in `qa_report.md`.

When in **Narrated Mode**:
1. For each beat in `02_script.json` with non-empty `vo_text`:
   - Synthesize `audio/vo_beats/<beat_id>.wav` (`48000 Hz` mono/stereo) in a calm, unhurried documentary voice, OR ingest user-supplied stems. Try engines in this order and use the first that is available: a local neural TTS (`kokoro`, `piper-tts`), a hosted TTS the user has configured (OpenAI TTS, ElevenLabs), then `espeak-ng` as a last resort.
   - If only `espeak-ng` is available, say so plainly to the user and offer the choice between that voice and the score-only fallback. Never present a robotic fallback as final-quality narration.
   - Measure exact duration `actual_vo_sec` via `soundfile` or `ffprobe`.

## Step 2: Master Timing Lock (Narrated Mode Only)

Prevent narration collisions or AV drift before committing to full rendering:
1. Recompute `03_timeline.json` sequentially across all beats while **preserving all metadata** (`mechanism_id`, `fidelity_badge`, `visual_model`, `headline`, `subheadline`, `visual_directive`, `telemetry_metrics`, `vo_text`, `lead_in_sec`, `hold_after_sec`, `audio_cue`, `transition_in`, `footnote`, `epistemic_tag`, `source_ids`, plus the top-level `sonic_palette`, `visual_language`, `closing_type`, `seed`):
   - `lead_in_frames = round(beat.lead_in_sec * FPS)`
   - `vo_frames = round(actual_vo_sec * FPS)` (or `0` if silent beat)
   - `hold_frames = round(beat.hold_after_sec * FPS)`
   - `beat.vo_start_frame = beat.start_frame + lead_in_frames`
   - `beat.vo_end_frame = beat.vo_start_frame + vo_frames`
   - `beat.end_frame = beat.vo_end_frame + hold_frames`
   - Set next beat's `start_frame = previous_beat.end_frame`, update `acts[].start_frame/end_frame`, and update `total_frames`.
2. Write the locked `03_timeline.json`.
3. Immediately re-generate telemetry and score before rendering frames, then re-validate:
   ```bash
   python render_frames.py --timeline 03_timeline.json --telemetry-only --telemetry-out 04_telemetry.jsonl
   python synthesize_audio.py --timeline 03_timeline.json --telemetry 04_telemetry.jsonl --out audio/score.wav
   python ../essay-film-director/scripts/validate_workspace.py workspace/<slug> --stage telemetry
   ```

## Step 3: Build Master Narration Track (`audio/vo.wav`, Narrated Mode Only)

Allocate a silent float32 stereo buffer of exact length `int(round((total_frames / FPS) * 48000))` samples. Insert each `audio/vo_beats/<beat_id>.wav` at sample index `int(round((beat.vo_start_frame / FPS) * 48000))`, normalizing speech peaks consistently (`~ -3.0 dBFS` prior to mix) and asserting zero beat overlaps.

## Step 4: Full Parallel Frame Render

Execute the deterministic render and verify completeness (pass `--draft` if running in draft mode):

```bash
python render_frames.py --timeline 03_timeline.json --out-dir frames --telemetry-out 04_telemetry.jsonl --workers 8
```

Verify exact frame count on disk equals `timeline.total_frames` (`frame_000000.png` through `frame_{total_frames-1:06d}.png`).

## Step 5: Audio Master & Video Mux

Normalize loudness in **two passes**: measure first, then apply the measured values. A single-pass `loudnorm` cannot reliably land inside the `±1.0 LU` tolerance checked in Step 6.

### Step 5A — Narrated Master Mix (Sidechain Ducking + Broadcast Loudness)

```bash
# Duck the score under narration and sum (no loudness change yet)
ffmpeg -y -i audio/score.wav -i audio/vo.wav \
  -filter_complex "[1:a]asplit=2[vo_sc][vo_mix];[0:a][vo_sc]sidechaincompress=threshold=0.02:ratio=4:attack=120:release=600[score_ducked];[score_ducked][vo_mix]amix=inputs=2:duration=longest:normalize=0[aout]" \
  -map "[aout]" -ar 48000 -c:a pcm_f32le audio/mix_raw.wav
```

Then run the two loudness passes in Step 5B on `audio/mix_raw.wav`.

### Step 5B — Loudness Master (Narrated and Score-Only)

For a score-only film, use `audio/score.wav` as the input instead of `audio/mix_raw.wav`.

```bash
# Pass 1: measure
ffmpeg -i <input.wav> -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2> loudnorm_measure.txt

# Pass 2: apply, filling in measured_I / measured_TP / measured_LRA / measured_thresh / offset from pass 1
ffmpeg -y -i <input.wav> \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=<>:measured_TP=<>:measured_LRA=<>:measured_thresh=<>:offset=<>:linear=true" \
  -ar 48000 -c:a pcm_f32le audio/master.wav
```

### Step 5C — Mux Final MP4

Match `-framerate` to `FPS`:

```bash
ffmpeg -y -framerate $FPS -i frames/frame_%06d.png -i audio/master.wav \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p \
  -c:a aac -b:a 320k -movflags +faststart final_essay.mp4
```

Optionally write `final_essay.srt` from the locked `vo_start_frame` / `vo_end_frame` values and each beat's `vo_text`; it costs nothing and helps accessibility.

## Step 6: Automated QA Gate (`qa_report.md`)

Run automated verification before reporting completion:
1. **Stream Sync & Duration Check (`ffprobe`):** Verify `abs(video_duration - audio_duration) < 0.05` seconds, confirm expected resolution and frame rate, and compare actual runtime against `01_blueprint.json.target_duration_sec`.
2. **Loudness Audit:** Run `ffmpeg -i final_essay.mp4 -af ebur128 -f null -` and record integrated LUFS (`target: -16 ± 1.0 LUFS`) and True Peak (`<= -1.0 dBTP`).
3. **Visual Frame Audit:** Extract 8 evenly spaced frames across all acts into `preview/qa_grid.png` (or individual PNGs) and inspect for HUD margin clipping, overlapping footnotes, ghosted headlines, blank frames, frozen visuals, text under `14 * scale` px, and a missing SCHEMATIC / ILLUSTRATIVE badge on beats whose mechanism is not a real model or dataset.
4. **Originality Scan:** `python ../essay-film-director/scripts/validate_workspace.py workspace/<slug> --stage leak` scans the generated `*.py` files for default references and leftover identifiers. A failure means a stage borrowed from memory instead of the blueprint; fix the offending file and rerun the affected stage.
5. **Honesty Report:** In `qa_report.md` state `research_mode`; which mechanisms are `real_model`/`real_data` versus `schematic`/`illustrative`; how many footnotes are `unchecked` (these must be verified by the user before publishing); and every `disputed` or `open_question` footnote.
6. Write `qa_report.md` with pass/fail checkmarks and metrics, then deliver `final_essay.mp4`.

## Step 7: Record the Run

Only after every QA item passes:

```bash
python ../essay-film-director/scripts/validate_workspace.py workspace/<slug> --record
```

This appends the essay's archetype, key, timbre, accents, visual families and refrain to `workspace/_ledger.jsonl`. The next essay's blueprint is checked against it, which is what stops the same shape, key and palette from creeping back. Skipping this step lets repetition return.

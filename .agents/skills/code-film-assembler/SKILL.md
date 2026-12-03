---
name: code-film-assembler
description: Generates or aligns voiceover narration, locks simulation and audio timing to spoken durations (or handles silent score-only essays), executes parallel frame rendering, mixes audio to broadcast loudness, muxes final MP4, and runs automated QA checks.
---

# Code Film Assembler

Assemble `01_blueprint.json`, `02_script.json`, `03_timeline.json`, `render_frames.py`, and `synthesize_audio.py` into a verified `final_essay.mp4`.

## Step 1: Detect Narration Mode & Synthesize/Ingest VO

Determine whether the project runs in **Narrated Mode** or **Score-Only (Silent Visual) Mode**:
- **Narrated Mode:** `timeline.mode == "narrated"` AND either user-supplied stems exist in `audio/vo_beats/` OR an available TTS engine (`kokoro`, `piper-tts`, OpenAI TTS, ElevenLabs) is configured.
- **Score-Only Fallback:** If `timeline.mode == "silent_visual"`, all `vo_text` strings are empty, or no TTS engine/stems are available, skip VO generation cleanly and proceed directly to Step 4 (rendering) and Step 5B (score-only mastering). Document this clearly in `qa_report.md`.

When in **Narrated Mode**:
1. For each beat in `02_script.json` with non-empty `vo_text`:
   - Synthesize `audio/vo_beats/<beat_id>.wav` (`48000 Hz` mono/stereo) in a calm, unhurried documentary voice, OR ingest user-supplied stems.
   - Measure exact duration `actual_vo_sec` via `soundfile` or `ffprobe`.

## Step 2: Master Timing Lock (Narrated Mode Only)

Prevent narration collisions or AV drift before committing to full rendering:
1. Recompute `03_timeline.json` sequentially across all beats while **preserving all metadata** (`visual_model`, `visual_directive`, `telemetry_metrics`, `vo_text`, `lead_in_sec`, `hold_after_sec`, `audio_cue`, `sonic_palette`, `visual_language`, `footnote`, `epistemic_tag`):
   - `lead_in_frames = round(beat.lead_in_sec * fps)`
   - `vo_frames = round(actual_vo_sec * fps)` (or `0` if silent beat)
   - `hold_frames = round(beat.hold_after_sec * fps)`
   - `beat.vo_start_frame = beat.start_frame + lead_in_frames`
   - `beat.vo_end_frame = beat.vo_start_frame + vo_frames`
   - `beat.end_frame = beat.vo_end_frame + hold_frames`
   - Set next beat's `start_frame = previous_beat.end_frame`, update `acts[].start_frame/end_frame`, and update `total_frames`.
2. Write the locked `03_timeline.json`.
3. Immediately re-generate telemetry and score before rendering frames:
   ```bash
   python render_frames.py --timeline 03_timeline.json --telemetry-only --telemetry-out 04_telemetry.jsonl
   python synthesize_audio.py --timeline 03_timeline.json --telemetry 04_telemetry.jsonl --out audio/score.wav
   ```

## Step 3: Build Master Narration Track (`audio/vo.wav`, Narrated Mode Only)

Allocate a silent float32 stereo buffer of exact length `int(round((total_frames / fps) * 48000))` samples. Insert each `audio/vo_beats/<beat_id>.wav` at sample index `int(round((beat.vo_start_frame / fps) * 48000))`, normalizing speech peaks consistently (`~ -3.0 dBFS` prior to mix) and asserting zero beat overlaps.

## Step 4: Full Parallel Frame Render

Execute the deterministic render and verify completeness (pass `--draft` if running in draft mode):

```bash
python render_frames.py --timeline 03_timeline.json --out-dir frames --telemetry-out 04_telemetry.jsonl --workers 8
```

Verify exact frame count on disk equals `timeline.total_frames` (`frame_000000.png` through `frame_{total_frames-1:06d}.png`).

## Step 5: Audio Master & Video Mux

### Step 5A — Narrated Master Mix (Sidechain Ducking + Broadcast Loudness)

```bash
ffmpeg -y -i audio/score.wav -i audio/vo.wav \
  -filter_complex "[1:a]asplit=2[vo_sc][vo_mix];[0:a][vo_sc]sidechaincompress=threshold=0.02:ratio=4:attack=120:release=600[score_ducked];[score_ducked][vo_mix]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]" \
  -map "[aout]" -ar 48000 -c:a pcm_f32le audio/master.wav
```

### Step 5B — Score-Only Master Mix (When `vo.wav` Is Not Used)

```bash
ffmpeg -y -i audio/score.wav \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 48000 -c:a pcm_f32le audio/master.wav
```

### Step 5C — Mux Final MP4

Match `-framerate` to `timeline.fps` (`60` for final, `30` for `--draft`):

```bash
ffmpeg -y -framerate 60 -i frames/frame_%06d.png -i audio/master.wav \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p \
  -c:a aac -b:a 320k -movflags +faststart final_essay.mp4
```

## Step 6: Automated QA Gate (`qa_report.md`)

Run automated verification before reporting completion:
1. **Stream Sync & Duration Check (`ffprobe`):** Verify `abs(video_duration - audio_duration) < 0.05` seconds, confirm expected resolution and frame rate, and compare actual runtime against `01_blueprint.json.target_duration_sec`.
2. **Loudness Audit:** Run `ffmpeg -i final_essay.mp4 -af ebur128 -f null -` and record integrated LUFS (`target: -16 ± 1.0 LUFS`) and True Peak (`<= -1.0 dBTP`).
3. **Visual Frame Audit:** Extract 8 evenly spaced frames across all acts into `preview/qa_grid.png` (or individual PNGs) and inspect for HUD margin clipping, overlapping footnotes, blank frames, or frozen visuals.
4. Write `qa_report.md` with pass/fail checkmarks and metrics, then deliver `final_essay.mp4`.

---
name: code-film-assembler
description: Generates or aligns voiceover narration, locks simulation and audio timing to spoken durations, executes parallel frame rendering, mixes audio to broadcast loudness, muxes final MP4, and runs automated QA checks. Use as the final assembly stage of the procedural essay pipeline.
---

# Code Film Assembler

Assemble `02_script.json`, `03_timeline.json`, `render_frames.py`, and `synthesize_audio.py` into a verified `final_essay.mp4`.

## Step 1: Voiceover Generation & Duration Measurement

1. For each beat in `02_script.json` with non-empty `vo_text`:
   - Synthesize `audio/vo_beats/<beat_id>.wav` (`48000 Hz` mono/stereo) using the available TTS engine (e.g., Kokoro, Piper, ElevenLabs, OpenAI TTS) with a calm, unhurried documentary tone, OR ingest user-supplied stems.
   - Measure exact duration `actual_vo_sec` via `soundfile` or `ffprobe`.

## Step 2: Master Timing Lock (Crucial Sync Gate)

Prevent narration collisions or AV drift before committing to full rendering:
1. Recompute `03_timeline.json` sequentially across all beats:
   - `lead_in_frames = round(beat.lead_in_sec * fps)`
   - `vo_frames = round(actual_vo_sec * fps)` (or `0` if silent)
   - `hold_frames = round(beat.hold_after_sec * fps)`
   - `beat.vo_start_frame = beat.start_frame + lead_in_frames`
   - `beat.vo_end_frame = beat.vo_start_frame + vo_frames`
   - `beat.end_frame = beat.vo_end_frame + hold_frames`
   - Set next beat's `start_frame = previous_beat.end_frame`, update `acts[].start_frame/end_frame`, and update `total_frames`.
2. Write the locked `03_timeline.json`.
3. Immediately run the fast sync updates:
   ```bash
   python render_frames.py --timeline 03_timeline.json --telemetry-only --telemetry-out 04_telemetry.jsonl
   python synthesize_audio.py --timeline 03_timeline.json --telemetry 04_telemetry.jsonl --out audio/score.wav
   ```

## Step 3: Build Master Narration Track (`audio/vo.wav`)

Allocate a silent float32 stereo buffer of exact length `int(round((total_frames / fps) * 48000))` samples. Insert each `audio/vo_beats/<beat_id>.wav` at sample index `int(round((beat.vo_start_frame / fps) * 48000))`, normalizing speech peaks consistently (`~ -3.0 dBFS` prior to mix) and verifying zero overlaps.

## Step 4: Full Parallel Frame Render

Execute the full deterministic render and verify completeness:

```bash
python render_frames.py --timeline 03_timeline.json --out-dir frames --telemetry-out 04_telemetry.jsonl --workers 8
```

Verify exact frame count on disk equals `timeline.total_frames` (`frame_000000.png` through `frame_{total_frames-1:06d}.png`).

## Step 5: Sidechain Audio Mix & Video Mux

Mix `audio/score.wav` and `audio/vo.wav` so narration smoothly ducks the music bed without cutting volume in half (`normalize=0`), then normalize to broadcast loudness (`-16 LUFS`):

```bash
ffmpeg -y -i audio/score.wav -i audio/vo.wav \
  -filter_complex "[1:a]asplit=2[vo_sc][vo_mix];[0:a][vo_sc]sidechaincompress=threshold=0.02:ratio=4:attack=120:release=600[score_ducked];[score_ducked][vo_mix]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]" \
  -map "[aout]" -ar 48000 -c:a pcm_f32le audio/master.wav
```

Mux frames and master audio (use `-framerate 30` if `--draft` mode was used):

```bash
ffmpeg -y -framerate 60 -i frames/frame_%06d.png -i audio/master.wav \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p \
  -c:a aac -b:a 320k -movflags +faststart final_essay.mp4
```

## Step 6: Automated QA Gate (`qa_report.md`)

Run automated verification before reporting completion:
1. **Stream Sync Check (`ffprobe`):** Verify `abs(video_duration - audio_duration) < 0.05` seconds and confirm expected resolution and frame rate.
2. **Loudness Audit:** Run `ffmpeg -i final_essay.mp4 -af ebur128 -f null -` and record integrated LUFS (`target: -16 ± 1.0 LUFS`) and True Peak (`<= -1.0 dBTP`).
3. **Visual Frame Audit:** Extract 8 evenly spaced frames across all acts into `preview/qa_grid.png` (or individual PNGs) and inspect for: HUD margin clipping, overlapping citations, blank frames, or frozen simulations.
4. Write `qa_report.md` with pass/fail checkmarks and metrics, then deliver `final_essay.mp4`.
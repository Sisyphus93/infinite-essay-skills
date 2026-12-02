---
name: procedural-sonifier
description: Synthesizes a frame-accurate ambient score and mathematical data sonification soundtrack in pure code from timeline and simulation telemetry logs. Use when scoring procedural videos or scientific animations without stock music.
---

# Procedural Sonifier

Build `synthesize_audio.py` using Python (`numpy`, `scipy.signal`, `soundfile`) to compute `audio/score.wav` (48,000 Hz stereo float32) strictly from `03_timeline.json` and `04_telemetry.jsonl`.

## Required CLI Interface for `synthesize_audio.py`

- `--timeline <path>` (default `03_timeline.json`)
- `--telemetry <path>` (default `04_telemetry.jsonl`)
- `--out <path>` (default `audio/score.wav`)
- `--sample-rate <int>` (default `48000`)

Exact output length MUST equal `int(round((timeline.total_frames / timeline.fps) * sample_rate))` samples.

## 3-Layer Synthesis Architecture

1. **Layer A — Harmonic Drone Bed (Macro Continuity)**
   - Map each `act_id` in `03_timeline.json` to an evolving harmonic chord voiced around `chord_root` (e.g., `sus2` / `min9` / `maj7#11`, resolving to pure octave fifth/unison in `act_6`).
   - Synthesize using slightly detuned (`±4 cents`) warm triangle/sine oscillators layered one octave apart.
   - Modulate a smooth zero-phase or state-variable low-pass filter (`220 Hz – 1400 Hz`) using interpolated `density` from `04_telemetry.jsonl`.
   - Crossfade act chords smoothly over `2.5–4.0s` centered on act transitions.

2. **Layer B — Geometric Chimes & Event Triggers (Meso Sync)**
   - Scan `events[]` in `04_telemetry.jsonl` and schedule sample-accurate voices at `sample_idx = int(frame / fps * sample_rate)`:
     - `loop_close`: Warm FM/additive bell (ratios `1:2:3:5`) with `1.8s` exponential decay.
     - `iteration_tick`: Crisp `12ms` high-Q bandpassed sine blip; auto-thin or compress gain when ticks exceed `25/sec` so rapid doublings sound crystalline, not distorted.
     - `limit_converge`: Soft rising fifth shimmer chord (`1.5s`).
     - `zoom_descent`: Slow octave harmonic swell modulated by `energy`.
     - `manifold_flip`: Stereo-swept resonant harmonic glide (`2.0s`).
     - `mosaic_dissolve`: Filtered pink-noise burst (`0.5s`) sweeping `400 Hz → 2400 Hz`.
     - `bang_expansion`: Sub-bass impact (`90 Hz → 38 Hz` pitch drop over `1.2s`) + wide filtered noise bloom.
     - `whiteout_peak`: Radiant major-ninth pad bloom fading smoothly to silence (`3.0s`).

3. **Layer C — Continuous Data Sonification (Micro Sync)**
   - Quantize `pitch_hint` (`0.0–1.0`) onto a consonant pentatonic or harmonic-overtone pitch lattice aligned to the current act's root.
   - Generate gentle, sparse pluck/pad ripples whose amplitude scales with `energy` and whose stereo balance pans smoothly via `centroid_x` (`L = cos(theta), R = sin(theta)`).

## DSP & Headroom Guardrails

- Apply `>= 5ms` linear or cosine fade-in/fade-out envelopes to every synthesized event to eliminate clicks.
- Gently carve `-2.5 dB` around `800 Hz – 2.5 kHz` on the drone bed so narration sits effortlessly on top (final voice-triggered ducking happens in `code-film-assembler`).
- High-pass non-bass layers at `90 Hz`.
- Peak-normalize `audio/score.wav` to `-3.0 dBFS` (hard-check `np.isfinite(audio).all()` before writing).
---
name: procedural-sonifier
description: Synthesizes a topic-adaptive, frame-accurate ambient score and data sonification soundtrack in pure code from timeline and simulation telemetry logs, with key, scale, timbre and ending taken from the essay's own blueprint. Use when scoring procedural essays without stock music.
---

# Procedural Sonifier

Build `synthesize_audio.py` using Python (`numpy`, `scipy.signal`, `soundfile`) to compute `audio/score.wav` (48,000 Hz stereo float32) strictly from `03_timeline.json` and `04_telemetry.jsonl`.

## Required CLI Interface for `synthesize_audio.py`

- `--timeline <path>` (default `03_timeline.json`)
- `--telemetry <path>` (default `04_telemetry.jsonl`)
- `--out <path>` (default `audio/score.wav`)
- `--sample-rate <int>` (default `48000`)
- `--seed <int>` (default `timeline.seed`; every stochastic texture uses this seeded RNG, so two runs give identical bytes)

Exact output length MUST equal `int(round((timeline.total_frames / timeline.fps) * sample_rate))` samples.

## Step 1: Derive Sound Design From `sonic_palette`

Never hardcode one default timbre or scale for every topic. Read `sonic_palette` (`mood`, `root_note`, `scale_mode`, `timbre_family`, `base_bpm`), per-act `chord_root` / `mood`, and `closing_type` from `03_timeline.json`:

1. **Scale Quantizer:** Build frequency tables from `root_note` using the semitone offsets of `scale_mode`:

   | mode | offsets | mode | offsets |
   | --- | --- | --- | --- |
   | `dorian` | 0 2 3 5 7 9 10 | `aeolian` | 0 2 3 5 7 8 10 |
   | `lydian` | 0 2 4 6 7 9 11 | `mixolydian` | 0 2 4 5 7 9 10 |
   | `phrygian` | 0 1 3 5 7 8 10 | `harmonic_minor` | 0 2 3 5 7 8 11 |
   | `minor_pentatonic` | 0 3 5 7 10 | `major_pentatonic` | 0 2 4 7 9 |
   | `whole_tone` | 0 2 4 6 8 10 | `just_intonation` | ratios 1, 9/8, 5/4, 4/3, 3/2, 5/3, 15/8 |

2. **Timbre Engine (`timbre_family`):** Implement distinct synthesis voices selected by `sonic_palette.timbre_family`:
   - `warm_analog_pad`: Band-limited detuned saw/triangle layers + slow LFO low-pass sweep.
   - `plucked_karplus`: Karplus-Strong delay-line string plucks with damped feedback for rhythmic or mechanistic subjects.
   - `glass_harmonic`: Pure additive/FM partials with bell-like inharmonic decay for microscopic, optical, or crystalline subjects.
   - `percussive_clockwork`: Crisp filtered impulse ticks, marimba/woodblock modal resonators, and subtle tempo-locked grids (`base_bpm`).
   - `wind_granular`: Dual-formant bandpassed pink noise + slow harmonic swells for earth, climate, historical, or atmospheric subjects.
   - `bowed_string`: Sawtooth through a narrow resonant band-pass with a slow (`1–2 s`) attack and gentle vibrato.
   - `metal_bar`: Sine modes at ratios `1 : 2.4 : 5.9 : 9.0` with long decays and sparse soft strikes.

## Step 2: 3-Layer Synthesis Architecture

1. **Layer A — Harmonic Continuity Bed (Macro)**
   - Evolve chord voicings across acts around each act's `chord_root` and `mood` (never locking every essay to the same progression).
   - Modulate filter cutoff (`180 Hz – 1800 Hz`) smoothly using interpolated `density` from `04_telemetry.jsonl`.
   - Crossfade smoothly over `2.0–3.5s` across act transitions.
   - **Ending.** The last act realizes `timeline.closing_type`:

     | closing | score |
     | --- | --- |
     | `resolve` | Consonant open chord (root, fifth, octave) held, then silence. |
     | `unresolved` | Suspended chord (second or fourth in place of the third) that never resolves; fade on that tone. |
     | `reversal` | The first act's chord returns, transposed a fourth or recolored by the final mood. |
     | `fade_out` | Voices drop out one at a time until a single partial remains, then silence. |
     | `hard_cut` | Everything stops together on the final frame (declicked), followed by room silence. |
     | `tally` | One soft tone per unit the film counted at the end, then silence. |

2. **Layer B — Telemetry Events & Script Cues (Meso Sync)**
   - Scan both `events[]` and `audio_cues[]` in `04_telemetry.jsonl` at `sample_idx = int(frame / fps * sample_rate)`, synthesizing each trigger using the active `timbre_family` and `scale_mode`. This is the complete vocabulary; the composer and script may use nothing else:
     - `calm_entry`: Gentle harmonic swell (`1.8s`).
     - `pulse_tick`: Crisp `10–18ms` bandpassed transient aligned to `pitch_hint`; auto-thin or compress gain above `20/sec` so dense bursts stay clean.
     - `tension_rise`: Soft filtered noise/harmonic lift (`1.2–2.0s`, capped `<= -12 dB` below the bed and low-passed below `2.2 kHz` so it never sounds siren-like).
     - `state_shift`: Stereo-panned tonal shift (`1.0–1.5s`).
     - `converge`: Consonant interval shimmer (`1.4s`).
     - `diverge`: Subtle detuned widening interval (`1.4s`).
     - `burst`: Short filtered noise + transient cluster (`0.5s`).
     - `impact_drop`: Deep sub-bass pitch drop (`95 Hz → 38 Hz` over `1.0s`).
     - `swell_peak`: Full harmonic chord bloom (`2.5s`) fading smoothly.
     - `quiet_breath`: Gentle low-pass dip / decay into near-silence.
     - `act_transition`: Subtle structural chime marking chapter change.
   - An unrecognized cue must never crash the script: print a warning, play a plain `pulse_tick`, and carry on.

3. **Layer C — Continuous Data Sonification (Micro Sync)**
   - Quantize `pitch_hint` (`0.0–1.0`) onto the active `scale_mode` pitch lattice.
   - Trigger sparse, velocity-scaled micro-notes/ripples driven by `energy` and panned across stereo via `centroid_x` (`theta = (centroid_x + 1.0) * pi / 4`, `L = cos(theta)`, `R = sin(theta)`).

## DSP & Headroom Guardrails

- Apply `>= 5ms` cosine fade-in/fade-out envelopes on every triggered voice to prevent clicks (`>= 150ms` attack/release on risers/swells).
- If `timeline.mode == "narrated"`, gently carve `-2.5 dB` around `900 Hz – 2.5 kHz` on the harmonic bed so speech sits cleanly above the score.
- High-pass non-bass layers at `85 Hz`.
- Peak-normalize `audio/score.wav` to `-3.0 dBFS` and assert `np.isfinite(audio).all()` before writing.

## Self-check

Print a short table of every cue name found in the telemetry and how many voices were scheduled. Any cue the script requested that never fired, or any cue that fired unhandled, means a contract problem upstream; report it instead of hiding it.

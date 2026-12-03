---
name: essay-narrative-architect
description: Designs a topic-native narrative blueprint, bespoke act structure, aphoristic voiceover script, sonic palette, and epistemically honest footnotes for any subject in a Telemetry-Noir documentary style. Use when turning any topic into an audiovisual essay script.
---

# Essay Narrative Architect

Transform any input topic `[T]` into `01_blueprint.json` and `02_script.json`. Write taut, visual-first documentary prose with zero conversational filler—while letting the subject matter itself dictate the structure, metaphors, pacing, and visual models.

## Anti-Template Rule (Critical)

Never force unrelated topics into a predetermined plot, fixed act names, or borrowed mathematical clichés.
- **Do NOT** default to "a point in a void", polygon-doubling limits, Mandelbrot zooms, stereographic spheres, or "we are the loop" endings unless the user's topic literally concerns geometry, fractals, or dynamical systems.
- **Do** invent chapter titles, telemetry variables, visual metaphors, and sound palettes directly from the mechanics, history, or phenomena of `[T]`.

## Step 1: Select a Topic-Native Narrative Strategy (`01_blueprint.json`)

Choose the structural archetype that best fits `[T]` (or compose a custom `3–7` act progression):

1. **Causal Cascade:** Trigger $\to$ Propagation $\to$ Bottleneck / Feedback $\to$ Macro Consequence $\to$ Lever / Mitigation *(e.g., supply chain shocks, autoimmune flare-ups, structural fatigue)*.
2. **Scale & Emergence:** Micro Agent $\to$ Local Interaction $\to$ Emergent Pattern $\to$ Boundary Constraint $\to$ System Redesign *(e.g., urban traffic jams, murmurations, antibiotic resistance)*.
3. **Mystery & Falsification:** Observed Anomaly $\to$ Early Hypothesis $\to$ Counter-Evidence $\to$ Revised Mechanism $\to$ Open Frontier *(e.g., Bronze Age collapse, rogue waves, sleep consolidation)*.
4. **Phase Transition & Evolution:** Baseline Equilibrium $\to$ Rising Stress $\to$ Tipping Point $\to$ New Regime *(e.g., printing press adoption, coral bleaching, transistor scaling)*.
5. **Contrast & Trade-Off:** Model A $\to$ Model B $\to$ Stress-Test Collision $\to$ Synthesis *(e.g., centralized vs. mesh grids, AC vs. DC, markets vs. central planning)*.

Define `01_blueprint.json`:

```json
{
  "title": "<CONCISE ESSAY TITLE>",
  "subtitle": "<short framing line specific to the topic>",
  "topic": "<user topic>",
  "mode": "narrated",
  "target_duration_sec": 240,
  "narrative_archetype": "causal_cascade",
  "core_question": "<The central question or tension driving the essay>",
  "domain_mechanisms": [
    {
      "name": "<Mechanism or variable specific to [T]>",
      "role": "<What it explains or controls>",
      "telemetry_metrics": [
        {"label": "<HUD LABEL>", "unit": "<unit>", "range": [0, 100]}
      ]
    }
  ],
  "visual_language": {
    "primary_accent": "#6CE5E8",
    "secondary_accent": "#D49B54",
    "preferred_visual_families": ["discrete_network", "time_series_spectral"]
  },
  "sonic_palette": {
    "mood": "<e.g., taut_mechanical | contemplative_warm | brittle_crystalline | kinetic_pulse>",
    "root_note": "C2",
    "scale_mode": "dorian",
    "timbre_family": "plucked_karplus",
    "base_bpm": 84
  }
}
```

Choose `sonic_palette` authentically for `[T]`:
- `scale_mode`: `dorian`, `minor_pentatonic`, `lydian`, `phrygian`, `just_intonation`, or `whole_tone`.
- `timbre_family`: `warm_analog_pad`, `plucked_karplus`, `glass_harmonic`, `percussive_clockwork`, or `wind_granular`.
- `primary_accent` / `secondary_accent`: Pick 2–3 colors from `#FFF4DC`, `#D49B54`, `#6CE5E8`, `#B689FF`, `#FF7AA8`, `#7CE38B`, `#FF9B6A` that contrast cleanly against `#07080B`.

## Step 2: Author the Script (`02_script.json`)

Build `3–7` acts (`act_0` through `act_{N-1}`) with topic-native `hud_chapter_label` values (e.g., `01 : THE BOTTLENECK`, `02 : LATENT HEAT`, `03 : COUNTER-EVIDENCE`).

### Writing & Pacing Rules
1. **Visual Lead-In Before Narration:** Give every beat `lead_in_sec` (`0.8–2.0s`) so the graphic transforms on screen *before* the voice explains it.
2. **Aphoristic Documentary Cadence:**
   - Average `6–14` words per sentence. Zero conversational filler (*"Today we'll explore..."*, *"In this video..."*).
   - Use short anchor statements (`2–5` words) followed by `hold_after_sec` (`1.2–2.8s`) after key turns.
   - Support silent breathing beats (`vo_text: ""`, `lead_in_sec: 0.0`, `hold_after_sec: 2.5–4.0`) for pure visual/audio transitions.
3. **Viewer-Facing Beat Headlines (Required in `silent_visual` Mode):**
   - Give beats a crisp `headline` (`2–6` words, e.g., `"FLOW HAS A CEILING."`) and optional `subheadline` (`<= 8` words) so the visual carries its takeaway cleanly even without voiceover (optional in `narrated` mode when voice carries the point).
4. **Shared System Thread & Transition Continuity:**
   - Carry one persistent core simulation, dataset, or spatial model across beats where possible (zooming in, projecting into phase space, slicing, or A/B testing that same system) rather than inventing unrelated slide graphics per beat.
   - Use `fade_from_black` only on `act_0_beat_01` (opening). Use `cross_dissolve`, `camera_pan`, `zoom_focus`, `split_wipe`, or `camera_pullback` between inner beats so the film flows without blackouts.
5. **Duration Budget Calibration:**
   - Estimate initial VO duration with `est_vo_sec = max(1.5, word_count / 2.3)` when `vo_text` is non-empty, else `0.0`.
   - Ensure total estimated runtime `sum(lead_in_sec + est_vo_sec + hold_after_sec)` lands within `±15%` of `target_duration_sec` in `01_blueprint.json`.
6. **Epistemic Honesty Rail:**
   - Attach a concise `footnote` (`<= 90` chars) and `epistemic_tag` to beats making empirical, historical, or comparative claims:
     - `verified`: Name + year/source (`"Framingham Heart Study cohort data, 1948–present"`).
     - `disputed`: Append `"— disputed"`.
     - `open_question`: Append `"— still an open question"`.
     - `analogy`: Append `"— structural analogy, not identity"`.
   - Leave `footnote: ""` on purely descriptive/observational beats.

### Output Schema (`02_script.json`)

Every beat must specify a `visual_model` (chosen from the 6 visual families in `telemetry-scene-composer`), concrete `visual_directive`, `telemetry_metrics` to show in the HUD, and a generic expressive `audio_cue`:

```json
{
  "title": "<ESSAY TITLE>",
  "subtitle": "<topic-specific subtitle>",
  "acts": [
    {
      "act_id": "act_0",
      "hud_chapter_label": "01 : <TOPIC-NATIVE CHAPTER>",
      "mood": "<act mood>",
      "chord_root": "C2",
      "beats": [
        {
          "beat_id": "act_0_beat_01",
          "visual_model": "discrete_network",
          "headline": "<CRISP VIEWER HEADLINE>",
          "subheadline": "<Optional 1-line framing subheadline>",
          "visual_directive": "<Exact spatial action, elements, camera motion, and parameter change>",
          "telemetry_metrics": ["ACTIVE_NODES", "THROUGHPUT"],
          "vo_text": "<Concise, domain-specific narration line.>",
          "lead_in_sec": 1.2,
          "hold_after_sec": 1.5,
          "footnote": "",
          "epistemic_tag": "verified",
          "transition_in": "fade_from_black",
          "audio_cue": "calm_entry"
        }
      ]
    }
  ]
}
```

Allowed `audio_cue` values:
`calm_entry`, `pulse_tick`, `tension_rise`, `state_shift`, `converge`, `diverge`, `burst`, `impact_drop`, `swell_peak`, `quiet_breath`.

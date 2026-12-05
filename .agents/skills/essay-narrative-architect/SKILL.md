---
name: essay-narrative-architect
description: Designs a topic-native narrative blueprint, bespoke act structure, aphoristic voiceover script, sonic palette, and epistemically honest footnotes for any subject in a Telemetry-Noir documentary style. Grounds the design in light research, lists the topic's obvious clichés to avoid, and ties every on-screen number to a real model or data. Use when turning any topic into an audiovisual essay script.
---

# Essay Narrative Architect

Transform any input topic `[T]` into `01_blueprint.json` and `02_script.json`. Write taut, visual-first documentary prose with zero conversational filler, while letting the subject matter itself dictate the structure, metaphors, pacing, and visual models.

Before starting, run `python ../essay-film-director/scripts/validate_workspace.py --show-ledger workspace/<slug>`. It lists what recent essays already used (archetypes, keys, accents, refrains). Choose differently.

## Anti-Template Rule (Critical)

Never force unrelated topics into a predetermined plot, fixed act names, or borrowed "profound" references.
- A famous idea belongs in the essay only if `[T]` is literally about it. Reaching for a celebrated reference to sound deep is the exact failure this pipeline was rebuilt to avoid; the validator keeps a blacklist and will reject it.
- Invent chapter titles, telemetry variables, visual metaphors, refrains, and sound palettes directly from the mechanics, history, or phenomena of `[T]`.
- Every value in the JSON templates below is a `<placeholder>`. Never copy a template value; choose each one for `[T]`.
- Test for genericity: *would this choice work unchanged in an essay on a different topic?* If yes, replace it.

## Step 0: Ground the topic (keep it light)

1. **Research.** If you have search or fetch tools, make 3-8 retrievals covering: how it actually works (find the **named model, equation, or method practitioners use**), real numbers with units, a dataset worth plotting, and one genuine controversy or open question. Open pages to read figures; do not rely on snippets. Record each as `sources[]` with `retrieved: true`, its real `url`, and an `evidence` line (what it supports).
2. **No tools?** Set `research_mode: "from_memory"` and leave `sources` empty. Everything you write is then unchecked: tag footnotes `unchecked`, never `verified`, and tell the user to verify before publishing. Never invent a source.
3. **Write the obvious set.** List 6-12 short terms (1-4 words each) for what a generic AI-made video on `[T]` would show, say, or cite, plus any celebrated references it might borrow. These are forbidden for this essay; the validator matches them literally, so write terms, not sentences.

## Step 1: Choose a topic-native strategy (`01_blueprint.json`)

Write **three** one-line candidate approaches in `archetype_candidates`, spanning at least two archetypes, then pick the best fit. (Or compose a custom `3-7` act progression and name it `custom:<name>`.)

1. `causal_cascade`: Trigger -> Propagation -> Bottleneck / Feedback -> Macro Consequence -> Lever. For systems with delayed or amplified effects.
2. `scale_emergence`: Micro Agent -> Local Interaction -> Emergent Pattern -> Boundary Constraint -> Redesign. For many small actors producing a large pattern.
3. `mystery_falsification`: Observed Anomaly -> Early Hypothesis -> Counter-Evidence -> Revised Mechanism -> Open Frontier. For topics defined by an unresolved puzzle.
4. `phase_transition`: Baseline Equilibrium -> Rising Stress -> Tipping Point -> New Regime. For topics with a before and an after.
5. `contrast_tradeoff`: Model A -> Model B -> Stress-Test Collision -> Synthesis. For competing designs or methods.
6. `anatomy`: Establish one real object -> dissect part by part -> add the parts back up as a ledger.
7. `relay_journey`: Follow one unit (a package, molecule, dollar, request) through the system until it exits.
8. `stress_test`: Nominal operation -> rising load -> first symptom -> failure -> aftermath.
9. `ledger_timeline`: Origin -> decisions as eras -> turning point -> present tally, with a running counter.
10. `counterfactual`: The world as it is -> remove one thing -> first ripple -> reorganization.
11. `census`: One instance -> ten -> a million; watch anecdote turn into statistics.

Pick by the topic's natural verb (cascade, dissect, follow, stress, count, compare, ask). Do not reuse an archetype from the last two runs.

Choose `closing_type` for the ending you have earned: `resolve`, `unresolved` (leave the best open question standing), `reversal`, `fade_out`, `hard_cut`, or `tally`. Do not default to a tidy resolution.

```json
{
  "title": "<CONCISE ESSAY TITLE>",
  "subtitle": "<short framing line specific to the topic>",
  "topic": "<user topic>",
  "slug": "<kebab-case>",
  "mode": "<narrated | silent_visual>",
  "target_duration_sec": "<number>",
  "research_mode": "<retrieved | from_memory>",
  "sources": [{"id": "s1", "title": "<>", "publisher": "<>", "url": "<real url>", "retrieved": true, "evidence": "<what it supports, <=120 chars>"}],
  "topic_native_terms": ["<terms insiders use>"],
  "obvious_set": ["<6-12 short clichés for this topic>"],
  "obvious_retained": [],
  "archetype_candidates": [{"archetype": "<id>", "one_line": "<approach>"}, {"archetype": "<id>", "one_line": "<>"}, {"archetype": "<id>", "one_line": "<>"}],
  "narrative_archetype": "<one of the three>",
  "closing_type": "<id>",
  "core_question": "<the central question or tension driving the essay>",
  "refrain": "<optional, <=6 words, from this topic's own vocabulary>",
  "domain_mechanisms": [{
    "id": "mech1", "name": "<mechanism or variable specific to [T]>", "role": "<what it explains or controls>",
    "fidelity": "<real_model | real_data | schematic | illustrative>",
    "model": "<the update rule or equation, or the dataset and how it is plotted>",
    "data_url": "<only for real_data>", "source_ids": ["s1"],
    "telemetry_metrics": [{"label": "<HUD LABEL>", "unit": "<unit>", "range": ["<lo>", "<hi>"]}]
  }],
  "visual_language": {"primary_accent": "<#RRGGBB>", "secondary_accent": "<#RRGGBB>", "preferred_visual_families": ["<family>", "<family>"]},
  "sonic_palette": {"mood": "<word>", "root_note": "<note+octave 1-4>", "scale_mode": "<mode>", "timbre_family": "<timbre>", "base_bpm": "<40-180>"}
}
```

**Fidelity ladder** (on-screen numbers must come from the mechanism's own model; prefer the highest rank):
- `real_model`: the model practitioners use, written out in `model` with parameters you can source.
- `real_data`: a real dataset, plotted. Needs a `data_url` the composer can download; if none is reachable, use `schematic`.
- `schematic`: a faithful toy model. The screen will show a SCHEMATIC badge.
- `illustrative`: a pure visual metaphor. Last resort (at most 25% of mechanisms); the screen will show an ILLUSTRATIVE badge.

Give each mechanism 2-4 `telemetry_metrics`; those become the HUD readouts, so they must be real quantities its `model` computes.

Choose `sonic_palette` and visuals authentically for `[T]`:
- `scale_mode`: `dorian`, `minor_pentatonic`, `major_pentatonic`, `lydian`, `phrygian`, `aeolian`, `mixolydian`, `harmonic_minor`, `just_intonation`, or `whole_tone`.
- `timbre_family`: `warm_analog_pad`, `plucked_karplus`, `glass_harmonic`, `percussive_clockwork`, `wind_granular`, `bowed_string`, or `metal_bar`.
- Accents: any colors with at least 5:1 contrast on `#07080B` and hues 30 degrees or more apart. A curated starting pool: `#D49B54`, `#6CE5E8`, `#B689FF`, `#FF7AA8`, `#7CE38B`, `#FF9B6A`, `#7AA8FF`, `#E8D36A`, `#4DE3B0`. Pick from the topic's own imagery (materials, instruments, light), not from habit; the validator rejects a pair identical to the previous run.
- `preferred_visual_families`: from the composer's families (`continuous_field`, `discrete_network`, `phase_trajectory`, `time_series_spectral`, `spatial_schematic`, `comparative_split`, `agent_swarm`, `flow_ledger`, `geo_map`).

## Step 2: Author the script (`02_script.json`)

Build `3-7` acts (`act_0` through `act_{N-1}`) with topic-native `hud_chapter_label` values numbered from `01` (so `act_0` is `01 : ...`). Name chapters with a noun from `[T]`, never an abstract role.

### Writing & pacing rules
1. **Visual lead-in before narration.** Give every beat `lead_in_sec` (`0.8-2.0 s`) so the graphic transforms on screen *before* the voice explains it.
2. **Aphoristic documentary cadence.**
   - Average `6-14` words per sentence. Zero conversational filler ("Today we'll explore...", "In this video...").
   - Use short anchor statements (`2-5` words) followed by `hold_after_sec` (`1.2-2.8 s`) after key turns, at least two per essay, in the topic's own words.
   - Support silent breathing beats (`vo_text: ""`, `lead_in_sec: 0.0`, `hold_after_sec: 2.5-4.0`) for pure visual/audio transitions.
3. **Viewer-facing beat headlines (required in `silent_visual` mode).** Give beats a crisp `headline` (`2-6` words) and optional `subheadline` (`<= 8` words) so the visual carries its takeaway without voiceover. In `silent_visual` mode every `vo_text` is empty.
4. **Shared system thread and transition continuity.**
   - Carry one persistent core simulation, dataset, or spatial model across beats where possible (zooming in, slicing, A/B testing the same system), but vary the `visual_model` lens so the film uses at least three families.
   - Use `fade_from_black` only on `act_0_beat_01`. Between inner beats use `cross_dissolve`, `camera_pan`, `zoom_focus`, `split_wipe`, `camera_pullback`, `match_cut`, or `time_scrub`, and keep one on-screen element constant across each cut.
5. **Duration budget.** Estimate VO as `est_vo_sec = max(1.5, word_count / 2.3)` when `vo_text` is non-empty, else `0.0`. Total `sum(lead_in_sec + est_vo_sec + hold_after_sec)` should land within `±15%` of `target_duration_sec`.
6. **Numbers are earned.** A figure in the VO either cites `source_ids` or is computed live by the mechanism (`computed_by_simulation: true`). Never invent statistics.
7. **Epistemic honesty rail.** Attach a concise `footnote` (`<= 90` chars) and `epistemic_tag` to beats making empirical, historical, or comparative claims. Leave `footnote: ""` and `epistemic_tag: ""` on purely descriptive beats. Required endings:
   - `verified`: Name + year/source. Allowed **only** when `source_ids` points at a retrieved source.
   - `unchecked`: recalled from memory; append `"— unchecked"`. Use this for any claim you did not retrieve.
   - `disputed`: append `"— disputed"`.
   - `open_question`: append `"— still an open question"`.
   - `analogy`: append `"— structural analogy, not identity"`. Use only when the research shows a real structural link, not a resemblance.
8. **Close as declared.** The last act realizes `closing_type`. If it is `unresolved`, end on the research's best open question, not a summary.

### Output schema (`02_script.json`)

Every beat names the `mechanism_id` it runs on, a `visual_model`, a concrete `visual_directive`, `telemetry_metrics` (labels defined by that mechanism), and an `audio_cue`:

```json
{
  "title": "<ESSAY TITLE>",
  "subtitle": "<topic-specific subtitle>",
  "acts": [{
    "act_id": "act_0",
    "hud_chapter_label": "01 : <TOPIC-NATIVE CHAPTER>",
    "mood": "<act mood>",
    "chord_root": "<note in the essay's scale>",
    "beats": [{
      "beat_id": "act_0_beat_01",
      "mechanism_id": "<id from domain_mechanisms>",
      "visual_model": "<family>",
      "headline": "<CRISP VIEWER HEADLINE>",
      "subheadline": "<optional 1-line framing>",
      "visual_directive": "<exact spatial action, elements, camera motion, and parameter change>",
      "telemetry_metrics": ["<LABEL from the mechanism>"],
      "vo_text": "<concise, domain-specific narration line>",
      "lead_in_sec": "<0.8-2.0>",
      "hold_after_sec": "<0.4-2.8>",
      "footnote": "",
      "epistemic_tag": "",
      "source_ids": [],
      "computed_by_simulation": false,
      "transition_in": "<fade_from_black on the first beat only, else another transition>",
      "audio_cue": "<cue>"
    }]
  }]
}
```

Allowed `audio_cue` values (every one has a defined sound in `procedural-sonifier`):
`calm_entry`, `pulse_tick`, `tension_rise`, `state_shift`, `converge`, `diverge`, `burst`, `impact_drop`, `swell_peak`, `quiet_breath`.

## Gate and self-audit

Run `python ../essay-film-director/scripts/validate_workspace.py workspace/<slug> --stage blueprint` after the blueprint and `--stage script` after the script. Fix every ERROR in the artifact; never edit the validator or the blacklist.

Before handing off, ask of each chapter, mechanism, analogy, and anchor line: *what in my research produced this?* If you cannot point to something, it came from habit; replace it. Then give the user a three-line summary: the approach you chose, the two you set aside, and why.

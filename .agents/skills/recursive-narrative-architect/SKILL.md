---
name: recursive-narrative-architect
description: Deconstructs any topic into a 6-variable domain map, a 7-act recursive audiovisual essay script, aphoristic voiceover lines, and epistemically honest footnotes. Use when designing scripts or narrative arcs in the style of "The Point at Infinity".
---

# Recursive Narrative Architect

Transform any input topic `[T]` into `01_blueprint.json` and `02_script.json`. Never write linear "PowerPoint explainer" prose; build a recursive arc that starts with one unit, repeats one rule, hits an infinite or chaotic edge, flips the coordinate frame, and closes back on the observer.

## Step 1: Build the Domain Translation Map (`01_blueprint.json`)

Map `[T]` onto the 6 structural variables before drafting narration:

```json
{
  "title": "THE POINT AT INFINITY",
  "triad_subtitle": "a loop · a universe · a mind",
  "topic": "<user topic>",
  "target_duration_sec": 300,
  "domain_variables": {
    "atomic_primitive": {
      "concept": "Irreducible 0D starting unit of [T]",
      "visual_metaphor": "Single warm glowing point in obsidian void"
    },
    "generative_loop": {
      "rule_name": "Short name of the core operation",
      "formula_or_pseudocode": "x_{n+1} = f(x_n)",
      "pivotal_word": "again."
    },
    "scale_failure_or_limit": {
      "concept": "Where iterating fast breaks linear prediction",
      "examples": ["Divergence", "Undecidability", "Long-tail spike"]
    },
    "boundary_phenomenon": {
      "concept": "Fractal/critical edge separating stability from runaway",
      "parameter_swept": "Control parameter c or threshold"
    },
    "topological_inversion": {
      "concept": "Coordinate change that turns unbounded space into a closed whole",
      "transform": "e.g., stereographic projection, embedding manifold, phase fold"
    },
    "cross_scale_isomorphisms": [
      {"domain": "Physics / Math", "pattern": "...", "epistemic_tag": "verified"},
      {"domain": "Biology / Cognition", "pattern": "...", "epistemic_tag": "parallel"}
    ],
    "reflexive_closure": {
      "concept": "How observing or participating in [T] completes the loop"
    }
  }
}
```

## Step 2: Author the 7-Act Script (`02_script.json`)

Every script must implement all 7 acts in order:

- **Act 0 (`act_0` / `00 : THE POINT`):** Isolate `atomic_primitive` in darkness. Highlight what cannot be measured without reference. Reveal title + `triad_subtitle`.
- **Act 1 (`act_1` / `01 : THE LOOP`):** Run `generative_loop` once to close a cycle. Then:
  1. Bound a limit via doubling/refinement.
  2. Tilt/unroll the loop across time into a wave.
  3. Stack or couple multiple loops (Fourier synthesis / coupled matrix / detuned resonance).
- **Act 2 (`act_2` / `02 : THE MACHINE`):** Show the rule running at algorithmic scale. Contrast predictable halting regimes with chaotic/unproven paths (`scale_failure_or_limit`).
- **Act 3 (`act_3` / `03 : THE BOUNDARY`):** Sweep `parameter_swept` across 2D space, color by escape/convergence time, and zoom deep into `boundary_phenomenon` until self-similarity emerges.
- **Act 4 (`act_4` / `04 : THE INVERSION`):** Apply `topological_inversion` (wrap plane onto sphere / lift into higher dimension) so infinity or the far boundary connects cleanly back through a single point.
- **Act 5 (`act_5` / `05 : THE MIRROR`):** Connect micro and macro patterns via `cross_scale_isomorphisms`. Frame objects as recurring *processes, not static things*.
- **Act 6 (`act_6` / `06 : THE RETURN`):** Turn the geometry back on the observer (`reflexive_closure`), invert inside/outside, rapidly echo motifs from Acts 1–5, and return visually and verbally to Frame 0.

## Step 3: Rhetorical & Epistemic Rules

1. **Aphoristic Cadence:**
   - Average `6–12` words per sentence. Zero conversational filler ("Today we will learn...").
   - Present the visual transformation (`lead_in_sec`: `0.8–2.0s`) *before* speaking its rule.
   - Anchor pivotal insights in isolated 1–3 word lines followed by `hold_after_sec`: `1.5–3.0s`.
   - Estimate initial VO duration using `len(words) / 2.2` seconds (minimum `1.5s` when `vo_text` is non-empty).
2. **Epistemic Honesty Rail:**
   - Attach a concise `footnote` and `epistemic_tag` to beats making empirical, historical, or cross-domain claims:
     - `verified`: Name + year/source (`"Stereographic projection: Hipparchus, ~150 BC"`).
     - `disputed`: Append `"— disputed"`.
     - `open_question`: Append `"— still an open question"`.
     - `parallel`: Append `"— a parallel, not a proof"`.

## Output Schema (`02_script.json`)

```json
{
  "title": "ESSAY TITLE",
  "triad_subtitle": "part one · part two · part three",
  "acts": [
    {
      "act_id": "act_0",
      "hud_chapter_label": "00 : THE POINT",
      "chord_root": "D2",
      "beats": [
        {
          "beat_id": "act_0_beat_01",
          "simulation_model": "origin_point",
          "visual_directive": "Single warm point pulsing in void; subtle concentric reticle rings.",
          "vo_text": "This is a point.",
          "lead_in_sec": 1.8,
          "hold_after_sec": 1.6,
          "footnote": "",
          "epistemic_tag": "verified",
          "transition_in": "fade_from_black",
          "audio_cue": "warm_drone_entry"
        }
      ]
    }
  ]
}
```
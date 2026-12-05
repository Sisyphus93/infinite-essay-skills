# Infinite Essay Skills

A set of five composable [Agent Skills](https://agents.md) that turn **any topic** into a deterministic, code-computed audiovisual essay in a crisp **Telemetry-Noir** documentary aesthetic: a topic-native multi-act script grounded in research, procedural visuals driven by each topic's own model or data, a 4-corner live HUD, a synthesized score driven by telemetry, and a final muxed MP4.

## Design Philosophy: Style, Not a Fixed Plot

The visual craft, aphoristic pacing, epistemic citation rail, and single-clock AV synchronization stay consistent across essays, while the narrative structure, chapter labels, mechanisms, and musical palette adapt completely to the subject matter. Three layers, kept apart:

| Layer | What it is |
| --- | --- |
| **Locked style** | Void background, neutral ink, 4-corner HUD, mono type, bloom, citation rail, aphoristic cadence, score texture. Identical every run. |
| **Flexible structure** | One of 11 narrative archetypes (or a custom one), 3-7 acts, and a closing type. Chosen per topic and different from recent runs. |
| **Generated content** | Chapters, models, datasets, references, refrain, accents, key, timbre. Derived from research on the topic. Never reused. |

## The Skills

| Skill | Role |
| --- | --- |
| `essay-film-director` | Showrunner. Initializes the workspace, runs the four production skills in order, and enforces quality gates. Owns `scripts/validate_workspace.py` and `references/canon_blacklist.json`. |
| `essay-narrative-architect` | Grounds the topic (light research + a list of its obvious clichés), picks a topic-native archetype from three candidates, writes the mechanisms and a 3-7 act script, and tags empirical claims honestly. |
| `telemetry-scene-composer` | Builds a deterministic Python renderer with time-invariant choreography, resolution-independent HUD, mechanism-driven visuals, and per-frame telemetry. |
| `procedural-sonifier` | Synthesizes a topic-adapted score and data sonification from the timeline and telemetry logs; the ending follows the essay's closing type. |
| `code-film-assembler` | Locks VO timing (or runs score-only), renders frames in parallel, masters to `-16 LUFS` in two passes, muxes the MP4, runs QA, and records the run. |

## Pipeline

```text
topic
  └─ essay-narrative-architect   → 01_blueprint.json, 02_script.json        gate: --stage blueprint / script
       └─ telemetry-scene-composer  → 03_timeline.json, render_frames.py, 04_telemetry.jsonl, preview/   gate: --stage timeline / telemetry
            └─ procedural-sonifier     → synthesize_audio.py, audio/score.wav
                 └─ code-film-assembler   → vo.wav (optional), frames/, final_essay.mp4, qa_report.md   gate: --stage leak, then --record
```

Every visual frame, HUD readout, narration beat, and sound trigger shares one master clock: `03_timeline.json`.

## What the validator checks

`scripts/validate_workspace.py` (standard library only) checks structure *and* content:

- **Structure:** schema and enums, frame contiguity, preserved metadata, telemetry ranges, event vocabulary, duration budget, silent-mode headlines.
- **Honesty:** `research_mode` is `retrieved` (real URLs, evidence lines) or an honest `from_memory`. `verified` footnotes need a retrieved source; recalled claims must be tagged `unchecked`. Every HUD metric must belong to a mechanism with a stated model, and purely illustrative visuals are capped at 25%.
- **Originality:** a blacklist of default "profound essay" references and leftovers from the original film (waived only when the topic is genuinely about them); the topic's own obvious-ideas list written in the blueprint; chapter labels and refrains.
- **Cross-run memory:** `workspace/_ledger.jsonl` remembers each essay's archetype, key, refrain, accents, timbre and visual families, and the next blueprint must differ. The original film is permanently the first entry. Use `--no-novelty` for a deliberate series.

```bash
V=.agents/skills/essay-film-director/scripts/validate_workspace.py
python $V --show-ledger workspace/<slug>        # what earlier runs used
python $V workspace/<slug> --stage blueprint    # also: script | timeline | telemetry | leak | all
python $V workspace/<slug> --record             # after QA passes
```

The blacklist and validator belong to you. The skills tell agents not to edit them.

## Prerequisites

- **Python 3.11+**
- **FFmpeg** (with `ffprobe`) on `PATH`, used for mixing, muxing, and QA loudness checks
- **Cairo** system libraries for `pycairo` (optional; Pillow works standalone) (e.g. `libcairo2-dev pkg-config` on Debian/Ubuntu, `cairo` via Homebrew on macOS)
- A **TTS engine** for narration (optional). Supports Kokoro, Piper, ElevenLabs, OpenAI TTS, user-supplied stems, or score-only silent visual essays.
- A **web search/fetch tool** for your agent (strongly recommended). Without one, research is `from_memory` and every footnote is `unchecked`.
- **Fonts** (optional): JetBrains Mono, IBM Plex Mono, Space Grotesk, Inter, Cormorant Garamond. Falls back cleanly to DejaVu fonts.

### Install system dependencies

```bash
# Debian / Ubuntu
sudo apt-get update
sudo apt-get install -y python3 python3-venv ffmpeg libcairo2-dev pkg-config

# macOS (Homebrew)
brew install python ffmpeg cairo pkg-config
```

### Install Python dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Installation

Copy or symlink `.agents/skills/*` into your agent's skills directory. Keep the skills side by side: they call each other's scripts by relative path.

```bash
# Generic / OpenCode (~/.agents/skills/)
mkdir -p ~/.agents/skills
ln -s "$PWD/.agents/skills/"* ~/.agents/skills/

# Claude Code (~/.claude/skills/)
mkdir -p ~/.claude/skills
ln -s "$PWD/.agents/skills/"* ~/.claude/skills/
```

**Upgrading:** `infinite-essay-director` was renamed `essay-film-director` (the old name primed agents toward infinity themes). Remove the stale link first, or both will trigger:

```bash
rm -f ~/.agents/skills/infinite-essay-director ~/.claude/skills/infinite-essay-director
```

## Usage

Ask your agent for any subject. Do not name a reference film in the prompt; the style is built in, and naming one invites the agent to import its content.

> Create a 4-minute procedural audiovisual essay explaining how a neighborhood bakery decides what to bake each morning.

> Create a 5-minute procedural documentary essay on how container shipping schedules are set, in draft mode first.

> Create a 3-minute silent visual essay on how a river changes its course.

For rapid iteration, request **draft mode** (`1280×720 @ 30 fps`); for delivery, **final mode** (`1920×1080 @ 60 fps`, or 4K on request).

## Tests

```bash
python3 tests/run_tests.py
```

Runs a complete worked example (`tests/fixtures/clean`, a short essay on a non-mathematical topic) through every validator stage, then re-introduces each known failure mode (a previous film's content leaking into an unrelated topic, memory-sourced "verified" footnotes, retired audio cues, repeated runs, broken timelines, non-ASCII text) and checks the right check fires. These tests cover the validator and the contracts between skills. They do not render video.

## If essays still feel similar

1. `python $V --show-ledger workspace/<slug>`: compare archetype, key and palette across recent runs.
2. Check `research_mode`. `from_memory` leans on the model's priors, which is where repeated references come from. Give the agent a search tool or your own sources.
3. Open the blueprint's `obvious_set`. If it is short or vague, the validator has little to match. Ask for 6-12 short terms.
4. Add repeat offenders to `references/canon_blacklist.json`.

## Visual & Audio Inspiration

The Telemetry-Noir presentation style (minimal dark canvas, warm focal highlights, 4-corner live HUD, and code-computed audiovisual coupling) takes aesthetic inspiration from **[Ryan Allen's film](https://youtu.be/M_cSeqG8PEk)**, generalized here into a topic-agnostic production pipeline whose content layer is deliberately not derived from it.

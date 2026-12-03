# Infinite Essay Skills

A set of five composable [Agent Skills](https://agents.md) that turn **any topic** into a deterministic, code-computed audiovisual essay in a crisp **Telemetry-Noir** documentary aesthetic: a topic-native multi-act script, domain-authentic procedural visuals, a 4-corner live HUD, a synthesized score driven by telemetry, and a final muxed MP4.

## Design Philosophy: Style, Not a Fixed Plot

The visual craft, aphoristic pacing, epistemic citation rail, and single-clock AV synchronization stay consistent across essays—while the narrative structure, chapter labels, visual models, and musical palette adapt completely to the subject matter.

## The Skills

| Skill | Role |
| --- | --- |
| `infinite-essay-director` | Showrunner. Initializes the workspace, runs the four production skills in order, and enforces quality gates (includes `scripts/validate_workspace.py`). |
| `essay-narrative-architect` | Chooses a topic-native narrative archetype, writes a 3–7 act script with aphoristic narration, selects the sonic palette, and tags empirical claims honestly. |
| `telemetry-scene-composer` | Builds a deterministic Python/Cairo renderer (`render_frames.py`) with time-invariant choreography, 4-corner domain HUD, and per-frame telemetry. |
| `procedural-sonifier` | Synthesizes a topic-adapted ambient/rhythmic score and data sonification (`synthesize_audio.py`) from the timeline and telemetry logs. |
| `code-film-assembler` | Locks VO timing (or runs in score-only mode when no TTS is used), renders frames in parallel, masters to `-16 LUFS`, muxes the MP4, and runs QA. |

## Pipeline

```text
topic
  └─ essay-narrative-architect   → 01_blueprint.json, 02_script.json
       └─ telemetry-scene-composer  → 03_timeline.json, render_frames.py, 04_telemetry.jsonl, preview/
            └─ procedural-sonifier     → synthesize_audio.py, audio/score.wav
                 └─ code-film-assembler   → audio/vo.wav (optional), frames/, final_essay.mp4, qa_report.md
```

Every visual frame, HUD readout, narration beat, and sound trigger shares one master clock: `03_timeline.json`.

## Prerequisites

- **Python 3.11+**
- **FFmpeg** (with `ffprobe`) on `PATH` — used for mixing, muxing, and QA loudness checks
- **Cairo** system libraries for `pycairo` (e.g. `libcairo2-dev pkg-config` on Debian/Ubuntu, `cairo` via Homebrew on macOS)
- A **TTS engine** for narration (optional). Supports Kokoro, Piper, ElevenLabs, OpenAI TTS, user-supplied stems, or score-only silent visual essays.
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

Copy or symlink `.agents/skills/*` into your agent's skills directory:

```bash
# Generic / OpenCode (~/.agents/skills/)
mkdir -p ~/.agents/skills
ln -s "$PWD/.agents/skills/"* ~/.agents/skills/

# Claude Code (~/.claude/skills/)
mkdir -p ~/.claude/skills
ln -s "$PWD/.agents/skills/"* ~/.claude/skills/
```

## Usage

Ask your agent for any subject:

> Create a 4-minute Telemetry-Noir procedural audiovisual essay explaining why phantom traffic jams form on highways.

> Create a 5-minute procedural documentary essay on how coral reefs bleach under thermal stress, in draft mode first.

> Create a 3-minute silent visual essay on how CRISPR-Cas9 locates and edits target DNA sequences.

For rapid iteration, request **draft mode** (`1280×720 @ 30 fps`); for delivery, **final mode** (`1920×1080 @ 60 fps`, or 4K on request).

## Visual & Audio Inspiration

The Telemetry-Noir presentation style (minimal dark canvas, warm focal highlights, 4-corner live HUD, and code-computed audiovisual coupling) takes aesthetic inspiration from **[Ryan Allen's film](https://youtu.be/M_cSeqG8PEk)**, generalized here into a topic-agnostic production pipeline.

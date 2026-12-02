# Infinite Essay Skills

A set of five composable [Agent Skills](https://agents.md) that turn any topic into a deterministic, code-computed audiovisual essay: a recursive 7-act script, real mathematical simulations, a live Telemetry-Noir HUD, a synthesized ambient score with data sonification, and a final muxed MP4.

These skills are modeled on — and deeply indebted to — **[*The Point at Infinity* by Ryan Allen](https://www.youtube.com/watch?v=0jHsq36_NTU)**. That film's recursive structure, aphoristic narration, telemetry HUD, and "one loop, one universe, one mind" arc are the structural and aesthetic inspiration for this pipeline. This repository is an independent, unaffiliated implementation of those ideas as reusable agent instructions.

## The Skills

| Skill | Role |
| --- | --- |
| `infinite-essay-director` | Showrunner. Initializes the workspace, runs the four production skills in order, and enforces the quality gates. |
| `recursive-narrative-architect` | Maps a topic onto 6 structural variables and writes the 7-act script with epistemic footnotes. |
| `telemetry-scene-composer` | Builds a deterministic Python/WebGL renderer with a 4-corner HUD, real solvers, and per-frame telemetry. |
| `procedural-sonifier` | Synthesizes the score and data sonification in pure code from the timeline and telemetry logs. |
| `code-film-assembler` | Locks VO timing, renders frames in parallel, mixes to broadcast loudness, muxes the MP4, and runs QA. |

## Pipeline

```
topic
  └─ recursive-narrative-architect   → 01_blueprint.json, 02_script.json
       └─ telemetry-scene-composer   → 03_timeline.json, render_frames.py, 04_telemetry.jsonl, preview/
            └─ procedural-sonifier   → synthesize_audio.py, audio/score.wav
                 └─ code-film-assembler → audio/vo.wav, frames/, final_essay.mp4, qa_report.md
```

Every visual frame, HUD readout, narration beat, and sound is driven by one master clock: `03_timeline.json`.

## Prerequisites

- **Python 3.11+**
- **FFmpeg** (with `ffprobe`) on `PATH` — used for mixing, muxing, and QA loudness checks
- **Cairo** system libraries for `pycairo` (e.g. `libcairo2-dev pkg-config` on Debian/Ubuntu, `cairo` via Homebrew on macOS)
- A **TTS engine** for narration (optional). The assembler can use Kokoro, Piper, ElevenLabs, OpenAI TTS, or your own pre-recorded stems.
- **Fonts** (optional): JetBrains Mono, IBM Plex Mono, Space Grotesk, Inter, Cormorant Garamond. The skills fall back to DejaVu fonts automatically.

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

Agent Skills live in a per-user skills directory. Copy or symlink the skill folders into the directory used by your agent.

### OpenCode / generic agents (`~/.agents/skills/`)

```bash
mkdir -p ~/.agents/skills
cp -R .agents/skills/* ~/.agents/skills/
```

### Claude Code (`~/.claude/skills/`)

```bash
mkdir -p ~/.claude/skills
cp -R .agents/skills/* ~/.claude/skills/
```

To keep a single source of truth, symlink instead of copying:

```bash
ln -s "$PWD/.agents/skills/"* ~/.agents/skills/
```

Each skill is a folder containing a `SKILL.md` with YAML front matter (`name`, `description`). Agents discover them automatically once they are in the skills directory.

## Usage

Ask your agent for the outcome, not the internals:

> Create a 5-minute procedural audiovisual essay about the Collatz conjecture in the style of *The Point at Infinity*.

The `infinite-essay-director` skill will select the pipeline, create `workspace/<topic-slug>/`, and advance through each gate. For quicker iteration, request draft mode (1280×720 @ 30 fps); for delivery, final mode (1920×1080 @ 60 fps, or 4K on request).

Generated artifacts are written under `workspace/` and are intentionally git-ignored.

## Repository Layout

```
.
├── .agents/skills/
│   ├── infinite-essay-director/SKILL.md
│   ├── recursive-narrative-architect/SKILL.md
│   ├── telemetry-scene-composer/SKILL.md
│   ├── procedural-sonifier/SKILL.md
│   └── code-film-assembler/SKILL.md
├── .gitignore
├── requirements.txt
└── README.md
```

## Notes on Output

- Renders are deterministic: the same timeline, code, and seed produce the same frames.
- Telemetry (`04_telemetry.jsonl`) is the contract between visuals and audio.
- QA targets: A/V drift `< 0.05 s`, integrated loudness `-16 LUFS ± 1.0`, true peak `≤ -1.0 dBTP`.

## Credit

Structural and aesthetic inspiration: **[*The Point at Infinity*](https://www.youtube.com/watch?v=0jHsq36_NTU) by Ryan Allen**. Please watch the original film. These skills are an homage and a toolkit, not a substitute for it.

# Fonts

Bundled so the Fibonacci-spine film renders with its intended typography on any machine.
`render_frames.py` discovers these paths first and falls back to DejaVu (present on most Linux systems),
then to Pillow's default bitmap font, so a missing font never crashes a render.

| File | Role in the film |
| --- | --- |
| `JetBrainsMono-{Regular,Medium,Bold,Light}.ttf` | HUD, telemetry, formulas, citation rail |
| `SpaceGrotesk-{Bold,Medium,Regular,Light}.ttf` | chapter headlines, numerals, end card |

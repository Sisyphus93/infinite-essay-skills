#!/usr/bin/env python3
"""Validate workspace artifacts across the Infinite Essay Skills pipeline.

Usage:
  python validate_workspace.py <workspace_dir> [--stage blueprint|script|timeline|telemetry|all]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

VALID_EPISTEMIC_TAGS = {"verified", "disputed", "open_question", "analogy"}
VALID_SCALE_MODES = {
    "dorian",
    "minor_pentatonic",
    "lydian",
    "phrygian",
    "just_intonation",
    "whole_tone",
}
VALID_TIMBRE_FAMILIES = {
    "warm_analog_pad",
    "plucked_karplus",
    "glass_harmonic",
    "percussive_clockwork",
    "wind_granular",
}
VALID_VISUAL_MODELS = {
    "continuous_field",
    "discrete_network",
    "phase_trajectory",
    "time_series_spectral",
    "spatial_schematic",
    "comparative_split",
}
VALID_AUDIO_CUES = {
    "calm_entry",
    "pulse_tick",
    "tension_rise",
    "state_shift",
    "converge",
    "diverge",
    "burst",
    "impact_drop",
    "swell_peak",
    "quiet_breath",
}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_blueprint(ws: Path, errors: list[str], warnings: list[str]) -> dict | None:
    path = ws / "01_blueprint.json"
    if not path.exists():
        errors.append(f"Missing {path.name}")
        return None
    bp = load_json(path)
    for key in ("title", "topic", "target_duration_sec", "narrative_archetype", "sonic_palette"):
        if key not in bp:
            errors.append(f"01_blueprint.json missing required key: {key}")

    sonic = bp.get("sonic_palette", {})
    if sonic.get("scale_mode") not in VALID_SCALE_MODES:
        errors.append(f"Invalid sonic_palette.scale_mode: {sonic.get('scale_mode')}")
    if sonic.get("timbre_family") not in VALID_TIMBRE_FAMILIES:
        errors.append(f"Invalid sonic_palette.timbre_family: {sonic.get('timbre_family')}")
    if not bp.get("domain_mechanisms"):
        warnings.append("01_blueprint.json has empty domain_mechanisms")
    return bp


def validate_script(ws: Path, bp: dict | None, errors: list[str], warnings: list[str]) -> dict | None:
    path = ws / "02_script.json"
    if not path.exists():
        errors.append(f"Missing {path.name}")
        return None
    sc = load_json(path)
    acts = sc.get("acts", [])
    if not (3 <= len(acts) <= 7):
        warnings.append(f"02_script.json has {len(acts)} acts (recommended 3-7)")

    est_total = 0.0
    is_silent = bool(bp and bp.get("mode") == "silent_visual")
    beat_index = 0
    for act in acts:
        for beat in act.get("beats", []):
            bid = beat.get("beat_id", "<unknown>")
            if beat.get("visual_model") not in VALID_VISUAL_MODELS:
                errors.append(f"{bid}: invalid visual_model '{beat.get('visual_model')}'")
            if beat.get("audio_cue") not in VALID_AUDIO_CUES:
                errors.append(f"{bid}: invalid audio_cue '{beat.get('audio_cue')}'")
            tag = beat.get("epistemic_tag")
            if tag not in VALID_EPISTEMIC_TAGS:
                errors.append(f"{bid}: invalid epistemic_tag '{tag}'")
            footnote = beat.get("footnote", "")
            if len(footnote) > 90:
                warnings.append(f"{bid}: footnote exceeds 90 chars ({len(footnote)})")
            if not beat.get("telemetry_metrics"):
                warnings.append(f"{bid}: telemetry_metrics is empty")
            if is_silent and not (beat.get("headline") or "").strip():
                warnings.append(f"{bid}: silent_visual mode should include a concise viewer 'headline'")
            if beat_index > 0 and beat.get("transition_in") == "fade_from_black":
                warnings.append(f"{bid}: avoid mid-essay 'fade_from_black' (use cross_dissolve/pan)")

            vo_text = (beat.get("vo_text") or "").strip()
            est_vo = max(1.5, len(vo_text.split()) / 2.3) if vo_text else 0.0
            est_total += float(beat.get("lead_in_sec", 0.0)) + est_vo + float(beat.get("hold_after_sec", 0.0))
            beat_index += 1

    if bp and bp.get("target_duration_sec"):
        target = float(bp["target_duration_sec"])
        ratio = abs(est_total - target) / max(1.0, target)
        if ratio > 0.15:
            warnings.append(
                f"Estimated script duration {est_total:.1f}s differs from target {target:.1f}s by {ratio*100:.1f}%"
            )
    return sc


def validate_timeline(ws: Path, errors: list[str]) -> dict | None:
    path = ws / "03_timeline.json"
    if not path.exists():
        errors.append(f"Missing {path.name}")
        return None
    tl = load_json(path)
    for key in ("fps", "width", "height", "total_frames", "sonic_palette", "acts", "beats"):
        if key not in tl:
            errors.append(f"03_timeline.json missing required key: {key}")

    beats = tl.get("beats", [])
    acts = tl.get("acts", [])
    if not beats or not acts:
        errors.append("03_timeline.json acts/beats cannot be empty")
        return tl

    expected_start = 0
    for beat in beats:
        bid = beat.get("beat_id", "<unknown>")
        for req in ("audio_cue", "visual_model", "lead_in_sec", "hold_after_sec", "vo_start_frame", "vo_end_frame"):
            if req not in beat:
                errors.append(f"03_timeline.json beat {bid} missing preserved key: {req}")
        sf, ef = beat.get("start_frame", -1), beat.get("end_frame", -1)
        vsf, vef = beat.get("vo_start_frame", -1), beat.get("vo_end_frame", -1)
        if sf != expected_start:
            errors.append(f"{bid}: start_frame {sf} != expected {expected_start}")
        if not (sf <= vsf <= vef <= ef):
            errors.append(f"{bid}: invalid frame ordering ({sf}, {vsf}, {vef}, {ef})")
        expected_start = ef

    if expected_start != tl.get("total_frames"):
        errors.append(f"total_frames {tl.get('total_frames')} != last beat end_frame {expected_start}")
    return tl


def validate_telemetry(ws: Path, tl: dict | None, errors: list[str]) -> None:
    path = ws / "04_telemetry.jsonl"
    if not path.exists():
        errors.append(f"Missing {path.name}")
        return
    count = 0
    with path.open("r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("frame") != idx:
                errors.append(f"04_telemetry.jsonl line {idx}: frame={row.get('frame')} != {idx}")
                break
            for k in ("beat_progress", "energy", "density", "pitch_hint"):
                v = row.get(k)
                if not isinstance(v, (int, float)) or not math.isfinite(v) or not (0.0 <= v <= 1.0):
                    errors.append(f"04_telemetry.jsonl frame {idx}: {k}={v} outside [0, 1]")
                    break
            cx = row.get("centroid_x")
            if not isinstance(cx, (int, float)) or not math.isfinite(cx) or not (-1.0 <= cx <= 1.0):
                errors.append(f"04_telemetry.jsonl frame {idx}: centroid_x={cx} outside [-1, 1]")
                break
            if "audio_cues" not in row:
                errors.append(f"04_telemetry.jsonl frame {idx}: missing audio_cues field")
                break
            count += 1

    if tl and count != tl.get("total_frames"):
        errors.append(f"04_telemetry.jsonl row count {count} != timeline.total_frames {tl.get('total_frames')}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument(
        "--stage",
        choices=["blueprint", "script", "timeline", "telemetry", "all"],
        default="all",
    )
    args = parser.parse_args()

    ws = args.workspace
    errors: list[str] = []
    warnings: list[str] = []

    bp = validate_blueprint(ws, errors, warnings) if args.stage in ("blueprint", "script", "all") else None
    if args.stage in ("script", "all"):
        validate_script(ws, bp, errors, warnings)
    tl = validate_timeline(ws, errors) if args.stage in ("timeline", "telemetry", "all") else None
    if args.stage in ("telemetry", "all"):
        validate_telemetry(ws, tl, errors)

    for w in warnings:
        print(f"WARN: {w}", file=sys.stderr)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    if errors:
        return 1
    print("OK: workspace artifacts passed validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

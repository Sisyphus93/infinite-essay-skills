#!/usr/bin/env python3
"""Validate workspace artifacts across the Essay Skills pipeline (standard library only).

Structural checks (formats, enums, frame contiguity, telemetry contract) catch broken
pipelines. Content checks (provenance, banned defaults, the topic's own "obvious ideas",
fidelity badges, a cross-run ledger) catch the failure that structural checks cannot:
every essay quietly converging on the same references, keys, palettes and endings.

Usage:
  python validate_workspace.py <workspace_dir> [--stage blueprint|script|timeline|telemetry|leak|all]
                               [--ledger PATH] [--no-novelty]
  python validate_workspace.py <workspace_dir> --record      # after QA passes: remember this run
  python validate_workspace.py --show-ledger [--ledger PATH] # what earlier runs already used

Exit code 0 = pass (warnings allowed), 1 = errors. Agents must fix the artifact, never this
script or references/canon_blacklist.json.
"""

from __future__ import annotations

import argparse
import colorsys
import datetime as dt
import json
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

BLACKLIST_PATH = Path(__file__).resolve().parent.parent / "references" / "canon_blacklist.json"

# --------------------------------------------------------------------------- vocabularies
ARCHETYPES = {
    "causal_cascade", "scale_emergence", "mystery_falsification", "phase_transition",
    "contrast_tradeoff", "anatomy", "relay_journey", "stress_test", "ledger_timeline",
    "counterfactual", "census",
}
CLOSING_TYPES = {"resolve", "unresolved", "reversal", "fade_out", "hard_cut", "tally"}
VALID_EPISTEMIC_TAGS = {"verified", "unchecked", "disputed", "open_question", "analogy"}
TAG_SUFFIX = {
    "unchecked": "— unchecked",
    "disputed": "— disputed",
    "open_question": "— still an open question",
    "analogy": "— structural analogy, not identity",
}
VALID_SCALE_MODES = {
    "dorian", "minor_pentatonic", "major_pentatonic", "lydian", "phrygian", "aeolian",
    "mixolydian", "harmonic_minor", "just_intonation", "whole_tone",
}
VALID_TIMBRE_FAMILIES = {
    "warm_analog_pad", "plucked_karplus", "glass_harmonic", "percussive_clockwork",
    "wind_granular", "bowed_string", "metal_bar",
}
VALID_VISUAL_MODELS = {
    "continuous_field", "discrete_network", "phase_trajectory", "time_series_spectral",
    "spatial_schematic", "comparative_split", "agent_swarm", "flow_ledger", "geo_map",
}
VALID_AUDIO_CUES = {
    "calm_entry", "pulse_tick", "tension_rise", "state_shift", "converge", "diverge",
    "burst", "impact_drop", "swell_peak", "quiet_breath",
}
TELEMETRY_EVENTS = VALID_AUDIO_CUES | {"act_transition"}
VALID_TRANSITIONS = {
    "fade_from_black", "cross_dissolve", "camera_pan", "zoom_focus", "split_wipe",
    "camera_pullback", "match_cut", "time_scrub",
}
FIDELITY = {"real_model", "real_data", "schematic", "illustrative"}
BADGES = {"schematic": "SCHEMATIC", "illustrative": "ILLUSTRATIVE"}
BG_VOID = "#07080B"

# Signature of the film these skills were first derived from; permanently first in the
# ledger so even the very first new essay is pushed away from it.
BASELINE = {
    "slug": "__original_reference_film__", "topic": "(baseline)",
    "narrative_archetype": "recursive_zoom_return", "closing_type": "reversal",
    "root_note": "D2", "scale_mode": "dorian", "timbre_family": None,
    "primary_accent": None, "secondary_accent": None, "visual_families": [], "refrain": "again",
}


# --------------------------------------------------------------------------- context
class Ctx:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg): self.errors.append(msg)
    def warn(self, msg): self.warnings.append(msg)


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def safe_load(path: Path, ctx: Ctx):
    if not path.exists():
        ctx.error(f"Missing {path.name}")
        return None
    try:
        data = load_json(path)
    except json.JSONDecodeError as e:
        ctx.error(f"{path.name} is not valid JSON: {e}")
        return None
    if not isinstance(data, dict):
        ctx.error(f"{path.name} must contain a JSON object at the top level")
        return None
    return data


def num(ctx: Ctx, label: str, val, default=None):
    """Parse a number; a leftover '<placeholder>' string becomes a readable error, not a crash."""
    if isinstance(val, bool) or val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(val)
    except (TypeError, ValueError):
        ctx.error(f"{label} must be a number (got {val!r}); did a template placeholder survive?")
        return default


def dict_list(ctx: Ctx, label: str, val) -> list:
    """Return val if it is a list of objects; otherwise record one error and return []."""
    if not isinstance(val, list) or any(not isinstance(x, dict) for x in val):
        ctx.error(f"{label} must be a list of objects")
        return []
    return val


# --------------------------------------------------------------------------- text helpers
@lru_cache(maxsize=None)
def term_re(term: str) -> re.Pattern:
    pat = re.escape(term)
    if term[-1:].isalpha():
        pat += r"(?:s|es)?"
    return re.compile(r"(?<!\w)" + pat + r"(?!\w)", re.IGNORECASE)


def norm_phrase(s: str) -> str:
    return re.sub(r"[^\w\s]", "", (s or "").casefold()).strip()


def words(s: str) -> int:
    return len((s or "").split())  # Unicode-safe: whitespace tokens, not an ASCII regex


def iter_strings(obj, skip_keys=()):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in skip_keys:
                yield from iter_strings(v, skip_keys)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_strings(v, skip_keys)


@lru_cache(maxsize=1)
def blacklist() -> dict:
    return load_json(BLACKLIST_PATH)


def make_waiver(bp: dict):
    """A blacklisted term is allowed if it is in the user's topic, or declared native AND
    supported by the title/evidence of a source that was actually retrieved."""
    topic = (bp.get("topic") or "").casefold()
    support = ""
    if bp.get("research_mode") == "retrieved":
        support = " ".join(
            f"{s.get('title', '')} {s.get('evidence', '')}".casefold()
            for s in bp.get("sources", []) if isinstance(s, dict) and s.get("retrieved")
        )
    native = [n.casefold() for n in bp.get("topic_native_terms", []) if isinstance(n, str)]

    def waived(term: str) -> bool:
        t = term.casefold()
        return t in topic or any(t in n and n in support for n in native)

    return waived


def canon_hits(text: str, waived) -> list[tuple[str, str]]:
    bl, hits = blacklist(), []
    for cat, terms in bl["terms"].items():
        for term in terms:
            if term_re(term).search(text) and not waived(term):
                hits.append((cat, term))
    for term in bl.get("filler_phrases", []):
        if term_re(term).search(text):
            hits.append(("filler_phrases", term))
    for term in bl.get("identifiers", []):
        if term_re(term).search(text):
            hits.append(("identifiers", term))
    return hits


def report_canon(ctx: Ctx, label: str, data, waived, skip_keys=()):
    text = "\n".join(iter_strings(data, skip_keys))
    seen = set()
    for cat, term in canon_hits(text, waived):
        if term in seen:
            continue
        seen.add(term)
        if cat in ("filler_phrases", "identifiers"):
            ctx.error(f"{label}: '{term}' ({cat}) is never allowed; rewrite it.")
        else:
            ctx.error(
                f"{label}: '{term}' ({cat}) is a default reference, not native to this topic. "
                f"Replace it with something from your research of THIS topic. (If it truly belongs, "
                f"it must appear in topic_native_terms and in a retrieved source's title/evidence.)"
            )


def obvious_items(bp: dict) -> list[str]:
    items = [s for s in bp.get("obvious_set", []) if isinstance(s, str) and len(s.strip()) >= 4]
    retained = {r.get("item", "").casefold() for r in bp.get("obvious_retained", [])
                if isinstance(r, dict) and len(str(r.get("reason", ""))) >= 20}
    return [i for i in items if i.casefold() not in retained]


def report_obvious(ctx: Ctx, label: str, data, bp: dict, skip_keys=()):
    text = "\n".join(iter_strings(data, skip_keys))
    for item in obvious_items(bp):
        if term_re(item).search(text):
            ctx.error(f"{label}: uses '{item}', which the blueprint lists in obvious_set as the "
                      f"cliché for this topic. Replace it, or justify it in obvious_retained.")


# --------------------------------------------------------------------------- color helpers
def hex_ok(h) -> bool:
    return isinstance(h, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", h) is not None


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _lum(c):
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(h1, h2):
    a, b = _lum(_rgb(h1)), _lum(_rgb(h2))
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def hue(h):
    r, g, b = _rgb(h)
    return colorsys.rgb_to_hls(r, g, b)[0] * 360


def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


# --------------------------------------------------------------------------- ledger
def read_ledger(path: Path | None, skip_slug=None) -> list[dict]:
    entries = [BASELINE]
    if path and path.exists():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                print(f"WARN: ledger line {n} is not valid JSON; skipped", file=sys.stderr)
                continue
            if e.get("slug") != skip_slug:
                entries.append(e)
    return entries


def signature(bp: dict) -> dict:
    vl, sp = bp.get("visual_language", {}), bp.get("sonic_palette", {})
    return {
        "slug": bp.get("slug"), "topic": bp.get("topic"),
        "narrative_archetype": bp.get("narrative_archetype"), "closing_type": bp.get("closing_type"),
        "root_note": sp.get("root_note"), "scale_mode": sp.get("scale_mode"),
        "timbre_family": sp.get("timbre_family"),
        "primary_accent": (vl.get("primary_accent") or "").upper() or None,
        "secondary_accent": (vl.get("secondary_accent") or "").upper() or None,
        "visual_families": sorted(vl.get("preferred_visual_families", [])),
        "refrain": norm_phrase(bp.get("refrain", "")) or None,
    }


def check_novelty(ctx: Ctx, bp: dict, ledger_path: Path | None):
    prior = read_ledger(ledger_path, skip_slug=bp.get("slug"))
    sig, last = signature(bp), prior[-1]
    if sig["narrative_archetype"] in {e.get("narrative_archetype") for e in prior[-2:]}:
        ctx.error(f"novelty: archetype '{sig['narrative_archetype']}' was used in one of the last "
                  f"2 runs. Choose a different candidate (see --show-ledger).")
    if (sig["root_note"], sig["scale_mode"]) == (last.get("root_note"), last.get("scale_mode")):
        ctx.error(f"novelty: key {sig['root_note']} {sig['scale_mode']} matches the previous run.")
    if sig["refrain"] and sig["refrain"] in {e.get("refrain") for e in prior if e.get("refrain")}:
        ctx.error(f"novelty: refrain '{sig['refrain']}' was already used by an earlier run.")
    pair = {sig["primary_accent"], sig["secondary_accent"]}
    if None not in pair and pair == {last.get("primary_accent"), last.get("secondary_accent")}:
        ctx.error("novelty: accent pair is identical to the previous run; derive colors from this "
                  "topic's own imagery.")
    if sig["timbre_family"] and sig["timbre_family"] == last.get("timbre_family"):
        ctx.warn("novelty: same timbre_family as the previous run.")
    if sig["visual_families"] and sig["visual_families"] == last.get("visual_families"):
        ctx.warn("novelty: same preferred_visual_families as the previous run.")


# --------------------------------------------------------------------------- blueprint
BP_EXEMPT = ("obvious_set", "obvious_retained", "topic_native_terms", "sources")


def validate_blueprint(ws: Path, ctx: Ctx, ledger: Path | None, novelty: bool):
    bp = safe_load(ws / "01_blueprint.json", ctx)
    if bp is None:
        return None
    for key in ("title", "topic", "mode", "target_duration_sec", "research_mode", "narrative_archetype",
                "closing_type", "archetype_candidates", "domain_mechanisms", "obvious_set",
                "visual_language", "sonic_palette"):
        if key not in bp:
            ctx.error(f"01_blueprint.json missing required key: {key}")
    if ctx.errors:
        return bp
    for k, t in (("sources", list), ("topic_native_terms", list), ("obvious_set", list),
                 ("obvious_retained", list), ("archetype_candidates", list), ("domain_mechanisms", list),
                 ("visual_language", dict), ("sonic_palette", dict)):
        if k in bp and not isinstance(bp[k], t):
            ctx.error(f"{k} must be a {t.__name__}")
    if ctx.errors:
        return bp
    for k in ("sources", "archetype_candidates", "domain_mechanisms", "obvious_retained"):
        if k in bp:
            dict_list(ctx, k, bp[k])
    if any(not isinstance(x, str) for x in bp["obvious_set"] + bp.get("topic_native_terms", [])):
        ctx.error("obvious_set and topic_native_terms must be lists of strings")
    if num(ctx, "target_duration_sec", bp["target_duration_sec"], 0) <= 0 and not ctx.errors:
        ctx.error("target_duration_sec must be a positive number")
    if ctx.errors:
        return bp

    if bp["mode"] not in ("narrated", "silent_visual"):
        ctx.error(f"mode must be 'narrated' or 'silent_visual' (got '{bp['mode']}')")

    # --- research honesty
    mode, sources = bp["research_mode"], bp.get("sources", [])
    ids = {s.get("id") for s in sources if isinstance(s, dict)}
    if mode not in ("retrieved", "from_memory"):
        ctx.error("research_mode must be 'retrieved' or 'from_memory'")
    elif mode == "retrieved":
        if len(sources) < 3:
            ctx.error(f"research_mode=retrieved needs >=3 sources (have {len(sources)}); retrieve more, "
                      f"or declare research_mode=from_memory honestly.")
        for s in sources:
            if not (s.get("retrieved") is True and str(s.get("url") or "").startswith("http")
                    and s.get("title") and s.get("evidence")):
                ctx.error(f"source {s.get('id')}: retrieved sources need retrieved=true, a real url, "
                          f"a title, and an evidence line. Never list a source you did not open.")
        if len({s.get("publisher") for s in sources}) < 2:
            ctx.warn("sources come from a single publisher; add a second viewpoint")
    else:
        if sources:
            ctx.warn("research_mode=from_memory but sources are listed; list only sources you actually "
                     "retrieved (or switch to research_mode=retrieved).")
        ctx.warn("research_mode=from_memory: footnotes must be tagged 'unchecked'. Tell the user to "
                 "verify every claim before publishing.")

    # --- archetype
    cands = bp["archetype_candidates"]
    names = [c.get("archetype") for c in cands if isinstance(c, dict)]
    if len(cands) < 3 or any(not (isinstance(c, dict) and c.get("archetype") and c.get("one_line")) for c in cands):
        ctx.error("archetype_candidates needs 3 entries, each with 'archetype' and a 'one_line' idea")
    if len(set(names)) < 2:
        ctx.error("archetype_candidates must span at least 2 different archetypes")
    arch = bp["narrative_archetype"]
    if arch not in names:
        ctx.error("narrative_archetype must be one of the archetype_candidates")
    if arch not in ARCHETYPES and not str(arch).startswith("custom:"):
        ctx.error(f"narrative_archetype '{arch}' is not in the catalog (use 'custom:<name>' for a new shape)")
    if bp["closing_type"] not in CLOSING_TYPES:
        ctx.error(f"closing_type must be one of {sorted(CLOSING_TYPES)}")

    # --- mechanisms (fidelity ladder)
    mechs = bp["domain_mechanisms"]
    if not mechs:
        ctx.error("domain_mechanisms cannot be empty")
    seen, ill, real = set(), 0, 0
    for m in mechs:
        mid = m.get("id", "<no id>")
        if mid in seen or not m.get("id"):
            ctx.error(f"mechanism id '{mid}' missing or duplicated")
        seen.add(mid)
        fid = m.get("fidelity")
        if fid not in FIDELITY:
            ctx.error(f"{mid}: fidelity must be one of {sorted(FIDELITY)}")
        if len(str(m.get("model", ""))) < 20:
            ctx.error(f"{mid}: 'model' must state the actual rule/equation or dataset and how it is plotted (>=20 chars)")
        if not m.get("name") or not m.get("role"):
            ctx.error(f"{mid}: needs 'name' and 'role'")
        metrics = m.get("telemetry_metrics", [])
        if not 2 <= len(metrics) <= 4 or any(
                not (isinstance(t, dict) and t.get("label") and "unit" in t and isinstance(t.get("range"), list)
                     and len(t["range"]) == 2 and all(isinstance(r, (int, float)) and not isinstance(r, bool)
                                                      for r in t["range"])) for t in metrics):
            ctx.error(f"{mid}: needs 2-4 telemetry_metrics, each with label, unit and a numeric range [lo, hi]")
        if fid in ("real_model", "real_data"):
            real += 1
            if mode == "retrieved" and not any(r in ids for r in m.get("source_ids", [])):
                ctx.error(f"{mid}: a {fid} mechanism must cite a retrieved source in source_ids")
        if fid == "real_data" and not str(m.get("data_url", "")).startswith("http"):
            ctx.error(f"{mid}: real_data needs a data_url the composer can download; if no dataset is "
                      f"reachable use fidelity 'schematic'")
        if fid == "illustrative":
            ill += 1
    if mechs and ill / len(mechs) > 0.25:
        ctx.error(f"too many purely illustrative mechanisms ({ill}/{len(mechs)}; max 25%)")
    if mechs and real == 0:
        (ctx.error if mode == "retrieved" else ctx.warn)(
            "no real_model/real_data mechanism: research should find at least one model or dataset that "
            "practitioners really use")

    # --- visual language / sonic palette
    vl, sp = bp["visual_language"], bp["sonic_palette"]
    for k in ("primary_accent", "secondary_accent"):
        if not hex_ok(vl.get(k)):
            ctx.error(f"visual_language.{k} must be #RRGGBB")
        elif contrast(vl[k], BG_VOID) < 5:
            ctx.error(f"visual_language.{k} has contrast {contrast(vl[k], BG_VOID):.1f}:1 on the void "
                      f"background (need >=5:1 for noir legibility)")
    if hex_ok(vl.get("primary_accent")) and hex_ok(vl.get("secondary_accent")) \
            and hue_dist(hue(vl["primary_accent"]), hue(vl["secondary_accent"])) < 30:
        ctx.error("primary_accent and secondary_accent hues are too close (<30 degrees)")
    fams = vl.get("preferred_visual_families", [])
    if len(fams) < 2 or any(f not in VALID_VISUAL_MODELS for f in fams):
        ctx.error(f"visual_language.preferred_visual_families needs >=2 values from {sorted(VALID_VISUAL_MODELS)}")
    if sp.get("scale_mode") not in VALID_SCALE_MODES:
        ctx.error(f"Invalid sonic_palette.scale_mode: {sp.get('scale_mode')}")
    if sp.get("timbre_family") not in VALID_TIMBRE_FAMILIES:
        ctx.error(f"Invalid sonic_palette.timbre_family: {sp.get('timbre_family')}")
    if not re.fullmatch(r"[A-G][#b]?[1-4]", str(sp.get("root_note", ""))):
        ctx.error("sonic_palette.root_note must look like 'D2' or 'F#1' (octave 1-4)")
    if not isinstance(sp.get("base_bpm"), (int, float)) or not 40 <= sp["base_bpm"] <= 180:
        ctx.error("sonic_palette.base_bpm must be a number between 40 and 180")

    # --- refrain
    refrain = bp.get("refrain") or ""
    if refrain:
        if words(refrain) > 6:
            ctx.error("refrain must be <=6 words")
        if norm_phrase(refrain) in {norm_phrase(r) for r in blacklist()["exact_match_banned"]["refrains"]}:
            ctx.error(f"refrain '{refrain}' is a banned default; derive one from this topic's own vocabulary")

    # --- obvious set, canon, native-term smuggling
    if len([s for s in bp["obvious_set"] if isinstance(s, str)]) < 6:
        ctx.error("obvious_set needs >=6 short terms (the clichés for THIS topic that you will avoid)")
    elif sum(words(s) > 4 for s in bp["obvious_set"]) > len(bp["obvious_set"]) / 3:
        ctx.warn("many obvious_set entries are long; use 1-4 word terms so they can be matched")
    waived = make_waiver(bp)
    for n in bp.get("topic_native_terms", []):
        for cat, terms in blacklist()["terms"].items():
            for t in terms:
                if t.casefold() in str(n).casefold() and not waived(t):
                    ctx.error(f"topic_native_terms contains '{n}' (blacklisted: '{t}') but no retrieved "
                              f"source's title/evidence mentions it. Native terms must come from your research.")
    report_canon(ctx, "blueprint", bp, waived, BP_EXEMPT)
    report_obvious(ctx, "blueprint", bp, bp, BP_EXEMPT)

    if novelty:
        check_novelty(ctx, bp, ledger)
    return bp


# --------------------------------------------------------------------------- script
def validate_script(ws: Path, bp: dict | None, ctx: Ctx):
    sc = safe_load(ws / "02_script.json", ctx)
    if sc is None:
        return None
    acts = sc.get("acts", [])
    if not isinstance(acts, list) or any(not isinstance(a, dict) for a in acts):
        ctx.error("02_script.json 'acts' must be a list of objects")
        return sc
    if any(not isinstance(a.get("beats", []), list) or any(not isinstance(b, dict) for b in a.get("beats", []))
           for a in acts):
        ctx.error("every act's 'beats' must be a list of objects")
        return sc
    if not (3 <= len(acts) <= 7):
        ctx.warn(f"02_script.json has {len(acts)} acts (recommended 3-7)")
    bp = bp or {}
    silent = bp.get("mode") == "silent_visual"
    mechs = {m.get("id"): m for m in bp.get("domain_mechanisms", []) if isinstance(m, dict)}
    src = {s.get("id"): s for s in bp.get("sources", []) if isinstance(s, dict)}
    retrieved = {i for i, s in src.items() if s.get("retrieved")}
    banned_refrains = {norm_phrase(r) for r in blacklist()["exact_match_banned"]["refrains"]}
    banned_tails = {t.casefold() for t in blacklist()["exact_match_banned"]["chapter_label_tails"]}

    est_total, n_beats, pivots, footnotes, illustrative, sentence_lens = 0.0, 0, 0, 0, 0, []
    models_used = []
    for ai, act in enumerate(acts):
        if act.get("act_id") != f"act_{ai}":
            ctx.error(f"act #{ai} must have act_id 'act_{ai}' (got '{act.get('act_id')}')")
        label = act.get("hud_chapter_label", "")
        if not re.match(rf"^{ai + 1:02d} : \S", label):
            ctx.error(f"act_{ai}: hud_chapter_label must look like '{ai + 1:02d} : TOPIC-NATIVE PHRASE' (got '{label}')")
        elif label.split(" : ", 1)[1].strip().casefold() in banned_tails:
            ctx.error(f"act_{ai}: chapter label '{label}' is a leftover default; name the chapter with a noun from THIS topic")
        if not act.get("beats"):
            ctx.error(f"act_{ai}: no beats")
        for beat in act.get("beats", []):
            bid = beat.get("beat_id", "<unknown>")
            n_beats += 1
            vm = beat.get("visual_model")
            if vm not in VALID_VISUAL_MODELS:
                ctx.error(f"{bid}: invalid visual_model '{vm}'")
            models_used.append(vm)
            if beat.get("audio_cue") not in VALID_AUDIO_CUES:
                ctx.error(f"{bid}: invalid audio_cue '{beat.get('audio_cue')}'")
            tr = beat.get("transition_in")
            if tr not in VALID_TRANSITIONS:
                ctx.error(f"{bid}: invalid transition_in '{tr}'")
            if n_beats > 1 and tr == "fade_from_black":
                ctx.warn(f"{bid}: avoid mid-essay 'fade_from_black' (use cross_dissolve/pan)")

            mid = beat.get("mechanism_id")
            mech = mechs.get(mid)
            if mech is None:
                ctx.error(f"{bid}: mechanism_id '{mid}' is not in blueprint.domain_mechanisms")
            else:
                labels = {t.get("label") for t in mech.get("telemetry_metrics", []) if isinstance(t, dict)}
                tm = beat.get("telemetry_metrics") or []
                if not tm:
                    ctx.warn(f"{bid}: telemetry_metrics is empty")
                for lbl in tm:
                    if lbl not in labels:
                        ctx.error(f"{bid}: telemetry metric '{lbl}' is not defined by mechanism '{mid}' "
                                  f"(HUD numbers must come from the mechanism's own model)")
                if mech.get("fidelity") == "illustrative":
                    illustrative += 1

            vo = (beat.get("vo_text") or "").strip()
            if silent:
                if vo:
                    ctx.error(f"{bid}: silent_visual mode requires empty vo_text")
                if not (beat.get("headline") or "").strip():
                    ctx.error(f"{bid}: silent_visual mode requires a concise viewer 'headline'")
            if beat.get("headline") and not 1 <= words(beat["headline"]) <= 7:
                ctx.warn(f"{bid}: headline should be 2-6 words")
            if vo:
                wc = words(vo)
                if norm_phrase(vo) in banned_refrains:
                    ctx.error(f"{bid}: '{vo}' is a banned default pivot line")
                for s in re.split(r"(?<=[.!?])\s+", vo):
                    if words(s) > 5:
                        sentence_lens.append(words(s))
                    if words(s) > 22:
                        ctx.error(f"{bid}: a sentence has {words(s)} words; split it (max 22)")
                if wc <= 5:
                    pivots += 1
                if re.search(r"\d", vo) and not beat.get("source_ids") and not beat.get("computed_by_simulation"):
                    ctx.warn(f"{bid}: VO contains a number but the beat has neither source_ids nor "
                             f"computed_by_simulation=true")
            est_vo = max(1.5, words(vo) / 2.3) if vo else 0.0
            lead = num(ctx, f"{bid}: lead_in_sec", beat.get("lead_in_sec", 0.0), 0.0)
            hold = num(ctx, f"{bid}: hold_after_sec", beat.get("hold_after_sec", 0.0), 0.0)
            est_total += lead + est_vo + hold

            # --- footnote honesty
            fn = (beat.get("footnote") or "").strip()
            tag = beat.get("epistemic_tag") or ""
            if tag and tag not in VALID_EPISTEMIC_TAGS:
                ctx.error(f"{bid}: invalid epistemic_tag '{tag}'")
            if fn:
                footnotes += 1
                if len(fn) > 110:
                    ctx.error(f"{bid}: footnote exceeds 110 chars ({len(fn)})")
                elif len(fn) > 90:
                    ctx.warn(f"{bid}: footnote exceeds 90 chars ({len(fn)})")
                if tag not in VALID_EPISTEMIC_TAGS:
                    ctx.error(f"{bid}: a footnote needs an epistemic_tag from {sorted(VALID_EPISTEMIC_TAGS)}")
                elif tag in TAG_SUFFIX and not fn.endswith(TAG_SUFFIX[tag]):
                    ctx.error(f"{bid}: '{tag}' footnotes must end with '{TAG_SUFFIX[tag]}'")
                if tag == "verified" and not any(
                        i in retrieved for i in (beat.get("source_ids") if isinstance(beat.get("source_ids"), list) else [])):
                    ctx.error(f"{bid}: 'verified' requires source_ids pointing at a retrieved source. "
                              f"If you recalled this from memory, tag it 'unchecked'.")
                for i in (beat.get("source_ids") if isinstance(beat.get("source_ids"), list) else []):
                    if i not in src:
                        ctx.error(f"{bid}: source_id '{i}' is not in blueprint.sources")

    # --- whole-script checks
    if bp.get("target_duration_sec") is not None:
        target = num(ctx, "target_duration_sec", bp["target_duration_sec"], 0.0)
        ratio = abs(est_total - target) / max(1.0, target)
        if target <= 0:
            pass
        elif ratio > 0.30:
            ctx.error(f"Estimated script duration {est_total:.0f}s is {ratio * 100:.0f}% off target {target:.0f}s")
        elif ratio > 0.15:
            ctx.warn(f"Estimated script duration {est_total:.1f}s differs from target {target:.1f}s by {ratio * 100:.1f}%")
    if n_beats and illustrative / n_beats > 0.25:
        ctx.error(f"{illustrative}/{n_beats} beats run on purely illustrative mechanisms (max 25%)")
    if n_beats >= 6 and len(set(models_used)) < 3:
        ctx.warn("fewer than 3 distinct visual_models across the film; vary the lenses on the shared system")
    if not silent and pivots < 2:
        ctx.warn(f"only {pivots} short pivot line(s); use at least 2 isolated 2-5 word lines with a hold")
    if sentence_lens:
        avg = sum(sentence_lens) / len(sentence_lens)
        if not 5 <= avg <= 14:
            ctx.warn(f"average sentence length {avg:.1f} words; aphoristic cadence targets 6-12")
    if footnotes < 3:
        ctx.warn(f"only {footnotes} footnoted beat(s); aim for at least 3")
    refrain = norm_phrase(bp.get("refrain", ""))
    if refrain and not silent and refrain not in norm_phrase(" ".join(iter_strings(sc))):
        ctx.warn("blueprint.refrain never appears in the script")

    waived = make_waiver(bp)
    report_canon(ctx, "script", sc, waived)
    report_obvious(ctx, "script", sc, bp)
    return sc


# --------------------------------------------------------------------------- timeline
def validate_timeline(ws: Path, ctx: Ctx):
    tl = safe_load(ws / "03_timeline.json", ctx)
    if tl is None:
        return None
    for key in ("title", "mode", "seed", "fps", "width", "height", "total_frames", "sonic_palette",
                "visual_language", "closing_type", "acts", "beats"):
        if key not in tl:
            ctx.error(f"03_timeline.json missing required key: {key}")
    beats, acts = tl.get("beats", []), tl.get("acts", [])
    if not beats or not acts:
        ctx.error("03_timeline.json acts/beats cannot be empty")
        return tl
    if not isinstance(beats, list) or not isinstance(acts, list) \
            or any(not isinstance(x, dict) for x in beats + acts):
        ctx.error("03_timeline.json 'acts' and 'beats' must be lists of objects")
        return tl

    expected = 0
    by_act: dict[str, list[dict]] = {}
    for beat in beats:
        bid = beat.get("beat_id", "<unknown>")
        for req in ("act_id", "audio_cue", "visual_model", "mechanism_id", "fidelity_badge", "lead_in_sec",
                    "hold_after_sec", "vo_start_frame", "vo_end_frame", "telemetry_metrics", "transition_in"):
            if req not in beat:
                ctx.error(f"03_timeline.json beat {bid} missing preserved key: {req}")
        sf, ef = beat.get("start_frame", -1), beat.get("end_frame", -1)
        vsf, vef = beat.get("vo_start_frame", -1), beat.get("vo_end_frame", -1)
        if any(isinstance(v, bool) or not isinstance(v, int) for v in (sf, ef, vsf, vef)):
            ctx.error(f"{bid}: start/vo_start/vo_end/end frames must be integers")
            continue
        if sf != expected:
            ctx.error(f"{bid}: start_frame {sf} != expected {expected}")
        if not (sf <= vsf <= vef <= ef):
            ctx.error(f"{bid}: invalid frame ordering ({sf}, {vsf}, {vef}, {ef})")
        expected = ef
        by_act.setdefault(beat.get("act_id"), []).append(beat)
    if expected != tl.get("total_frames"):
        ctx.error(f"total_frames {tl.get('total_frames')} != last beat end_frame {expected}")
    for act in acts:
        group = by_act.get(act.get("act_id"), [])
        if not group:
            ctx.error(f"timeline act {act.get('act_id')} has no beats")
        elif act.get("start_frame") != group[0].get("start_frame") or act.get("end_frame") != group[-1].get("end_frame"):
            ctx.error(f"timeline act {act.get('act_id')} frame span does not match its beats")
    return tl


# --------------------------------------------------------------------------- telemetry
def validate_telemetry(ws: Path, tl: dict | None, ctx: Ctx):
    path = ws / "04_telemetry.jsonl"
    if not path.exists():
        ctx.error(f"Missing {path.name}")
        return
    count, bad = 0, 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            if bad >= 5:
                ctx.error("04_telemetry.jsonl: stopping after 5 errors")
                break
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                ctx.error(f"04_telemetry.jsonl row {count}: invalid JSON")
                break
            problems = []
            if row.get("frame") != count:
                problems.append(f"frame={row.get('frame')} != {count}")
            for k in ("beat_progress", "energy", "density", "pitch_hint"):
                v = row.get(k)
                if not isinstance(v, (int, float)) or not math.isfinite(v) or not 0.0 <= v <= 1.0:
                    problems.append(f"{k}={v} outside [0, 1]")
            cx = row.get("centroid_x")
            if not isinstance(cx, (int, float)) or not math.isfinite(cx) or not -1.0 <= cx <= 1.0:
                problems.append(f"centroid_x={cx} outside [-1, 1]")
            for field in ("events", "audio_cues"):
                if field not in row:
                    problems.append(f"missing {field}")
                else:
                    for e in row[field]:
                        if e not in TELEMETRY_EVENTS:
                            problems.append(f"{field} contains unknown cue '{e}' (allowed: {sorted(TELEMETRY_EVENTS)})")
            if problems:
                bad += 1
                ctx.error(f"04_telemetry.jsonl frame {count}: " + "; ".join(problems))
            count += 1
    if tl and count != tl.get("total_frames"):
        ctx.error(f"04_telemetry.jsonl row count {count} != timeline.total_frames {tl.get('total_frames')}")


# --------------------------------------------------------------------------- leak scan
def validate_leak(ws: Path, bp: dict | None, ctx: Ctx):
    if bp is None:
        return
    waived = make_waiver(bp)
    scanned = 0
    for p in sorted(ws.glob("*.py")):
        scanned += 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        seen = set()
        for cat, term in canon_hits(text, waived):
            if term not in seen:
                seen.add(term)
                ctx.error(f"{p.name}: contains '{term}' ({cat}); generated code borrowed a default "
                          f"reference or a leftover identifier instead of using the blueprint")
        for item in obvious_items(bp):
            if term_re(item).search(text):
                ctx.error(f"{p.name}: contains '{item}' from the blueprint's obvious_set")
    if scanned == 0:
        ctx.warn("leak scan: no generated *.py files found in the workspace yet")


# --------------------------------------------------------------------------- ledger commands
def record_run(ws: Path, ledger: Path, ctx: Ctx):
    bp = safe_load(ws / "01_blueprint.json", ctx)
    if bp is None:
        return
    entry = signature(bp)
    entry["recorded_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"Recorded '{entry['slug']}' in {ledger}")


def show_ledger(ledger: Path):
    for e in read_ledger(ledger)[-6:]:
        print(f"- {e.get('slug')}: archetype={e.get('narrative_archetype')} closing={e.get('closing_type')} "
              f"key={e.get('root_note')} {e.get('scale_mode')} timbre={e.get('timbre_family')}\n"
              f"    accents={e.get('primary_accent')}/{e.get('secondary_accent')} "
              f"families={e.get('visual_families')} refrain={e.get('refrain')!r}")


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workspace", type=Path, nargs="?")
    ap.add_argument("--stage", choices=["blueprint", "script", "timeline", "telemetry", "leak", "all"], default="all")
    ap.add_argument("--ledger", type=Path)
    ap.add_argument("--no-novelty", action="store_true", help="skip cross-run novelty checks (user use only)")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--show-ledger", action="store_true")
    args = ap.parse_args()

    if args.show_ledger:
        ledger = args.ledger or (args.workspace.resolve().parent / "_ledger.jsonl" if args.workspace
                                 else Path("workspace/_ledger.jsonl"))
        show_ledger(ledger)
        return 0
    if args.workspace is None:
        ap.error("workspace is required")
    ws = args.workspace
    ledger = args.ledger or ws.resolve().parent / "_ledger.jsonl"
    ctx = Ctx()

    try:
        if args.record:
            record_run(ws, ledger, ctx)
        else:
            st = args.stage
            bp = None
            if st in ("blueprint", "script", "leak", "all"):
                bp = validate_blueprint(ws, ctx, ledger, novelty=not args.no_novelty and st in ("blueprint", "all"))
            if st in ("script", "all"):
                validate_script(ws, bp, ctx)
            tl = validate_timeline(ws, ctx) if st in ("timeline", "telemetry", "all") else None
            if st in ("telemetry", "all"):
                validate_telemetry(ws, tl, ctx)
            if st == "leak" or (st == "all" and any(ws.glob("*.py"))):
                validate_leak(ws, bp, ctx)
    except Exception as e:  # malformed input must produce a readable error, never a traceback
        ctx.error(f"could not finish validating because an artifact has an unexpected structure "
                  f"({type(e).__name__}: {e}). Check that lists are lists, objects are objects, "
                  f"numbers are numbers, and no <placeholder> text was left in.")

    for w in ctx.warnings:
        print(f"WARN: {w}", file=sys.stderr)
    for e in ctx.errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if ctx.errors:
        return 1
    if not args.record:
        print("OK: workspace artifacts passed validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

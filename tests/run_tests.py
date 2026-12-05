#!/usr/bin/env python3
"""Regression tests for validate_workspace.py.

A valid worked example (tests/fixtures/clean) must pass every stage. Every other test
re-introduces one failure mode and checks that the right check fires:
  * the original failure (a previous film's content leaking into an unrelated topic),
  * the weaknesses found in review of both earlier versions (format-only validation,
    schema defaults, memory-sourced "verified" footnotes, event-vocabulary mismatch,
    ASCII-only text handling, timeline metadata gaps).

    python3 tests/run_tests.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / ".agents/skills/essay-film-director/scripts/validate_workspace.py"
FIXTURE = ROOT / "tests/fixtures/clean"
FPS = 10
results = []


def run(*args):
    p = subprocess.run([sys.executable, str(VALIDATOR), *map(str, args)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(f"  {'ok  ' if cond else 'FAIL'} {name}" + (f"\n       {detail}" if not cond else ""))


def build_timeline(bp, sc, fps=FPS):
    mech = {m["id"]: m for m in bp["domain_mechanisms"]}
    beats, acts, cur = [], [], 0
    for act in sc["acts"]:
        start = cur
        for b in act["beats"]:
            vo = b["vo_text"].strip()
            est = max(1.5, len(vo.split()) / 2.3) if vo else 0.0
            sf = cur
            vsf = sf + round(b["lead_in_sec"] * fps)
            vef = vsf + round(est * fps)
            ef = vef + round(b["hold_after_sec"] * fps)
            fid = mech[b["mechanism_id"]]["fidelity"]
            beats.append({"beat_id": b["beat_id"], "act_id": act["act_id"], "mechanism_id": b["mechanism_id"],
                          "visual_model": b["visual_model"], "audio_cue": b["audio_cue"],
                          "fidelity_badge": {"schematic": "SCHEMATIC", "illustrative": "ILLUSTRATIVE"}.get(fid, ""),
                          "lead_in_sec": b["lead_in_sec"], "hold_after_sec": b["hold_after_sec"],
                          "telemetry_metrics": b["telemetry_metrics"], "transition_in": b["transition_in"],
                          "start_frame": sf, "vo_start_frame": vsf, "vo_end_frame": vef, "end_frame": ef})
            cur = ef
        acts.append({"act_id": act["act_id"], "start_frame": start, "end_frame": cur})
    return {"title": bp["title"], "mode": bp["mode"], "seed": 12345, "fps": fps, "width": 1280, "height": 720,
            "total_frames": cur, "sonic_palette": bp["sonic_palette"], "visual_language": bp["visual_language"],
            "closing_type": bp["closing_type"], "acts": acts, "beats": beats}


def build_telemetry(tl):
    rows = []
    starts = {b["start_frame"]: b for b in tl["beats"]}
    cur = None
    for i in range(tl["total_frames"]):
        cur = starts.get(i, cur)
        span = max(1, cur["end_frame"] - cur["start_frame"])
        rows.append({"frame": i, "t": i / tl["fps"], "act_id": cur["act_id"], "beat_id": cur["beat_id"],
                     "beat_progress": min(1.0, (i - cur["start_frame"]) / span), "energy": 0.5, "density": 0.5,
                     "pitch_hint": 0.5, "centroid_x": 0.0, "events": [],
                     "audio_cues": [cur["audio_cue"]] if i == cur["start_frame"] else []})
    return rows


class Work:
    def __init__(self, with_timeline=False):
        self.dir = Path(tempfile.mkdtemp(prefix="essay_"))
        self.root = self.dir / "workspace" / "tidal-power"
        self.root.mkdir(parents=True)
        for f in FIXTURE.glob("*.json"):
            shutil.copy(f, self.root / f.name)
        self.ledger = self.dir / "workspace" / "_ledger.jsonl"
        if with_timeline:
            self.write_timeline()

    def load(self, name): return json.loads((self.root / name).read_text(encoding="utf-8"))

    def save(self, name, data): (self.root / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def write_timeline(self):
        tl = build_timeline(self.load("01_blueprint.json"), self.load("02_script.json"))
        self.save("03_timeline.json", tl)
        rows = build_telemetry(tl)
        (self.root / "04_telemetry.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")

    def gate(self, stage="all", *extra): return run(self.root, "--stage", stage, "--ledger", self.ledger, *extra)


def expect_fail(name, w, stage, needle, *extra):
    code, out = w.gate(stage, *extra)
    check(name, code == 1 and needle in out, f"exit={code}\n{out}")


def mutate(w, fname, fn):
    d = w.load(fname); fn(d); w.save(fname, d)


RETRIEVED_SOURCES = [{"id": f"s{i}", "title": f"Test source {i}", "publisher": f"Publisher {i % 2}",
                      "url": f"https://example.org/{i}", "retrieved": True, "evidence": "test evidence line"} for i in (1, 2, 3)]

print("clean fixture")
w = Work(with_timeline=True)
for st in ("blueprint", "script", "timeline", "telemetry"):
    code, out = w.gate(st)
    check(f"the worked example passes the {st} stage", code == 0, out)
code, out = w.gate("all")
check("the worked example passes --stage all", code == 0, out)

print("\nthe ORIGINAL failure: a previous film's content in an unrelated topic")
w = Work()
def contaminate(sc):
    sc["acts"][0]["beats"][0]["vo_text"] = "A point in a void. Zoom into the Mandelbrot boundary."
    sc["acts"][0]["beats"][1]["vo_text"] = "Again."
mutate(w, "02_script.json", contaminate)
code, out = w.gate("script")
check("a script made of the old film's content is rejected (the old validator printed OK)",
      code == 1 and "Mandelbrot" in out and "banned default pivot line" in out, out)

w = Work(); mutate(w, "01_blueprint.json", lambda b: b.update(refrain="again."))
expect_fail("refrain 'again.' is rejected", w, "blueprint", "banned default")

w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][3].update(hud_chapter_label="04 : THE MIRROR"))
expect_fail("original chapter labels are rejected", w, "script", "leftover default")

w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][0]["beats"][0].update(audio_cue="calm_drop"))
expect_fail("the retired 'calm_drop' cue is rejected", w, "script", "invalid audio_cue")

w = Work(); mutate(w, "01_blueprint.json", lambda b: b["sonic_palette"].update(root_note="D2", scale_mode="dorian"))
expect_fail("the first run cannot reuse the original film's key and mode", w, "blueprint", "matches the previous run")

print("\nwaivers: legitimate use vs smuggling")
w = Work()
def topic_mandelbrot(b):
    b["topic"] = "the Mandelbrot set"
    b["domain_mechanisms"][0]["role"] += " near the Mandelbrot boundary"
mutate(w, "01_blueprint.json", topic_mandelbrot)
code, out = w.gate("blueprint")
check("a topic literally about the Mandelbrot set may mention it", code == 0 and "Mandelbrot" not in out, out)

w = Work(); mutate(w, "01_blueprint.json", lambda b: b["topic_native_terms"].append("Mandelbrot"))
expect_fail("declaring a blacklisted term 'native' without retrieved evidence is rejected", w, "blueprint", "Native terms must come from your research")

w = Work()
def native_with_evidence(b):
    b.update(research_mode="retrieved", sources=[dict(s) for s in RETRIEVED_SOURCES])
    b["sources"][0]["evidence"] = "describes a Fibonacci spacing used in the studied structure"
    b["topic_native_terms"].append("Fibonacci spacing")
    b["domain_mechanisms"][1]["role"] += " using Fibonacci spacing"
    for m in b["domain_mechanisms"]:
        if m["fidelity"] in ("real_model", "real_data"):
            m["source_ids"] = ["s1"]
mutate(w, "01_blueprint.json", native_with_evidence)
mutate(w, "02_script.json", lambda s: [b.update(epistemic_tag="unchecked") for a in s["acts"] for b in a["beats"] if b["footnote"]])
code, out = w.gate("blueprint")
check("a native term supported by a retrieved source's evidence is allowed", code == 0 and "Fibonacci" not in out, out)

print("\nresearch honesty")
w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][0]["beats"][0].update(
    footnote="Principal lunar semidiurnal tide: period about 12.42 hours", epistemic_tag="verified"))
expect_fail("'verified' from memory is rejected", w, "script", "'verified' requires source_ids pointing at a retrieved source")

w = Work(); mutate(w, "01_blueprint.json", lambda b: b.update(research_mode="retrieved", sources=[dict(RETRIEVED_SOURCES[0])]))
expect_fail("'retrieved' mode needs real sources", w, "blueprint", "needs >=3 sources")

w = Work(); mutate(w, "01_blueprint.json", lambda b: b.update(
    research_mode="retrieved", sources=[{**s, "url": None} for s in RETRIEVED_SOURCES]))
expect_fail("sources without a real url cannot be listed as retrieved", w, "blueprint", "Never list a source you did not open")

w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][0]["beats"][0].update(
    footnote="Principal lunar semidiurnal tide: period about 12.42 hours", epistemic_tag="unchecked"))
expect_fail("a tagged footnote must carry its suffix", w, "script", "must end with")

w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][1]["beats"][0].update(footnote="", epistemic_tag="verified"))
code, out = w.gate("script")
check("a tag on an empty footnote no longer errors (bug in the previous validator)", code == 0 and "epistemic_tag" not in out, out)

print("\nfidelity and contract")
w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][0]["beats"][0].update(mechanism_id="mech99"))
expect_fail("a beat must reference a real mechanism", w, "script", "mech99")

w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][0]["beats"][0].update(telemetry_metrics=["CONGESTION"]))
expect_fail("HUD metrics must come from the mechanism's own model", w, "script", "CONGESTION")

w = Work()
def mostly_illustrative(b):
    for m in b["domain_mechanisms"][2:]:
        m["fidelity"] = "illustrative"
mutate(w, "01_blueprint.json", mostly_illustrative)
expect_fail("too many purely illustrative mechanisms are rejected", w, "blueprint", "purely illustrative")

w = Work(); mutate(w, "01_blueprint.json", lambda b: b["domain_mechanisms"][0].pop("data_url"))
expect_fail("real_data needs a downloadable data_url", w, "blueprint", "data_url")

w = Work()
def silent(b): b["mode"] = "silent_visual"
mutate(w, "01_blueprint.json", silent)
expect_fail("silent mode requires viewer headlines and empty VO", w, "script", "silent_visual mode requires")

print("\nobvious-set elimination")
w = Work(); mutate(w, "02_script.json", lambda s: s["acts"][0]["beats"][0].update(
    visual_directive="Waves crashing on the shore while the readout ticks upward."))
expect_fail("a script that uses the blueprint's own listed clichés is rejected", w, "script", "waves crashing")

print("\ncross-run ledger")
w = Work()
code, out = run(w.root, "--record", "--ledger", w.ledger)
check("a run can be recorded", code == 0 and w.ledger.exists(), out)
code, out = w.gate("blueprint")
check("re-validating the same slug ignores its own ledger entry", code == 0, out)

mutate(w, "01_blueprint.json", lambda b: b.update(slug="second-run"))
expect_fail("a second run with the same archetype, key, refrain and palette is rejected", w, "blueprint", "novelty")

def different(b):
    b.update(slug="second-run", narrative_archetype="relay_journey", refrain="last mile",
             archetype_candidates=[{"archetype": "relay_journey", "one_line": "Follow one parcel from depot to door."},
                                   {"archetype": "census", "one_line": "One parcel, then ten, then a million."},
                                   {"archetype": "stress_test", "one_line": "Raise volume until the hub breaks."}],
             closing_type="fade_out")
    b["sonic_palette"].update(root_note="A2", scale_mode="dorian", timbre_family="glass_harmonic")
    b["visual_language"].update(primary_accent="#B689FF", secondary_accent="#7CE38B")
mutate(w, "01_blueprint.json", different)
code, out = w.gate("blueprint")
check("a genuinely different second essay is accepted (the ledger is not over-strict)", code == 0, out)
w3 = Work()
run(w3.root, "--record", "--ledger", w3.ledger)
mutate(w3, "01_blueprint.json", lambda b: b.update(slug="series-part-two"))
code_strict, _ = w3.gate("blueprint")
code_series, out = w3.gate("blueprint", "--no-novelty")
check("--no-novelty lets a user make a deliberate series (same look, repeat run)",
      code_strict == 1 and code_series == 0, out)

print("\nrobustness the earlier versions lacked")
w = Work()
def turkish(sc):
    sc["acts"][0]["hud_chapter_label"] = "01 : ŞEBEKE İSTASYONU"
    sc["acts"][0]["beats"][0]["vo_text"] = "Şehrin ışıkları gece yarısı sönüyor çünkü şebeke yükü aşıyor."
    sc["acts"][0]["beats"][0]["lead_in_sec"] = 1.2
mutate(w, "02_script.json", turkish)
code, out = w.gate("script")
check("non-ASCII labels and narration are handled (v2 gates rejected these)", "hud_chapter_label" not in out and "words" not in out, out)

w = Work(with_timeline=True)
def break_timeline(tl):
    tl["beats"][2]["start_frame"] += 3
mutate(w, "03_timeline.json", break_timeline)
expect_fail("timeline frame contiguity is enforced", w, "timeline", "start_frame")

w = Work(with_timeline=True)
mutate(w, "03_timeline.json", lambda tl: tl["beats"][0].pop("lead_in_sec"))
expect_fail("the timeline must preserve downstream metadata (lead_in_sec etc.)", w, "timeline", "preserved key")

w = Work(with_timeline=True)
rows = [json.loads(l) for l in (w.root / "04_telemetry.jsonl").read_text().splitlines()]
rows[3]["events"] = ["calm_drop"]
(w.root / "04_telemetry.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
expect_fail("an event the sonifier cannot play is rejected", w, "telemetry", "unknown cue 'calm_drop'")

w = Work(with_timeline=True)
rows = [json.loads(l) for l in (w.root / "04_telemetry.jsonl").read_text().splitlines()]
for r in rows[:50]:
    r["energy"] = 7
(w.root / "04_telemetry.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
code, out = w.gate("telemetry")
check("telemetry errors are capped instead of flooding the output", code == 1 and out.count("energy=7") <= 5, out[:400])

print("\nleak scan of generated code")
w = Work()
(w.root / "render_frames.py").write_text("# draws the tidal basin\nimport numpy as np\n", encoding="utf-8")
code, out = w.gate("leak")
check("clean generated code passes the leak scan", code == 0, out)
(w.root / "render_frames.py").write_text("def stereographic_lift(x):\n    return x  # Mandelbrot zoom\n", encoding="utf-8")
code, out = w.gate("leak")
check("generated code carrying leftovers fails the leak scan", code == 1 and "stereographic_lift" in out and "Mandelbrot" in out, out)

print("\nmalformed input never crashes the validator (smaller models leave placeholders and wrong types)")
def _set(path_fn):
    def f(d): path_fn(d)
    return f
malformed = [
    ("a <placeholder> left in lead_in_sec", "02_script.json", lambda s: s["acts"][0]["beats"][0].update(lead_in_sec="<0.8-2.0>"), "lead_in_sec must be a number"),
    ("a <placeholder> left in target_duration_sec", "01_blueprint.json", lambda b: b.update(target_duration_sec="<number>"), "must be a number"),
    ("telemetry_metrics given as plain strings", "01_blueprint.json", lambda b: b["domain_mechanisms"][0].update(telemetry_metrics=["A", "B"]), "numeric range"),
    ("metric ranges left as placeholders", "01_blueprint.json", lambda b: b["domain_mechanisms"][0]["telemetry_metrics"][0].update(range=["<lo>", "<hi>"]), "numeric range"),
    ("acts given as an object", "02_script.json", lambda s: s.update(acts={"a": 1}), "must be a list of objects"),
    ("a beat given as a string", "02_script.json", lambda s: s["acts"][0].update(beats=["oops"]), "list of objects"),
    ("mechanisms given as an object", "01_blueprint.json", lambda b: b.update(domain_mechanisms={"m": 1}), "must be a list"),
    ("sources given as a string", "01_blueprint.json", lambda b: b.update(sources="none"), "must be a list"),
    ("obvious_set given as a string (used to pass by iterating characters)", "01_blueprint.json", lambda b: b.update(obvious_set="cliches"), "must be a list"),
    ("visual_language given as a list", "01_blueprint.json", lambda b: b.update(visual_language=[]), "must be a dict"),
    ("base_bpm left as a placeholder", "01_blueprint.json", lambda b: b["sonic_palette"].update(base_bpm="<40-180>"), "base_bpm"),
]
for name, fname, fn, needle in malformed:
    w = Work(); mutate(w, fname, fn)
    code, out = w.gate("script")
    check(name, code == 1 and "Traceback" not in out and needle in out, out[-300:])
w = Work(); (w.root / "01_blueprint.json").write_text("[]", encoding="utf-8")
code, out = w.gate("all")
check("a blueprint that is not a JSON object is reported, not a crash", code == 1 and "Traceback" not in out, out[-300:])
w = Work(with_timeline=True); mutate(w, "03_timeline.json", lambda tl: tl["beats"][1].update(start_frame="soon"))
code, out = w.gate("timeline")
check("non-integer frame numbers in the timeline are reported, not a crash", code == 1 and "Traceback" not in out, out[-300:])

print("\ncontract consistency: skills vs validator (the 'calm_drop' class of bug)")
import importlib.util
_spec = importlib.util.spec_from_file_location("validator", VALIDATOR)
V = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(V)
SK = ROOT / ".agents/skills"
doc = {n: (SK / n / "SKILL.md").read_text(encoding="utf-8") for n in
       ("essay-film-director", "essay-narrative-architect", "telemetry-scene-composer", "procedural-sonifier", "code-film-assembler")}

def covered(vocab, skill):
    return sorted(t for t in vocab if f"`{t}`" not in doc[skill])

contracts = [
    ("audio cues the script may use", V.VALID_AUDIO_CUES, ["essay-narrative-architect"]),
    ("cues/events the sonifier must play", V.TELEMETRY_EVENTS, ["procedural-sonifier", "telemetry-scene-composer"]),
    ("timbre families", V.VALID_TIMBRE_FAMILIES, ["essay-narrative-architect", "procedural-sonifier"]),
    ("scale modes", V.VALID_SCALE_MODES, ["essay-narrative-architect", "procedural-sonifier"]),
    ("visual families", V.VALID_VISUAL_MODELS, ["essay-narrative-architect", "telemetry-scene-composer"]),
    ("transitions", V.VALID_TRANSITIONS, ["essay-narrative-architect", "telemetry-scene-composer"]),
    ("archetypes", V.ARCHETYPES, ["essay-narrative-architect"]),
    ("closing types", V.CLOSING_TYPES, ["essay-narrative-architect", "procedural-sonifier"]),
    ("fidelity levels", V.FIDELITY, ["essay-narrative-architect"]),
    ("epistemic tags", V.VALID_EPISTEMIC_TAGS, ["essay-narrative-architect"]),
]
for label, vocab, skills in contracts:
    for sk in skills:
        missing = covered(vocab, sk)
        check(f"{sk} documents every {label} the validator accepts", not missing, f"missing: {missing}")

bl = json.loads((SK / "essay-film-director/references/canon_blacklist.json").read_text(encoding="utf-8"))
priming = [t for terms in bl["terms"].values() for t in terms] + bl["identifiers"]
leaks = {n: [t for t in priming if V.term_re(t).search(text)] for n, text in doc.items()}
leaks = {n: v for n, v in leaks.items() if v}
check("no skill instruction contains a default reference or leftover identifier (templates stay placeholders)",
      not leaks, str(leaks))
check("retired cue 'calm_drop' is mentioned nowhere in the skills", all("calm_drop" not in t for t in doc.values()))

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)

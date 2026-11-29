#!/usr/bin/env python3
"""Self-test for ai_v2 archetype modules.

Usage (from app/):
  python scripts/ai_v2/selftest.py logic            # test one module
  python scripts/ai_v2/selftest.py logic --png DIR  # also render every SVG to DIR/*.png for visual checks
  python scripts/ai_v2/selftest.py all

Checks, for every (archetype, use):
  * fn(params, t) works for t = 0..4, returns 5 distinct non-empty option strings and an answer index 0..4
  * the correct answer TEXT is the same for every t (answer does not depend on option placement)
  * topic is one of arithmetic | spatial | measurement | logic; vi/en stems non-empty; >= 2 explanation steps
  * SVG (if any) is well-formed XML
  * normalized stems (digits -> #) are unique across all uses of all modules AND differ from every
    question already in server/data/ai_exams.seed.json
"""
from __future__ import annotations

import importlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
APP = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

MODULES = ["logic", "arithmetic", "number_theory", "geometry", "combinatorics"]
TOPICS = {"arithmetic", "spatial", "measurement", "logic"}
PREFIX = {"logic": "tl_", "arithmetic": "ta_", "number_theory": "tn_", "geometry": "tg_", "combinatorics": "tc_"}


def norm(stem: str) -> str:
    return re.sub(r"\d+", "#", stem).strip()


def existing_norms() -> set[str]:
    seed = APP / "server/data/ai_exams.seed.json"
    if not seed.exists():
        return set()
    data = json.loads(seed.read_text(encoding="utf-8"))
    # only legacy questions: v2 questions in the seed are the modules' own output
    return {norm(q["stem_vi"]) for q in data["questions"] if not q["answer_source"].startswith("AI generate v2")}


def load(name):
    return importlib.import_module(f"ai_v2.{name}")


def run(names, png_dir=None):
    old = existing_norms()
    seen: dict[str, str] = {}
    errors = []
    totals = Counter()
    for name in names:
        try:
            mod = load(name)
        except ModuleNotFoundError as exc:
            if exc.name == f"ai_v2.{name}":
                print(f"[skip] {name}: module not written yet")
                continue
            raise
        sections = Counter()
        fns = set()
        for arch in mod.ARCHETYPES:
            fn = arch["fn"]
            if fn.__name__ in fns:
                errors.append(f"{name}: archetype {fn.__name__} listed twice")
            fns.add(fn.__name__)
            if not fn.__name__.startswith(PREFIX[name]):
                errors.append(f"{name}: {fn.__name__} must start with {PREFIX[name]}")
            for u, (section, params) in enumerate(arch["uses"]):
                tag = f"{fn.__name__}#{u} ({section})"
                if section not in ("A", "B", "C"):
                    errors.append(f"{tag}: bad section")
                sections[section] += 1
                answers = set()
                q = None
                for t in range(5):
                    try:
                        q = fn(params, t)
                    except Exception as exc:  # noqa: BLE001
                        errors.append(f"{tag} t={t}: {type(exc).__name__}: {exc}")
                        q = None
                        break
                    opts = q["options"]
                    if len(opts) != 5 or len(set(opts)) != 5 or any(not str(o).strip() for o in opts):
                        errors.append(f"{tag} t={t}: options invalid {opts}")
                    if not 0 <= q["answer"] < 5:
                        errors.append(f"{tag} t={t}: answer index {q['answer']}")
                    else:
                        answers.add(opts[q["answer"]])
                if q is None:
                    continue
                if len(answers) != 1:
                    errors.append(f"{tag}: answer text changes with t: {answers}")
                if q["topic"] not in TOPICS:
                    errors.append(f"{tag}: topic {q['topic']}")
                if not q["vi"].strip() or not q["en"].strip():
                    errors.append(f"{tag}: empty stem")
                if not isinstance(q["expl"], list) or len(q["expl"]) < 2:
                    errors.append(f"{tag}: explanation needs >= 2 steps")
                if q["svg"]:
                    try:
                        ET.fromstring(q["svg"])
                    except ET.ParseError as exc:
                        errors.append(f"{tag}: SVG not well-formed: {exc}")
                    if png_dir:
                        import pymupdf
                        out = Path(png_dir)
                        out.mkdir(parents=True, exist_ok=True)
                        doc = pymupdf.open(stream=q["svg"].encode("utf-8"), filetype="svg")
                        doc[0].get_pixmap(dpi=72).save(str(out / f"{fn.__name__}_{u}.png"))
                n = norm(q["vi"])
                if n in old:
                    errors.append(f"{tag}: stem template already used by an existing AI question")
                if n in seen:
                    errors.append(f"{tag}: stem template duplicates {seen[n]}")
                seen[n] = tag
                print(f"  {tag}: [{q['topic']}] answer={opts[q['answer']]!r} | {q['vi'][:90]}")
        print(f"[{name}] archetypes={len(fns)} uses={sum(sections.values())} sections={dict(sorted(sections.items()))}")
        totals.update(sections)
    print(f"TOTAL sections={dict(sorted(totals.items()))}")
    if errors:
        print("\nERRORS:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    args = sys.argv[1:]
    png = None
    if "--png" in args:
        i = args.index("--png")
        png = args[i + 1]
        del args[i:i + 2]
    target = args[0] if args else "all"
    run(MODULES if target == "all" else [target], png)

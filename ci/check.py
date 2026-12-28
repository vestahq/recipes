#!/usr/bin/env python3
"""The Vesta Registry's checks (ADR 0025 of vestahq/vesta). One subcommand per check; each prints one line per
problem and exits 1 when it found any.

  check.py overlay SYBIL OUT      copy Sybil's Registry to OUT and lay this registry/ over it (for lab.py check)
  check.py evidence               every recipe has its evidence file, Probe passed, suggest picked it; proxies equal
  check.py images ALLOW...        every container image is under one of the ALLOW repository prefixes
  check.py drift SYBIL            ids shared with Sybil's Registry equal Sybil's; Sybil withdrew none we hold
  check.py upstream SYBIL         report (never fail) the recipes Sybil does not hold yet

SYBIL is a clone of github.com/sybil-solutions/local-ai-registry.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "registry"
EVIDENCE = ROOT / "evidence"
KINDS = ("cards", "engines", "launches")


def load(path):
    with open(path) as f:
        return json.load(f)


def entries(reg, kind):
    """{id: (path, object)} of cards/, engines/ or launches/; cards sit under a vendor directory."""
    out = {}
    for p in sorted((reg / kind).rglob("*.json")):
        obj = load(p)
        out[obj.get("id", p.stem)] = (p, obj)
    return out


def recipes(reg):
    """{"<card>/<stem>": (path, object)}, Vesta's recipe id."""
    return {f"{p.parent.name}/{p.stem}": (p, load(p)) for p in sorted((reg / "recipes").glob("*/*/*.json"))}


def rel(p):
    return p.relative_to(ROOT) if p.is_relative_to(ROOT) else p


def finish(problems, what):
    for line in problems:
        print(f"error {line}")
    print(f"{what}: {len(problems)} problem(s)")
    return 1 if problems else 0


def overlay(sybil, out):
    sybil, out = Path(sybil), Path(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(sybil, out, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    for kind in KINDS + ("recipes",):
        for p in (REG / kind).rglob("*.json"):
            dest = out / "registry" / p.relative_to(REG)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
    models = load(out / "registry" / "models.json")
    models["models"].update(load(REG / "models.json").get("models", {}))
    with open(out / "registry" / "models.json", "w") as f:
        json.dump(models, f, indent=2)
        f.write("\n")
    return 0


EVIDENCE_KEYS = {"recipe", "reference", "proof", "probe", "suggest", "exam", "by", "upstream"}
REQUIRED = {
    "proof": {"at", "on", "log"},
    "probe": {"at", "vesta", "accuracy", "silent_stops", "passed"},
    "suggest": {"at", "vesta", "picked"},
    "exam": {"name", "hash", "completion", "tool_accuracy", "silent_stops", "cost_per_solved"},
}


def evidence():
    problems = []
    ours = recipes(REG)
    for rid, (path, recipe) in ours.items():
        ev_path = EVIDENCE / f"{rid}.json"
        if not ev_path.exists():
            problems.append(f"{rel(path)}: no evidence file {rel(ev_path)}")
            continue
        try:
            ev = load(ev_path)
        except json.JSONDecodeError as e:
            problems.append(f"{rel(ev_path)}: {e}")
            continue
        where = rel(ev_path)
        if unknown := set(ev) - EVIDENCE_KEYS:
            problems.append(f"{where}: unknown keys {sorted(unknown)}")
        for key in ("recipe", "reference", "proof", "probe", "suggest", "by"):
            if key not in ev:
                problems.append(f"{where}: missing {key!r}")
        for key, want in REQUIRED.items():
            if isinstance(ev.get(key), dict):
                if missing := want - set(ev[key]):
                    problems.append(f"{where}: {key} lacks {sorted(missing)}")
                if extra := set(ev[key]) - want:
                    problems.append(f"{where}: {key} has unknown keys {sorted(extra)}")
            elif key in ev:
                problems.append(f"{where}: {key} must be an object")
        if ev.get("recipe") != rid:
            problems.append(f"{where}: recipe is {ev.get('recipe')!r}, want {rid!r}")
        if (ev.get("probe") or {}).get("passed") is not True:
            problems.append(f"{where}: the Probe did not pass")
        if (ev.get("suggest") or {}).get("picked") is not True:
            problems.append(f"{where}: vesta suggest did not pick it")
        ref = ev.get("reference")
        if ref and ref != rid:  # a proxy copy: equal to its reference recipe except card and proofs
            if ref not in ours:
                problems.append(f"{where}: reference {ref!r} is not a recipe of this Registry")
            else:
                strip = lambda r: {k: v for k, v in r.items() if k not in ("card", "proof")}
                if strip(recipe) != strip(ours[ref][1]):
                    problems.append(f"{rel(path)}: a proxy copy of {ref} differs from it outside card and proof")
    for p in sorted(EVIDENCE.rglob("*.json")):
        rid = f"{p.parent.name}/{p.stem}"
        if rid not in ours:
            problems.append(f"{rel(p)}: no recipe {rid} for this evidence")
    return finish(problems, f"evidence of {len(ours)} recipe(s)")


def image_allowed(image, prefixes):
    """Vesta's config.ImageAllowed: the repository, without tag and digest, equals a prefix or lies under it."""
    repo = image.split("@", 1)[0]
    last = repo.rsplit("/", 1)
    if ":" in last[-1]:
        repo = repo[: len(repo) - len(last[-1]) + last[-1].index(":")]
    return any(repo == p or repo.startswith(p + "/") for p in prefixes)


def images(prefixes):
    if not prefixes:
        print("error no allowlist given")
        return 1
    problems, n = [], 0
    for kind in ("engines", "launches"):
        for _, (path, obj) in entries(REG, kind).items():
            image = obj.get("image")
            if not image:
                continue
            n += 1
            if not image_allowed(image, prefixes):
                problems.append(f"{rel(path)}: image {image} is not under Vesta's images.allow ({', '.join(prefixes)})")
    return finish(problems, f"{n} image(s)")


def drift(sybil):
    sreg = Path(sybil) / "registry"
    problems = []
    for kind in KINDS:
        theirs = entries(sreg, kind)
        for eid, (path, obj) in entries(REG, kind).items():
            if eid in theirs and theirs[eid][1] != obj:
                problems.append(f"{rel(path)}: {kind[:-1]} {eid} differs from Sybil's {rel(theirs[eid][0])}")
    theirs = recipes(sreg)
    for rid, (path, obj) in recipes(REG).items():
        if rid not in theirs:
            continue
        t = theirs[rid][1]
        for key in ("weights", "engine", "set", "card"):
            if obj.get(key) != t.get(key):
                problems.append(f"{rel(path)}: {key} differs from Sybil's ({obj.get(key)!r} here, {t.get(key)!r} there)")
        if any(p.get("withdrawn") for p in t.get("proof", [])):
            problems.append(f"{rel(path)}: Sybil's Registry withdrew {rid}")
    return finish(problems, "clash and drift against Sybil")


def upstream(sybil):
    theirs = recipes(Path(sybil) / "registry")
    missing = [rid for rid in recipes(REG) if rid not in theirs]
    print(f"{len(missing)} recipe(s) Sybil's Registry does not hold yet (upstream candidates)")
    for rid in missing:
        print(f"- {rid}")
    return 0


def main(argv):
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    if cmd == "overlay" and len(args) == 2:
        return overlay(*args)
    if cmd == "evidence" and not args:
        return evidence()
    if cmd == "images":
        return images(args)
    if cmd in ("drift", "upstream") and len(args) == 1:
        return {"drift": drift, "upstream": upstream}[cmd](args[0])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

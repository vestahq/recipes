# The Vesta Registry

A small catalogue of tested first models: one recipe per kind of machine that [Vesta](https://getvesta.app) installs
by itself on a new Host. Vesta reads it after your own Cookbook and before
[Sybil's Registry](https://github.com/sybil-solutions/local-ai-registry), the broad catalogue this one stays a narrow
companion of. The rules are Vesta's decision record 0025 ("A small Vesta Registry of tested first models is read before
Sybil's"); this page is their short form.

## What is in it

One first model per machine class: Apple Silicon with 16, 24 and 32 GB; NVIDIA with 12, 16, 24 and 32 GB; CPU
(x86-64 with AVX2). Each class's recipe is proven on its reference card, the slowest common card of the class, and
copied onto the class's other cards with a `proxy` proof that names the reference card. Beside the recipes: the card
files, engine profiles and launches they need, and nothing else (no Drafts, adapters, aliases, Pools or Plans).

```
registry/            Sybil's format, unchanged: every file passes Sybil's lab.py check
  cards/<vendor>/<card>.json
  engines/<id>.json
  launches/<id>.json
  recipes/<vendor>/<card>/<stem>.json
  models.json
evidence/<card>/<stem>.json   one per recipe: what Sybil's format cannot hold; Vesta does not read it
```

A recipe moves to or from Sybil's Registry by copying its files. A card, engine profile or launch whose id Sybil also
has is a copy of Sybil's; a recipe whose id Sybil also has has Sybil's weights, engine, settings and card (its proofs
may differ). Once merged, a recipe's launch never changes: another launch is another recipe, and one that stops
working gets a `withdrawn` proof rather than being deleted.

## What qualifies a recipe

Measured on a real machine with the reference card, never estimated:

1. a passing lab proof from `vesta prove` (all six gates: load, chat, reasoning, tools, context, speed);
2. a passing Probe (`vesta exam probe`: 90 % tool-call accuracy or more, no silent stops) against its Deployment;
3. `vesta suggest` with its defaults picks it on a Host with that card (its size is known, it fits with the reserve,
   it reaches 20 tok/s with chat and tools, it downloads in 8 GiB or less);
4. its container images match Vesta's default `images.allow`, so it starts with no override.

An Exam summary is added only when the maintainer ran one; it decides between two candidates for a class.

## The evidence file

`evidence/<card>/<stem>.json`, for the recipe `registry/recipes/<vendor>/<card>/<stem>.json`:

```json
{
  "recipe": "<card>/<stem>",
  "reference": "<reference card>/<stem>",
  "proof": {"at": "2026-12-28", "on": "owner", "log": "sha256:..."},
  "probe": {"at": "2026-12-28", "vesta": "0.1.0", "accuracy": 0.95, "silent_stops": 0, "passed": true},
  "suggest": {"at": "2026-12-28", "vesta": "0.1.0", "picked": true},
  "exam": {"name": "...", "hash": "...", "completion": 0.8, "tool_accuracy": 0.95, "silent_stops": 0, "cost_per_solved": 0.01},
  "by": "who ran it, on which machine",
  "upstream": "https://github.com/sybil-solutions/local-ai-registry/pull/..."
}
```

`reference` is the recipe itself on the reference card; a proxy copy names the reference card's recipe. `exam` and
`upstream` are optional; nothing else is allowed.

## Adding or replacing a recipe

Open a pull request with the recipe, the files it needs and its evidence file; the template lists what to tick. Anyone
may; the Vesta maintainer reviews and merges (`.github/CODEOWNERS`). A class has one first model: replacing it takes
evidence on the same reference card that beats the current one's. Offering a recipe to Sybil's Registry is a person's
choice, through `vesta publish --to sybil`; record its pull request in `upstream`.

## CI

`.github/workflows/ci.yml` runs on every pull request, on `main` and daily, and must pass to merge:

1. **format**: Sybil's `lab/lab.py check` at Sybil's HEAD, with this `registry/` laid over a clone of Sybil's so
   engine ids resolve;
2. **Vesta load**: the latest Vesta release and Vesta's `main` load `registry/` (`vesta cookbook check` with a
   throwaway `host.json` whose Cookbook is empty);
3. **evidence**: every recipe has its evidence file, its Probe passed and `suggest.picked` is true; a proxy copy
   equals its reference recipe except `card` and its proofs;
4. **images**: every container image is under the released Vesta's default `images.allow`, read from the binary;
5. **clash and drift** against Sybil's HEAD, as above, and no recipe held here is withdrawn there;
6. a report, never a failure, of the recipes Sybil does not hold yet.

Run them locally with `python3 ci/check.py` (its help lists the subcommands) and `ci/vesta.sh load|allow BIN`.

## Licence

MIT, as Sybil's Registry, so recipes move both ways.

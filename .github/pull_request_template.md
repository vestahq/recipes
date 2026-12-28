## Recipe

- Recipe: `registry/recipes/<vendor>/<card>/<stem>.json`
- Machine class and reference card:
- New first model for its class, or replaces one (link the current one's evidence and say how this beats it):

## Evidence

- [ ] `evidence/<card>/<stem>.json` is in this pull request, filled from my own runs on a real machine with the reference card (never estimated)
- [ ] lab proof from `vesta prove` passed all six gates (its `log` hash is in `proof`)
- [ ] `vesta exam probe` passed: 90 % tool-call accuracy or more, no silent stops
- [ ] `vesta suggest` with its defaults picked this recipe on a Host with the card (`suggest.picked: true`)
- [ ] its container images run under Vesta's default `images.allow` (no `--allow-image`)
- [ ] proxy copies onto the other cards of the class each carry a `proxy` proof and an evidence file whose `reference` is the reference card's recipe
- [ ] card files, engine profiles and launches that Sybil's Registry already has are copied unchanged

Sybil pull request (if offered upstream):

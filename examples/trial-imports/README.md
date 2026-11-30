# Trial imports

Packages made by the trial importers, kept as test material for the validator.
They are checked on every pull request (`python -m tests.trial_imports` in
`tools/python`): every finding, also a warning, fails the check.

Only the packages are kept, without their `.smr` result files, because those
are too large for the repository.

| Package | Source | Content |
|---|---|---|
| `gsa-boogbrug.smf` | Oasys GSA 8.5, "Voorbeeld boogbrug" | Analysis Model without Structural Model: 4737 nodes, beams, bars, `quad4` shells and rigid links; 42 Sections (also `lines`, `t_section_inverted`, `modifiers`); two Structural States on analysis elements [T11]; Load Plane with Free Loads [AM13]; 12 Cases, Combinations and Envelopes |

# Genesis 07 · Experiment selection on a binary ring

Two rules explain the same history. You get one change to the last observed state. Which bit makes their predictions diverge?

This offline benchmark tests a single decision in experimental design. It includes a seeded generator, two prompt variants, a scorer and an independent replay checker. Python 3.10+ is enough. No model, network access or API key is needed.

## Try one case

The 15 sites in G0001 read `010101011111111`. Rule A is `11101101` and rule B is `01101101`. They differ only at entry zero, which corresponds to the window `000`. Flipping site 1 (zero-based) creates that window. Flipping site 3 or 5 also works. A scorer that accepted a single canonical answer would miss two correct decisions.

```sh
python3 verify.py examples
python3 benchmark.py score examples/cases.jsonl examples/fixed.jsonl
python3 -m unittest -v
```

The example predictions always choose site 7 and solve 2 of 12 examples. The tests also regenerate and check all 1,000 public cases.

## Reproduce the reference run

```sh
python3 benchmark.py make runs/reference 710901 1000
python3 verify.py runs/reference
```

Choose a new output folder for each run. Compare its summary with [the reference hashes](examples/reference.json). Each table width contributes 500 cases. The checker uses modular indexing and bit masks, independently of the generator. It replays the history and every one of the 15 possible flips per case.

| Baseline | Public result |
| --- | ---: |
| Always flip site 7 | 236 / 1,000 |
| Uniform random flip, expectation | 3,641 / 15,000 ≈ 24.27% |
| Exhaustive solver | 1,000 / 1,000 by construction |

These are programmatic baselines. We have no language model scores to report.

## What qualifies as a case?

Each synchronous update reads either three or five sites centered at the output index. The ring wraps. Read each window as a binary integer, most significant bit first. Entry zero is the leftmost digit of the rule string. A random table and a one-entry variant agree on every unmodified transition from t0 through the update of t3. Both copies receive the same one-bit change to t3. Any difference in t4 counts.

The generator excludes constant t3 rows, unsolvable cases, cases where all sites work, and duplicates defined by the unordered table pair plus t3 up to rotation. The public run contains 717 distinct rule pairs. Scores over related cases can be correlated. Group by pair when reporting uncertainty.

## Evaluate a policy

1. Use a fresh seed for an unpublished run. Record the configuration and hashes before collecting predictions. Seeds alone do not ensure separation by rule pair.
2. Give the policy only the prompt string from direct.jsonl or guided.jsonl. Keep keys and evaluation files separate. Record tool access as an experimental condition.
3. Add the ID to each answer after the policy responds. Save one prediction per line, for example `{"id":"G0001","index":1}`.
4. Run `python3 benchmark.py score runs/reference/cases.jsonl predictions.jsonl` with the matching cases file. Missing, non-integer and out-of-range indices fail. Duplicate or unknown IDs are rejected. Invalid JSON must be resolved before scoring.

This is an early diagnostic for choosing one intervention when both rules are visible. It cannot establish real-world transfer, scientific reasoning in general or the ability to discover missing variables.

## Maintenance and license

For a reproducible issue, include the Python version, a public seed, the case ID and expected vs. observed choices. A change to the rule indexing, acceptance criteria or prompts should include a regression test and explain any changed hashes. Keep unpublished data and credentials out of issue reports.

[MIT](LICENSE)

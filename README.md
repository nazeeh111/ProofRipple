<p align="center"><img src="docs/media/v0.3/wordmark.svg" alt="PROOFRIPPLE · Follow the consequences" width="820"></p>
<p align="center">
<a href="https://github.com/nazeeh111/ProofRipple/actions/workflows/ci.yml"><img src="https://github.com/nazeeh111/ProofRipple/actions/workflows/ci.yml/badge.svg" alt="Tests and Lean verification"></a>
<img src="https://img.shields.io/badge/Lean-4.33.1-9ac9b2" alt="Lean 4.33.1">
<img src="https://img.shields.io/badge/Mathlib-pinned-9ac9b2" alt="Pinned Mathlib">
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-9ac9b2" alt="MIT license"></a>
</p>

**A checked theorem is only the beginning. Follow what it enables.**

ProofRipple derives consequences of supported Lean theorems, checks their proof terms, then measures whether reusing them helps a bounded search. The LAB makes the exact statements, premises, dependencies and saved evidence inspectable.

<picture><source media="(max-width: 600px)" srcset="docs/presentation/consequence-phone.svg"><img src="docs/presentation/consequence.svg" alt="Explicit implication assumptions yield a checked p4 to p11 consequence. Adding it changes this saved eight-expansion example from one to four solved goals; a longer chain still solves none." width="1120"></picture>

This core-Lean illustration uses arbitrary propositions and explicit implication hypotheses. Its 1/4 → 4/4 result is a selected case, **not a new mathematical result or general performance claim**. A longer retained case remains 0/4. Bounded failure is not a counterexample. [Exact types, raw runs and portable case](docs/presentation/README.md).

## Reproduce the four searches offline

Once installed, try the retained implication run from the checkout. Python
recreates the selection and searches at the original budget before trying the
second budget. This step requires no Lean installation.

```sh
proofripple verify-run docs/presentation/selected --at-budget 5
```

| Expansions per goal | Starting registry | With `ripple_p4_p11` | Newly solved |
| --- | ---: | ---: | ---: |
| 8 · original | 1/4 | 4/4 | 3 |
| 5 · alternative | 0/4 | 4/4 | 4 |

The apparent extra gain at five comes from a **weaker baseline**. The augmented
search solves the same four goals at both budgets. Try the same command with
`docs/presentation/negative` to see a case that still solves none at eight.
A search that runs out of expansions leaves a question open.

[Read the verification fields and reproduce the negative control](docs/replaying-runs.md) ·
[Inspect individual goals](docs/presentation/README.md)

## Try one small, fresh proof

Python 3.10+, no runtime Python packages or keys. Install this checkout with `python -m pip install .`. Recorded LAB evidence opens without Lean; fresh core checks need the pinned **Lean 4.33.1** on PATH, without Mathlib.

```sh
proofripple lab --port 0
# Open the printed loopback URL. No browser opens automatically.
```

Choose **Implication calculus**, **Graph heuristic**, one selected consequence and eight search expansions. Run exploration, inspect a candidate's proof and assumptions, then change the budget to five and run again. Export run JSON or Lean. A fresh page can import the JSON, explicitly marked file-reported until rechecked. [Actual edited workspace](docs/presentation/lab-desktop.png) · [Phone capture](docs/presentation/lab-phone.png).

```sh
proofripple discover examples/invariants.json --method graph --select 1 --budget 8 --out outputs/logic-fresh
proofripple verify-run outputs/logic-fresh --replay --recheck
```

Use a new output directory each time. [Portable example and offline reader](docs/presentation/proofripple-case.zip) · [Reopen and trust boundaries](docs/presentation/README.md#reopen-the-portable-case).

## Recorded Mathlib context

This checkout is **0.3.2.dev0**, an unreleased workbench successor. The original v0.3.1 release and all recorded study artifacts remain unchanged. The recorded v0.3 study evaluates Mathlib set algebra. Its learned policy does not establish an advantage over dynamic greedy selection. The retained evidence contains all 1,997 expected declaration audits; a separate general automation control checks all 254 held-out goals after a documented preprocessing fix.

[Recorded Mathlib workspace and verification scope](docs/media/current/README.md) · [Watch the actual LAB](docs/media/v0.3/walkthrough.mp4) · [Research report](docs/mathlib-research-report.md) · [Download v0.3.1](https://github.com/nazeeh111/ProofRipple/releases/tag/v0.3.1).

## Open the laboratory

Python 3.10+, CPU, no runtime Python dependencies or API keys. Recorded evidence opens without Lean. Fresh Mathlib checks require the pinned Lean toolchain and targeted Mathlib cache.

```sh
git clone https://github.com/nazeeh111/ProofRipple.git
cd ProofRipple
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
proofripple lab
```

Open **http://127.0.0.1:8765/lab/**. The first screen displays the recorded Mathlib example. Select a proof step to inspect its full relation and required premises; Tab and Enter operate the graph controls, and ArrowRight scrolls the focused graph. Inspect assumptions, change ranking or budgets, and export the Lean source. Imported runs are explicitly file-reported. To run a fresh example with core Lean alone, choose **Implication calculus**, then **Run exploration**. Fresh Mathlib checks require the separately prepared pinned cache below.

`proofripple lab --port 0` selects an available loopback port and prints its URL. No browser opens automatically. Ctrl-C stops the server. `proofripple --version` identifies the installed delivery.

For fresh formal verification, [install elan](https://github.com/leanprover/elan), then:

```sh
elan toolchain install leanprover/lean4:v4.33.1
python3 scripts/setup_mathlib.py
proofripple doctor
proofripple demo --domain mathlib --out outputs/mathlib-demo
```

The wheel includes the recorded evidence and linked proof/driver source for inspection. The installed LAB serves driver source under `/scripts/`; run the setup and reproduction scripts from the source checkout. Fresh verification still requires Lean and Mathlib.

The setup fetches the required lattice/set cache, not a full Mathlib build. [Pinned runtime and offline checks](docs/mathlib-setup.md).

## From a theorem to a useful consequence

The [canonical Mathlib example](examples/mathlib_sets.json) starts from `inf_sup_left`, a distributivity theorem. Expressions describe unions and intersections of six arbitrary `Set Nat` variables. The engine applies checked lattice rules, including genuinely two-premise steps.

1. **Import** the registered theorem and inspect its exact Lean type, dependencies and axioms.
2. **Explore** seed-dependent consequences, excluding recognized identities, prior-index statements and held-out answers.
3. **Prove** candidates in an independent pinned Lean process. The example passes all 15 expected declaration audits.
4. **Evaluate** the selected portfolio: with three lemmas and eight goal visits, the example improves from **0/1 to 1/1**.
5. **Inspect and reuse** the actual AND/OR proof tree and [exported Lean source](artifacts/mathlib/Demo.lean).

This hand-declared example illustrates the workflow. Performance claims use the separate frozen study below. The facts are known mathematics; a bounded search failure does not establish mathematical necessity or global novelty.

## Does learned ranking help?

The prospectively frozen study uses **40 training, 12 validation and 24 test contexts**, with **254 retained test goals**. Twenty-three test contexts have more candidates than the largest five-lemma budget. All ten policies use the same candidate pools and nine fixed combinations of lemma and search budgets.

The compact seven-member ridge ensemble predicts usefulness conditional on the already selected portfolio. Its 6,180 training examples include zero outcomes, structural features, symbolic syntax hashes, training-only rule reuse and portfolio features. It rescores after every choice. It uses no pretrained embeddings, language model or graph neural network.

| Selection policy | Mean gain over starting registry, all nine profiles |
| --- | ---: |
| Dynamic greedy coverage | +25.46 pp |
| Complementary-branch heuristic | +25.03 pp |
| Structural learned ablation | +24.85 pp |
| Portfolio-aware learned ensemble | +24.82 pp |
| Static structural estimate | +24.46 pp |
| Singleton/static learned ablation | +23.06 pp |

The primary learned-minus-greedy difference is **−0.64 percentage points**, with a paired context bootstrap interval of **[−1.55, +0.20] pp**. This does not establish a learned advantage. At the default three-lemma/eight-visit profile, learned solves **82/254**, greedy **96/254**, and the starting registry **0/254**. These raw totals use a different weighting from the primary context average.

All nine profiles, ten policies, five random repetitions, ablations, costs, decisions and uncertainty are published. Repeated goals across budget profiles are not independent tasks. No test-driven model or budget tuning was used to force a win.

**General automation solves all 254 goals unaided.** The original registered control failed because preprocessing treated “nothing to simplify” as an error. Its failed bundles remain published. A separate post-study repair inserts only `try` before the same preprocessing tactic; all exact goal types and resource limits are preserved, and fresh checks pass 254/254. This puts the bounded-search gains in context and makes no unrestricted prover-superiority claim. [Control provenance and independent review](docs/independent-review-v0.3.md).

```sh
# Full fixed study; CPU training plus fresh Lean checks can take about half an hour
proofripple benchmark --domain mathlib --certify \
  --frozen-protocol artifacts/mathlib --out outputs/reproduction

# Reproduce the separately repaired automation control
python3 scripts/mathlib_automation_control.py \
  --contexts artifacts/mathlib/contexts.json.gz \
  --original-controls artifacts/mathlib/automation \
  --out outputs/repaired-control

python -m unittest discover -s tests -v
node --test tests/*.test.cjs
```

[Full results](docs/mathlib-research-report.md) · [Frozen protocol](artifacts/mathlib/frozen-protocol.json) · [Prospective review](docs/mathlib-protocol-review.md) · [Independent artifact review](docs/independent-review-v0.3.md)

## Import and integrate

```sh
proofripple import-declaration inf_sup_left --out outputs/imported
proofripple discover examples/mathlib_sets.json --out outputs/custom
proofripple export-seed examples/mathlib_sets.json --out outputs/MathlibSeed.lean
proofripple discover outputs/MathlibSeed.lean --out outputs/from-lean
proofripple demo --domain mathlib --method learned --select 3 --out outputs/learned
```

The declaration registry currently supports `inf_sup_left` and `List.length_filter_le`. JSON describes validated typed expressions. The Lean importer accepts the canonical exported format and rejects appended executable commands. Arbitrary uploaded Lean modules are not executed. [Mathlib API](docs/mathlib-api.md) · [General CLI/Python API](docs/api.md).

<a id="limitations"></a>

## Trust and scope

Lean's kernel checks generated proof terms in independent memory/time-bounded processes. Exact statements, expected audit coverage, source/context hashes, dependencies and transitive axioms are retained. Mathlib permits only the standard `propext`, `Classical.choice` and `Quot.sound` foundations; custom, admitted and native-computation axioms fail closed. Imported JSON statuses are reported evidence, not self-authenticating proof.

Positive Boolean normal forms and joint variable renaming guard dataset exclusions. Search cannot use that semantic oracle as a free proof step or ranking feature. This is generated structural/statement holdout within a restricted positive-set language, not transfer to unrelated mathematics or an unrestricted Mathlib index. Formal validity does not certify empirical bookkeeping or natural-language fidelity; independent replay checks the experiment separately.

Selection and training add costs beyond the common lemma/goal-visit budgets. Selected facts can guide midpoint search as well as compress proofs. Ensemble disagreement is not a calibrated probability. Immediate marginal labels can miss future partner value. Explanations are deterministic templates grounded in actual witnesses.

## Earlier domains and research

The preserved [v0.2 list-capacity study](docs/natural-research-report.md) composes filtering, mapping, reversal and prefix bounds. Its learned policy ties graph/proof-cost selection at 15/61, with only two contexts offering a ranking choice. A separate [paired `grind` case study](docs/budgeted-automation.md) records a local automation benefit at a fixed generation limit. The [v0.1 implication testbed](docs/research-report.md) remains available.

```sh
proofripple demo --domain lists --out outputs/lists
proofripple demo --domain implications --out outputs/logic
```

[Research foundations](docs/research-foundations.md) examines theorem-discovery studies, Lean/Mathlib, MathVet, Prove2Me, Verso Blueprint, PaperVizAgent and the optional OpenAI/math case study. The contribution is an auditable theorem-to-consequence-to-utility workflow; ridge regression, bootstrap ensembles, feature hashing and graph search are established methods.

[Architecture](docs/architecture.md) · [Methodology](docs/methodology.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

MIT licensed. Lean and optional Mathlib are separately installed Apache-2.0 dependencies. [Media provenance](docs/media/README.md) records the launch capture.

### Saved run generations

`demo` and `discover` require a new `--out` directory. Each run writes `run.json`, an optional `ProofRipple.lean`, and `manifest.json` last. A failed or interrupted write can leave an incomplete directory; use a fresh destination to retry. Existing output is never overwritten. A run without Lean source contains no Lean file. `proofripple verify-run OUTPUT` checks the complete member set and byte hashes; these hashes are not a signature and do not prove the theorem. Add [`--replay`](docs/replaying-runs.md) to check the selection and search claims. `proofripple verify-run OUTPUT --recheck` explicitly reconstructs the run with the existing Lean certification path; it can return unavailable or failed, and does not run the saved Lean file as a script.

Implication batch certification writes its report, audits, captured inputs and Lean sources as a separate fresh `certification/` generation under the benchmark directory. The original benchmark inputs remain unchanged. The manifest marks a complete generation, not power-loss durability.

Recipient verification reads each regular file once with a no-follow final component and checks at most 50 MB per member and 100 MB in total. Recheck uses the admitted run bytes. Keep the parent directory stable during verification; this is not protection against an attacker replacing parent directories or changing files during the read, and the manifest is not authenticated.

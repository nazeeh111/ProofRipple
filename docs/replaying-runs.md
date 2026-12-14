# Replaying a saved exploration

Use the commands from a checkout after `python -m pip install .`. The saved
illustrations contain only conditional implications between arbitrary propositions.

## Choose the question

| Question | Command options after `proofripple verify-run DIRECTORY` |
| --- | --- |
| Did the files survive copying? | No flags. Check every manifest member and its exact byte digest. |
| Does the reported search reproduce? | `--replay` regenerates candidates, selects them and repeats both searches at the recorded budget. |
| What changes at another budget? | `--at-budget 5` first replays the original and then recomputes selection and both searches with five expansions per goal. |
| Do the original witnesses type-check? | `--recheck` constructs fresh Lean declarations from the recorded witnesses and invokes the existing verification path. |
| Do both the counts and original proofs check? | `--replay --recheck` or `--at-budget 5 --recheck`. The alternative always remains a search result. |

A matching digest cannot identify an author. A checked theorem cannot establish
how much search was needed. A reproduced search cannot establish theorem validity.
All operations use the same admitted run snapshot. Verification never executes
saved Lean text as a script or replaces the run.

## Inspect individual successes and failures

```sh
proofripple verify-run docs/presentation/selected --at-budget 5
proofripple verify-run docs/presentation/edited --replay
proofripple verify-run docs/presentation/without --replay
proofripple verify-run docs/presentation/negative --replay
```

Read `search.metrics` and the two outcomes under each entry of `search.goals`.
In the selected run, the starting registry reaches the fourth goal in eight
expansions. With five available it no longer does. The selected consequence
takes the augmented search to that goal in two expansions at either budget.
`search.alternative.same_selection` tells you whether the second policy run
kept the same IDs. Its `verification` is always `not_run`. The second command
opens a separately saved five-expansion run. The last two are controls. With
no new consequence the original counts stay 1/4 and 1/4. In the longer chain
they stay 0/4 and 0/4.

### What replay compares

Replay supports single-run generations from the ordinary implication, typed
list and Mathlib set workflows. It checks the context digest, seed, candidate
witnesses and scores, model metadata, selected IDs in order, declared budgets,
all goal paths or proof trees, expansion counts, failure states and aggregate
metrics. For Mathlib it also compares the selection trace, graph limits,
obligation visits, feature and prediction calls and heuristic work. A warm graph
cache can reduce construction work without changing a single choice. Replay
therefore excludes cache hits and misses, graph construction and preprocessing
counts, elapsed time, presentation text, proof annotations and archived
verification flags.

The same local workflow is used on both sides. A learned policy requires its
bundled model. A missing, null or incompatible model stops replay. Verification
never fits a substitute. Different software or a
custom Python experiment that used an external model, a different random seed
or separate goal overrides may fail to reproduce. Restore that environment and
the original inputs before drawing conclusions. A repeatable result establishes
the behavior of this bounded search on its recorded context. It cannot establish
coverage of all proofs, priority of a mathematical result or superiority on
held-out workloads.

### What Lean checks

```sh
lean --version
proofripple verify-run docs/presentation/selected --replay --recheck
```

Even by itself, `--recheck` rejects contradictory evidence before starting
Lean. It checks the recorded workload, the selected IDs, the expansion limits
and the counts implied by the saved outcomes. This requires no ranking model.
A plausible count could still be wrong. Add `--replay` to check the actual
decisions and work against a fresh search.

Use the pinned Lean 4.33.1 compiler. Set workloads additionally need the
[pinned Mathlib cache](mathlib-setup.md). The existing checker builds terms for
the supported declarations, then inspects the declaration and axiom reports.
The core implication case requires no axioms. Other supported domains have
their own explicit foundational allowances. See Lean’s [kernel description](https://lean-lang.org/doc/reference/latest/Elaboration-and-Compilation/)
and [axiom tracking](https://lean-lang.org/doc/reference/latest/Axioms/).

`run_sha256` identifies the inspected JSON. With `--recheck`, `source_sha256`
identifies the rebuilt Lean source. If an original Lean file exists,
`saved_source_matches` checks exact agreement. A proposed run without an original
source returns null there. `declaration_audits` counts the collected reports.
`verification` concerns the reconstructed original witnesses only. Read
`search_replayed` separately. Only `kernel_verified` is a passing Lean result.

A successful check exits 0. Exit 2 with a replay difference names the first
inconsistency on stderr. Recover the original data, checkout and model before
retrying. A missing compiler or failed proof also exits 2 and reports its
diagnostic in JSON. If the regenerated source differs, keep both versions
separate and inspect the original environment. Use a fresh directory for any
new `discover` run.

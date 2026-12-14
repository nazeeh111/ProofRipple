"""Replay the recorded workflow without trusting a saved score or running Lean."""
from __future__ import annotations

import copy
import json

from . import workflow
from .engine import context_hash


def _same(saved, expected, field):
    # JSON distinguishes a numeric counter from a Boolean or string.
    if json.dumps(saved, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True, allow_nan=False):
        raise ValueError(f"Search replay differs at {field}")


def _proposal(item):
    # Certification replaces annotations and rendered Lean text. The actual
    # proof witnesses are path (core) or proof_ast (Mathlib).
    annotations = {"status", "axioms", "dependencies", "explanation", "proof", "statement", "inference_rule"}
    return {key: value for key, value in item.items() if key not in annotations}


def _check_search(saved, fresh, mathlib):
    for field in ("schema_version", "budget", "ranking_model", "selected", "metrics"):
        _same(saved[field], fresh[field], field)
    _same(saved.get("domain"), fresh.get("domain"), "domain")
    if mathlib:
        # Graph construction/cache counters and elapsed times vary by process.
        _same(saved["selection_cost"]["selection_trace"], fresh["selection_cost"]["selection_trace"],
              "selection trace")
        if "seed" in saved:
            _same(_proposal(saved["seed"]), fresh["context"]["seed"], "seed")
    else:
        _same(_proposal(saved["seed"]), _proposal(fresh["seed"]), "seed")
    for field in ("candidates", "goals"):
        entries = saved[field]
        if not isinstance(entries, list) or len(entries) != len(fresh[field]):
            raise ValueError(f"Search replay differs at {field} count")
        for index, (before, after) in enumerate(zip(entries, fresh[field])):
            if field == "candidates":
                before, after = _proposal(before), _proposal(after)
            _same(before, after, f"{field}[{index}] ({after['id']})")


def _summary(run):
    return {
        "budget": run["budget"], "selected": run["selected"], "metrics": run["metrics"],
        "goals": [
            {"id": goal["id"], **{
                variant: {key: goal[variant][key] for key in ("solved", "expansions")}
                for variant in ("baseline", "augmented")
            }} for goal in run["goals"]
        ],
    }


def replay_run(run, *, at_budget=None):
    """Check deterministic search evidence. A second budget is a new, unproved exploration."""
    try:
        return _replay(copy.deepcopy(run), at_budget)
    except (KeyError, IndexError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError(f"Incomplete or invalid search evidence: {exc}") from exc


def _replay(run, at_budget):
    context = run["context"]
    domain = context.get("domain")
    if domain not in (None, "list-capacity", "mathlib-set-lattice"):
        raise ValueError("Search replay requires a supported context domain")
    mathlib = domain == "mathlib-set-lattice"
    _same(run["schema_version"], 1, "schema version")
    _same(run["context_sha256"], context_hash(context), "context digest")
    budget = run["budget"]["search_expansions" if mathlib else "search_expansions_per_goal"]
    select, method = run["budget"]["selected_lemmas"], run["metrics"]["method"]
    if type(select) is not int or not isinstance(method, str):
        raise ValueError("Missing selection count or method")
    if at_budget is not None and (type(at_budget) is not int or not 1 <= at_budget <= 128):
        raise ValueError("Alternative expansion budget must be 1..128")

    # Share a single model snapshot across both budgets. Replay may never
    # silently train a replacement model when the recorded assets are absent.
    models = {}

    def frozen(name):
        if name not in models:
            models[name] = workflow.load_model(name, frozen_only=True)
        return models[name]

    def evaluate(limit):
        return workflow._execute(context, limit, select, False, method, model_loader=frozen)

    fresh = evaluate(budget)
    _check_search(run, fresh, mathlib)
    result = {
        "domain": domain or "implications", "context_sha256": fresh["context_sha256"],
        **_summary(fresh),
    }
    if at_budget is not None:
        alternative = fresh if at_budget == budget else evaluate(at_budget)
        result["alternative"] = {
            **_summary(alternative), "same_selection": fresh["selected"] == alternative["selected"],
            "verification": "not_run",
        }
    return result

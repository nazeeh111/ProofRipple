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
        variable = {"obligation_build_visits", "graph_primitive_preprocess_pairs",
                    "graph_cache_hits", "graph_cache_misses", "selection_elapsed_seconds"}
        for key, value in fresh["selection_cost"].items():
            if key not in variable:
                _same(saved["selection_cost"].get(key), value, f"selection_cost.{key}")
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


def check_witness_record(run):
    """Reject internal contradictions before Lean, without loading a model or rerunning search."""
    try:
        _check_witness_record(run)
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise ValueError(f"Incomplete or invalid witness record: {exc}") from exc


def _check_witness_record(run):
    context, budget, metrics = run["context"], run["budget"], run["metrics"]
    mathlib = context.get("domain") == "mathlib-set-lattice"
    limit = budget["search_expansions" if mathlib else "search_expansions_per_goal"]
    select = budget["selected_lemmas"]
    workflow.validate_limits(limit, select)
    if run["context_sha256"] != context_hash(context):
        raise ValueError("Witness record differs from its context digest")
    timeline = run.get("timeline", [])
    if not isinstance(timeline, list) or any(not isinstance(row, dict) or
            not isinstance(row.get("stage"), str) for row in timeline):
        raise ValueError("Expected timeline rows with a stage")
    if run.get("ranking_model") is not None and not isinstance(run["ranking_model"], dict):
        raise ValueError("Expected ranking_model metadata or null")

    goals, candidates, selected = run["goals"], run["candidates"], run["selected"]
    if not all(isinstance(rows, list) for rows in (goals, candidates, selected)):
        raise ValueError("Expected arrays for goals, candidates and selected IDs")
    ids = {item["id"] for item in candidates}
    if (len(ids) != len(candidates) or not all(isinstance(i, str) for i in ids)
            or len(selected) != min(select, len(ids)) or len(set(selected)) != len(selected)
            or not ids.issuperset(selected)):
        raise ValueError("Selected IDs must be distinct available candidates within the selection budget")
    if mathlib:
        trace = run.get("selection_cost", {}).get("selection_trace")
        if trace is not None and [row["chosen_id"] for row in trace] != selected:
            raise ValueError("Selected IDs disagree with the selection trace")
    else:
        registry = {edge["id"] for edge in context["edges"]} | {context["seed"]["id"]}

    workload = context.get("goals", [])
    if len(workload) != len(goals):
        raise ValueError("Goal count differs from context")
    counts = {"goal_count": len(goals), "candidate_count": len(ids),
              "baseline_solved": 0, "augmented_solved": 0, "newly_solved": 0, "regressed": 0}
    for index, (goal, request) in enumerate(zip(goals, workload)):
        if (goal["id"] != request.get("id", f"goal_{index}")
                or any(goal[k] != request[k] for k in ("source", "target"))):
            raise ValueError(f"Goal {index} differs from context")
        for variant in ("baseline", "augmented"):
            result = goal[variant]
            solved, used = result["solved"], result["expansions"]
            if type(solved) is not bool or type(used) is not int or not 0 <= used <= limit:
                raise ValueError(f"Invalid {variant} result or expansion count for goal {index}")
            if mathlib:
                if used == 0 or solved != (result["proof"] is not None):
                    raise ValueError(f"Invalid {variant} proof evidence for goal {index}")
            else:
                path = result["path"]
                allowed = registry if variant == "baseline" else registry.union(selected)
                trivial = goal["source"] == goal["target"]
                if (not isinstance(path, list) or len(path) > used or not allowed.issuperset(path)
                        or trivial != (used == 0) or solved != (trivial or bool(path))):
                    raise ValueError(f"Invalid {variant} path or selection for goal {index}")
            counts[variant + "_solved"] += solved
        if not selected and goal["baseline"] != goal["augmented"]:
            raise ValueError(f"Different searches without selected consequences for goal {index}")
        before, after = goal["baseline"]["solved"], goal["augmented"]["solved"]
        counts["newly_solved"] += after and not before
        counts["regressed"] += before and not after
    counts["marginal_solved"] = counts["augmented_solved"] - counts["baseline_solved"]
    for key, expected in counts.items():
        if type(metrics[key]) is not int or metrics[key] != expected:
            raise ValueError(f"Reported {key} contradicts the witness record")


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
    except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError, RecursionError) as exc:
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

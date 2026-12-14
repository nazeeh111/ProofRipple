"""Search evidence and proof checking answer different questions."""
import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from proofripple import cli, publication, workflow
from proofripple.replay import replay_run

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "docs/presentation"


def archived(name="selected"):
    return publication.admit(CASES / name)[1]


def invoke(*args):
    output, errors = io.StringIO(), io.StringIO()
    with redirect_stdout(output), redirect_stderr(errors):
        code = cli.main(list(args))
    return code, json.loads(output.getvalue()) if output.getvalue() else None, errors.getvalue()


class ReplayTests(unittest.TestCase):
    def test_all_four_saved_outcomes_and_the_edited_budget(self):
        for case, counts in [("selected", (1, 4)), ("without", (1, 1)), ("negative", (0, 0)), ("edited", (0, 4))]:
            with self.subTest(case=case):
                run = archived(case)
                original = copy.deepcopy(run)
                report = replay_run(run)
                measured = report["metrics"]
                self.assertEqual((measured["baseline_solved"], measured["augmented_solved"]), counts)
                self.assertEqual(run, original)
        code, result, _ = invoke("verify-run", str(CASES / "selected"), "--at-budget", "5")
        self.assertEqual(code, 0)
        self.assertTrue(result["search_replayed"])
        self.assertFalse(result["lean_rechecked"])
        self.assertEqual(result["run_sha256"], hashlib.sha256((CASES / "selected/run.json").read_bytes()).hexdigest())
        second = result["search"]["alternative"]
        self.assertEqual(second["verification"], "not_run")
        self.assertTrue(second["same_selection"])
        for field in ("metrics", "selected", "budget", "goals"):
            self.assertEqual(second[field], replay_run(archived("edited"))[field])

    def test_changed_claims_fail_even_when_a_fresh_manifest_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            for field in ("selection", "goal", "budget", "metric", "context", "candidate", "seed", "bool", "omission"):
                run = archived()
                if field == "selection":
                    run["selected"] = []
                elif field == "goal":
                    run["goals"][0]["baseline"]["expansions"] -= 1
                elif field == "budget":
                    run["budget"]["search_expansions_per_goal"] = 2
                elif field == "metric":
                    run["metrics"]["augmented_solved"] = 0
                elif field == "context":
                    run["context_sha256"] = "0" * 64
                elif field == "candidate":
                    run["candidates"][0]["path"].reverse()
                elif field == "seed":
                    run["seed"]["target"] = "p0"
                elif field == "bool":
                    run["metrics"]["baseline_solved"] = True
                else:
                    run["goals"].pop()
                path = str(cli.save_run(run, Path(folder) / field))
                with self.subTest(field=field), patch.object(cli, "certify_run") as certify:
                    code, integrity, _ = invoke("verify-run", path)
                    self.assertEqual(code, 0)
                    self.assertFalse(integrity["search_replayed"])
                    code, result, errors = invoke("verify-run", path, "--replay", "--recheck")
                    self.assertEqual(code, 2)
                    self.assertIsNone(result)
                    self.assertIn("Search replay differs", errors)
                    certify.assert_not_called()

    def test_mathlib_and_lists_replay_without_compilers_or_training(self):
        for fixture in ("mathlib_sets.json", "list_capacity.json"):
            context = json.loads((ROOT / "examples" / fixture).read_text())
            for method in (None, "learned"):
                with self.subTest(fixture=fixture, method=method):
                    run = workflow.run_context(context, method=method, verify=False)
                    report = replay_run(run, at_budget=3)
                    self.assertEqual(report["metrics"], run["metrics"])
                    self.assertEqual(report["selected"], run["selected"])
                    self.assertEqual(report["alternative"]["metrics"],
                                     workflow.run_context(context, budget=3, method=method, verify=False)["metrics"])
                    if fixture.startswith("mathlib"):
                        run["candidates"][0]["proof_ast"] = {}
                        with self.assertRaisesRegex(ValueError, "candidates"):
                            replay_run(run)
                    elif method:
                        with tempfile.TemporaryDirectory() as folder, patch.object(workflow, "data_root", return_value=Path(folder)), \
                                patch("proofripple.natural_model.train_natural_model") as train:
                            with self.assertRaisesRegex(ValueError, "frozen"):
                                replay_run(run)
                            train.assert_not_called()

    def test_replay_uses_one_admitted_snapshot_and_no_proof_annotations(self):
        run = archived()
        run["verification"] = {"status": "unavailable"}
        run["candidates"][0]["status"] = "proposed"
        with tempfile.TemporaryDirectory() as folder:
            path = cli.save_run(run, Path(folder) / "run")
            read = publication._read_regular

            def capture(file, limit):
                data = read(file, limit)
                if file.name == "run.json":
                    file.write_bytes(b"{}")
                return data

            with patch.object(publication, "_read_regular", side_effect=capture):
                code, result, _ = invoke("verify-run", str(path), "--replay")
            self.assertEqual(code, 0)
            self.assertEqual(result["search"]["metrics"], run["metrics"])
            self.assertNotIn("verification", result)
            self.assertEqual(invoke("verify-run", str(path), "--replay")[0], 2)

    def test_unavailable_compiler_and_different_source_are_distinct(self):
        with patch("proofripple.lean.shutil.which", return_value=None):
            code, report, _ = invoke("verify-run", str(CASES / "selected"), "--replay", "--recheck")
        self.assertEqual(code, 2)
        self.assertTrue(report["search_replayed"])
        self.assertFalse(report["lean_rechecked"])
        self.assertEqual(report["verification"], "unavailable")
        self.assertTrue(report["saved_source_matches"])
        self.assertIn("Lean is missing", report["diagnostic"])
        with tempfile.TemporaryDirectory() as folder:
            run = archived()
            run["lean_source"] += "\n-- different stored text\n"
            path = cli.save_run(run, Path(folder) / "different")
            rebuilt = {"verification": {"status": "kernel_verified"}, "lean_source": archived()["lean_source"]}
            with patch.object(cli, "certify_run", return_value=rebuilt):
                code, result, _ = invoke("verify-run", str(path), "--recheck")
            self.assertEqual(code, 2)
            self.assertFalse(result["saved_source_matches"])
            self.assertFalse(result["search_replayed"])

    def test_limits_and_ambiguous_records(self):
        for value in (0, 129, True, 1.5):
            with self.assertRaisesRegex(ValueError, "1..128"):
                replay_run(archived(), at_budget=value)
        for raw in (b'{"count": 1, "count": 0}', b'{"score": NaN}', b'{"score": 1e400}'):
            with tempfile.TemporaryDirectory() as folder:
                path = publication.publish(Path(folder) / "case", {"run.json": raw}, "run")
                with self.assertRaises(ValueError):
                    publication.admit(path)

    def test_invalid_frozen_models_cannot_trigger_training(self):
        context = cli.load_context(ROOT / "examples/invariants.json")
        run = workflow.run_context(context, verify=False)
        with tempfile.TemporaryDirectory() as folder, patch("proofripple.model.default_model") as default, \
                patch("proofripple.model.train_model") as train:
            root = Path(folder)
            model = root / "artifacts/model.json"
            model.parent.mkdir()
            path = str(cli.save_run(run, root / "run"))
            with patch.object(workflow, "data_root", return_value=root):
                for raw in ("null", "[]", "{}", "{", '{"kind":"context-bootstrap-ridge"}'):
                    model.write_text(raw)
                    with self.subTest(model=raw):
                        code, _, error = invoke("verify-run", path, "--at-budget", "5")
                        self.assertEqual(code, 2)
                        self.assertIn("Invalid frozen model", error)
            default.assert_not_called()
            train.assert_not_called()

    def test_mathlib_selection_configuration_and_work_are_replayable_across_cache_states(self):
        from proofripple.mathlib_search import _cached_obligation_graph
        context = cli.load_context(ROOT / "examples/mathlib_sets.json")
        _cached_obligation_graph.cache_clear()
        cold = workflow.run_context(context, method="learned", verify=False)
        warm = workflow.run_context(context, method="learned", verify=False)
        self.assertLess(cold["selection_cost"]["graph_cache_hits"], warm["selection_cost"]["graph_cache_hits"])
        self.assertEqual(replay_run(cold), replay_run(warm))
        for key in ("obligation_depth", "obligation_visits", "model_prediction_calls",
                    "graph_cache_capacity", "conditional_feature_calls", "selection_trace"):
            changed = copy.deepcopy(warm)
            del changed["selection_cost"][key]
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, f"selection_cost.{key}"):
                replay_run(changed)
        warm["selection_cost"]["model_prediction_calls"] = 0
        with self.assertRaisesRegex(ValueError, "model_prediction_calls"):
            replay_run(warm)

    def test_proof_only_rejects_contradictions_before_lean(self):
        changes = {
            "count": lambda run: run["metrics"].update(augmented_solved=0),
            "regression": lambda run: run["metrics"].update(regressed=True),
            "goals": lambda run: run["goals"].pop(),
            "endpoint": lambda run: run["goals"][0].update(source="p11"),
            "budget": lambda run: run["budget"].update(search_expansions_per_goal=2),
            "selection": lambda run: run.update(selected=[]),
            "unknown": lambda run: run.update(selected=["missing"]),
            "membership": lambda run: run.update(selected=[run["candidates"][0]["id"]]),
            "timeline": lambda run: run.update(timeline=[None]),
        }
        with tempfile.TemporaryDirectory() as folder, patch.object(cli, "certify_run") as certify:
            for key, change in changes.items():
                run = archived()
                change(run)
                path = str(cli.save_run(run, Path(folder) / key))
                with self.subTest(case=key):
                    code, _, error = invoke("verify-run", path, "--recheck")
                    self.assertEqual(code, 2)
                    self.assertIn("proofripple:", error)
                    if key == "timeline":
                        self.assertIn("timeline", invoke("verify-run", path, "--replay", "--recheck")[2])
            certify.assert_not_called()

    def test_proof_only_accepts_plausible_unreplayed_counts_without_models(self):
        context = cli.load_context(ROOT / "examples/invariants.json")
        run = workflow.run_context(context, verify=False)
        run["budget"]["search_expansions_per_goal"] += 1
        with tempfile.TemporaryDirectory() as folder, patch.object(workflow, "load_model") as loader, \
                patch("proofripple.lean.shutil.which", return_value=None):
            path = str(cli.save_run(run, Path(folder) / "source"))
            code, report, _ = invoke("verify-run", path, "--recheck")
            self.assertEqual(code, 2)
            self.assertEqual(report["verification"], "unavailable")
            self.assertFalse(report["search_replayed"])
            loader.assert_not_called()

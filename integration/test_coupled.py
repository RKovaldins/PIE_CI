"""Adversarial tests for coupled closure and durable consequence reuse."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe_coupled import examine_controller, examine_reviewer, load, closed_receipt


class CodingControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.module = load(HERE / "controller.py")
        self.program = self.root / "generated.py"
        self.program.write_text("def result(x):\n    return x * x\n", encoding="utf-8")
        self.binding_file = self.root / "bound-source"
        self.binding_file.write_text("fixture source", encoding="utf-8")
        self.grant = {"execution_authorized": True, "grant_id": "fixture", "directory": str(self.root),
                      "domain": "polynomial_observational_program_v0_1"}
        for key in ("python", "evaluator", "executor_binding"):
            self.grant[key] = self.module.ref(self.binding_file)
        grant_path = self.root / "grant.json"
        self.module.new(grant_path, self.grant)
        self.request = {"schema": "pie-ci-coding-controller-request-v0.1",
                        "grant_source": self.module.ref(grant_path),
                        "runtime": {"endpoint": "http://127.0.0.1:28741", "identity": "fixture",
                                    "implementation": {"coding.py": "a" * 64}, "token_file": "not-read-by-fixture"}}
        self.config = {"lease_file": str(self.root / "lease.json"), "session_id": "fixture"}
        self.task_id = "b" * 32
        self.posts = 0
        self.task_status = "completed"
        self.identity = "fixture"

    def http(self, binding, path, body=None):
        if path == "/health":
            return {"identity": self.identity, "implementation": {"coding.py": "a" * 64}}
        if path == "/coding/start":
            self.posts += 1
            self.assertEqual(body, self.grant)
            return {"task_id": self.task_id}
        tasks = {} if self.posts == 0 else {self.task_id: {
            "status": self.task_status, "domain": self.grant["domain"], "operations": 7,
            "solution": {"path": "generated.py"}, "history": [{"operation": "validate"}]}}
        return {"tasks": tasks, "decisions": 7, "returns": 7}

    def call(self, seconds=2):
        with patch.object(self.module, "coding_http", side_effect=self.http):
            return self.module.coding_call(self.config, self.request, self.root / "operation", seconds)

    def test_actual_worker_return_and_duplicate_reuse(self):
        first = self.call()
        second = self.call()
        self.assertEqual(first, second)
        self.assertEqual(self.posts, 1)
        self.assertEqual(first["worker_kind"], "CodingController")
        self.assertEqual(first["actual_consequence"]["executed_step_count"], 7)
        witness = self.module.bound(first["actual_consequence"]["execution_witness"])
        self.assertEqual(witness["actual_task"]["history"][0]["operation"], "validate")
        self.assertEqual(witness["artifact"], self.module.ref(self.program))

    def test_uncertain_start_is_never_repeated(self):
        work = self.root / "operation"
        work.mkdir()
        self.module.new(work / "coding-intent.json", {})
        with self.assertRaisesRegex(ValueError, "DISPATCH_AMBIGUOUS"):
            self.call()
        self.assertEqual(self.posts, 0)

    def test_acknowledged_task_survives_observer_deadline(self):
        self.task_status = "running"
        with self.assertRaisesRegex(ValueError, "ACKNOWLEDGED_TASK_RETAINED"):
            self.call(seconds=0)
        self.task_status = "completed"
        self.assertEqual(self.call()["worker_kind"], "CodingController")
        self.assertEqual(self.posts, 1)

    def test_runtime_identity_change_prevents_dispatch(self):
        self.identity = "different-runtime"
        with self.assertRaisesRegex(ValueError, "IDENTITY_CHANGED"):
            self.call()
        self.assertEqual(self.posts, 0)

    def test_source_change_prevents_dispatch(self):
        self.binding_file.write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "GRANT_SOURCE_CHANGED"):
            self.call()
        self.assertEqual(self.posts, 0)

    def test_changed_generated_artifact_is_not_reused(self):
        self.call()
        self.program.write_text("changed output", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ARTIFACT_CHANGED"):
            self.call()
        self.assertEqual(self.posts, 1)

    def test_runtime_implementation_change_prevents_dispatch(self):
        self.request["runtime"]["implementation"]["coding.py"] = "e" * 64
        with self.assertRaisesRegex(ValueError, "IMPLEMENTATION_CHANGED"):
            self.call()
        self.assertEqual(self.posts, 0)

    def test_unbounded_http_timeout_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "BOUNDED_TIMEOUT_REQUIRED"):
            self.module.coding_http({"endpoint": "http://127.0.0.1:28741", "timeout_seconds": 0}, "/coding")

    def test_failed_construction_is_not_a_pass(self):
        self.task_status = "blocked"
        with self.assertRaisesRegex(ValueError, "TASK_OPEN: blocked"):
            self.call()
        self.assertFalse((self.root / "operation/coding-result.json").exists())

    def test_changed_request_cannot_borrow_acknowledgement(self):
        self.call()
        self.request["runtime"]["identity"] = "other"
        with self.assertRaisesRegex(ValueError, "REQUEST_CONFLICT"):
            self.call()

    def test_nonlocal_endpoint_is_refused_before_token_access(self):
        with self.assertRaisesRegex(ValueError, "LOOPBACK_BINDING_REQUIRED"):
            self.module.coding_http({"endpoint": "http://example.com:80", "token_file": "missing"},
                                    "/coding/start", {})

    def test_ci_retains_construction_when_review_is_open(self):
        request_path = self.root / "coding-request.json"
        self.module.new(request_path, self.request)
        config = dict(self.config, repository_id=1, project_id="fixture", journal_root=str(self.root / "journal"),
                      pile_root=str(self.root / "pile"), routes={"run": {
                          "worker": "CodingController", "request_source": self.module.ref(request_path)}})
        event = {"event_key": "c" * 64, "repository_id": 1, "project_id": "fixture",
                 "runtime_binding": {"session_id": "fixture"}, "operation": "run", "budget": {"seconds": 2},
                 "authority": {"schema": "pie-original-repo-authority-v0.1", "repository": "author/original",
                               "repository_id": 1, "branch": "main", "revision": "d" * 40,
                               "source": "CONTROLLED_LOCAL_FIXTURE"}}
        with patch.object(self.module, "coding_http", side_effect=self.http), \
             patch.object(self.module, "paired_review", side_effect=ValueError("COUPLED_REVIEW_OPEN")), \
             patch.object(self.module, "native_call", side_effect=AssertionError("wrong worker")):
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "COUPLED_REVIEW_OPEN"):
                    self.module.execute_event(config, event)
        self.assertEqual(self.posts, 1)
        work = Path(config["journal_root"]) / event["event_key"]
        self.assertTrue((work / "consequence.json").exists())
        self.assertFalse((work / "result.json").exists())


class CoupledTests(unittest.TestCase):
    def test_original_repo_authority_and_advanced_head(self):
        m = load(HERE.parent / "runtime/repo_pile.py")
        a = {"schema":"pie-original-repo-authority-v0.1", "repository":"author/original",
             "repository_id":1,"branch":"main","revision":"a"*40,"source":"CONTROLLED_LOCAL_FIXTURE"}
        self.assertTrue(m.publication_ready(a, dict(a)))
        self.assertFalse(m.publication_ready(a, dict(a, revision="b"*40)))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "actual-test.json"
            path.write_text('{"actual_return":7}')
            artifact = m.ref(path)
            saved = m.record(Path(temp) / "pile", a, "test", [artifact], question="What changed?")
            self.assertEqual(saved, m.record(Path(temp) / "pile", a, "test", [artifact], question="What changed?"))
            path.write_text('{"actual_return":8}')
            with self.assertRaises(ValueError):
                m.record(Path(temp) / "pile", a, "test", [artifact], question="What changed?")

    def test_fork_resolves_to_original_authors_head(self):
        module = load(HERE.parent / ".github/PIE/adapter.py")
        seen = []
        class Reply:
            def __init__(self,value): self.value=value
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self,limit): return json.dumps(self.value).encode()
        class Opener:
            def open(self,request,timeout):
                path = request.full_url.removeprefix("https://api.github.com")
                seen.append(path)
                if path == "/repos/contributor/fork":
                    return Reply({"fork":True,"full_name":"contributor/fork","source":{"full_name":"author/original"}})
                if path == "/repos/author/original":
                    return Reply({"id":9,"full_name":"author/original","default_branch":"main"})
                return Reply({"object":{"sha":"c"*40}})
        with patch.object(module.urllib.request,"build_opener",return_value=Opener()):
            client = module.GitHub("fixture", "contributor/fork")
            authority = client.authority()
            with self.assertRaises(module.Refusal):
                client.api("/repos/author/original")
            with self.assertRaises(module.Refusal):
                client.api("/repos/contributor/fork",method="PATCH",body={})
        self.assertEqual((authority["repository"], authority["repository_id"], authority["revision"]),
                         ("author/original",9,"c"*40))
        self.assertIn("/repos/author/original/git/ref/heads/main",seen)

    def test_controller_preserves_actual_consequence_while_review_is_open(self):
        self.assertTrue(all(examine_controller(load(HERE / "controller.py")).values()))

    def test_comparison_and_anti_forgery(self):
        module = load(HERE.parent / "runtime/coupled_review.py")
        self.assertTrue(all(examine_reviewer(module).values()))

    def test_evidenced_unchanged_is_an_exit(self):
        module = load(HERE.parent / "runtime/coupled_review.py")
        self.assertTrue(module.closure_ready(closed_receipt(module)))

    def test_unresolved_is_carried(self):
        module = load(HERE.parent / "runtime/coupled_review.py")
        compared = module.compare_observations({"x": True}, {"x": False}, {"x": False})
        self.assertEqual(compared["disposition"], "OPEN")
        self.assertEqual(compared["unresolved"], ["x"])

    def test_stale_case_never_executes(self):
        module = load(HERE.parent / "runtime/coupled_review.py")
        result = module.run_review({"path": str(HERE / "controller.py"), "sha256": "0" * 64})
        self.assertEqual(result["status"], "NEEDS_BINDINGS")
        self.assertFalse(result["seats"])


if __name__ == "__main__":
    unittest.main()

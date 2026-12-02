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

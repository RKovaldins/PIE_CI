"""Adversarial adapter fixtures, not fabricated claims of native certification."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.source_admission import admit, canonical, file_ref, snapshot, STAGES
from runtime.coupled_review import compare_observations


class SourceAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.command("init", "-q")
        # Match the publication's byte-preserving Git contract. The gate must
        # reject a tested working copy whose bytes differ from its Git blob.
        (self.repo / ".gitattributes").write_bytes(b"* -text\n")
        (self.repo / "code.py").write_text("value = 1\n")
        self.commit("base")
        self.base = self.command("rev-parse", "HEAD")
        (self.repo / "code.py").write_text("value = 2\n")
        self.commit("candidate")
        self.candidate = self.command("rev-parse", "HEAD")
        self.artifact = self.save("artifact.json", snapshot(self.repo, self.base, self.candidate))
        self.authority = {"specification": {"residents": [{"id": "source", "obligations": ["Exact tree obeys the source contract"]}], "hyperedges": []}}
        self.case = self.save("case.json", {"candidate_artifact": self.artifact})
        seats = {}
        for seat in ("candidate", "core", "examiner"):
            data = compare_observations({"control": True}, {"control": True}, {"control": True})
            data["executions"] = [{"phase": phase, "returncode": 0, "stdout": '{"control": true}', "snapshot": file_ref(self.repo / "code.py")} for phase in ("before", "after")]
            seats[seat] = data
        self.review = {"schema": "pie-coupled-review-result-v0.1", "status": "COUPLED_REVIEW_CLOSED",
                       "seats": seats, "case_source": self.case, "source_bindings": []}
        self.law = {"resident_id": "source", "obligation": "Exact tree obeys the source contract", "passed": True,
                    "predicate_scope": "ADAPTER_FIXTURE"}
        deps = {name: {"source": self.save(name + ".json", {"fixture_role": name})} for name in ("pile", "plan", "build")}
        deps["updates"] = [{"source": self.save("update.json", {"fixture_role": "update"})}]
        self.result = {"port": "VerificationResult", "verification_complete": True, "authority": self.authority,
            "claim_target": {"kind": "artifact", "source": self.artifact},
            "certificate": {"verdict": "SCOPED_EXECUTABLE_PREDICATES_PASSED", "predicate_verdict": "SCOPED_EXECUTABLE_PREDICATES_PASSED",
                "claim_scope": ["source"], "unbound_obligations": [], "open_residents": []},
            "dependency_boundary": {"status": "DEPENDENCIES_BOUND", "open_seats": [], "checked_dependencies": deps},
            "trial": {"trial_complete": True, "ordered_stages": STAGES.copy(), "quarantine": [], "stages": {"law_trial": [self.law]}},
            "hessian": {"verdict": "MATCHED_SOURCE_BOUND_HESSIANS"}, "update_demands": [],
            "observed_runtime": {"verification_module_sha256": "trusted-fixture-verifier"},
            "parameters_source": self.save("parameters.json", {"fixture": True})}
        self.request = {"schema": "pie-source-admission-v0.1", "repository": "fixture/project",
            "base_revision": self.base, "candidate_revision": self.candidate, "artifact": self.artifact}
        self.policy = {"schema": "pie-source-admission-policy-v0.1", "repository": "fixture/project",
            "authority": self.save("authority.json", self.authority), "evidence_roots": [str(self.root)],
            "required_claim_scope": ["source"], "verifier_sha256": "trusted-fixture-verifier", "coupled_case": self.case,
            "source_coverage": [{"pattern": "code.py", "claims": ["source"]}, {"pattern": "core/*", "claims": ["source"]}]}

    def command(self, *args):
        result = subprocess.run(["git", "-c", "safe.directory=" + str(self.repo), "-c", "user.name=Fixture",
            "-c", "user.email=fixture@example.invalid", "-C", str(self.repo), *args], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def commit(self, name):
        self.command("add", ".")
        self.command("commit", "-q", "-m", name)

    def save(self, name, value):
        path = self.root / name
        path.write_bytes(canonical(value))
        return file_ref(path)

    def run_admission(self):
        self.request["core_update"] = self.save("review.json", self.review)
        witness = {"passed": True, "executed_step_count": 4, "contract_identity": "Verify::fixture",
                   "actual_results": [{"port": "VerificationIntake"}, {"port": "VerificationAdmitted"}, {"port": "VerificationTrial"}, self.result]}
        self.request["verification"] = self.save("witness.json", witness)
        return admit(self.request, self.policy, repo=self.repo)

    def test_exact_candidate_admitted(self):
        self.assertEqual(self.run_admission()["status"], "SOURCE_ADMITTED")

    def test_other_tree_rejected(self):
        (self.repo / "other.py").write_text("different = True\n")
        self.commit("unverified successor")
        self.request["candidate_revision"] = self.command("rev-parse", "HEAD")
        with self.assertRaisesRegex(ValueError, "EXACT_CANDIDATE_TREE"):
            self.run_admission()

    def test_uncovered_changed_interface_rejected(self):
        self.policy["source_coverage"] = []
        with self.assertRaisesRegex(ValueError, "INTERFACE_UNCOVERED"):
            self.run_admission()

    def test_reviewed_source_must_belong_to_candidate_commit(self):
        (self.repo / "code.py").write_text("value = 999\n")
        self.review["seats"]["candidate"]["executions"][1]["snapshot"] = file_ref(self.repo / "code.py")
        with self.assertRaisesRegex(ValueError, "TESTED_SOURCE_DIFFERS"):
            self.run_admission()

    def test_unrelated_authority_rejected(self):
        self.result["authority"] = {"specification": {"residents": []}}
        with self.assertRaisesRegex(ValueError, "AUTHORITY_CHANGED"):
            self.run_admission()

    def test_open_dependencies_rejected(self):
        self.result["dependency_boundary"]["status"] = "DEPENDENCY_CLOSURE_OPEN"
        with self.assertRaisesRegex(ValueError, "CERTIFICATION_DEPENDENCIES"):
            self.run_admission()

    def test_smaller_claim_scope_rejected(self):
        self.result["certificate"]["claim_scope"] = []
        with self.assertRaisesRegex(ValueError, "CLAIMS_NOT_CERTIFIED"):
            self.run_admission()

    def test_empty_dependency_binding_map_rejected(self):
        self.result["dependency_boundary"]["checked_dependencies"] = {}
        with self.assertRaisesRegex(ValueError, "DEPENDENCY_BINDINGS"):
            self.run_admission()

    def test_stale_action_parameters_rejected(self):
        (self.root / "parameters.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "STALE_SOURCE"):
            self.run_admission()

    def test_missing_colosseum_stage_rejected(self):
        self.result["trial"]["ordered_stages"] = STAGES[:-1]
        with self.assertRaisesRegex(ValueError, "COLOSSEUM_STAGES"):
            self.run_admission()

    def test_missing_hessian_rejected(self):
        self.result["hessian"] = {}
        with self.assertRaisesRegex(ValueError, "HESSIAN_REQUIRED"):
            self.run_admission()

    def test_unbound_obligation_rejected(self):
        self.law["obligation"] = None
        with self.assertRaisesRegex(ValueError, "OBLIGATION_BINDINGS"):
            self.run_admission()

    def test_presence_only_law_rejected(self):
        self.law["predicate_scope"] = "SUPPORT_FACE_PRESENCE_ONLY"
        with self.assertRaisesRegex(ValueError, "OBLIGATION_BINDINGS"):
            self.run_admission()

    def test_claim_count_cannot_discharge_substantive_obligation(self):
        self.law["pointer"] = "/exact_state/source/claim_count"
        with self.assertRaisesRegex(ValueError, "OBLIGATION_BINDINGS"):
            self.run_admission()

    def test_wrong_verifier_rejected(self):
        self.result["observed_runtime"]["verification_module_sha256"] = "other"
        with self.assertRaisesRegex(ValueError, "TRUSTED_VERIFIER"):
            self.run_admission()

    def test_forged_coupled_verdict_rejected(self):
        self.review["seats"]["core"]["executions"][1]["stdout"] = '{"control": false}'
        with self.assertRaisesRegex(ValueError, "COUPLED_CANDIDATE"):
            self.run_admission()

    def test_other_case_rejected(self):
        self.review["case_source"] = self.save("other-case.json", {"candidate_artifact": self.artifact})
        with self.assertRaisesRegex(ValueError, "TRUSTED_COUPLED_CASE"):
            self.run_admission()

    def test_core_change_requires_existing_sequence(self):
        (self.repo / "core").mkdir()
        (self.repo / "core/law.txt").write_text("changed core\n")
        self.commit("core change")
        self.request["candidate_revision"] = self.command("rev-parse", "HEAD")
        self.artifact = self.save("core-artifact.json", snapshot(self.repo, self.base, self.request["candidate_revision"]))
        self.request["artifact"] = self.artifact
        self.result["claim_target"]["source"] = self.artifact
        self.case = self.save("core-case.json", {"candidate_artifact": self.artifact})
        self.policy["coupled_case"] = self.case
        self.review["case_source"] = self.case
        with self.assertRaises((ValueError, KeyError)):
            self.run_admission()

    def test_stale_artifact_rejected(self):
        (self.root / "artifact.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "STALE_SOURCE"):
            self.run_admission()


if __name__ == "__main__":
    unittest.main()

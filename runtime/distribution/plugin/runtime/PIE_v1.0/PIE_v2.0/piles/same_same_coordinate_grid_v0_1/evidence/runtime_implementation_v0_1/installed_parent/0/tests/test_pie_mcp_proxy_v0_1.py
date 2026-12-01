from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).parents[1] / "mcp_proxy" / "pie_mcp_proxy_v0_1.py"
SPEC = importlib.util.spec_from_file_location("pie_mcp_proxy_v0_1", SOURCE)
assert SPEC and SPEC.loader
proxy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(proxy)


class PieProxyOrchestrationTests(unittest.TestCase):
    def test_protected_model_recovers_in_each_fresh_solver_process(self):
        wrapper=SOURCE.with_name("pie_system_solver_v0_1.py")
        messages=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"ZP recovery test","version":"1"}}},
            {"jsonrpc":"2.0","method":"notifications/initialized"},
            {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_model","arguments":{"index":0}}},
            {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"solve_model","arguments":{"timeout":10}}}]
        models=[]
        for _ in range(2):
            run=subprocess.run([sys.executable,str(wrapper)],input="\n".join(map(json.dumps,messages))+"\n",
                text=True,capture_output=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)
            replies={r["id"]:r for r in map(json.loads,run.stdout.splitlines()) if "id" in r}
            self.assertNotIn("error",replies[2])
            model=json.dumps(replies[2]["result"])
            self.assertIn("candidate_has_actual_return",model)
            self.assertNotIn("Empty model",model)
            self.assertFalse(replies[3]["result"].get("isError"),replies[3])
            models.append(model)
        self.assertEqual(models[0],models[1])

    def setUp(self) -> None:
        proxy.TRANSACTIONS.clear()
        proxy.PLANS.clear()
        proxy.ENGINE_STATES.clear()
        proxy.HOOK_THREADS.clear()

    def test_exact_inventory_is_normalized_and_target_is_prioritized(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            pie_v1 = Path(raw) / "PIE_v1.0"
            workspace = pie_v1 / "PIE_v2.0"
            run_root = workspace / "Fin" / "runs" / "pie_development_assistant_v0_1"
            target_root = workspace / "Fin" / "codex_plugin_pie_host_v0_1"
            target = target_root / "mcp_proxy" / "pie_mcp_proxy_v0_1.py"
            pile = workspace / "piles" / "pie_plugin_continuity_v0_1" / "PILE_SPEC_v0_1.json"
            target.parent.mkdir(parents=True)
            pile.parent.mkdir(parents=True)
            target.write_text("pass\n", encoding="utf-8")
            pile.write_text("{}\n", encoding="utf-8")

            with patch.object(proxy, "_backend_roots", return_value=(run_root, workspace, pie_v1)):
                routed = proxy._normalize_route_inventory(
                    {"implementation_root": "Fin/codex_plugin_pie_host_v0_1"},
                    {"source_artifacts": [str(pile), str(target), "missing.txt"]},
                )

            self.assertIn("primary_artifact", routed, routed)
            self.assertEqual(
                routed["primary_artifact"],
                "PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py",
            )
            self.assertIn("PIE_v2.0/piles/pie_plugin_continuity_v0_1/PILE_SPEC_v0_1.json", routed["admitted_files"])
            self.assertEqual(routed["inventory_authority"], "RECOVERED_EXACT_SOURCE_ARTIFACTS")

    def test_xi_heads_survive_process_memory_clear(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            proxy.TRANSACTIONS["pie-tx::1"] = {"state": "PLANNED"}
            proxy.PLANS["pie-plan::1"] = {"consumed_by_engine": False}
            proxy.ENGINE_STATES["pie-engine::1"] = {"status": "RUNNING"}
            proxy._xi_checkpoint("TEST", transaction_identity="pie-tx::1", payload={})
            proxy.TRANSACTIONS.clear()
            proxy.PLANS.clear()
            proxy.ENGINE_STATES.clear()
            proxy._xi_recover()
            self.assertEqual(proxy.TRANSACTIONS["pie-tx::1"]["state"], "PLANNED")
            self.assertFalse(proxy.PLANS["pie-plan::1"]["consumed_by_engine"])
            self.assertEqual(proxy.ENGINE_STATES["pie-engine::1"]["status"], "RUNNING")

    def test_xi_heads_recover_in_a_fresh_process(self) -> None:
        loader = (
            "import importlib.util; from pathlib import Path; "
            f"p=Path({str(SOURCE)!r}); s=importlib.util.spec_from_file_location('p',p); "
            "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
        )
        with tempfile.TemporaryDirectory() as raw:
            env = dict(os.environ)
            env["PIE_HOST_XI_ROOT"] = raw
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    loader
                    + "m.TRANSACTIONS['pie-tx::fresh']={'state':'PLANNED'}; "
                    + "m._xi_checkpoint('FRESH_WRITE',transaction_identity='pie-tx::fresh',payload={})",
                ],
                check=True,
                env=env,
                capture_output=True,
                text=True,
            )
            recovered = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    loader
                    + "m._xi_recover(); import json; "
                    + "print(json.dumps(m.TRANSACTIONS['pie-tx::fresh']))",
                ],
                check=True,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(json.loads(recovered.stdout)["state"], "PLANNED")

    def test_alignment_allows_different_result_faces(self) -> None:
        anchors = {"core_sha256": "a" * 64, "operators_sha256": "b" * 64, "pile_sha256": "c" * 64}
        protected = {
            "constraint_identifiers": ["c1"],
            "types": {"command": "Cmd", "result": "Result", "comparison_interface": "chi_d"},
            "transaction_identity": "pie-tx::1",
            "domain_id": "development.pie_plugin",
        }
        plugin_coordinates = {
            **protected,
            "model_role": "ZP_SYSTEM_REFERENCE",
            "authority_owner": "PIEplugin.BRAIN",
            "closure_verdict": "OPEN",
            "residue_verdict": "NONE",
            "witness_class": "system",
        }
        solver_coordinates = {
            **protected,
            "model_role": "ZS_DOMAIN_RESEARCH",
            "authority_owner": "PIEsolver.BRAIN",
            "closure_verdict": "CLOSED_WITH_RESIDUE",
            "residue_verdict": "CARRIED",
            "witness_class": "domain",
        }
        projection = {
            "owner": "PIEplugin.BRAIN",
            "transaction_identity": "pie-tx::1",
            "anchor_hashes": anchors,
            "typed_coordinates": plugin_coordinates,
            "model_source_sha256": "source",
            "projection_digest": "projection",
        }
        solution = {
            "execution_engine": "mcp_solver.z3.environment.execute_z3_code",
            "model_source_sha256": "source",
            "status": "success",
            "satisfiable": True,
            "anchor_hashes": anchors,
            "typed_coordinates": plugin_coordinates,
            "model_digest": "zp",
        }
        proxy.TRANSACTIONS["pie-tx::1"] = {
            "plugin_projection": projection,
            "plugin_solution": solution,
        }
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            result = proxy._verify_brain_sync(
                transaction={"transaction_identity": "pie-tx::1", "anchor_hashes": anchors},
                solver_projection={
                    "satisfiable": True,
                    "anchor_hashes": anchors,
                    "typed_coordinates": solver_coordinates,
                    "model_digest": "zs",
                },
            )
        self.assertTrue(result["Align_B"])
        self.assertFalse(result["structural_equality_required"])
        self.assertIn("authority_owner", result["I_PS"])
        self.assertIn("model_role", result["I_PS"])
        self.assertIn("closure_verdict", result["I_PS"])

    def test_six_resident_projection_keeps_owners_distinct(self) -> None:
        transaction = {
            "transaction_identity": "pie-tx::six",
            "state": "ENGINE_RUNNING",
            "anchor_hashes": {
                "core_sha256": "a" * 64,
                "operators_sha256": "b" * 64,
                "pile_sha256": "c" * 64,
            },
            "model_split": {
                "ZS": {
                    "owner": "PIEsolver.BRAIN",
                    "solver_parent": "zs-parent",
                    "domain_id": "plugin_development",
                }
            },
        }
        value = proxy._compile_resident_projections(
            transaction,
            phase="ENGINE_RUNNING",
            cell={"routed_action": {"action_class": "refine", "primitive": "tool"}},
        )
        self.assertTrue(value["coherent_transaction_identity"])
        self.assertEqual(set(value["projections"]), {"K_t", "O_t", "T_t", "A_t", "B_t", "Xi_t"})
        self.assertNotEqual(
            value["projections"]["A_t"]["owner"],
            value["projections"]["B_t"]["owner"],
        )

    def test_translation_packet_has_no_commit_authority(self) -> None:
        class Translator:
            @staticmethod
            def load_registry():
                return {"entries": []}

            @staticmethod
            def translate(registry, query, source_domain, target_domain):
                return {"verdict": "RECORDED_NOT_GRADED", "receipt_sha256": "r"}

        with patch.object(proxy, "_universal_translator_module", return_value=Translator):
            packet = proxy._translate_packet({"mode": "operation", "query": "addition"})
        self.assertEqual(packet["owner"], "PIEplugin.BRAIN.S_language")
        self.assertEqual(packet["authority"], "RECORDED_NOT_GRADED_NO_COMMIT_AUTHORITY")

    def test_real_zp_execution_aligns_with_distinct_zs_role(self) -> None:
        anchors = {
            "core_sha256": "a" * 64,
            "operators_sha256": "b" * 64,
            "pile_sha256": "c" * 64,
        }
        transaction = {
            "transaction_identity": "pie-tx::real",
            "anchor_hashes": anchors,
            "model_split": {
                "ZP": {"update_law": "FROZEN_WITHIN_TRANSACTION"},
                "ZS": {
                    "update_law": "RECOVERABLE_DESCENDANT_ONLY",
                    "domain_id": "plugin_development",
                },
            },
        }
        cell = {
            "routed_action": {
                "action_class": "operator_refinement",
                "primitive": "CoreMechanismPullUp::dispatch_request",
            },
            "active_obstruction": {"selected": "under_specified"},
            "carried_residue": {"items": ["r"]},
        }
        projection = proxy._compile_plugin_projection(transaction, cell)
        solution = proxy._execute_plugin_projection(projection)
        plugin_coordinates = projection["typed_coordinates"]
        solver_coordinates = {
            **plugin_coordinates,
            "model_role": "ZS_DOMAIN_RESEARCH",
            "authority_owner": "PIEsolver.BRAIN",
            "witness_class": "plugin_development",
        }
        proxy.TRANSACTIONS["pie-tx::real"] = {
            **transaction,
            "plugin_projection": projection,
            "plugin_solution": solution,
        }
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            result = proxy._verify_brain_sync(
                transaction=transaction,
                solver_projection={
                    "satisfiable": True,
                    "anchor_hashes": anchors,
                    "typed_coordinates": solver_coordinates,
                    "model_digest": "zs-live",
                },
            )
        self.assertTrue(result["Align_B"], result)
        self.assertEqual(result["I_PS"]["model_role"]["ZS"], "ZS_DOMAIN_RESEARCH")

    def test_unrequested_promotion_does_not_create_sync_residue(self) -> None:
        captured = {}

        def fake_http(method, path, payload, timeout):
            captured.update(payload or {})
            return {"outcome": "CLOSE_CURRENT"}

        proxy.TRANSACTIONS["pie-tx::1"] = {
            "transaction_identity": "pie-tx::1",
            "engine_identity": "pie-engine::1",
            "brain_alignment_verified": False,
        }
        proxy.ENGINE_STATES["pie-engine::1"] = {"status": "AWAITING_RETURN"}
        with tempfile.TemporaryDirectory() as raw, patch.object(proxy, "_http", side_effect=fake_http):
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            result = proxy._call_tool(
                "pie_return_result",
                {
                    "active_cell_identity": "pie-cell::1",
                    "files_changed": [],
                    "result": {"passed": True},
                    "unexpected_residue": [],
                    "transaction": {"transaction_identity": "pie-tx::1"},
                    "promotion_requested": False,
                    "explicit_update_decision": "NONE",
                },
            )
        self.assertFalse(result["isError"])
        self.assertEqual(captured["unexpected_residue"], [])
        self.assertTrue(captured["result"]["passed"])
        self.assertEqual(captured["result"]["promotion"]["state"], "NOT_REQUESTED")

    def test_requested_promotion_is_carried_without_revoking_closure(self) -> None:
        captured = {}

        def fake_http(method, path, payload, timeout):
            captured.update(payload or {})
            return {"outcome": "CLOSE_AND_CARRY_CHILD"}

        proxy.TRANSACTIONS["pie-tx::2"] = {
            "transaction_identity": "pie-tx::2",
            "engine_identity": "pie-engine::2",
            "brain_alignment_verified": False,
        }
        proxy.ENGINE_STATES["pie-engine::2"] = {"status": "AWAITING_RETURN"}
        with tempfile.TemporaryDirectory() as raw, patch.object(proxy, "_http", side_effect=fake_http):
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            result = proxy._call_tool(
                "pie_return_result",
                {
                    "active_cell_identity": "pie-cell::2",
                    "files_changed": [],
                    "result": {"passed": True},
                    "unexpected_residue": [],
                    "transaction": {"transaction_identity": "pie-tx::2"},
                    "promotion_requested": True,
                    "explicit_update_decision": "PROMOTE_SUCCESSOR",
                },
            )
        self.assertFalse(result["isError"])
        self.assertEqual(result["content"][0]["text"], "CLOSE_AND_CARRY_CHILD")
        self.assertIn("ordinary closure remains available", captured["unexpected_residue"][0])
        self.assertTrue(captured["result"]["passed"])
        self.assertEqual(captured["result"]["promotion"]["state"], "BLOCKED_BY_ALIGNMENT")

    def test_hook_thread_continues_only_one_authorized_edge(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            opened = proxy._dispatch_hook_event(
                {
                    "event": "UserPromptSubmit",
                    "session_id": "session-1",
                    "turn_id": "turn-1",
                    "prompt": "change the PIE plugin",
                }
            )
            stopped = proxy._dispatch_hook_event(
                {
                    "event": "Stop",
                    "session_id": "session-1",
                    "turn_id": "turn-1",
                    "stop_hook_active": False,
                }
            )
        self.assertEqual(
            opened["structuredContent"]["hookSpecificOutput"]["hookEventName"],
            "UserPromptSubmit",
        )
        self.assertEqual(stopped["decision"], "block")
        self.assertIn("Route the request through PIE", stopped["reason"])

    def test_hook_thread_carries_child_and_stops(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            proxy._dispatch_hook_event(
                {
                    "event": "UserPromptSubmit",
                    "session_id": "session-2",
                    "turn_id": "turn-2",
                    "prompt": "one bounded task",
                }
            )
            proxy._dispatch_hook_event(
                {
                    "event": "PostToolUse",
                    "session_id": "session-2",
                    "turn_id": "turn-2",
                    "tool_name": "mcp__pie_host_runtime__pie_return_result",
                    "tool_input": {},
                    "tool_response": {
                        "content": [{"type": "text", "text": "CLOSE_AND_CARRY_CHILD"}]
                    },
                }
            )
            stopped = proxy._dispatch_hook_event(
                {
                    "event": "Stop",
                    "session_id": "session-2",
                    "turn_id": "turn-2",
                    "stop_hook_active": False,
                }
            )
        self.assertNotIn("decision", stopped)
        thread = proxy.HOOK_THREADS["session-2"]
        self.assertEqual(thread["state"], "WAITING_USER")
        self.assertEqual(thread["process"], "report_stop")
        self.assertEqual(thread["enabled_edges"], [])
        self.assertTrue(thread["residue"]["child"])

    def test_hook_thread_celebrates_once_after_exact_close(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            proxy._dispatch_hook_event(
                {
                    "event": "UserPromptSubmit",
                    "session_id": "session-3",
                    "turn_id": "turn-3",
                    "prompt": "one bounded task",
                }
            )
            proxy._dispatch_hook_event(
                {
                    "event": "PostToolUse",
                    "session_id": "session-3",
                    "turn_id": "turn-3",
                    "tool_name": "mcp__pie_host_runtime__pie_return_result",
                    "tool_input": {},
                    "tool_response": {
                        "content": [{"type": "text", "text": "CLOSE_CURRENT"}]
                    },
                }
            )
            first_stop = proxy._dispatch_hook_event(
                {
                    "event": "Stop",
                    "session_id": "session-3",
                    "turn_id": "turn-3",
                    "stop_hook_active": False,
                }
            )
            second_stop = proxy._dispatch_hook_event(
                {
                    "event": "Stop",
                    "session_id": "session-3",
                    "turn_id": "turn-3",
                    "stop_hook_active": True,
                }
            )
        self.assertEqual(first_stop["decision"], "block")
        self.assertIn("celebrate", first_stop["reason"].lower())
        self.assertNotIn("decision", second_stop)
        self.assertEqual(proxy.HOOK_THREADS["session-3"]["state"], "TERMINAL")

    def test_route_cache_hit_never_certifies_the_action(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            proxy._dispatch_hook_event(
                {
                    "event": "UserPromptSubmit",
                    "session_id": "session-4",
                    "turn_id": "turn-4",
                    "prompt": "one bounded task",
                }
            )
            proxy._dispatch_hook_event(
                {
                    "event": "PostToolUse",
                    "session_id": "session-4",
                    "turn_id": "turn-4",
                    "tool_name": "mcp__pie_host_runtime__pie_route_task",
                    "tool_input": {},
                    "tool_response": {
                        "content": [{"type": "text", "text": "LEMMA_CACHE_HIT"}]
                    },
                }
            )
        thread = proxy.HOOK_THREADS["session-4"]
        self.assertEqual(thread["process"], "intake_analysis")
        self.assertEqual(thread["enabled_edges"], ["recover_exact_inventory"])
        self.assertIn("Use Serena", thread["next_operation"])
        self.assertNotIn("Execute", thread["next_operation"])

    def test_refused_route_recovers_inventory_before_planning(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            setattr(proxy, "_XI_ROOT_CACHE", Path(raw))
            proxy._dispatch_hook_event(
                {
                    "event": "UserPromptSubmit",
                    "session_id": "session-5",
                    "turn_id": "turn-5",
                    "prompt": "capture the plugin conjugate system",
                }
            )
            proxy._dispatch_hook_event(
                {
                    "event": "PostToolUse",
                    "session_id": "session-5",
                    "turn_id": "turn-5",
                    "tool_name": "mcp__pie_host_runtime__pie_route_task",
                    "tool_input": {},
                    "tool_response": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(
                                    {
                                        "routed_action": {
                                            "verdict": "ACTUATION_REFUSED",
                                            "primitive": "CoreMechanismPullUp::dispatch_request",
                                        },
                                        "admitted_files": [],
                                    }
                                ),
                            }
                        ]
                    },
                }
            )
        thread = proxy.HOOK_THREADS["session-5"]
        self.assertEqual(thread["enabled_edges"], ["recover_exact_inventory"])
        self.assertIn("CoreMechanismPullUp::dispatch_request", thread["next_operation"])
        self.assertIn("pie_plan_update", thread["next_operation"])


if __name__ == "__main__":
    unittest.main()

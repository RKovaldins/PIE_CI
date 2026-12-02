"""Assemble PIE's executable deployment inside its plugin, with byte lineage.

Reuses the existing portable handoff inventory. Does not copy live receipts,
process state, environments, another client's models, or sender solver history.
Python and third-party libraries are explicit installation prerequisites.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone


PLUGIN_SOURCE = Path(__file__).resolve().parents[1]
V2_SOURCE = PLUGIN_SOURCE.parents[1]
ROLES = {
    "pie-v1-engine-lineage", "pie-plugin-backend", "pie-backend-launcher",
    "universal-translation-tool", "state-model-specification",
    "solver-parent-certification", "plugin-continuity-pile",
    "language-translation-pile", "qwen-active-manifest", "qwen-base-model",
    "qwen-adapters", "qwen-training-lineage", "pie-solver-source",
    "qwen-runtime-dependency",
}
SKIP = {".git", ".venv", ".cache", "__pycache__", ".pytest_cache", ".serena", "node_modules"}
MODEL_PROTOTYPE_RECOVERY_ARTIFACTS = (
    "Fin/spec/FIN_DUAL_QWEN_WORLD_ARRAY_BUILD_PLAN_v0_1.md",
    "Fin/models/factorio_player_assist_qdom_v0_1/20261011_01/Q_dom/adapter_model.safetensors",
    "runs/factorio_guard_calibration_v0_1/qdom_retraining_comparison_20261011_03/report.json",
)
NAVIGATION_PARENT = "piles/present_arms_onboarding/construction/present-arms-navigation-v0.1/scripts/navigation.py"
NAVIGATION_PARENT_SHA256 = "502191572368573e70f6406d7fb2caa209ec3894c50dd6748f5190a28f372f3f"

PATH_NOTE = """# PIE plugin executable/data bindings

Executable plugin components belong to this plugin root. The MCP entry points,
backend launcher, protected-Z3 implementation, universal translator, registry,
core/operator snapshot and required Qwen assets are bundled here. Relative MCP
paths resolve from this root; `PLUGIN_DATA` owns writable client receipts,
service state, caches and the Python environment. Neither AppData nor an index
file's parent chain is authority for finding executable code.

Caution: systems outside the user's system can break routing if they relocate
or virtualize AppData, substitute a plugin/data root, or keep an older process
alive after an update. This deployment rejects mismatched `PLUGIN_ROOT`, escaped
or absent bundled components, and missing backend source bindings. It does not
guess a repository from storage or silently fall back to the development tree.

`BUNDLE_MANIFEST.json` retains original source paths as provenance, source hashes,
deployed hashes, and the small packaging-only transformations. Those original
paths are not executable fallback locations or aliases. The bundle is a versioned
snapshot: rebuilding/installing is required to update it from the working repo.
`runtime.local.json` separately names the admitted repository field, if supplied.
That is a target/data binding, not an executable fallback. The bundled router
and protected implementation continue to execute inside this plugin. With no
repository binding the bundled PIE snapshot is the field. It does not silently
synchronize that separate working tree or import sender
solver history. External documents, worlds and independently managed domain
solver sessions remain explicit inputs, not copied process state.

Python with the Qwen libraries and the custom solver's third-party dependencies
is required. `runtime.local.json` records the receiver-local Python interpreter;
set `PIE_RUNTIME_PYTHON` to override it. Custom MCP-Solver *source* is in this
plugin; its original repository environment is not an executable requirement.

SessionStart replaces an older backend only when its PID matches this client's
saved service-state record. Other clients are never stopped. Existing receipts
are retained, even when the atlas must rebind from a development tree to this
bundled tree. A relocated install is tested separately from those live receipts.
"""


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def files(source: Path):
    if source.is_file():
        yield source, Path(source.name)
        return
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if path.is_file() and not set(relative.parts).intersection(SKIP) and path.suffix not in {".pyc", ".pyo", ".lock", ".pid", ".tmp", ".incomplete"}:
            yield path, relative


def apply_launch_token_replacements(text: str, replacements: dict[str, str]) -> str:
    """Preserve the exact already-seated stronger liveness implementation.

    The historical transform still applies to its original unique source.
    Only the witnessed stronger guard may satisfy that one transform early.
    All other launch-token replacements retain the original source-match multiplicity.
    """
    for old, new in replacements.items():
        count = text.count(old)
        if count > 0:
            text = text.replace(old, new)
            continue
        if count == 0 and old.startswith("def _service_alive("):
            nodes = [n for n in ast.parse(text).body
                     if isinstance(n, ast.FunctionDef) and n.name == "_service_alive"]
            if len(nodes) == 1:
                guard = ast.get_source_segment(text, nodes[0])
                if guard is not None and hashlib.sha256(guard.encode("utf-8")).hexdigest() == "fa38d7e5b8cd392301c213434a0e0c38eae735ced034fb78852e2e5975976f2c":
                    continue
        raise ValueError(f"bundled launch-token transform is not uniquely locatable: {old!r}")
    return text


def backend_field_binding(source: Path, target: Path) -> tuple[bytes, str]:
    text = source.read_text(encoding="utf-8")
    marker = '            "schema": "pie-development-assistant-status-v0.1",'
    if text.count(marker) != 1:
        raise ValueError("backend status binding insertion is not uniquely located")
    roots_marker = "PIE_V1_ROOT = V2_ROOT.parent"
    router_marker = "def __init__(self, pie_root: Path = PIE_V1_ROOT)"
    if text.count(roots_marker) != 1 or text.count(router_marker) != 1:
        raise ValueError("runtime/field root split is not uniquely located")
    text = text.replace(roots_marker, "RUNTIME_V1_ROOT = V2_ROOT.parent\nFIELD_V1_ROOT = Path(os.environ.get('PIE_REPOSITORY_ROOT') or RUNTIME_V1_ROOT).resolve()\nPIE_V1_ROOT = FIELD_V1_ROOT")
    text = text.replace(router_marker, "def __init__(self, pie_root: Path = RUNTIME_V1_ROOT)")
    execution_replacements = {
        'core_path = PIE_V1_ROOT / "core/TYPED_OPERATOR_RING_v0_38_COUPLED_REVIEW.txt"':
            'core_path = RUNTIME_V1_ROOT / "core/TYPED_OPERATOR_RING_v0_38_COUPLED_REVIEW.txt"',
        'operator_path = PIE_V1_ROOT / "operators/pie_main_operator_v1_17.py"':
            'operator_path = RUNTIME_V1_ROOT / "operators/pie_main_operator_v1_17.py"',
        'if not source_current(row,PIE_V1_ROOT):\n                    raise ValueError("frozen system source changed; begin a successor transaction")':
            'if not source_current(row,RUNTIME_V1_ROOT):\n                    raise ValueError("frozen bundled system source changed; rebuild/install a successor plugin")',
        'root=PIE_V1_ROOT, runtime_python=runtime)':
            'root=RUNTIME_V1_ROOT, runtime_python=runtime)',
        'binding = bind_constructed_contract(generated, result, root=PIE_V1_ROOT)':
            'binding = bind_constructed_contract(generated, result, root=RUNTIME_V1_ROOT)',
        'expected = PIE_V1_ROOT / "tools/run_cross_lane_hessian_upgrade_v0_1.py"':
            'expected = RUNTIME_V1_ROOT / "tools/run_cross_lane_hessian_upgrade_v0_1.py"',
        'not source_current(step["implementation"],PIE_V1_ROOT)':
            'not source_current(step["implementation"],RUNTIME_V1_ROOT)',
        'matched_chart_hessians(dict(step_context["chart_pair"]),root=PIE_V1_ROOT)':
            'matched_chart_hessians(dict(step_context["chart_pair"]),root=RUNTIME_V1_ROOT)',
        'not source_current(implementation,PIE_V1_ROOT)':
            'not source_current(implementation,RUNTIME_V1_ROOT)',
    }
    for old, new in execution_replacements.items():
        if old not in text:
            raise ValueError(f"bundled execution-root transform is not uniquely locatable: {old!r}")
        text = text.replace(old, new)
    text = text.replace(marker, marker + '\n            "path_bindings": {"pie_v1_root": str(FIELD_V1_ROOT), "workspace_root": str(FIELD_V1_ROOT / "PIE_v2.0"), "runtime_root": str(RUNTIME_V1_ROOT), "run_root": str(self.run_root), "bundle_sha256": os.environ.get("PIE_BUNDLE_DIGEST")},')
    data, transform = text.encode(), "explicit-bundled-execution-vs-field-and-status-bindings"
    return data, transform


def build(source_v2: Path, output: Path, python: Path, backup_root: Path | None = None) -> dict:
    source_v2, output, python = source_v2.resolve(), output.resolve(), python.resolve()
    source_plugin = source_v2 / "Fin/codex_plugin_pie_host_v0_1"
    if output in {source_v2, source_v2.parent, source_v2.parent.parent} or output == Path(output.anchor):
        raise ValueError("output must be a dedicated plugin directory")
    if not python.is_file():
        raise FileNotFoundError(f"Python prerequisite missing: {python}")
    builder = source_v2 / "piles/pie_plugin_state_model_v0_1/build_claude_portable_handoff_v0_1.py"
    spec = importlib.util.spec_from_file_location("pie_existing_portable_inventory", builder)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    inventory = {}
    output.mkdir(parents=True, exist_ok=True)
    backup = backup_root.resolve() / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") if backup_root else None

    def put(relative: Path, *, source: Path | None = None, data: bytes | None = None, role: str, transform: str | None = None):
        target = (output / relative).resolve()
        if not target.is_relative_to(output):
            raise ValueError(f"bundle output escapes root: {relative}")
        source_hash = sha(source) if source else None
        content_hash = hashlib.sha256(data).hexdigest() if data is not None else source_hash
        # Keep already-correct large models without recopying or touching them.
        if target != source and (not target.is_file() or sha(target) != content_hash):
            if backup and target.is_file():
                old = backup / relative
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, old)
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + f".{os.getpid()}.tmp")
            if data is None:
                shutil.copy2(source, temporary)
            else:
                temporary.write_bytes(data)
            temporary.replace(target)
        inventory[relative.as_posix()] = {"path": relative.as_posix(), "sha256": content_hash,
            "source": str(source) if source else None, "source_sha256": source_hash,
            "role": role, "packaging_transform": transform}

    # Plugin entry points themselves are also installed copies, never repo paths.
    for name in (".codex-plugin", "assets", "hooks", "mcp_proxy", "skills", "tests", "tools"):
        for source, relative in files(source_plugin / name):
            put(Path(name) / relative, source=source, role="plugin-component")
    put(Path(".mcp.json"), source=source_plugin / ".mcp.json", role="plugin-launch-manifest")

    for item in module.build_copy_specs(source_v2):
        if item.role not in ROLES:
            continue
        if not item.source.exists():
            if item.required:
                raise FileNotFoundError(f"required bundle dependency missing: {item.source}")
            continue
        destination = Path("runtime") / item.destination.relative_to("payload")
        for source, relative in files(item.source):
            target = destination if item.source.is_file() else destination / relative
            data = None
            transform = None
            if target.as_posix().endswith("/Fin/tools/run_pie_development_assistant_v0_1.py"):
                text = source.read_text(encoding="utf-8")
                replacements = {
                    "def _service_alive(state: dict[str, Any]) -> bool:\n    pid = int(state.get(\"pid\") or 0)\n":
                        "def _service_alive(state: dict[str, Any]) -> bool:\n    if state.get(\"state\") in {\"STOPPED\", \"FAILED\"}:\n        return False\n    pid = int(state.get(\"pid\") or 0)\n",
                    "def _terminal_launch_state(state: dict[str, Any], expected_pid: int) -> bool:\n":
                        "def _terminal_launch_state(state: dict[str, Any], expected_launch_id: str) -> bool:\n",
                    "        int(state.get(\"pid\") or 0) == expected_pid\n":
                        "        state.get(\"launch_id\") == expected_launch_id\n",
                    "            \"run_root\": str(paths[\"run_root\"]),\n            \"started_at_unix\": started_at,\n":
                        "            \"run_root\": str(paths[\"run_root\"]),\n            \"launch_id\": args.launch_id,\n            \"started_at_unix\": started_at,\n",
                    "            \"run_root\": str(paths[\"run_root\"]),\n            \"error\": type(error).__name__,\n":
                        "            \"run_root\": str(paths[\"run_root\"]),\n            \"launch_id\": args.launch_id,\n            \"error\": type(error).__name__,\n",
                    "    command = [\n":
                        "    launch_id = f\"pie-launch::{time.time_ns()}::{os.getpid()}\"\n    command = [\n",
                    "        \"--run-root\", str(paths[\"run_root\"]),\n        \"--active-manifest\", str(args.active_manifest),\n":
                        "        \"--run-root\", str(paths[\"run_root\"]),\n        \"--launch-id\", launch_id,\n        \"--active-manifest\", str(args.active_manifest),\n",
                    "    last = {\"state\": \"STARTING\", \"pid\": process.pid, \"host\": args.host, \"port\": args.port}\n":
                        "    last = {\"state\": \"STARTING\", \"pid\": process.pid, \"launch_id\": launch_id, \"host\": args.host, \"port\": args.port}\n",
                    "        if int(observed.get(\"pid\") or 0) == process.pid:\n":
                        "        if observed.get(\"launch_id\") == launch_id:\n",
                    "        if _terminal_launch_state(last, process.pid):\n":
                        "        if _terminal_launch_state(last, launch_id):\n",
                    "    if not _terminal_launch_state(last, process.pid):\n":
                        "    if not _terminal_launch_state(last, launch_id):\n",
                    "    serve_parser.add_argument(\"--active-manifest\", type=Path, default=DEFAULT_ACTIVE_MANIFEST)\n":
                        "    serve_parser.add_argument(\"--launch-id\", required=True)\n    serve_parser.add_argument(\"--active-manifest\", type=Path, default=DEFAULT_ACTIVE_MANIFEST)\n",
                }
                text = apply_launch_token_replacements(text, replacements)
                data, transform = text.encode(), "cross-machine-launch-token-readiness"
            elif target.as_posix().endswith("/pie_runtime/development_assistant.py"):
                data, transform = backend_field_binding(source, target)
            put(target, source=source, data=data, role=item.role, transform=transform)

    # Explicit closure for the projection constructor and shared CI review.
    for relative in (
        "core/TYPED_OPERATOR_RING_v0_37_PROJECTION_RECOVERY.txt",
        "core/TYPED_OPERATOR_RING_v0_38_COUPLED_REVIEW.txt",
        "PIE_v2.0/Fin/pie_runtime/projection_recovery.py",
        "PIE_v2.0/Fin/pie_runtime/coupled_review.py",
        "PIE_v2.0/Fin/pie_runtime/repo_pile.py",
        "PIE_v2.0/Fin/tests/test_compiled_context_v0_1.py",
        "PIE_v2.0/Fin/tests/test_modular_operations_v0_1.py",
        "PIE_v2.0/Fin/pie_runtime/thought_gremlin/recovery_kernel.py",
        "PIE_v2.0/Fin/pie_runtime/thought_gremlin/quotient_domain.py",
        "PIE_v2.0/Fin/pie_runtime/thought_gremlin/opencode.py",
        "PIE_v2.0/piles/PIE_development_v0_1/builds/analytic_continuation_recovery_v0_1/affine_constraint_model.py",
    ):
        put(Path("runtime/PIE_v1.0") / relative, source=source_v2.parent / relative,
            role="projection-and-coupled-review-closure")

    # Source-backed modular operation declarations and their exact ancestry.
    put(Path("runtime/PIE_v1.0/PIE_v2.0/exchanges/pie_v2_research_v0_1/exchange_packet.py"),
        source=source_v2 / "exchanges/pie_v2_research_v0_1/exchange_packet.py", role="agent-exchange-seal-contract")
    put(Path("runtime/PIE_v1.0/PIE_v2.0/Fin/spec/runtime_operations_v0_1.json"),
        source=source_v2 / "Fin/spec/runtime_operations_v0_1.json", role="modular-operation-declarations")
    put(Path("runtime/PIE_v1.0/docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md"),
        source=source_v2.parent / "docs/architecture/PIE_OPERATOR_CLUSTER_CLOSURE_v0_1.md", role="modular-operation-ancestry")
    navigation_parent = source_v2 / NAVIGATION_PARENT
    if not navigation_parent.is_file() or sha(navigation_parent) != NAVIGATION_PARENT_SHA256:
        raise ValueError("original recoverable navigation parent is missing or changed")
    put(Path("runtime/PIE_v1.0/PIE_v2.0") / NAVIGATION_PARENT,
        source=navigation_parent, role="recoverable-understanding-navigation-parent")

    # All declared tool realizations travel with the plugin. Catalogues cannot
    # advertise methods whose code was left behind on the sender's computer.
    for name in ("tools", "operators", "orchestrator", "docs/architecture"):
        for source, relative in files(source_v2.parent / name):
            put(Path("runtime/PIE_v1.0") / name / relative, source=source, role="declared-v1-tool-closure")
    proxy_relative=Path("runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py")
    put(proxy_relative,source=source_plugin/"mcp_proxy/pie_mcp_proxy_v0_1.py",role="native-gateway-schema-ancestry")
    put(proxy_relative.with_name("pie_native_capabilities_v0_1.py"),
        source=source_plugin/"mcp_proxy/pie_native_capabilities_v0_1.py",
        role="native-gateway-schema-ancestry")
    put(proxy_relative.with_name("pie_serena_retrieval_v0_1.py"),
        source=source_plugin/"mcp_proxy/pie_serena_retrieval_v0_1.py",
        role="request-cone-retrieval-ancestry")
    put(proxy_relative.with_name("pie_project_runtime_v0_1.py"),
        source=source_plugin/"mcp_proxy/pie_project_runtime_v0_1.py",
        role="native-gateway-schema-ancestry")
    put(proxy_relative.with_name("pie_contribution_bindings_v0_1.py"),
        source=source_plugin/"mcp_proxy/pie_contribution_bindings_v0_1.py",
        role="native-contribution-validator-ancestry")
    put(proxy_relative.with_name("pie_project_comparison_v0_1.py"),
        source=source_plugin/"mcp_proxy/pie_project_comparison_v0_1.py",
        role="native-project-comparison-ancestry")

    # Runtime tool closure not included in the older handoff's inventory.
    # The Factorio CLI is an existing native executor. Its bridge and guarded
    # recurrence must be importable from the deployed tree, not sender paths.
    for name in ("Fin/factorio_bridge/fin_factorio", "Fin/factorio_factory", "Fin/factorio/fin_universe_0.1.0"):
        for source, relative in files(source_v2 / name):
            put(Path("runtime/PIE_v1.0/PIE_v2.0") / name / relative, source=source, role="factorio-native-executor-closure")
    put(Path("runtime/PIE_v1.0/PIE_v2.0/Fin/spec/fin_factorio_protocol_v0_1.schema.json"),
        source=source_v2 / "Fin/spec/fin_factorio_protocol_v0_1.schema.json", role="factorio-native-protocol-contract")
    for name in ("tools", "architecture"):
        for source, relative in files(source_v2 / name):
            put(Path("runtime/PIE_v1.0/PIE_v2.0") / name / relative, source=source, role="current-v2-tool-closure")
    for source,relative in files(source_v2 / "Fin/tools"):
        target=Path("runtime/PIE_v1.0/PIE_v2.0/Fin/tools") / relative
        # Existing launcher transforms must not be overwritten by raw sources.
        if target.as_posix() not in inventory:
            put(target,source=source,role="current-fin-tool-closure")
    # Retain the exact last model-building witness named by the transfer note.
    # These bytes are recovery lineage only: the adapter remains unactivated.
    for relative in MODEL_PROTOTYPE_RECOVERY_ARTIFACTS:
        source = source_v2 / relative
        put(Path("runtime/PIE_v1.0/PIE_v2.0") / relative, source=source,
            role="model-prototype-recovery-lineage")
    # Registry members can live outside the three seed directories. Carry only
    # their explicitly resolved source ancestry, not whole historical epochs.
    # The multilingual corpus is runtime data, with its original source rows;
    # it must not be reduced to a pointer into the sender's parent repository.
    language_update_spec = importlib.util.spec_from_file_location(
        "_pie_language_document_members", source_v2 / "tools/install_language_document_update_v0_1.py")
    language_update = importlib.util.module_from_spec(language_update_spec)
    language_update_spec.loader.exec_module(language_update)
    for relative, source in language_update.replacements().items():
        put(Path(relative), source=source, role="recoverable-language-and-document-pack")
    source_env={**os.environ,"PYTHONPATH":str(source_v2/"Fin"),"PYTHONUTF8":"1"}
    declared=subprocess.run([str(python),"-W","ignore::SyntaxWarning","-m","pie_runtime.operation_catalogue",
        "--root",str(source_v2.parent),"--inventory-only"],env=source_env,cwd=str(source_v2),
        capture_output=True,text=True,encoding="utf-8",timeout=60)
    if declared.returncode: raise ValueError("declared source closure failed: "+declared.stderr[-3000:])
    for relative in json.loads(declared.stdout)["sources"]:
        source=(source_v2.parent/relative).resolve()
        if not source.is_relative_to(source_v2.parent): raise ValueError("declared source escaped PIE root")
        target=Path("runtime/PIE_v1.0")/relative
        if target.as_posix() not in inventory:
            put(target,source=source,role="explicit-registry-member-ancestry")
    for source, relative in files(source_v2 / "piles/same_same_coordinate_grid_v0_1"):
        put(Path("runtime/PIE_v1.0/PIE_v2.0/piles/same_same_coordinate_grid_v0_1") / relative, source=source, role="current-finished-pile")
    # The v1 demand translator reads the risk grammar as executable routing
    # data. It is part of the router closure, not an external user document.
    for source, relative in files(source_v2.parent / "RISK ANALYSIS"):
        put(Path("runtime/PIE_v1.0/RISK ANALYSIS") / relative, source=source, role="pie-risk-analysis-runtime")

    # Incremental native updates can add source-bound cases, skill references
    # and ancestry copies beyond the older handoff inventory. Retain those
    # verified members when rebuilding; an older inventory must not erase them.
    # Freshly constructed members above take precedence, and generated controls
    # below are still rebound to the actual receiver/interpreter.
    previous_manifest = source_plugin / "BUNDLE_MANIFEST.json"
    if previous_manifest.is_file():
        previous = json.loads(previous_manifest.read_text(encoding="utf-8"))
        for row in previous.get("files", []):
            relative = Path(row["path"])
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("retained bundle member escapes root")
            if relative.as_posix() in inventory:
                continue
            source = (source_plugin / relative).resolve()
            if not source.is_relative_to(source_plugin.resolve()) or not source.is_file() or sha(source) != row["sha256"]:
                raise ValueError("retained bundle member is missing or stale: " + row["path"])
            put(relative, source=source, role=row.get("role", "retained-verified-bundle-member"))

    # Regenerate the non-executable recovery family from checked native pile
    # outputs, independently of executable contract admission.
    recovery_relative=Path("runtime/PIE_v1.0/PIE_v2.0/Fin/spec/recovery_library_v0_1.json")
    recovery_path=output/recovery_relative
    recovery_run=subprocess.run([str(python),str(source_v2/"tools/compile_recovery_library_v0_1.py"),
        "--root",str(source_v2.parent),"--output",str(recovery_path)],
        env=source_env,cwd=str(source_v2),capture_output=True,text=True,encoding="utf-8",timeout=30)
    if recovery_run.returncode: raise ValueError("recovery library compilation failed: "+recovery_run.stderr[-3000:])
    put(recovery_relative,data=recovery_path.read_bytes(),role="recovery-derivation-library",
        transform="native-pile-output-and-derived-contract-not-executable-admission")

    # Derive forms from the DEPLOYED signatures (including packaging transforms)
    # in a fresh interpreter, so no sender module/root leaks into the catalogue.
    deployed=output/"runtime/PIE_v1.0"
    catalogue=deployed/"PIE_v2.0/Fin/spec/tool_operations_v0_1.json"
    environment={**os.environ,"PYTHONPATH":str(deployed/"PIE_v2.0/Fin"),"PYTHONUTF8":"1"}
    run=subprocess.run([str(python),"-m","pie_runtime.operation_catalogue","--root",str(deployed),
        "--proxy",str(output/proxy_relative),"--output",str(catalogue)],
        env=environment,cwd=str(output),capture_output=True,text=True,encoding="utf-8",timeout=60)
    if run.returncode: raise ValueError("operation catalogue compilation failed: "+run.stderr[-4000:])
    put(catalogue.relative_to(output),data=catalogue.read_bytes(),role="compiled-deployed-operation-forms",transform="source-signature-and-native-schema-compilation")

    # Legacy backend checker reads this exact control file. Its command is an
    # explicit interpreter dependency, not an external custom solver executable.
    control = {"mcpServers": {"pie-plugin-solver": {"command": str(python)}}}
    put(Path("runtime/PIE_v1.0/PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/.mcp.json"), data=canonical(control), role="backend-interpreter-binding")
    put(Path("runtime.local.json"), data=canonical({"schema":"pie-local-dependency-binding-v0.1", "python":str(python), "repository_root":str(source_v2.parent)}), role="receiver-python-and-admitted-field")
    put(Path("HOST_PATH_BINDINGS.md"), data=PATH_NOTE.encode(), role="deployment-caution")
    entries = sorted(inventory.values(), key=lambda row: row["path"])
    digest = hashlib.sha256(canonical(entries)).hexdigest()
    manifest = {"schema":"pie-plugin-executable-bundle-v0.1", "files":entries,
        "content_set_sha256":digest, "source_inventory":str(builder), "source_inventory_sha256":sha(builder),
        "mutable_state_copied":False, "backup_root":str(backup) if backup else None}
    manifest["native_capabilities"] = {
        "contract": "assets/PIE_CAPABILITIES_v0_1.json",
        "tool_discovery": "pie_tools",
        "agent_tools": ["pie_agent_bind", "pie_agent_dispatch", "pie_agent_status"],
        "project_tools": ["pie_project_create", "pie_project_state", "pie_project_claim", "pie_project_products", "pie_project_contribution"],
        "agent_protocol": "assets/PIE_AGENT_PROTOCOL_v0_1.md",
        "agent_onboarding": "assets/PIE_AGENT_ONBOARDING_v0_1.md",
        "registry": "runtime/PIE_v1.0/PIE_v2.0/Fin/spec/tool_operations_v0_1.json",
        "skills": sorted(path.parent.name for path in (source_plugin / "skills").glob("*/SKILL.md")),
        "recoverable_understanding": {
            "operations": ["RecoverableUnderstanding", "NavigationRecover", "SemanticPacketProposal"],
            "navigation_parent": "runtime/PIE_v1.0/PIE_v2.0/" + NAVIGATION_PARENT,
            "navigation_parent_sha256": NAVIGATION_PARENT_SHA256,
            "skills": ["pie-understanding", "present-arms"],
            "scope": "Task-relative source recovery; packets and skill invocation do not authorize world action.",
        },
        "calibration": {"operations": ["CalibrationExamples", "CalibrateReadout"],
            "guide": "runtime/PIE_v1.0/PIE_v2.0/architecture/CALIBRATION_AND_PREMISE_RECOVERY_v0_1.md",
            "cases": "runtime/PIE_v1.0/PIE_v2.0/Fin/spec/calibration/index.json"},
    }
    path = output / "BUNDLE_MANIFEST.json"
    path.write_bytes(canonical(manifest) + b"\n")
    return {"root":str(output), "files":len(entries), "content_set_sha256":digest,
        "manifest":str(path), "backup_root":str(backup) if backup else None}


def verify(root: Path) -> dict:
    root = root.resolve()
    manifest = json.loads((root / "BUNDLE_MANIFEST.json").read_text(encoding="utf-8"))
    if hashlib.sha256(canonical(manifest["files"])).hexdigest() != manifest["content_set_sha256"]:
        raise ValueError("bundle manifest content-set digest mismatch")
    failures = []
    for row in manifest["files"]:
        path = (root / row["path"]).resolve()
        if not path.is_relative_to(root) or not path.is_file() or sha(path) != row["sha256"]:
            failures.append(row["path"])
    return {"verdict":"PASS" if not failures else "FAIL", "checked":len(manifest["files"]), "failures":failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-v2", type=Path, default=V2_SOURCE)
    parser.add_argument("--output", type=Path, default=PLUGIN_SOURCE)
    parser.add_argument("--python", type=Path, default=Path(sys.executable))
    parser.add_argument("--backup-root", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    result = verify(args.output) if args.verify else build(args.source_v2, args.output, args.python, args.backup_root)
    print(json.dumps(result, indent=2))
    return 1 if result.get("verdict") == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())

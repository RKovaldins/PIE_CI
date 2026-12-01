"""Configure a transferred PIE release without rewriting global Codex config."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile


def _seed_member(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or '\\' in name:
        raise ValueError('Expected a root-relative POSIX seed member')
    relative = PurePosixPath(name)
    if relative.is_absolute() or PureWindowsPath(name).drive or '..' in relative.parts:
        raise ValueError('Absolute/traversal seed member refused')
    path = (root.resolve() / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Seed member escapes root')
    return path


def generate_workspace(root: Path, field: Path, workers: int = 3) -> dict:
    """Materialize checked seed bytes into a NEW field; never import live state."""
    root, field = root.resolve(), field.resolve()
    if not 1 <= workers <= 16:
        raise ValueError('Select one to sixteen OpenCode workers')
    if field.exists():
        raise ValueError('Workspace exists; preserve it and use an explicit successor')
    if field == root or field.is_relative_to(root / 'plugin'):
        raise ValueError('Workspace must not replace release execution code')
    template = json.loads((root / 'WORKSPACE_TEMPLATE.json').read_text(encoding='utf-8'))
    if template.get('schema') != 'pie-receiver-workspace-template-v0.1':
        raise ValueError('Unsupported workspace template')
    rows, loaded, seen = template.get('members') or [], [], set()
    if not rows:
        raise ValueError('Workspace seed must not be empty')
    for row in rows:
        target = row['destination']
        _seed_member(field, target)
        key = target.casefold()
        if key in seen or key in {'workspace.json', 'agents.md', 'workspace_seed_receipt.json'}:
            raise ValueError('Duplicate/reserved workspace destination')
        seen.add(key)
        source = _seed_member(root, row['source'])
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Stale workspace source: ' + row['source'])
        loaded.append((target, data))
    directories = template.get('directories') or []
    for directory in directories:
        _seed_member(field, directory)
    manifest = json.loads((root / 'plugin/BUNDLE_MANIFEST.json').read_text(encoding='utf-8'))
    runtime_index = [{'field_coordinate': row['path'].removeprefix('runtime/PIE_v1.0/'),
                      'release_member': 'plugin/' + row['path'], 'sha256': row['sha256']}
                     for row in manifest['files'] if row['path'].startswith('runtime/PIE_v1.0/')]
    field.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pie-workspace-', dir=field.parent) as temporary:
        stage = Path(temporary) / 'field'
        stage.mkdir()
        for directory in directories:
            _seed_member(stage, directory).mkdir(parents=True, exist_ok=True)
        for target, data in loaded:
            path = _seed_member(stage, target)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        write(stage / 'WORKSPACE.json', {
            'schema': 'pie-generated-workspace-v0.1',
            'release_content_set_sha256': manifest['content_set_sha256'],
            'roles': {'codex_orchestrators': 1, 'opencode_workers': workers},
            'roots': {'field': '.', 'execution': {'binding': 'RELEASE', 'path': 'plugin/runtime/PIE_v1.0'},
                      'plans': 'PIE_v2.0/plans', 'projects': 'PIE_v2.0/projects',
                      'evidence': 'PIE_v2.0/evidence', 'runs': 'PIE_v2.0/runs',
                      'exchange': 'PIE_v2.0/exchanges/pie_v2_research_v0_1',
                      'claims': 'PIE_v2.0/coordination/claims', 'inbox': 'PIE_v2.0/coordination/inbox'},
            'agent_projects': {'binding': 'roots.inbox', 'relative_path': 'projects'},
            'fresh_state': True, 'inherited_live_claims': False,
            'runtime_source_index': runtime_index,
            'source_transport_scope': 'INDEX_LOCATES_RUNTIME_SOURCES_NOT_EDIT_AUTHORITY_OR_AUTOMATIC_TRANSPORT',
            'dependency_closure_status': template['dependency_closure_status']})
        guidance = '''# Working in this PIE workspace

Use the installed PIE plugin and its current skills. Check pie_status first.
Recover the declared form for the actual demand; fill values, never invent
context.obligation. A named reference is not execution permission.

Use work_cone.serena.targets on the one shared HTTP Serena service. Retrieve
exact incident sources/symbols. Do not start another Serena, change the shared
active project, or crawl the whole repository to rediscover an admitted target.

THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST.
IF YOU ARE LOST READ SKILL - pie-tools.

Agent delegation and model-worker invocation require an explicit user request.
For authorized delegation, one Codex orchestrator assigns bounded work. Keep host
histories separate; share requests, constraints, immutable products and seals.
Claim only an assigned task with exclusive create-new and retain the owner.
Use the bundled exchange_packet.py seal/verify contract. Publish products plus
REPORT and CURRENT_STATE; never repair drift by replacing a recorded hash.
There is no inherited task claim or Qwen lease. Acquire the shared QWEN_LEASE.json
under the declared exchange root before admitted model work; release only your
own lease. Instructions alone are not proof of runtime resource enforcement.

ENGINE carries source-bound work and actual executor returns; advancement is
not execution. Qwen proposals are not completed builds. Use the installed
ProposeConstruction form only for an admitted supported construction domain.
Missing domains remain located obligations. Bind actual consequences to owned
work/return handles; do not borrow or fabricate an expired cell.

The Tamagotchi example is a PLAN ONLY. No Meowniverse game/assets are bundled,
and reading or accepting the example does not authorize building the game.
Use public citations and retain user design as user design.
'''
        (stage / 'AGENTS.md').write_text(guidance, encoding='utf-8')
        onboarding = stage / 'PIE_v2.0/onboarding'
        onboarding.mkdir(parents=True)
        (onboarding / 'CODEX_ORCHESTRATOR.md').write_text(
            'Read AGENTS.md, WORKSPACE.json and the plan-only example. Check native PIE and shared Serena. '
            'Recover the current demand. Delegate only on explicit user request; otherwise use PIE tools directly. '
            'consume current sealed products, and keep publication, return and certification distinct.\n', encoding='utf-8')
        (onboarding / 'OPENCODE_WORKER.md').write_text(
            'Read AGENTS.md and your bounded assignment. Use native PIE forms and exact Serena cone targets. '
            'Retain ownership, scope, actual tool returns, hashes and residue. Publish an immutable batch '
            'through the exchange helper and return its manifest to the requester. Do not install, promote '
            'or mutate shared state beyond the assignment.\n', encoding='utf-8')
        receipt = {'schema': 'pie-workspace-seed-receipt-v0.1',
                   'template_sha256': digest(root / 'WORKSPACE_TEMPLATE.json'),
                   'seed_members': rows, 'roles': {'codex_orchestrators': 1, 'opencode_workers': workers},
                   'scope': 'FRESH_WORKSPACE_SEED_NOT_NATIVE_HOST_OR_FULL_RESEARCH_PATH_CERTIFICATION',
                   'services_started': False, 'sessions_created': False, 'qwen_invoked': False}
        write(stage / 'WORKSPACE_SEED_RECEIPT.json', receipt)
        # rename is non-replacing for the existing Windows receiver. Check again
        # immediately before publication; existing workspaces are never merged.
        if field.exists():
            raise ValueError('Workspace appeared during generation; refusing replacement')
        stage.rename(field)
    return receipt


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def package_root() -> Path:
    here = Path(__file__).resolve()
    # Root setup.py and the identical bundled hook helper are both supported.
    return here.parent if (here.parent / 'plugin').is_dir() else here.parents[2]


def verify(root: Path) -> dict:
    manifest = json.loads((root / 'TRANSFER_MANIFEST.json').read_text(encoding='utf-8'))
    entries = manifest['files']
    encoded = json.dumps(entries, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    if hashlib.sha256(encoded).hexdigest() != manifest['content_set_sha256']:
        raise ValueError('Transfer manifest digest mismatch')
    failures = []
    seen = set()
    for row in entries:
        path = (root / row['path']).resolve()
        if row['path'] in seen or not path.is_relative_to(root.resolve()) or not path.is_file() or digest(path) != row['sha256']:
            failures.append(row['path'])
        seen.add(row['path'])
    return {'verdict': 'FAIL' if failures else 'PASS', 'checked': len(entries), 'failures': failures}


def reseal(plugin: Path, parent_digest: str) -> dict:
    manifest_path = plugin / 'BUNDLE_MANIFEST.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest['receiver_parent_content_set_sha256'] = parent_digest
    for row in manifest['files']:
        path = (plugin / row['path']).resolve()
        if not path.is_relative_to(plugin.resolve()) or not path.is_file():
            raise ValueError('Invalid bundle member: ' + row['path'])
        new = digest(path)
        if new != row['sha256']:
            row['pre_receiver_sha256'] = row['sha256']
            row['sha256'] = new
            row['receiver_transform'] = 'receiver-local-binding-or-source-signature-recompilation'
    canonical = json.dumps(manifest['files'], sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    manifest['content_set_sha256'] = hashlib.sha256(canonical).hexdigest()
    write(manifest_path, manifest)
    return manifest


def run(command: list[str], **kwargs) -> None:
    subprocess.run(command, check=True, **kwargs)


def configure(root: Path, args) -> dict:
    prior_receipt = root / 'RECEIVER_SETUP_RECEIPT.json'
    if prior_receipt.exists():
        raise ValueError('Already configured. Keep this installation; extract a fresh release to reconfigure.')
    checked = verify(root)
    if checked['verdict'] != 'PASS':
        raise ValueError('Transfer verification failed: ' + json.dumps(checked))
    plugin = root / 'plugin'
    parent = json.loads((plugin / 'BUNDLE_MANIFEST.json').read_text())['content_set_sha256']
    data = Path(args.data_root or root / 'receiver-data').resolve()
    if data == root or data == plugin or data.is_relative_to(plugin):
        raise ValueError('Receiver data must not overwrite the plugin code')
    data.mkdir(parents=True, exist_ok=True)
    if args.reuse_python:
        python = Path(args.reuse_python).resolve()
    else:
        if sys.version_info[:2] != (3, 12):
            raise ValueError('Run configure with Python 3.12, or explicitly supply --reuse-python')
        run([sys.executable, '-m', 'venv', str(data / 'python')])
        python = data / 'python/Scripts/python.exe'
        run([str(python), '-m', 'pip', 'install', 'torch==2.6.0', '--index-url', 'https://download.pytorch.org/whl/cpu'])
        run([str(python), '-m', 'pip', 'install', '-r', str(root / 'requirements-runtime.txt')])
    if not python.is_file():
        raise ValueError('Runtime Python is unavailable')
    run([str(python), '-c', 'import torch,transformers,peft,accelerate,safetensors,mcp,z3,tomli,six,nest_asyncio'])
    serena = Path(args.serena).resolve() if args.serena else data / 'serena-bin/serena.exe'
    if not args.serena:
        uv = shutil.which('uv')
        if not uv:
            raise ValueError('Install uv, or supply --serena with an existing Serena 1.7.0 executable')
        env = {**os.environ, 'UV_TOOL_DIR': str(data / 'serena-tools'), 'UV_TOOL_BIN_DIR': str(data / 'serena-bin'), 'UV_CACHE_DIR': str(data / 'uv-cache')}
        run([uv, 'tool', 'install', '--python', str(python), 'serena-agent==1.7.0'], env=env)
    version = subprocess.check_output([str(serena), '--version'], encoding='utf-8').strip()
    import re
    if not re.search(r'(?<![\d.])1\.7\.0(?![\d.])', version):
        raise ValueError('This transfer requires Serena 1.7.0; observed: ' + version)
    field = Path(args.repository_root or root / 'workspace/PIE_v1.0').resolve()
    workspace_seed = None
    if not field.exists() and (root / 'WORKSPACE_TEMPLATE.json').is_file():
        workspace_seed = generate_workspace(root, field, getattr(args, 'workers', 3))
    elif (root / 'WORKSPACE_TEMPLATE.json').is_file() and (field / 'WORKSPACE_SEED_RECEIPT.json').is_file():
        workspace_seed = json.loads((field / 'WORKSPACE_SEED_RECEIPT.json').read_bytes())
        if workspace_seed.get('template_sha256') != digest(root / 'WORKSPACE_TEMPLATE.json'):
            raise ValueError('Existing generated workspace belongs to another seed; review a successor')
    if not (field / 'PIE_v2.0').is_dir():
        raise ValueError('Receiver field must contain PIE_v2.0')
    project = field / '.serena/project.yml'
    project_binding = {'existing_config_preserved': project.exists()}
    if not project.exists():
        uvx = shutil.which('uvx')
        if not uvx:
            raise ValueError('uvx is required for a receiver-bound Python language server; install uv outside Codex')
        # JSON is valid YAML; these keys are the Serena 1.7 project contract.
        # No global Serena configuration or existing project is overwritten.
        write(project, {'project_name': 'PIE_v1.0', 'language_servers': ['python', 'markdown'],
             'encoding': 'utf-8', 'read_only': False, 'ignore_all_files_in_gitignore': True,
             'ignored_paths': ['**/__pycache__/**', '**/.cache/**', 'PIE_v2.0/Fin/models/**'],
             'ls_specific_settings': {'python': {'ls_base_cmd': [str(Path(uvx).resolve()), '-p', str(python),
                                                               '--from', 'pyright==1.1.403', 'pyright-langserver']}}})
        project_binding.update({'path': str(project), 'sha256': digest(project), 'language_python': str(python), 'uvx': str(Path(uvx).resolve())})
    codex_data = data / 'codex' if workspace_seed else data
    opencode_data = data / 'opencode'
    opencode_port = getattr(args, 'opencode_backend_port', 27631)
    if workspace_seed and opencode_port == args.backend_port:
        raise ValueError('Codex and OpenCode require distinct backend ports')
    local = {'schema': 'pie-local-dependency-binding-v0.1', 'python': str(python), 'repository_root': str(field),
             'data_root': str(codex_data), 'serena_executable': str(serena), 'serena_port': args.serena_port, 'backend_port': args.backend_port}
    if workspace_seed:
        if not 1 <= opencode_port <= 65535 or opencode_port == args.serena_port:
            raise ValueError('OpenCode requires a distinct valid backend port')
        write(root / 'RECEIVER_HOST_BINDINGS.json', {
            'schema': 'pie-receiver-host-bindings-v0.1', 'binding_scope': 'RECEIVER_LOCAL_ONLY',
            'shared_bundle': str(plugin), 'shared_python': str(python), 'workspace': str(field),
            'codex': {'data_root': str(codex_data), 'backend_port': args.backend_port},
            'opencode': {'data_root': str(opencode_data), 'backend_port': opencode_port},
            'serena': {'url': f'http://127.0.0.1:{args.serena_port}/mcp', 'instances': 1},
            'native_registration': 'REQUIRED_NOT_PERFORMED_BY_CONFIGURE'})
        if (root / 'hosts/opencode/opencode.binding.json').is_file():
            write(root / 'hosts/opencode/opencode.binding.json', {
                'schema': 'pie-opencode-local-binding-v0.1', 'receiver_setup_required': False,
                'bundle_root': str(plugin), 'python': str(python), 'repository_root': str(field),
                'data_root': str(opencode_data), 'register_solvers': True,
                'backend': {'host': '127.0.0.1', 'port': opencode_port}})
            write(root / 'OPENCODE_CONFIG_ADDITIONS.json', {
                'plugins': [(root / 'hosts/opencode/index.ts').resolve().as_uri()]})
    write(plugin / 'runtime.local.json', local)
    mcp = json.loads((plugin / '.mcp.json').read_text())
    for name, server in mcp['mcpServers'].items():
        if name == 'serena':
            server['url'] = f'http://127.0.0.1:{args.serena_port}/mcp'
        else:
            server['command'] = str(python)
            server['env'] = {'PIE_ASSISTANT_HOST': '127.0.0.1', 'PIE_ASSISTANT_PORT': str(args.backend_port),
                             'PLUGIN_ROOT': str(plugin.resolve()), 'PLUGIN_DATA': str(codex_data),
                             'PIE_RUNTIME_PYTHON': str(python), 'PIE_REPOSITORY_ROOT': str(field),
                             'PIE_HOST_XI_ROOT': str(codex_data / 'backend/plugin-host-runtime')}
    write(plugin / '.mcp.json', mcp)
    hooks = json.loads((plugin / 'hooks/hooks.json').read_text())
    for group in hooks['hooks'].values():
        for item in group:
            for hook in item.get('hooks', []):
                if hook.get('type') == 'command' and hook['command'].startswith('python '):
                    hook['command'] = '"' + str(python) + '"' + hook['command'][6:]
    write(plugin / 'hooks/hooks.json', hooks)
    runtime_v2 = plugin / 'runtime/PIE_v1.0/PIE_v2.0'
    legacy = runtime_v2 / 'Fin/codex_plugin_pie_host_v0_1/.mcp.json'
    write(legacy, {'mcpServers': {'pie-plugin-solver': {'command': str(python)}}})
    env = {**os.environ, 'PYTHONPATH': str(runtime_v2 / 'Fin'), 'PYTHONUTF8': '1'}
    run([str(python), '-m', 'pie_runtime.operation_catalogue', '--root', str(runtime_v2.parent),
         '--proxy', str(runtime_v2 / 'Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py'),
         '--output', str(runtime_v2 / 'Fin/spec/tool_operations_v0_1.json')], env=env, cwd=root)
    child = reseal(plugin, parent)
    receipt = {'schema': 'pie-transfer-receiver-setup-v0.1', 'source_transfer_sha256': json.loads((root / 'TRANSFER_MANIFEST.json').read_text())['content_set_sha256'],
               'parent_bundle_sha256': parent, 'receiver_bundle_sha256': child['content_set_sha256'], 'bindings': local,
               'serena_version': version, 'serena_project_binding': project_binding,
               'global_codex_config_changed': False, 'services_started': False, 'hook_trust_granted': False,
               'workspace_seed': workspace_seed}
    write(prior_receipt, receipt)
    return receipt


def shared_serena_start(plugin: Path) -> None:
    """Either host may request readiness; the same receiver guard owns it."""
    local = json.loads((plugin / 'runtime.local.json').read_text(encoding='utf-8'))
    env = {**os.environ, 'PLUGIN_ROOT': str(plugin), 'PLUGIN_DATA': local['data_root'],
           'PIE_RUNTIME_PYTHON': local['python'], 'PYTHONUTF8': '1'}
    run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
         str(plugin / 'hooks/receiver_serena_v0_1.ps1')], env=env, timeout=135,
        stdout=subprocess.DEVNULL)


def session_start(plugin: Path) -> None:
    local = json.loads((plugin / 'runtime.local.json').read_text(encoding='utf-8'))
    env = {**os.environ, 'PLUGIN_ROOT': str(plugin), 'PIE_RUNTIME_PYTHON': local['python'],
           'PIE_ASSISTANT_HOST': '127.0.0.1', 'PIE_ASSISTANT_PORT': str(local['backend_port']), 'PYTHONUTF8': '1'}
    env.setdefault('PLUGIN_DATA', local['data_root'])
    backend = subprocess.run([local['python'], str(plugin / 'hooks/pie_session_start_v0_1.py')],
                             input='{}', capture_output=True, encoding='utf-8', env=env, timeout=250)
    if backend.returncode:
        raise RuntimeError(backend.stderr or backend.stdout)
    shared_serena_start(plugin)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['verify', 'workspace', 'configure', 'start', 'register', 'session-start', 'shared-start'])
    parser.add_argument('--root', type=Path)
    parser.add_argument('--data-root', type=Path)
    parser.add_argument('--repository-root', type=Path)
    parser.add_argument('--reuse-python', type=Path)
    parser.add_argument('--serena', type=Path)
    parser.add_argument('--serena-port', type=int, default=9121)
    parser.add_argument('--backend-port', type=int, default=27632, help='Codex-owned PIE endpoint')
    parser.add_argument('--opencode-backend-port', type=int, default=27631)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    if args.action in ('session-start', 'shared-start'):
        # Called from the installed plugin copy, not the marketplace source.
        plugin = Path(__file__).resolve().parents[1]
        (session_start if args.action == 'session-start' else shared_serena_start)(plugin)
        return 0
    root = (args.root or package_root()).resolve()
    if args.action == 'verify':
        if (root / 'RECEIVER_SETUP_RECEIPT.json').exists():
            spec = importlib.util.spec_from_file_location('receiver_bundle', root / 'plugin/tools/build_plugin_bundle_v0_1.py')
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            result = module.verify(root / 'plugin')
        else:
            result = verify(root)
    elif args.action == 'workspace':
        checked = verify(root)
        if checked['verdict'] != 'PASS':
            raise ValueError('Verify package bytes before generating a workspace')
        result = generate_workspace(root, Path(args.repository_root or root / 'workspace/PIE_v1.0'), args.workers)
    elif args.action == 'configure':
        if not (1 <= args.serena_port <= 65535 and 1 <= args.backend_port <= 65535) or args.serena_port == args.backend_port:
            raise ValueError('Distinct valid local service ports are required')
        result = configure(root, args)
    else:
        if not (root / 'RECEIVER_SETUP_RECEIPT.json').exists():
            raise ValueError('Configure the receiver before starting/registering')
        if args.action == 'start':
            session_start(root / 'plugin')
            result = {'services_started': True, 'note': 'Check semantic Serena tools and PIE status in Codex after installation'}
        else:
            run(['codex', 'plugin', 'marketplace', 'add', str(root)], cwd=root)
            result = {'marketplace_registered': True, 'next': 'Install PIE Host Runtime from the Codex plugin directory; approve hook trust, then restart Codex'}
    print(json.dumps(result, indent=2))
    return 1 if result.get('verdict') == 'FAIL' else 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)

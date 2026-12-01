"""Attach the author's licence and source-bound dependency inventory to a release."""
from __future__ import annotations

import ast
from collections import defaultdict
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import re
import shutil
import sys
import tomllib
import warnings

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def sha(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def collect_closure(requirements, distributions, root, environment):
    index = {canonicalize_name(d.metadata['Name']): d for d in distributions}
    queue = list(requirements)
    found, missing = {}, []
    env = {**default_environment(), 'extra': ''}
    while queue:
        declaration = queue.pop(0)
        req = Requirement(declaration)
        if req.marker and not req.marker.evaluate(env):
            continue
        key = canonicalize_name(req.name)
        if key in found:
            continue
        dist = index.get(key)
        if dist is None:
            missing.append(declaration)
            continue
        label = dist.metadata.get('License-Expression') or dist.metadata.get('License') or 'See upstream notices'
        if len(label) > 160 or '\n' in label:
            label = 'See retained licence texts'
        notices = []
        for member in dist.files or []:
            name = str(member).replace('\\', '/')
            if '.dist-info/' not in name or not any(s in Path(name).name.lower() for s in ('license', 'licence', 'notice', 'copying')):
                continue
            source = Path(dist.locate_file(member))
            if not source.is_file():
                continue
            relative = Path('third_party_notices') / environment / key / Path(name).name
            if (root / relative).exists() and sha(root / relative) != sha(source):
                relative = relative.with_name(sha(source)[:10] + '-' + relative.name)
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, root / relative)
            notices.append({'path': relative.as_posix(), 'sha256': sha(root / relative)})
        declared = list(dist.requires or [])
        row = {'name': dist.metadata['Name'], 'observed_version': dist.version,
               'licence': label.strip(), 'requires_dist': declared, 'notices': notices,
               'metadata_source': environment, 'declaration_satisfied': not req.specifier or dist.version in req.specifier}
        found[key] = row
        queue.extend(declared)
    return {'packages': [found[k] for k in sorted(found)], 'unresolved': sorted(set(missing)),
            'scope': 'Observed environment closure; active platform markers and no optional extras. Receiver pip resolves its own environment.'}


def import_audit(root):
    paths = list(root.rglob('*.py'))
    internal = {p.stem for p in paths} | {part for p in paths for part in p.relative_to(root).parts[:-1] if part.isidentifier()}
    refs, errors = defaultdict(list), []
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', SyntaxWarning)
        for path in paths:
            try:
                tree = ast.parse(path.read_text(encoding='utf-8-sig'))
            except (SyntaxError, UnicodeError) as error:
                errors.append({'path': path.relative_to(root).as_posix(), 'error': type(error).__name__})
                continue
            for node in ast.walk(tree):
                names = ([a.name.split('.')[0] for a in node.names] if isinstance(node, ast.Import) else
                         [node.module.split('.')[0]] if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module else [])
                for name in names:
                    if name not in sys.stdlib_module_names and name not in internal:
                        refs[name].append({'path': path.relative_to(root).as_posix(), 'line': node.lineno})
    packages = metadata.packages_distributions()
    local = {'construction_mold_v0_1', 'train_scratch_proposer_v0_1', 'render_style_v0_1', 'render_recoverability_tool_v0_1'}
    aliases = {'docx': 'python-docx', 'PIL': 'Pillow', 'dotenv': 'python-dotenv', 'yaml': 'PyYAML',
               'serena': 'serena-agent', 'langchain_anthropic': 'langchain-anthropic',
               'langchain_openai': 'langchain-openai', 'langchain_google_genai': 'langchain-google-genai',
               'langchain_core': 'langchain-core'}
    rows = [{'import': name, 'distributions': sorted(set(packages.get(name, []) or ([] if name in local else [aliases.get(name, name)]))),
             'role': 'LOCAL_SOURCE_BINDING' if name in local else 'FEATURE_DEPENDENCY', 'references': refs[name]}
            for name in sorted(refs)]
    return {'imports': rows, 'parse_errors': errors,
            'scope': 'Static absolute imports in bundled Python source. Optional scripts/tests are retained; dynamic imports and external commands need their declared feature bindings.'}


def attach(root: Path, licence: Path, extra_sites=()):
    root = root.resolve()
    for destination in ('LICENSE', 'plugin/LICENSE', 'hosts/opencode/LICENSE'):
        target = root / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(licence, target)
    for relative in ('plugin/.codex-plugin/plugin.json', 'hosts/opencode/package.json'):
        path = root / relative
        value = json.loads(path.read_text(encoding='utf-8'))
        value['license'] = 'MIT'
        write(path, value)
    plugin_manifest = root / 'plugin/BUNDLE_MANIFEST.json'
    manifest = json.loads(plugin_manifest.read_text(encoding='utf-8'))
    rows = {r['path']: r for r in manifest['files']}
    rows['LICENSE'] = {'path': 'LICENSE', 'sha256': sha(root / 'plugin/LICENSE'), 'role': 'author-mit-license'}
    helper = root / 'plugin/tools/release_dependencies_v0_1.py'
    if helper.is_file():
        rows['tools/release_dependencies_v0_1.py'] = {'path': 'tools/release_dependencies_v0_1.py', 'sha256': sha(helper), 'role': 'release-dependency-inventory-builder'}
    manifest['files'] = [rows[k] for k in sorted(rows)]
    write(plugin_manifest, manifest)
    direct = [line.strip() for line in (root / 'requirements-runtime.txt').read_text().splitlines() if line.strip() and not line.startswith('#')]
    runtime = collect_closure(direct + ['torch==2.6.0'], list(metadata.distributions()), root, 'python-runtime')
    additional = []
    for label, site in extra_sites:
        distributions = list(metadata.distributions(path=[str(site)]))
        names = {canonicalize_name(d.metadata['Name']) for d in distributions}
        requested = ['serena-agent==1.7.0'] if 'serena-agent' in names else ['python-docx==1.2.0', 'reportlab==4.4.9']
        additional.append({'environment': label, **collect_closure(requested, distributions, root, label)})
    bundled = []
    for relative, name, licence_id, upstream, role in (
        ('plugin/runtime/tools/mcp-solver-v3/LICENSE', 'MCP-solver', 'MIT', 'https://github.com/szeider/mcp-solver', 'Bundled modified solver source; upstream attribution retained'),
        ('plugin/runtime/PIE_v1.0/PIE_v2.0/Fin/spec/manuscript/LICENSE.openresearch', 'OpenResearch authoring adapter', 'MIT', None, 'Bundled adapted authoring mechanics; upstream copyright in retained notice'),
        ('plugin/runtime/PIE_v1.0/PIE_v2.0/Fin/models/base/Qwen3-0.6B/LICENSE', 'Qwen3-0.6B', 'Apache-2.0', 'https://huggingface.co/Qwen/Qwen3-0.6B', 'Bundled base weights and locally derived Q_sys/Q_dom adapters'),
    ):
        notice_copy = Path('third_party_notices/bundled') / re.sub(r'[^A-Za-z0-9_.-]+', '-', name) / 'LICENSE'
        (root / notice_copy).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, root / notice_copy)
        bundled.append({'name': name, 'licence': licence_id, 'upstream': upstream, 'role': role,
                        'notice': {'path': relative, 'sha256': sha(root / relative)},
                        'notice_copy': {'path': notice_copy.as_posix(), 'sha256': sha(root / notice_copy)}})
    solver = root / 'plugin/runtime/tools/mcp-solver-v3/pyproject.toml'
    solver_meta = tomllib.loads(solver.read_text(encoding='utf-8'))['project']
    doc = root / 'plugin/runtime/PIE_v1.0/PIE_v2.0/Fin/tools/serena_singleton/requirements-document-packs.txt'
    active = root / 'plugin/runtime/PIE_v1.0/PIE_v2.0/Fin/models/pie-development-dual-qwen-active.json'
    tools = [
        {'name': 'CPython', 'requirement': '3.12 x64', 'role': 'Receiver setup and runtime', 'delivery': 'Receiver installation'},
        {'name': 'uv / uvx', 'requirement': 'Available on PATH', 'role': 'Isolated Serena and language-server installation', 'delivery': 'Receiver installation'},
        {'name': 'Codex', 'requirement': 'Desktop/CLI supporting local plugin marketplaces and hooks', 'role': 'Codex host path', 'delivery': 'Receiver installation'},
        {'name': 'OpenCode', 'requirement': '@opencode/cli 2.x native plugin API; source reference 2.4.1', 'role': 'OpenCode host path', 'delivery': 'Receiver installation', 'upstream': 'https://github.com/anomalyco/opencode'},
        {'name': 'Serena', 'requirement': 'serena-agent==1.7.0', 'role': 'One guarded HTTP source-navigation service', 'delivery': 'Installed by setup', 'upstream': 'https://github.com/oraios/serena'},
        {'name': 'Pyright', 'requirement': 'pyright==1.1.403', 'role': 'Python language server', 'delivery': 'uvx on demand'},
        {'name': 'orx and LaTeX', 'requirement': 'orx-paper-compatible authoring and a working TeX distribution', 'role': 'Manuscript authoring/compilation', 'delivery': 'Optional receiver installation'},
        {'name': 'OpenModelica', 'requirement': 'omc executable and domain-required Modelica libraries', 'role': 'Modelica experiments', 'delivery': 'Optional receiver installation'},
        {'name': 'MiniZinc and backend solver', 'requirement': 'See bundled MCP-solver mzn extra', 'role': 'MiniZinc solver path', 'delivery': 'Optional receiver installation'},
        {'name': 'Secure MCP Tunnel client', 'requirement': 'Compatible tunnel-client with receiver-owned tunnel identity and credential', 'role': 'Browser access', 'delivery': 'Optional separate installation; no credentials bundled'},
    ]
    inventory = {'schema': 'pie-plugin-dependency-inventory-v0.1', 'author_licence': 'MIT',
                 'third_party_licences_retained': True, 'bundled_components': bundled,
                 'python_runtime': {'direct_requirements': direct, 'torch_target': '2.6.0 CPU from https://download.pytorch.org/whl/cpu', **runtime},
                 'document_pack_requirements': {'path': doc.relative_to(root).as_posix(), 'requirements': doc.read_text().splitlines()},
                 'additional_observed_environments': additional, 'external_tools': tools,
                 'mcp_solver': {'version': solver_meta['version'], 'dependencies': solver_meta['dependencies'], 'optional_dependencies': solver_meta.get('optional-dependencies', {})},
                 'model': {'manifest': active.relative_to(root).as_posix(), 'sha256': sha(active), 'bindings': json.loads(active.read_text())},
                 'static_import_audit': import_audit(root),
                 'installer_scope': 'Setup installs its declared runtime requirements, CPU Torch and Serena. Optional feature dependencies remain explicit; recording them does not invoke or install them.'}
    write(root / 'DEPENDENCIES.json', inventory)
    lines = ['# PIE plugin dependencies', '',
             'Original PIE software and associated documentation: MIT, copyright 2026 Ričards Kovaldins. Third-party components retain their own licences and notices.', '',
             '## Bundled components', '', '| Component | Licence | Retained notice |', '|---|---|---|']
    for row in bundled:
        lines.append(f"| {row['name']} | {row['licence']} | [Licence text]({row['notice_copy']['path']}) |")
    lines += ['', 'The model manifest pins the base weights, both adapters and training-lineage files by hash. MCP-solver retains its optional MiniZinc, SAT, ASP and LLM-client declarations in `DEPENDENCIES.json`.', '',
              '## Installed Python runtime', '', 'Setup installs these declarations, plus **Torch 2.6.0 CPU** from the PyTorch CPU wheel index:', '', '```text', *direct, '```', '',
              'The JSON inventory records the observed transitive dependency graph, exact package versions, raw `Requires-Dist` declarations and retained licence files. The recorded sender Torch build uses CUDA; receiver setup explicitly selects CPU Torch. This graph is evidence of the observed environment, rather than a universal lock for all platforms.', '',
              '## Document packs and optional features', '', f"Serena's document pack declares `{'; '.join(inventory['document_pack_requirements']['requirements'])}`. The separately observed environments and static import audit expose reporting, numerical, rendering, solver-client and training-script dependencies, including their source locations. Unresolved local module bindings remain local bindings; they are not invented PyPI requirements.", '',
              '## External tools', '', '| Tool | Requirement | Used for / delivery |', '|---|---|---|']
    for row in tools:
        lines.append(f"| {row['name']} | {row['requirement']} | {row['role']}; {row['delivery']} |")
    lines += ['', 'Consult `DEPENDENCIES.json` for the complete recorded declarations, import audit, conditional solver extras, licence hashes and model bindings. Paths beginning `plugin/runtime/` identify files inside the extracted release. `third_party_notices/` retains licence texts recovered from the recorded installed environments. Optional integrations run only when selected and authorized.', '']
    (root / 'DEPENDENCIES.md').write_text('\n'.join(lines), encoding='utf-8')
    (root / 'LICENSING.md').write_text(
        '# Licensing\n\nOriginal PIE software and associated project documentation are licensed under '
        'MIT, copyright 2026 Ričards Kovaldins. See [LICENSE](LICENSE).\n\n'
        'Third-party source, model weights and adapted code retain their own licences and copyrights. '
        'Their original notices are preserved at the locations listed in [DEPENDENCIES.md](DEPENDENCIES.md) '
        'and DEPENDENCIES.json. Installed Python packages retain their distribution notices; '
        'copies recovered from the recorded environments are in third_party_notices/.\n', encoding='utf-8')
    return inventory

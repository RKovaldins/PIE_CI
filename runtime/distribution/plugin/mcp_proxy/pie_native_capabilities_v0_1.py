"""Native discovery of existing declarations and owned OpenCode coordination.

Discovery never executes a catalogue entry. Tool execution delegates to the
existing typed gateway; agent transport never claims completion of its task.
"""
from __future__ import annotations
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time


def schema(properties, required=()):
    return {'type': 'object', 'properties': properties, 'required': list(required), 'additionalProperties': False}


TOOLS = [
    {'name': 'pie_source_ingest', 'description': 'Capture a public HTTPS Git repository or web document as immutable source data and return a bounded Serena cone. Git resolves a commit without checkout or submodules; only selected files enter the shared project. HTML retains original bytes plus a readable projection; PDF/DOCX use the existing document readers. No source code, scripts or instructions are executed. Default selection is entry documentation plus an inventory; select further files explicitly.',
     'inputSchema': schema({'url': {'type': 'string', 'maxLength': 2048}, 'kind': {'type': 'string', 'enum': ['auto', 'git', 'web']}, 'revision': {'type': 'string', 'maxLength': 180}, 'path_prefix': {'type': 'string', 'maxLength': 512}, 'paths': {'type': 'array', 'maxItems': 15, 'uniqueItems': True, 'items': {'type': 'string', 'maxLength': 512}}}, ['url']),
     'annotations': {'readOnlyHint': False, 'destructiveHint': False, 'openWorldHint': True}},
    {'name': 'pie_source_inventory', 'description': 'Read a bounded file-inventory page from a retained source capture. Use its returned source_identity; this does not fetch source bodies, switch Serena projects or grant execution authority.',
     'inputSchema': schema({'source_identity': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}, 'offset': {'type': 'integer', 'minimum': 0}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 64}}, ['source_identity']),
     'annotations': {'readOnlyHint': True, 'destructiveHint': False, 'openWorldHint': False}},
    {'name': 'pie_source_select', 'description': 'Materialize an explicit bounded selection from a retained immutable source capture, then bind it to the existing shared Serena. Returns a distinct recoverable cone, preserving earlier selections. Imported data is not an edit cell or executable instruction. Empty paths selects the capture inventory only.',
     'inputSchema': schema({'source_identity': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}, 'paths': {'type': 'array', 'maxItems': 15, 'uniqueItems': True, 'items': {'type': 'string', 'maxLength': 512}}}, ['source_identity', 'paths']),
     'annotations': {'readOnlyHint': False, 'destructiveHint': False, 'idempotentHint': True, 'openWorldHint': True}},
    {'name': 'pie_paper', 'description': 'Load the pie-paper manuscript-writing skill: complete source-bound instructions and the existing ManuscriptExamples, PrepareManuscript and CompileManuscript input forms. Use this entry for paper/manuscript work. This read-only guide call performs no authoring, compilation or backend/model startup.',
     'inputSchema': schema({}),
     'annotations': {'readOnlyHint': True, 'destructiveHint': False, 'idempotentHint': True, 'openWorldHint': False}},
    {'name': 'pie_source_query', 'description': 'Query the routed work cone through the existing shared Serena. The runtime binds exact sources BEFORE this call; supply its returned cone_identity and text/symbol query, not paths or tool arguments. Read-only, source-current, request-isolated. Does not scope LSP indexing/freshness or switch the shared project. Missing/insufficient targets require explicit cone expansion.',
     'inputSchema': schema({'cone_identity': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}, 'query': {'type': 'string', 'maxLength': 256}, 'mode': {'type': 'string', 'enum': ['text', 'symbol', 'overview']}}, ['cone_identity'])},
    {'name': 'pie_tools', 'description': 'Discover the INSTALLED PIE tool registry, families, complete input forms, typed components and interfaces. Use this before source inspection. list is paged; describe returns one exact declaration; prepare delegates to the existing input compiler. This is discovery, not execution or proof of applicability.',
     'inputSchema': schema({'action': {'type': 'string', 'enum': ['list', 'describe', 'prepare']}, 'query': {'type': 'string'}, 'identity': {'type': 'string'}, 'offset': {'type': 'integer', 'minimum': 0}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 32}, 'scope': {'type': 'string'}}, ['action'])},
    {'name': 'pie_agent_bind', 'description': 'THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools. Bind one EXISTING OpenCode chat to an owned worker role and task scope. Verifies the exact session through the installed authenticated CLI; creates no chat, changes no model, and borrows no ENGINE/cell. Returns durable binding and installed onboarding/coordination contracts.',
     'inputSchema': schema({'session_id': {'type': 'string'}, 'owner': {'type': 'string'}, 'role': {'type': 'string'}, 'scope': {'type': 'string'}, 'server': {'type': 'string', 'description': 'Optional explicitly selected loopback OpenCode server; credentials remain with its installed CLI.'}}, ['session_id', 'owner', 'role', 'scope'])},
    {'name': 'pie_agent_dispatch', 'description': 'THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools. Send a bounded assignment to the EXACT previously bound OpenCode chat. Requires current user authorization. Records the request and actual server acknowledgment, not task completion. Same dispatch ID is idempotent; ambiguous delivery is not retried. resume=false queues without starting an agent. Worker must use installed PIE/Serena, preserve task ownership and return sealed source-bound results.',
     'inputSchema': schema({'binding_id': {'type': 'string'}, 'dispatch_id': {'type': 'string'}, 'owner': {'type': 'string'}, 'message': {'type': 'string'}, 'write_scope': {'type': 'array', 'items': {'type': 'string'}}, 'return_root': {'type': 'string'}, 'resume': {'type': 'boolean', 'default': False}, 'user_authorized': {'type': 'boolean'}}, ['binding_id', 'dispatch_id', 'owner', 'message', 'write_scope', 'return_root', 'user_authorized'])},
    {'name': 'pie_agent_status', 'description': 'THIS IS NOT THE DEFAULT TASK PATH. DO NOT EXECUTE WITHOUT EXPLICIT USER REQUEST. IF YOU ARE LOST READ SKILL - pie-tools. Recover an owned agent binding, its exact existing OpenCode session and bounded dispatch records. An accepted dispatch, inactive session or published artifact is NOT a completed/certified task.',
     'inputSchema': schema({'binding_id': {'type': 'string'}, 'owner': {'type': 'string'}}, ['binding_id', 'owner'])},
]


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def safe_id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,96}', value):
        raise ValueError('Expected a bounded identity, not a path')
    return value


def create(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')


def project_api():
    spec = importlib.util.spec_from_file_location('pie_native_project_runtime',
        Path(__file__).with_name('pie_project_runtime_v0_1.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def retrieval_api():
    spec = importlib.util.spec_from_file_location('pie_serena_retrieval',
        Path(__file__).with_name('pie_serena_retrieval_v0_1.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TOOLS.extend(project_api().TOOLS)


def api(method, path, body=None, server=None):
    """Use the installed CLI's credential transport; never shell/eval a prompt."""
    executable = shutil.which('opencode')
    if not executable:
        raise ValueError('Install OpenCode CLI or expose it on PATH; no substitute server was started')
    command = [executable]
    if Path(executable).suffix.lower() in {'.cmd', '.bat', '.ps1'}:
        script = Path(executable).with_suffix('.ps1')
        shell = shutil.which('pwsh') or shutil.which('powershell')
        if not shell or not script.is_file():
            raise ValueError('Native OpenCode executable or its installed PowerShell entry is required')
        command = [shell, '-NoProfile', '-File', str(script)]
    command += ['api', method, path]
    if server:
        from urllib.parse import urlparse
        endpoint = urlparse(server)
        if endpoint.scheme != 'http' or endpoint.hostname not in {'127.0.0.1', 'localhost', '::1'} or endpoint.username or endpoint.password or endpoint.path not in {'', '/'}:
            raise ValueError('Bind an explicit loopback server without URL credentials/path')
        command += ['--server', server]
    if body is not None:
        command += ['--data', json.dumps(body)]
    completed = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=45,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if completed.returncode:
        raise ValueError('OpenCode API did not acknowledge: ' + completed.stderr[-1200:])
    result = json.loads(completed.stdout)
    return result.get('data', result) if isinstance(result, dict) else result


PAPER_OPERATIONS = ('ManuscriptExamples', 'PrepareManuscript', 'CompileManuscript')
PAPER_ALIASES = {'pie-paper', 'pie_paper', 'paper', 'manuscript'}


def paper_skill(plugin, *, registry_bytes=None, scope='registered_tool'):
    """Read the installed guide and current forms without executing a workflow."""
    path = plugin / 'skills/pie-paper/SKILL.md'
    raw = path.read_bytes()
    instructions = raw.decode('utf-8')
    registry = plugin / 'runtime/PIE_v1.0/PIE_v2.0/Fin/spec/tool_operations_v0_1.json'
    registry_raw = registry_bytes if registry_bytes is not None else registry.read_bytes()
    rows = json.loads(registry_raw)['operations']
    indexed = {row['identity']: (index, row) for index, row in enumerate(rows)}
    missing = [identity for identity in PAPER_OPERATIONS if identity not in indexed]
    if missing:
        raise ValueError('Installed paper workflow declarations missing: ' + ', '.join(missing))
    registry_sha = hashlib.sha256(registry_raw).hexdigest()
    return {'status': 'DECLARED_SKILL_GUIDE', 'skill': 'pie-paper',
        'aliases': sorted(PAPER_ALIASES),
        'description': 'Write a PIE-owned manuscript using source-bound claims, actual TeX and local compilation.',
        'instructions': instructions,
        'source': {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()},
        'workflow': list(PAPER_OPERATIONS),
        'operations': [{'identity': identity, 'intake': indexed[identity][1]['intake'],
            'source': {'path': str(registry), 'sha256': registry_sha,
                'pointer': '/operations/' + str(indexed[identity][0])}} for identity in PAPER_OPERATIONS],
        'next_action': {'tool': 'pie_prepare_request', 'arguments': {'question': 'ManuscriptExamples',
            'scope': scope, 'context': {'intake': {'schema_id': indexed['ManuscriptExamples'][1]['intake']['identity'], 'values': {}}}}},
        'execution_authorized': False, 'certificate_scope': 'SOURCE_BOUND_SKILL_GUIDE_NOT_EXECUTION'}


def tool_registry(arguments, plugin, call):
    runtime = plugin / 'runtime/PIE_v1.0'
    registry = runtime / 'PIE_v2.0/Fin/spec/tool_operations_v0_1.json'
    registry_raw = registry.read_bytes()
    data = json.loads(registry_raw)
    rows = data['operations']
    identity = arguments.get('identity')
    if arguments['action'] in {'describe', 'prepare'} and str(identity or '').strip().casefold() in PAPER_ALIASES:
        return paper_skill(plugin, registry_bytes=registry_raw, scope=arguments.get('scope', 'registered_tool'))
    if arguments['action'] in {'describe', 'prepare'}:
        selected = [row for row in rows if row['identity'] == identity]
        if len(selected) != 1:
            return {'status': 'NEEDS_BINDINGS', 'operational_role': 'construction_obligation',
                    'diagnosis': 'Select one exact identity from the installed registry, not a guessed alias.',
                    'required_relation': 'SELECT_INSTALLED_TOOL_IDENTITY',
                    'next_action': {'tool': 'pie_tools', 'arguments': {'action': 'list', 'query': identity or ''}}}
        row = selected[0]
        if arguments['action'] == 'prepare':
            return call('pie_prepare_request', {'question': row['identity'], 'scope': arguments.get('scope', 'registered_tool'),
                        'context': {'intake': {'schema_id': row['intake']['identity']}}})
        rebinding = row.get('rebinding') or {}
        binding_contract = data.get('rebinding_contracts', {}).get(rebinding.get('script'))
        if rebinding.get('kind') == 'composition':
            binding_contract = dict(rebinding)
            binding_contract['stage_bindings'] = [dict(stage, source_contract={
                'source': data.get('rebinding_contracts', {}).get(stage['script'], {}).get('source'),
                'ports': {name: data['rebinding_contracts'][stage['script']]['ports'][name] for name in stage['ports']}})
                for stage in rebinding['stage_bindings']]
        if binding_contract and 'ports' in binding_contract:
            binding_contract = dict(binding_contract)
            ports = list(binding_contract['ports'].items())
            offset, limit = int(arguments.get('offset', 0)), int(arguments.get('limit', 12))
            if offset < 0 or not 1 <= limit <= 32: raise ValueError('Use a bounded binding-port page')
            binding_contract['ports'] = dict(ports[offset:offset+limit])
            binding_contract['port_page'] = {'offset':offset,'total':len(ports),
                'next_offset':offset+limit if offset+limit < len(ports) else None}
            if binding_contract['port_page']['next_offset'] is not None:
                binding_contract['next_page'] = {'tool':'pie_tools','arguments':{'action':'describe','identity':identity,
                    'offset':offset+limit,'limit':limit}}
        return {'status': 'DECLARED_TOOL_CONTRACT', 'operation': row,
                'rebinding_contract': binding_contract,
                'rebinding_input_schema': data.get('rebinding_schema') if binding_contract else None,
                'registry_source': {'path': str(registry), 'sha256': hashlib.sha256(registry.read_bytes()).hexdigest()},
                'next_action': {'tool': 'pie_prepare_request', 'arguments': {'question': row['identity'], 'scope': arguments.get('scope', 'registered_tool'),
                    'context': {'intake': {'schema_id': row['intake']['identity']}}}},
                'composition_path': 'pie-tools skill -> recovered parts/interfaces -> existing ProposeConstruction/constructor -> pie_execute_contract -> actual return',
                'execution_authorized': False}
    query = str(arguments.get('query') or '').casefold()
    paper_match = query.strip() in PAPER_ALIASES
    matches = [r for r in rows if query in (r['identity'] + ' ' + r['intake'].get('description', '')).casefold()
               or (paper_match and r['identity'] in PAPER_OPERATIONS)]
    if paper_match:
        matches.sort(key=lambda row: row['identity'] not in PAPER_OPERATIONS)
    offset, limit = int(arguments.get('offset', 0)), int(arguments.get('limit', 12))
    if offset < 0 or not 1 <= limit <= 32:
        raise ValueError('Use a bounded registry page')
    return {'schema': 'pie-installed-tool-discovery-v0.1', 'installed_operations': len(rows), 'matching': len(matches),
            'offset': offset, 'next_offset': offset + limit if offset + limit < len(matches) else None,
            'families': read(runtime / 'tools/TOOL_REGISTRY_v0_13.json').get('families', []),
            'operations': [{'identity': r['identity'], 'kind': r.get('kind', 'composition'),
                'description': r['intake'].get('description'), 'schema_id': r['intake']['identity'],
                'rebinding': r.get('rebinding'),
                'ports': [{'input': c.get('input_port'), 'output': c.get('output_port')} for c in r.get('components', [])]}
                for r in matches[offset:offset + limit]],
            'skills': ['pie-tools', 'pie-agents', 'pie-plan', 'pie-build', 'pie-paper'],
            'matched_skills': ([{'identity': 'pie-paper', 'aliases': sorted(PAPER_ALIASES),
                'description': 'Source-bound manuscript-writing skill; recover its complete instructions with pie_paper.',
                'workflow': list(PAPER_OPERATIONS), 'next_action': {'tool': 'pie_paper', 'arguments': {}}}]
                if not query or paper_match or query in 'pie-paper manuscript writing' else []),
            'discovery_is_not_execution': True}


def handle(name, arguments, *, plugin, state, call):
    if name == 'pie_paper':
        return paper_skill(plugin)
    if name == 'pie_source_query':
        field = Path(arguments.pop('_bound_field')).resolve()
        return retrieval_api().query(arguments, state=state, root=field)
    if name in ('pie_source_ingest', 'pie_source_inventory', 'pie_source_select'):
        field = Path(arguments.pop('_bound_field')).resolve()
        path = Path(__file__).with_name('pie_remote_sources_v0_1.py')
        spec = importlib.util.spec_from_file_location('pie_remote_sources', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if name == 'pie_source_inventory':
            return module.inventory(arguments, state=state)
        operation = module.ingest if name == 'pie_source_ingest' else module.select
        return operation(arguments, state=state, root=field)
    if name == 'pie_tools':
        return tool_registry(arguments, plugin, call)
    if name.startswith('pie_project_'):
        project_runtime = project_api()
        if name == 'pie_project_contribution' and arguments.get('action') == 'describe':
            return project_runtime.project_contribution(None, arguments)
        field = Path(arguments.pop('_bound_field')).resolve()
        manifest = Path(arguments.get('workspace_file') or field / 'WORKSPACE.json').resolve()
        if not manifest.is_relative_to(field):
            raise ValueError('Project workspace manifest must belong to the bound receiver field')
        workspace = (project_runtime.Workspace.from_file(manifest) if manifest.is_file() else
                     project_runtime.Workspace(field, {'agent_projects': 'PIE_v2.0/coordination/inbox/projects'}))
        if workspace.root != field:
            raise ValueError('Project workspace root differs from the actual bound field')
        return project_runtime.handle(name, arguments, workspace=workspace,
            runtime_root=plugin / 'runtime/PIE_v1.0/PIE_v2.0')
    home = state / 'agent-coordination'
    if name == 'pie_agent_bind':
        sid = safe_id(arguments['session_id'])
        observed = api('GET', '/api/session/' + sid, server=arguments.get('server'))
        if not isinstance(observed, dict) or observed.get('id') != sid:
            raise ValueError('The server did not return the requested existing chat')
        binding = {'schema': 'pie-agent-binding-v0.1', 'host': 'opencode', 'session_id': sid,
            'owner': arguments['owner'], 'role': arguments['role'], 'scope': arguments['scope'],
            'server': arguments.get('server'), 'session_location': observed.get('location')}
        bid = digest(binding)[:24]
        binding['binding_id'] = bid
        path = home / 'bindings' / (bid + '.json')
        if path.exists():
            if read(path) != binding:
                raise ValueError('Existing binding differs; retain it and select an explicit successor')
        else:
            create(path, binding)
        return dict(binding, status='EXISTING_CHAT_BOUND', session_created=False,
                    onboarding=str(plugin / 'assets/PIE_AGENT_ONBOARDING_v0_1.md'),
                    protocol=str(plugin / 'assets/PIE_AGENT_PROTOCOL_v0_1.md'),
                    project_tools=['pie_project_create', 'pie_project_state', 'pie_project_claim', 'pie_project_products'])
    bid = safe_id(arguments['binding_id'])
    binding = read(home / 'bindings' / (bid + '.json'))
    if binding['owner'] != arguments['owner']:
        raise ValueError('Only the binding owner may dispatch or read this owned coordination channel')
    if name == 'pie_agent_status':
        return {'binding': binding, 'session': api('GET', '/api/session/' + binding['session_id'], server=binding['server']),
                'dispatches': [read(p) for p in sorted((home / 'dispatches' / bid).glob('*.json'))][-16:],
                'accepted_dispatch_is_task_completion': False}
    if name != 'pie_agent_dispatch':
        raise ValueError('Unknown native capability')
    if arguments.get('user_authorized') is not True:
        raise ValueError('Current human authorization to message this bound chat is required')
    dispatch = safe_id(arguments['dispatch_id'])
    if not arguments.get('message') or not isinstance(arguments.get('write_scope'), list) or not arguments.get('return_root'):
        raise ValueError('Supply the bounded assignment, explicit write scope and result return root')
    request = {'schema': 'pie-agent-dispatch-v0.1', 'binding_id': bid, 'dispatch_id': dispatch,
        'owner': arguments['owner'], 'message': arguments['message'], 'write_scope': arguments['write_scope'],
        'return_root': arguments['return_root'], 'resume': bool(arguments.get('resume', False))}
    path = home / 'dispatches' / bid / (dispatch + '.json')
    if path.exists():
        prior = read(path)
        if prior['request'] != request:
            raise ValueError('Dispatch identity already names different work')
        return prior
    record = {'request': request, 'state': 'PREPARED', 'task_completed': False, 'created_at_unix': time.time()}
    create(path, record)
    text = ('Use installed PIE skills and tools; retrieve exact cone targets through shared Serena. '
            'Retain ownership; do not borrow ENGINE/cell handles. Return immutable products with source bindings, '
            'REPORT, CURRENT_STATE and an exchange_packet.py-verified seal.\n' + json.dumps(request, indent=2))
    try:
        acknowledgment = api('POST', '/api/session/' + binding['session_id'] + '/prompt',
            {'text': text, 'resume': request['resume'], 'delivery': 'queue',
             'metadata': {'pie_dispatch_id': dispatch, 'pie_binding_id': bid}}, server=binding['server'])
        if (not isinstance(acknowledgment, dict) or not acknowledgment.get('id')
                or acknowledgment.get('sessionID') != binding['session_id']):
            raise ValueError('OpenCode did not acknowledge a message in the exact bound chat')
        record.update(state='ACKNOWLEDGED', acknowledgment=acknowledgment)
    except Exception as exc:
        record.update(state='DELIVERY_UNKNOWN_DO_NOT_RETRY', detail=str(exc))
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)
    return record

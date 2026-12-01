"""Source-bound data ports for existing scripts; executable bodies stay intact.

Discovery uses ASTs only. Rebinding is installed inside a single invocation
worker, including modules loaded through importlib. Caller strings are data,
never Python source. Existing composition contracts retain their own stages.
"""
from __future__ import annotations

import ast
import builtins
import copy
import hashlib
import importlib.machinery
import inspect
import json
import os
from pathlib import Path
import sys
import types

SCHEMA = "pie-script-rebinding-v0.1"
PROTECTED = {"SPEC", "PIE_TOOL_SPEC", "__all__", "STAGES", "REQUIRED_STAGES", "STAGE_ORDER",
             "ENGINE_STAGE_ORDER", "COMPONENTS", "INTERFACES", "INPUT_PORT", "OUTPUT_PORT"}
PATH_SUFFIXES = {'.json', '.jsonl', '.md', '.txt', '.csv', '.tsv', '.pdf', '.docx', '.py', '.yaml', '.yml', '.toml', '.html', '.zip', '.npz', '.npy'}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_ref(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return {'path': path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path),
            'sha256': sha(path.read_bytes())}


def resolve(raw, root):
    path = Path(raw)
    return (path if path.is_absolute() else Path(root) / path).resolve()


def bound_object(binding, root):
    """Read precisely one current source object; preserve explicit null values."""
    if not isinstance(binding, dict) or set(binding) - {'path', 'sha256', 'pointer'}:
        raise ValueError('BIND_EXACT_SOURCE_REFERENCE')
    path = resolve(binding['path'], root)
    data = path.read_bytes()
    if len(data) > 16 * 1024 * 1024 or sha(data) != binding.get('sha256'):
        raise ValueError('RECOVER_CURRENT_BOUND_SOURCE: ' + str(path))
    value = json.loads(data.decode('utf-8-sig'))
    pointer = binding.get('pointer', '')
    if pointer and not pointer.startswith('/'):
        raise ValueError('BIND_JSON_POINTER')
    for part in pointer.split('/')[1:]:
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def _path_expression(node):
    if isinstance(node, ast.Name):
        return node.id.endswith(('_ROOT', '_DIR', '_PATH')) or node.id in {'ROOT', 'HERE'}
    if isinstance(node, (ast.Attribute, ast.Subscript)):
        return _path_expression(node.value)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return (_path_expression(node.left) or _path_expression(node.right)
                or isinstance(node.left, ast.Constant) and isinstance(node.left.value, str)
                or isinstance(node.right, ast.Constant) and isinstance(node.right.value, str))
    return (isinstance(node, ast.Call) and (
                isinstance(node.func, ast.Name) and node.func.id in {'Path', 'PurePath', 'PurePosixPath', 'PureWindowsPath'}
                or isinstance(node.func, ast.Attribute) and node.func.attr in {'resolve', 'absolute', 'with_name', 'with_suffix', 'joinpath'}))


def _data_expression(node):
    try:
        value = ast.literal_eval(node)
        json.dumps(value)
        return True
    except (ValueError, TypeError, SyntaxError):
        pass
    if isinstance(node, ast.Name):
        return True
    if _path_expression(node):
        return True
    # Reading a source is an input operation. Calls performing constructions,
    # trials or mutations are never exposed as replaceable data initializers.
    if isinstance(node, ast.Call):
        name = node.func.id if isinstance(node.func, ast.Name) else ''
        return name in {'read_json', 'load_json', 'read_yaml'}
    return False


def _callable_data(node):
    if isinstance(node, ast.Lambda): return 'callable'
    if isinstance(node, ast.Dict) and node.values and all(isinstance(v, (ast.Lambda, ast.Name, ast.Attribute)) for v in node.values):
        return 'callable_map'
    return None


def _nodes(tree):
    ports = {}
    protected_literals = set()
    for node in tree.body:
        name = (node.targets[0].id if isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) else
                node.target.id if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) else None)
        if name in PROTECTED:
            protected_literals.update(id(n) for n in ast.walk(node))
        if name and not name.startswith('__') and name not in PROTECTED and node.value is not None and (_data_expression(node.value) or _callable_data(node.value)):
            ports['global:' + name] = (node.value, {'kind': _callable_data(node.value) or 'module_data', 'name': name,
                'python_type': 'Path' if _path_expression(node.value) else 'source_declared_data',
                'line': node.value.lineno, 'column': node.value.col_offset,
                'default_expression': ast.unparse(node.value)})
    for node in ast.walk(tree):
        if (id(node) not in protected_literals and isinstance(node, ast.Constant) and isinstance(node.value, str) and '\n' not in node.value
                and len(node.value) <= 2048 and (Path(node.value).suffix.lower() in PATH_SUFFIXES
                or ('/' in node.value or '\\' in node.value) and not any(c.isspace() for c in node.value))):
            key = 'literal:' + str(node.lineno) + ':' + str(node.col_offset)
            ports[key] = (node, {'kind': 'path_literal', 'python_type': 'str', 'default': node.value,
                'line': node.lineno, 'column': node.col_offset})
    return ports


class _Mask(ast.NodeTransformer):
    def __init__(self, selected):
        self.selected = selected

    def global_selected(self, name, value):
        row = self.selected.get('global:' + name)
        return row is not None and (value.lineno, value.col_offset) == (row[0].lineno, row[0].col_offset)

    def visit_Assign(self, node):
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and self.global_selected(node.targets[0].id, node.value):
            node.value = ast.Constant(value=None)
            return node
        return self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if isinstance(node.target, ast.Name) and node.value is not None and self.global_selected(node.target.id, node.value):
            node.value = ast.Constant(value=None)
            return node
        return self.generic_visit(node)

    def visit_Constant(self, node):
        if 'literal:' + str(getattr(node, 'lineno', 0)) + ':' + str(getattr(node, 'col_offset', 0)) in self.selected:
            return ast.copy_location(ast.Constant(value=None), node)
        return node


def control_digest(tree, ports):
    return sha(ast.dump(_Mask(ports).visit(copy.deepcopy(tree)), include_attributes=False).encode('utf-8'))


def describe_script(path, root):
    path = Path(path).resolve()
    tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
    ports = _nodes(tree)
    functions = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith('_')]
    guard = any(isinstance(n, ast.If) and '__main__' in ast.unparse(n.test) for n in tree.body)
    return {'schema': SCHEMA, 'source': source_ref(path, root), 'control_sha256': control_digest(tree, ports),
        'entrypoints': ['__main__', *functions], 'has_main_guard': guard,
        'ports': {key: value[1] for key, value in ports.items()},
        'argv_declared': any(isinstance(n, ast.Attribute) and n.attr in {'argv', 'add_argument'} for n in ast.walk(tree)),
        'protected': 'imports, function bodies, control flow, declared composition stages and contracts',
        'completion_scope': 'SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL',
        'binding_form': {'modules': [{'source': source_ref(path, root), 'values': {'<returned port id>': {'value': '<JSON data>'}}}],
                         'working_directory': '<optional receiver directory>', 'use_defaults': False}}


def binding_schema(optional=False):
    return {'type': 'object', 'optional': optional, 'additionalProperties': False,
        'description': 'Source-bound data rebinding; discover exact ports in rebinding_contract. No caller Python code or stage removal.',
        'properties': {
            'modules': {'type': 'array', 'maxItems': 64, 'items': {'type': 'object', 'required': ['source', 'values'],
                'properties': {'source': {'type': 'object', 'required': ['path', 'sha256'], 'properties': {
                    'path': {'type': 'string'}, 'sha256': {'type': 'string'}}}, 'values': {'type': 'object'}}}},
            'working_directory': {'type': 'string'}, 'use_defaults': {'type': 'boolean'}}}


class _Rebind(ast.NodeTransformer):
    def __init__(self, runtime, path):
        self.runtime, self.path = runtime, str(path)
        self.selected = runtime.modules[self.path]['values']
        self.ports = runtime.modules[self.path]['contract']['ports']

    def global_selected(self, key, value):
        return (key in self.selected and value is not None
                and (value.lineno, value.col_offset) == (self.ports[key]['line'], self.ports[key]['column']))

    def replace(self, node, key):
        return ast.copy_location(ast.Call(func=ast.Name(id='__pie_rebound_input__', ctx=ast.Load()),
            args=[ast.Constant(value=self.path), ast.Constant(value=key)], keywords=[]), node)

    def visit_Assign(self, node):
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            key = 'global:' + node.targets[0].id
            if self.global_selected(key, node.value):
                node.value = self.replace(node.value, key)
                return node
        return self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if isinstance(node.target, ast.Name) and self.global_selected('global:' + node.target.id, node.value):
            node.value = self.replace(node.value, 'global:' + node.target.id)
            return node
        return self.generic_visit(node)

    def visit_Constant(self, node):
        key = 'literal:' + str(getattr(node, 'lineno', 0)) + ':' + str(getattr(node, 'col_offset', 0))
        return self.replace(node, key) if key in self.selected else node


class BindingRuntime:
    """One invocation's bindings; no mutable per-chat module or latest binding."""
    def __init__(self, binding, root, allowed_sources):
        self.root = Path(root).resolve()
        self.field = Path(os.environ.get('PIE_REPOSITORY_ROOT') or self.root).resolve()
        self.binding = binding or {}
        if not isinstance(self.binding, dict) or set(self.binding) - {'modules', 'working_directory', 'use_defaults'}:
            raise ValueError('BIND_SCRIPT_DATA_FORM')
        allowed = {str(resolve(r['path'], self.root)): r['sha256'] for r in allowed_sources}
        self.modules, self.used, self.inputs = {}, [], []
        modules = self.binding.get('modules', [])
        if not isinstance(modules, list) or len(modules) > 64:
            raise ValueError('BIND_BOUNDED_SCRIPT_MODULES')
        for row in modules:
            if set(row) != {'source', 'values'} or not isinstance(row['values'], dict):
                raise ValueError('BIND_SOURCE_AND_PORT_VALUES')
            source = row['source']; path = resolve(source['path'], self.root)
            if str(path) in self.modules or allowed.get(str(path)) != source.get('sha256') or sha(path.read_bytes()) != source['sha256']:
                raise ValueError('BIND_CURRENT_DECLARED_MODULE: ' + str(path))
            description = describe_script(path, self.root)
            tree = ast.parse(path.read_text(encoding='utf-8-sig'))
            nodes = _nodes(tree)
            values = {}
            selected_nodes = []
            for port, value in row['values'].items():
                if port not in nodes:
                    raise ValueError('SELECT_DECLARED_DATA_PORT: ' + port)
                node, spec = nodes[port]
                span = (node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                for prior in selected_nodes:
                    if (span[0:2] <= prior[0:2] <= span[2:4] or prior[0:2] <= span[0:2] <= prior[2:4]):
                        raise ValueError('BINDING_PORTS_OVERLAP')
                selected_nodes.append(span)
                values[port] = self.decode(value, spec)
            self.modules[str(path)] = {'source': source, 'values': values, 'contract': description}
        if not any(m['values'] for m in self.modules.values()) and self.binding.get('use_defaults') is not True:
            raise ValueError('BIND_VALUES_OR_EXPLICIT_SOURCE_DEFAULTS')
        self.directory = self.field
        if self.binding.get('working_directory'):
            self.directory = resolve(self.binding['working_directory'], self.field)
            if not self.directory.is_relative_to(self.field) or not self.directory.is_dir():
                raise ValueError('BIND_EXISTING_RECEIVER_WORKING_DIRECTORY')

    def decode(self, value, port):
        if not isinstance(value, dict):
            raise ValueError('BIND_JSON_VALUE_OR_CURRENT_SOURCE')
        if set(value) == {'callable'}:
            return self.callback(value['callable'])
        if set(value) == {'callables'}:
            if not isinstance(value['callables'], dict) or len(value['callables']) > 256:
                raise ValueError('BIND_BOUNDED_CALLABLE_MAP')
            return {key:self.callback(source) for key,source in value['callables'].items()}
        if set(value) == {'value'}:
            # Validate JSON data. In particular, strings are not eval'd.
            data = json.loads(canonical(value['value']))
        elif set(value) <= {'source', 'read'} and 'source' in value:
            source = value['source']; path = resolve(source['path'], self.field)
            raw = path.read_bytes()
            if len(raw) > 16 * 1024 * 1024 or sha(raw) != source.get('sha256'):
                raise ValueError('RECOVER_CURRENT_INPUT_SOURCE: ' + str(path))
            self.inputs.append(dict(source, path=str(path)))
            mode = value.get('read', 'path')
            if mode == 'path': data = str(path)
            elif mode == 'json': data = bound_object(dict(source, path=str(path)), self.field)
            elif mode == 'text': data = raw.decode('utf-8-sig')
            else: raise ValueError('BIND_SOURCE_READ_MODE')
        else:
            raise ValueError('BIND_JSON_VALUE_OR_CURRENT_SOURCE')
        if port['python_type'] == 'Path':
            if not isinstance(data, str): raise ValueError('BIND_PATH_VALUE')
            return resolve(data, self.field)
        if port['kind'] == 'path_literal' and not isinstance(data, str):
            raise ValueError('BIND_PATH_LITERAL_STRING')
        return data

    def callback(self, source):
        import importlib.util
        if not isinstance(source,dict) or set(source) != {'path','sha256','symbol'} or source['symbol'].startswith('_'):
            raise ValueError('BIND_PUBLIC_SOURCE_CALLABLE')
        path=resolve(source['path'],self.field)
        if sha(path.read_bytes())!=source['sha256']:
            raise ValueError('RECOVER_CURRENT_CALLABLE_SOURCE')
        name='pie_bound_readout_'+source['sha256'][:20]
        spec=importlib.util.spec_from_file_location(name,path)
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module
        spec.loader.exec_module(module)
        function=getattr(module,source['symbol'])
        if not callable(function): raise ValueError('BIND_CALLABLE_SOURCE_SYMBOL')
        self.inputs.append(dict(source,path=str(path),role='EXECUTABLE_INPUT'))
        return function

    def get(self, path, port):
        self.used.append({'module': path, 'port': port})
        return self.modules[path]['values'][port]

    def code(self, path):
        path = Path(path).resolve()
        row = self.modules[str(path)]
        if sha(path.read_bytes()) != row['source']['sha256']:
            raise ValueError('BOUND_SCRIPT_CHANGED_BEFORE_EXECUTION')
        tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
        changed = _Rebind(self, path).visit(tree)
        # Only returned data-port expressions were replaced. Calls/control
        # outside those expressions remain byte-for-byte AST-equivalent.
        return compile(ast.fix_missing_locations(changed), str(path), 'exec')

    def __enter__(self):
        self._previous_getter = getattr(builtins, '__pie_rebound_input__', None)
        builtins.__pie_rebound_input__ = self.get
        self._get_code = importlib.machinery.SourceFileLoader.get_code
        runtime = self
        def get_code(loader, fullname):
            path = str(Path(loader.path).resolve())
            return runtime.code(path) if path in runtime.modules else runtime._get_code(loader, fullname)
        importlib.machinery.SourceFileLoader.get_code = get_code
        self._cwd = Path.cwd()
        if self.binding: os.chdir(self.directory)
        return self

    def __exit__(self, *error):
        importlib.machinery.SourceFileLoader.get_code = self._get_code
        if self._previous_getter is None: delattr(builtins, '__pie_rebound_input__')
        else: builtins.__pie_rebound_input__ = self._previous_getter
        os.chdir(self._cwd)

    def load(self, path, name=None, main=False):
        path = Path(path).resolve()
        name = '__main__' if main else name or 'pie_rebound_' + sha(str(path).encode())[:20]
        module = types.ModuleType(name)
        module.__file__, module.__package__ = str(path), None
        module.__dict__['__pie_rebound_input__'] = self.get
        if not main: sys.modules[name] = module
        for parent in (path.parent, path.parents[1], path.parents[1] / 'tools', path.parents[1] / 'operators'):
            sys.path.insert(0, str(parent))
        code = self.code(path) if str(path) in self.modules else compile(path.read_text(encoding='utf-8-sig'), str(path), 'exec')
        exec(code, module.__dict__)
        return module

    def receipt(self):
        return {'schema': SCHEMA, 'modules': [row['source'] for row in self.modules.values()],
            'control_sha256': {path: row['contract']['control_sha256'] for path, row in self.modules.items()},
            'bound_ports': {path: list(row['values']) for path, row in self.modules.items()},
            'used_ports': self.used, 'input_sources': self.inputs, 'working_directory': str(self.directory),
            'control_flow_preserved': True, 'completion_requires':'ORIGINAL_DECLARED_STAGE_RESULTS',
            'scope': 'DATA_BINDING_NOT_DOMAIN_OR_COMPOSITION_CERTIFICATION'}

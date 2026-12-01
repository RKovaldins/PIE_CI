from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / 'tools'))
import receiver_setup_v0_1 as setup
import build_transfer_package_v0_1 as transfer


class TransferTests(unittest.TestCase):
    def test_either_host_uses_same_receiver_serena_owner(self):
        with tempfile.TemporaryDirectory() as raw:
            plugin = Path(raw)/'plugin'
            owner = str(Path(raw)/'dedicated-codex-owner')
            setup.write(plugin/'runtime.local.json',{'python':sys.executable,'data_root':owner})
            with patch.object(setup,'run') as launch, patch.dict(os.environ,{'PLUGIN_DATA':'foreign-opencode-state'}):
                setup.shared_serena_start(plugin)
            self.assertEqual(launch.call_args.kwargs['env']['PLUGIN_DATA'],owner)
            self.assertEqual(launch.call_args.args[0][-1],str(plugin/'hooks/receiver_serena_v0_1.ps1'))

    def test_both_hosts_receive_identical_complete_skill_set(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / 'source'
            release = root / 'release'
            setup.write(release/'plugin/BUNDLE_MANIFEST.json', {'files':[]})
            for name in transfer.WORKFLOW_SKILLS:
                path = source/'Fin/opencode_plugin_pie_host_v0_1/skills'/name/'SKILL.md'
                path.parent.mkdir(parents=True)
                path.write_text('---\nname: '+name+'\ndescription: Synthetic skill fixture\n---\n')
            result = transfer.synchronize_skills(source,release)
            self.assertEqual(len(result['skills']),len(transfer.WORKFLOW_SKILLS))
            for name in transfer.WORKFLOW_SKILLS:
                relative = 'skills/'+name+'/SKILL.md'
                self.assertEqual((release/'plugin'/relative).read_bytes(),
                                 (release/'hosts/opencode'/relative).read_bytes())
            manifest = json.loads((release/'plugin/BUNDLE_MANIFEST.json').read_bytes())
            self.assertEqual(len(manifest['files']),len(transfer.WORKFLOW_SKILLS))

    @unittest.skipUnless(shutil.which('node'), 'Node 24+ is required to exercise native OpenCode loading')
    def test_native_opencode_discovers_all_skills_and_shared_serena(self):
        """Real TS setup with inert transport doubles, not a native-app install."""
        with tempfile.TemporaryDirectory(prefix='PIE native host ') as raw:
            fixture = Path(raw).resolve()
            native = fixture/'native'; native.mkdir()
            (native/'src').mkdir()
            (native/'index.ts').write_text('// receiver plugin marker')
            bundle = fixture/'bundle'
            for name in ('runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/forcing_map.py',
                         'runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py'):
                path = bundle/name; path.parent.mkdir(parents=True,exist_ok=True); path.touch()
            setup.write(bundle/'.mcp.json',{'mcpServers':{'serena':{'url':'http://127.0.0.1:9121/mcp'}}})
            setup.write(native/'opencode.binding.json',{'bundle_root':str(bundle),'python':sys.executable,
                'data_root':str(fixture/'data'),'register_solvers':False})
            for name in transfer.WORKFLOW_SKILLS:
                path = native/'skills'/name/'SKILL.md'; path.parent.mkdir(parents=True)
                path.write_text('---\nname: '+name+'\ndescription: Synthetic fixture\n---\n# '+name)
            entry = PLUGIN.parent/'hosts/opencode/index.ts'
            if not entry.is_file():
                entry = PLUGIN.parents[1]/'Fin/opencode_plugin_pie_host_v0_1/index.ts'
            dispatcher = entry.parent/'src/dispatcher.ts'
            script = '''import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,n){try{return n(s,c)}catch(e){if(s.startsWith('./')||s.startsWith('../'))return n(s+'.ts',c);throw e}}});
const {PieHost}=await import(process.env.TEST_DISPATCHER);
PieHost.prototype.primeBackend=function(){};
PieHost.prototype.toolSchemas=async function(){return []};
PieHost.prototype.diagnostics=function(){return {bundleRoot:'fixture',backend:'inert'}};
const skills=[],mcp=[];
const noop=async()=>({dispose(){}});
const ctx={mcp:{transform:async f=>f({set:(n,c)=>mcp.push([n,c])})},
 tool:{transform:async f=>f({add(){}}),hook:noop},
 skill:{transform:async f=>f({add:s=>skills.push(s)})},
 permission:{hook:noop},session:{hook:noop},event:{async *subscribe(){}}};
const plugin=(await import(process.env.TEST_ENTRY)).default;
await plugin.setup(ctx);
console.log(JSON.stringify({skills:skills.map(s=>s.id),mcp}));'''
            env = {**os.environ,'PIE_PLUGIN_ROOT':str(native),'PIE_PLUGIN_ROOT_BUNDLE':str(bundle),
                   'TEST_ENTRY':entry.as_uri(),'TEST_DISPATCHER':dispatcher.as_uri()}
            run = subprocess.run(['node','--experimental-transform-types','--input-type=module','-e',script],
                env=env,capture_output=True,text=True,encoding='utf-8',timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)
            result = json.loads(run.stdout.strip().splitlines()[-1])
            self.assertEqual(set(result['skills']),set(transfer.WORKFLOW_SKILLS))
            self.assertEqual(result['mcp'],[['serena',{'type':'remote','url':'http://127.0.0.1:9121/mcp'}]])

    def seed_fixture(self, root):
        (root / 'plugin').mkdir()
        setup.write(root / 'plugin/BUNDLE_MANIFEST.json', {'content_set_sha256': 'f' * 64, 'files': []})
        (root / 'seed').mkdir()
        (root / 'seed/example.txt').write_text('plan only', encoding='utf-8')
        template = {'schema': 'pie-receiver-workspace-template-v0.1',
                    'directories': ['PIE_v2.0/coordination/claims', 'PIE_v2.0/coordination/inbox'],
                    'members': [{'source': 'seed/example.txt', 'destination': 'PIE_v2.0/plans/example.txt',
                                 'sha256': setup.digest(root / 'seed/example.txt')}],
                    'dependency_closure_status': 'SYNTHETIC_UNIT_FIXTURE'}
        setup.write(root / 'WORKSPACE_TEMPLATE.json', template)
        return template

    def test_workspace_is_generated_fresh_with_roles(self):
        with tempfile.TemporaryDirectory(prefix='PIE path with spaces ') as raw:
            root = Path(raw)
            self.seed_fixture(root)
            field = root / 'workspace/PIE_v1.0'
            result = setup.generate_workspace(root, field, 4)
            workspace = json.loads((field / 'WORKSPACE.json').read_text())
            self.assertEqual(workspace['roles'], {'codex_orchestrators': 1, 'opencode_workers': 4})
            self.assertFalse(any((field / 'PIE_v2.0/coordination/claims').iterdir()))
            self.assertFalse(result['services_started'])
            self.assertTrue((field / 'AGENTS.md').is_file())
            self.assertEqual((field / 'PIE_v2.0/plans/example.txt').read_text(), 'plan only')

    def test_workspace_refuses_existing_field_without_modifying_it(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            self.seed_fixture(root)
            field = root / 'field'
            field.mkdir()
            (field / 'owned.txt').write_text('keep')
            with self.assertRaisesRegex(ValueError, 'Workspace exists'):
                setup.generate_workspace(root, field)
            self.assertEqual((field / 'owned.txt').read_text(), 'keep')

    def test_workspace_corruption_refused_before_field_creation(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            self.seed_fixture(root)
            (root / 'seed/example.txt').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Stale workspace source'):
                setup.generate_workspace(root, root / 'field')
            self.assertFalse((root / 'field').exists())

    def test_workspace_path_escapes_and_duplicate_destinations_refused(self):
        for mode in ('source', 'destination', 'duplicate'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                template = self.seed_fixture(root)
                if mode == 'duplicate':
                    template['members'].append(dict(template['members'][0]))
                else:
                    template['members'][0][mode] = '../outside'
                setup.write(root / 'WORKSPACE_TEMPLATE.json', template)
                with self.assertRaises(ValueError):
                    setup.generate_workspace(root, root / 'field')
                self.assertFalse((root / 'field').exists())

    def test_workspace_can_be_generated_after_release_relocation(self):
        with tempfile.TemporaryDirectory() as raw:
            source = Path(raw) / 'source'
            source.mkdir()
            self.seed_fixture(source)
            relocated = Path(raw) / 'relocated path with spaces'
            shutil.copytree(source, relocated)
            setup.generate_workspace(relocated, relocated / 'field')
            self.assertTrue((relocated / 'field/WORKSPACE_SEED_RECEIPT.json').is_file())
            self.assertFalse((source / 'field').exists())

    def test_acceptance_ledger_never_initializes_success(self):
        with tempfile.TemporaryDirectory() as raw:
            ledger = transfer.initialize_acceptance(Path(raw))
            self.assertFalse(ledger['release_certified'])
            self.assertTrue(all(row['status'] == 'NOT_RUN' and not row['witnesses'] for row in ledger['cases']))
            self.assertIn('qwen_construction_return', {r['id'] for r in ledger['cases']})

    def example_fixture(self, source):
        source.mkdir()
        for name in transfer.EXAMPLE_FILES:
            setup.write(source / name, {'execution_authorized': False, 'human_acceptance': 'NOT_RECORDED'})
        rows = [{'path': name, 'sha256': setup.digest(source / name)} for name in sorted(transfer.EXAMPLE_FILES)]
        setup.write(source / 'EXAMPLE_MANIFEST.json', {'schema': 'pie-public-plan-example-v0.1', 'files': rows})

    def test_example_is_plan_only_and_rejects_game_payload(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            source = root / 'example'
            self.example_fixture(source)
            release = root / 'release'
            release.mkdir()
            result = transfer.attach_example(source, release)
            self.assertIn('PLAN_ONLY', result['scope'])
            (source / 'game.js').write_text('not permitted')
            with self.assertRaisesRegex(ValueError, 'Unexpected example payload'):
                transfer.attach_example(source, root / 'other')

    def test_example_rejects_stale_and_sender_path_members(self):
        for mode in ('stale', 'sender_path'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                source = root / 'example'
                self.example_fixture(source)
                (source / 'PLAN.md').write_text('C:/Users/sender/private.md' if mode == 'sender_path' else 'modified')
                if mode == 'sender_path':
                    manifest = json.loads((source / 'EXAMPLE_MANIFEST.json').read_text())
                    for row in manifest['files']:
                        row['sha256'] = setup.digest(source / row['path'])
                    setup.write(source / 'EXAMPLE_MANIFEST.json', manifest)
                with self.assertRaisesRegex(ValueError, 'Stale example|Sender filesystem'):
                    transfer.attach_example(source, root / 'release')

    def test_public_https_reference_is_not_a_windows_drive(self):
        with tempfile.TemporaryDirectory() as raw:
            source = Path(raw) / 'example'
            self.example_fixture(source)
            (source / 'PLAN.md').write_text('Reference: https://arxiv.org/abs/2304.03442v2', encoding='utf-8')
            manifest = json.loads((source / 'EXAMPLE_MANIFEST.json').read_text())
            for row in manifest['files']:
                row['sha256'] = setup.digest(source / row['path'])
            setup.write(source / 'EXAMPLE_MANIFEST.json', manifest)
            self.assertEqual(transfer.validate_example(source)['schema'], 'pie-public-plan-example-v0.1')

    def test_transfer_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / 'sample').write_text('original')
            transfer.seal(root)
            self.assertEqual(setup.verify(root)['verdict'], 'PASS')
            (root / 'sample').write_text('changed')
            self.assertEqual(setup.verify(root)['failures'], ['sample'])

    def test_manifest_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            entries = [{'path': '../outside', 'sha256': '0' * 64}]
            import hashlib
            setup.write(root / 'TRANSFER_MANIFEST.json', {'files': entries,
                        'content_set_sha256': hashlib.sha256(transfer.canonical(entries)).hexdigest()})
            self.assertEqual(setup.verify(root)['verdict'], 'FAIL')

    def test_release_never_overwrites_source_or_existing_destination(self):
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaisesRegex(ValueError, 'never overwritten'):
                transfer.assemble(PLUGIN.parents[1], Path(raw), Path(sys.executable), 'test')

    def test_runtime_inventory_omits_download_cache_and_partial_weights(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / '.cache').mkdir()
            (root / '.cache/partial').write_text('not runtime')
            (root / 'download.incomplete').write_text('not runtime')
            (root / 'model.safetensors').write_text('runtime')
            self.assertEqual([str(rel) for _, rel in transfer.files(root)], ['model.safetensors'])

    def test_serena_owner_script_is_valid_and_not_stdio(self):
        path = PLUGIN / 'hooks/receiver_serena_v0_1.ps1'
        script = path.read_text(encoding='utf-8')
        self.assertIn('streamable-http', script)
        self.assertIn('Threading.Mutex', script)
        self.assertIn('CreationDate', script)
        self.assertNotIn('--transport stdio', script)
        command = "$taskTokens=$null; $taskErrors=$null; [Management.Automation.Language.Parser]::ParseFile('" + str(path).replace("'", "''") + "',[ref]$taskTokens,[ref]$taskErrors) | Out-Null; if ($taskErrors) { $taskErrors | Out-String | Write-Error; exit 1 }"
        run = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command], capture_output=True, encoding='utf-8')
        self.assertEqual(run.returncode, 0, run.stderr)


@unittest.skipUnless(os.environ.get('PIE_TRANSFER_ROOT'), 'assembled transfer required')
class RelocatedTransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['PIE_TRANSFER_ROOT']).resolve()
        cls.plugin = cls.root / 'plugin'

    def test_complete_distribution_hashes(self):
        self.assertEqual(setup.verify(self.root)['verdict'], 'PASS')

    def test_two_solver_roles_and_http_connection(self):
        config = json.loads((self.plugin / '.mcp.json').read_text())['mcpServers']
        self.assertEqual(set(config), {'pie-host-runtime', 'pie-plugin-solver', 'pie-solver', 'serena'})
        self.assertIn('system_solver', config['pie-plugin-solver']['args'][0])
        self.assertIn('domain_solver', config['pie-solver']['args'][0])
        self.assertNotIn('command', config['serena'])
        local = json.loads((self.plugin / 'runtime.local.json').read_text())
        self.assertIsNone(local['python'])
        self.assertIsNone(local['repository_root'])

    def test_historical_evidence_bytes_are_preserved(self):
        index = json.loads((self.root / 'CALIBRATION_EVIDENCE_INDEX.json').read_text())
        for row in index['historical_sources']:
            self.assertEqual(setup.digest(self.root / row['path']), row['sha256'])
        self.assertIn('not recreated', index['recovery_boundary'])

    def test_engine_model_prototype_note_is_receiver_visible_and_sealed(self):
        name = transfer.ENGINE_MODEL_PROTOTYPE_NOTE
        copies = [self.root / name,
                  self.root / 'historical-reference' / name]
        for path in copies:
            self.assertTrue(path.is_file(), path)
            text = path.read_text(encoding='utf-8')
            self.assertIn('ENGINE is not the concrete executor', text)
            self.assertIn('remained unactivated', ' '.join(text.split()))
        manifest = json.loads((self.root / 'TRANSFER_MANIFEST.json').read_text(encoding='utf-8'))
        paths = {row['path'] for row in manifest['files']}
        self.assertIn(name, paths)
        self.assertIn('historical-reference/' + name, paths)

    def test_model_prototype_recovery_chain_is_byte_recoverable(self):
        scripts = [
            'Fin/tools/prepare_resident_dual_qwen_successor_v0_1.py',
            'Fin/tools/train_qwen_guard_face_sft_v0_1.py',
        ]
        index = json.loads((self.root / 'MODEL_PROTOTYPE_RECOVERY_INDEX.json').read_text(encoding='utf-8'))
        self.assertEqual(index['authority'], 'RECOVERY_LINEAGE_ONLY_NOT_ACTIVATION_OR_PROMOTION')
        expected = {row['path']: row['sha256'] for row in index['artifacts']}
        for relative in scripts + list(transfer.MODEL_PROTOTYPE_RECOVERY_ARTIFACTS):
            plugin = self.root / 'plugin/runtime/PIE_v1.0/PIE_v2.0' / relative
            workspace = self.root / 'workspace/PIE_v1.0/PIE_v2.0' / relative
            self.assertTrue(plugin.is_file(), plugin)
            self.assertFalse(workspace.exists(), 'Immutable runtime must not be duplicated into the thin field')
            if relative in expected:
                self.assertEqual(setup.digest(plugin), expected[relative])
        bundle = json.loads((self.root / 'plugin/BUNDLE_MANIFEST.json').read_text(encoding='utf-8'))
        rows = {row['path']: row for row in bundle['files']}
        for relative, digest in expected.items():
            row = rows['runtime/PIE_v1.0/PIE_v2.0/' + relative]
            self.assertEqual(row['role'], 'model-prototype-recovery-lineage')
            self.assertEqual(row['source_sha256'], digest)

    def test_receiver_configuration_recompiles_and_does_not_register_or_start(self):
        with tempfile.TemporaryDirectory(prefix='PIE foreign receiver ') as raw:
            root = Path(raw) / 'different path with spaces'
            shutil.copytree(self.root, root, ignore=shutil.ignore_patterns('*.safetensors', '*.bin', '*.gguf', '__pycache__'))
            # This isolated source-only fixture has its own distribution seal.
            bundle = json.loads((root / 'plugin/BUNDLE_MANIFEST.json').read_text())
            bundle['files'] = [row for row in bundle['files'] if (root / 'plugin' / row['path']).is_file()]
            import hashlib
            bundle['content_set_sha256'] = hashlib.sha256(transfer.canonical(bundle['files'])).hexdigest()
            setup.write(root / 'plugin/BUNDLE_MANIFEST.json', bundle)
            transfer.seal(root)
            args = argparse.Namespace(data_root=root / 'local data', reuse_python=Path(sys.executable),
                 serena=Path(raw) / 'serena.exe', repository_root=None, serena_port=39121, backend_port=37631,
                 opencode_backend_port=37632,workers=3)
            with patch.object(setup.subprocess, 'check_output', return_value='Serena 1.7.0'), patch.object(setup, 'run') as runs:
                receipt = setup.configure(root, args)
            self.assertFalse(receipt['services_started'])
            self.assertFalse(receipt['global_codex_config_changed'])
            self.assertFalse(receipt['hook_trust_granted'])
            self.assertTrue(any('pie_runtime.operation_catalogue' in str(c) for c in runs.call_args_list))
            self.assertFalse(any('marketplace' in str(c) for c in runs.call_args_list))
            config = json.loads((root / 'plugin/.mcp.json').read_text())['mcpServers']
            self.assertEqual(config['serena']['url'], 'http://127.0.0.1:39121/mcp')
            self.assertEqual(config['pie-solver']['command'], sys.executable)
            self.assertNotEqual(receipt['parent_bundle_sha256'], receipt['receiver_bundle_sha256'])
            self.assertTrue((root/'OPENCODE_CONFIG_ADDITIONS.json').is_file())
            bindings = json.loads((root/'RECEIVER_HOST_BINDINGS.json').read_text())
            self.assertNotEqual(bindings['codex']['data_root'],bindings['opencode']['data_root'])
            with self.assertRaisesRegex(ValueError, 'Already configured'):
                setup.configure(root, args)

    def test_real_relocated_system_and_domain_mcp_solve(self):
        # Use this machine's explicit prerequisite without copying its venv or
        # changing the transfer's runtime.local.json; code is the release copy.
        for script, expected in [('pie_system_solver_v0_1.py', 'protected projection'), ('pie_domain_solver_v0_1.py', 'PIE v1.0 model manifest')]:
            messages = [{'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
                'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'foreign transfer test', 'version': '1'}}},
                {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list', 'params': {}},
                {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'get_model', 'arguments': {'index': 0}}},
                {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'solve_model', 'arguments': {'timeout': 10}}}]
            env = {**os.environ, 'PLUGIN_ROOT': str(self.plugin), 'PIE_RUNTIME_PYTHON': sys.executable, 'PYTHONUTF8': '1'}
            env.pop('MCP_SOLVER_BOOTSTRAP_ITEMS', None)
            with tempfile.TemporaryDirectory(prefix='PIE unrelated cwd ') as cwd:
                run = subprocess.run([sys.executable, str(self.plugin / 'mcp_proxy' / script)],
                     input='\n'.join(map(json.dumps, messages)) + '\n', capture_output=True, encoding='utf-8', env=env, cwd=cwd, timeout=50)
            self.assertEqual(run.returncode, 0, run.stderr)
            replies = {r['id']: r for r in map(json.loads, run.stdout.splitlines()) if 'id' in r}
            for i in (2, 3, 4):
                self.assertNotIn('error', replies[i], replies[i])
                self.assertFalse(replies[i]['result'].get('isError'), replies[i])
            self.assertIn(expected, replies[3]['result']['content'][0]['text'])
            solved = ast.literal_eval(replies[4]['result']['content'][0]['text'])
            self.assertEqual(solved['status'], 'success', solved)
            self.assertTrue(solved['satisfiable'], solved)

    @unittest.skipUnless(os.environ.get('PIE_TEST_COLD_BACKEND') == '1', 'explicit isolated cold backend test')
    def test_real_cold_backend_and_source_bound_pile_form(self):
        with tempfile.TemporaryDirectory(prefix='PIE transferred backend ', ignore_cleanup_errors=True) as raw:
            field = Path(raw)/'receiver field with spaces'
            setup.generate_workspace(self.root,field)
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
            launcher = self.plugin / 'runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py'
            common = ['--host', '127.0.0.1', '--port', str(port), '--run-root', str(Path(raw) / 'backend')]
            env = {**os.environ, 'PYTHONUTF8': '1', 'PIE_BUNDLE_DIGEST': 'isolated-transfer-test',
                   'PIE_REPOSITORY_ROOT': str(field)}
            try:
                started = subprocess.run([sys.executable, str(launcher), 'start', *common, '--wait-seconds', '180'],
                     cwd=raw, env=env, capture_output=True, encoding='utf-8', timeout=195)
                self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/status', timeout=5) as response:
                    status = json.load(response)
                self.assertEqual(status['state'], 'READY')
                self.assertEqual(Path(status['path_bindings']['runtime_root']), self.plugin / 'runtime/PIE_v1.0')
                self.assertEqual(Path(status['path_bindings']['pie_v1_root']).resolve(), field.resolve())
                messages = [{'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}},
                  {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'pie_prepare_request', 'arguments': {
                   'question': 'Use ConstructPile. Recover its declared input form only, without executing it.', 'scope': 'transfer_calibration'}}}]
                proxy_env = {**env, 'PLUGIN_ROOT': str(self.plugin), 'PLUGIN_DATA': str(Path(raw) / 'client'),
                    'PIE_ASSISTANT_PORT': str(port), 'PIE_RUNTIME_PYTHON': sys.executable}
                call = subprocess.run([sys.executable, str(self.plugin / 'mcp_proxy/pie_mcp_proxy_v0_1.py')],
                     input='\n'.join(map(json.dumps, messages)) + '\n', env=proxy_env, cwd=raw,
                     capture_output=True, encoding='utf-8', timeout=40)
                self.assertEqual(call.returncode, 0, call.stderr)
                replies = {r['id']: r for r in map(json.loads, call.stdout.splitlines()) if 'id' in r}
                self.assertNotIn('error', replies[2], replies[2])
                self.assertFalse(replies[2]['result'].get('isError'), replies[2])
                self.assertIn('ConstructPile', json.dumps(replies[2]))
                # Exercise the formerly broken native two-step composition in
                # this fresh backend/field, not the sender's loaded service.
                pile_path = field/'PIE_v2.0/piles/receiver_probe.json'
                setup.write(pile_path,{'residents':[
                    {'id':'R_source','obligations':['Retain exact source inputs']},
                    {'id':'R_review','obligations':['Draft is not acceptance']}],
                    'hyperedges':[{'id':'E_joint','members':['R_source','R_review'],
                                   'joint_obligations':['Return an auditable draft']} ]})
                demand = {'pile_source':{'path':pile_path.relative_to(field).as_posix(),
                          'sha256':setup.digest(pile_path)},
                          'operation_ids':['ConstructPile','RecoverWorkflowLineage'],
                          'title':'Fresh receiver plan','intent':'Assist planning only',
                          'summary':'A real native draft, not a build',
                          'user_inputs':[{'id':'U_goal','text':'Help me plan without executing the plan'}]}
                messages = [{'jsonrpc':'2.0','id':1,'method':'initialize','params':{}},
                    {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{
                        'name':'pie_execute_contract','arguments':{
                            'question':'AuthorPlan','scope':'receiver_native_plan',
                            'context':{'execution_authorized':True,'intake':{
                                'schema_id':'pie.intake.assisted_plan','values':demand}}}}}]
                call = subprocess.run([sys.executable,str(self.plugin/'mcp_proxy/pie_mcp_proxy_v0_1.py')],
                    input='\n'.join(map(json.dumps,messages))+'\n',env=proxy_env,cwd=raw,
                    capture_output=True,encoding='utf-8',timeout=90)
                self.assertEqual(call.returncode,0,call.stderr)
                replies = {r['id']:r for r in map(json.loads,call.stdout.splitlines()) if 'id' in r}
                self.assertNotIn('error',replies[3],replies[3])
                self.assertFalse(replies[3]['result'].get('isError'),replies[3])
                native = json.loads(replies[3]['result']['content'][0]['text'])
                consequence = native['routed_action']['actual_consequence']
                self.assertTrue(consequence['passed'],consequence)
                self.assertEqual(consequence['executed_step_count'],2)
                self.assertTrue(consequence['output']['plan_drafted'])
                identity = native['current_scope']['active_cell_identity']
                returned = [{'jsonrpc':'2.0','id':1,'method':'initialize','params':{}},
                    {'jsonrpc':'2.0','id':4,'method':'tools/call','params':{
                        'name':'pie_return_result','arguments':{
                            'active_cell_identity':identity,'files_changed':[],
                            'result':consequence,'unexpected_residue':[]}}}]
                back = subprocess.run([sys.executable,str(self.plugin/'mcp_proxy/pie_mcp_proxy_v0_1.py')],
                    input='\n'.join(map(json.dumps,returned))+'\n',env=proxy_env,cwd=raw,
                    capture_output=True,encoding='utf-8',timeout=40)
                self.assertEqual(back.returncode,0,back.stderr)
                replies = {r['id']:r for r in map(json.loads,back.stdout.splitlines()) if 'id' in r}
                self.assertNotIn('error',replies[4],replies[4])
                self.assertFalse(replies[4]['result'].get('isError'),replies[4])
                self.assertIn('CLOSE_CURRENT',json.dumps(replies[4]))
                if os.environ.get('PIE_RELEASE_EVIDENCE_DIR'):
                    evidence = Path(os.environ['PIE_RELEASE_EVIDENCE_DIR']).resolve()
                    if evidence.exists():
                        raise ValueError('Preserve prior release evidence; select a successor directory')
                    evidence.mkdir(parents=True)
                    witness = consequence['execution_witness']
                    self.assertEqual(setup.digest(Path(witness['path'])),witness['sha256'])
                    shutil.copy2(witness['path'],evidence/'AUTHORPLAN_EXECUTION_WITNESS.json')
                    setup.write(evidence/'COLD_NATIVE_RETURN.json',{
                        'schema':'pie-release-cold-native-return-v0.1',
                        'status':status,'native_return':native,'closure_reply':replies[4],
                        'retained_witness':{'path':'AUTHORPLAN_EXECUTION_WITNESS.json',
                                            'sha256':witness['sha256']},
                        'scope':'ISOLATED_PACKAGED_BACKEND_NATIVE_PLAN_AND_RETURN_NOT_DESKTOP_INSTALL',
                        'qwen_invoked':False,'global_config_changed':False})
            finally:
                stopped = subprocess.run([sys.executable, str(launcher), 'stop', *common, '--wait-seconds', '30'],
                     env=env, cwd=raw, capture_output=True, encoding='utf-8', timeout=40)
                self.assertEqual(stopped.returncode, 0, stopped.stdout + stopped.stderr)
                # Windows can retain service log handles briefly after shutdown.
                # Do not turn cleanup into success or hide the real assertion.
                import time
                for _ in range(50):
                    try:
                        with socket.create_connection(('127.0.0.1', port), timeout=.2):
                            time.sleep(.1)
                    except OSError:
                        break
                else:
                    self.fail('Owned test backend still listening after stop')


if __name__ == '__main__':
    unittest.main(verbosity=2)

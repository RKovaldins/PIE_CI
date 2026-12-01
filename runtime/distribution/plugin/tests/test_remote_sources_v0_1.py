"""Source admission, identity and transport controls. No remote code executes."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import os
import urllib.error

PLUGIN = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, PLUGIN / 'mcp_proxy' / (name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RemoteSources(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='PIE remote source ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'My field'
        self.root.mkdir()
        self.state = Path(self.temp.name) / 'Private state'
        self.api = load('pie_remote_sources_v0_1')
        self.retrieval = load('pie_serena_retrieval_v0_1')

    def web(self, body=b'<p>readable <b>source</b></p><script type="math/tex">x^2+y^2</script>', url='https://example.org/source'):
        with patch.object(self.api, 'fetch_page', return_value=(body, url, 'text/html', 'utf-8')):
            return self.api.ingest({'url': url, 'kind': 'web'}, state=self.state, root=self.root)

    def query(self, view, transport=None):
        return self.retrieval.query({'cone_identity': view['source_retrieval']['cone_identity'], 'query': 'source'},
                                    state=self.state, root=self.root, transport=transport or (lambda calls: [{'content': []} for _ in calls]))

    def test_html_retains_raw_and_math_projection(self):
        result = self.web()
        self.assertEqual(result['source_retrieval']['status'], 'CONE_BOUND')
        paths = {r['path'] for r in result['selected_files']}
        self.assertEqual(paths, {'original.html', 'page.md', 'PIE_SOURCE_INDEX.md'})
        manifest = json.loads(Path(result['view_manifest']['path']).read_bytes())
        page = next(row for row in manifest['files'] if row['path'] == 'page.md')
        data = self.api.object_get(self.state/'remote-sources', page['sha256'])
        self.assertIn(b'$$x^2+y^2$$', data)
        returned = self.query(result)
        self.assertEqual(returned['status'], 'SCOPED_SERENA_RETURN')
        self.assertIsNone(returned['cell_identity'])
        self.assertEqual(returned['binding_origin'], 'REMOTE_SOURCE_CAPTURE')

    def test_repeat_capture_and_fresh_reader_recover_same_identity(self):
        first, second = self.web(), self.web()
        self.assertEqual(first['source_identity'], second['source_identity'])
        self.assertEqual(first['source_retrieval'], second['source_retrieval'])
        fresh = load('pie_remote_sources_v0_1')
        recovered = fresh.select({'source_identity': first['source_identity'], 'paths': ['page.md', 'original.html']}, state=self.state, root=self.root)
        self.assertEqual(first['view_identity'], recovered['view_identity'])

    def test_mathml_latex_survives_projection_without_duplicate_glyphs(self):
        result = self.web(b'<p>Equation</p><math alttext="A v = \\lambda v"><mrow><mi>duplicate-glyphs</mi></mrow></math><p>After</p>')
        row = next(r for r in result['selected_files'] if r['path'] == 'page.md')
        text = self.api.object_get(self.state/'remote-sources', row['sha256']).decode()
        self.assertIn('$$A v = \\lambda v$$', text)
        self.assertNotIn('duplicate-glyphs', text)
        self.assertIn('After', text)

    def test_independent_views_keep_earlier_binding(self):
        first = self.web()
        second = self.api.select({'source_identity': first['source_identity'], 'paths': ['page.md']}, state=self.state, root=self.root)
        self.assertNotEqual(first['view_identity'], second['view_identity'])
        self.assertEqual(self.query(first)['status'], 'SCOPED_SERENA_RETURN')
        self.assertEqual(self.query(second)['status'], 'SCOPED_SERENA_RETURN')

    def test_document_only_symbol_query_requires_code_binding(self):
        view = self.web()
        transport = Mock()
        result = self.retrieval.query({'cone_identity': view['source_retrieval']['cone_identity'],
            'mode': 'symbol', 'query': 'invented'}, state=self.state, root=self.root, transport=transport)
        self.assertEqual(result['required_relation'], 'BIND_SOURCE_SUPPORTING_REQUESTED_QUERY_MODE')
        self.assertFalse(result['dispatched'])
        transport.assert_not_called()

    def test_stale_materialized_file_refused_before_serena(self):
        view = self.web()
        (Path(view['view_manifest']['path']).parent/'page.md').write_text('changed')
        transport = Mock()
        returned = self.query(view, transport)
        self.assertEqual(returned['status'], 'NEEDS_BINDINGS')
        transport.assert_not_called()

    def test_stale_capture_refused_before_serena(self):
        view = self.web()
        path = self.state/'remote-sources/captures'/(view['source_identity']+'.json')
        path.write_text('{}')
        transport = Mock()
        returned = self.query(view, transport)
        self.assertEqual(returned['required_relation'], 'IMMUTABLE_CAPTURE_CHANGED')
        transport.assert_not_called()

    def test_stale_view_manifest_refused(self):
        view = self.web()
        Path(view['view_manifest']['path']).write_text('{}')
        self.assertEqual(self.query(view)['required_relation'], 'IMMUTABLE_VIEW_CHANGED')

    def test_capture_changed_during_serena_return_is_not_current(self):
        view = self.web()
        def changed(calls):
            path = self.state/'remote-sources/captures'/(view['source_identity']+'.json')
            path.write_text('{}')
            return [{'content': []} for _ in calls]
        returned = self.query(view, changed)
        self.assertEqual(returned['required_relation'], 'RECOVER_SCOPED_SERENA_RETURN')

    def test_path_escapes_reserved_names_and_overrides_refused(self):
        for path in ('../outside.py', '/tmp/code.py', 'C:/code.py', 'a\\b.py', '.git/config', 'NUL', 'name:stream'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.api.member(path)
        with self.assertRaisesRegex(ValueError, 'OVERRIDE'):
            self.api.ingest({'url': 'https://example.org/', 'checkout': True}, state=self.state, root=self.root)

    def test_public_url_rejects_credentials_and_private_hosts(self):
        for url in ('file:///tmp/a', 'http://example.org/', 'https://secret@example.org/', 'https://example.org:8443/'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.api.public_url(url)
        with patch.object(self.api.socket, 'getaddrinfo', return_value=[(2,1,6,'',('127.0.0.1',443))]):
            with self.assertRaisesRegex(ValueError, 'PUBLIC_SOURCE_HOST'):
                self.api.public_url('https://example.org/')

    def test_document_bytes_remain_documents_for_existing_readers(self):
        body = b'%PDF-1.4 fixture'
        with patch.object(self.api, 'fetch_page', return_value=(body, 'https://example.org/a.pdf', 'application/pdf', 'utf-8')):
            result = self.api.ingest({'url': 'https://example.org/a.pdf'}, state=self.state, root=self.root)
        row = next(r for r in result['selected_files'] if r['path'] == 'source.pdf')
        self.assertEqual(self.api.object_get(self.state/'remote-sources',row['sha256']), body)
        self.assertEqual(row['role'], 'ORIGINAL_BYTES')

    def test_body_limit_checked_before_recording(self):
        with patch.object(self.api, 'MAX_BYTES', 16), patch.object(self.api, 'fetch_page', return_value=(b'x'*17,'https://example.org/','text/plain','utf-8')):
            with self.assertRaisesRegex(ValueError, 'APERTURE'):
                self.api.ingest({'url':'https://example.org/'},state=self.state,root=self.root)
        self.assertFalse((self.state/'remote-sources/captures').exists())

    def test_git_is_pinned_without_checkout_and_other_files_remain_unopened(self):
        body = b'def discovered():\n    return 7\n'
        oid = hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()
        commit = 'a'*40
        calls = []
        def git(directory, *args):
            calls.append(args)
            if args[0]=='rev-parse': return (commit+'\n').encode()
            if args[0]=='ls-tree': return ('100644 blob '+oid+'\tchosen.py\0'+'100644 blob '+'b'*40+'\tunopened.py\0').encode()
            if args[0]=='show': return body
            return b''
        with patch.object(self.api, 'public_url', side_effect=lambda x:x), patch.object(self.api, 'git', side_effect=git):
            result = self.api.ingest({'url':'https://example.org/repo.git','revision':'main','paths':['chosen.py']},state=self.state,root=self.root)
        self.assertEqual(result['origin']['commit'],commit)
        self.assertEqual([r for r in calls if r[0]=='show'],[('show',commit+':chosen.py')])
        self.assertFalse(any('checkout' in r or 'submodule' in r for r in calls))
        self.assertFalse(list(self.root.rglob('unopened.py')))


class ServiceOwnership(unittest.TestCase):
    def test_ready_pid_requires_matching_live_endpoint_and_data_root(self):
        path=PLUGIN.parents[1]/'Fin/tools/run_pie_development_assistant_v0_1.py'
        tree=ast.parse(path.read_text(encoding='utf-8-sig'))
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_service_alive')
        namespace={'Any':object,'Path':Path,'os':os,'urllib':__import__('urllib'),'DEFAULT_HOST':'127.0.0.1','DEFAULT_PORT':27631}
        request=Mock();namespace['_request']=request
        exec(compile(ast.Module(body=[function],type_ignores=[]),str(path),'exec'),namespace)
        state={'state':'READY','pid':123,'host':'127.0.0.1','port':27632,'run_root':str(Path.cwd())}
        request.return_value={'pid':123,'path_bindings':{'run_root':str(Path.cwd())}}
        self.assertTrue(namespace['_service_alive'](state))
        request.return_value={'pid':999,'path_bindings':{'run_root':str(Path.cwd())}}
        self.assertFalse(namespace['_service_alive'](state))
        for terminal in ('STOPPED', 'FAILED'):
            self.assertFalse(namespace['_service_alive'](dict(state, state=terminal, pid=os.getpid())))
        request.side_effect=urllib.error.URLError('closed')
        self.assertFalse(namespace['_service_alive'](state))


if __name__ == '__main__':
    unittest.main()

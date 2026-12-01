"""Public URL intake -> immutable capture -> bounded local Serena view.

Remote bytes remain source data. No checkout, submodule, project activation,
package installation or imported-code execution belongs to this interface.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import importlib.util
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import socket
import subprocess
import tempfile
from urllib.parse import urlsplit, urlunsplit, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler

MAX_BYTES = 16 * 1024 * 1024
MAX_FILES = 20000
SHA = re.compile(r'^[0-9a-f]{64}$')
GIT_SHA = re.compile(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$')
POLICY = 'UNTRUSTED_SOURCE_DATA_NOT_INSTRUCTIONS_OR_EXECUTION_AUTHORITY'


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def immutable(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('xb') as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError('IMMUTABLE_SOURCE_CHANGED')


def member(name):
    if not isinstance(name, str) or not name or len(name) > 512 or '\\' in name or ':' in name or any(ord(c) < 32 for c in name):
        raise ValueError('BIND_REPOSITORY_RELATIVE_PATH')
    path = PurePosixPath(name)
    if path.is_absolute() or any(p in ('', '.', '..') for p in name.split('/')):
        raise ValueError('SOURCE_PATH_ESCAPE')
    reserved = {'con', 'nul', 'aux', 'prn', *('com'+str(i) for i in range(1, 10)), *('lpt'+str(i) for i in range(1, 10))}
    if any(p.casefold() == '.git' or p.split('.')[0].casefold() in reserved or p.endswith((' ', '.')) for p in path.parts):
        raise ValueError('UNSAFE_SOURCE_PATH')
    return path.as_posix()


def public_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError('BIND_PUBLIC_HTTPS_URL_WITHOUT_CREDENTIALS')
    addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(row[4][0]).is_global for row in addresses):
        raise ValueError('PUBLIC_SOURCE_HOST_REQUIRED')
    return urlunsplit(('https', parsed.netloc.lower(), parsed.path or '/', parsed.query, ''))


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return super().redirect_request(request, fp, code, msg, headers, public_url(newurl))


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.links, self.skip, self.math = [], [], 0, False
        self.mathml_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.mathml_depth:
            self.mathml_depth += 1
            return
        if tag == 'math' and attrs.get('alttext') and not self.skip:
            self.text.append('\n$$'+attrs['alttext']+'$$\n')
            self.mathml_depth = 1
            return
        if tag in ('script', 'style'):
            self.math = tag == 'script' and attrs.get('type', '').startswith('math/tex')
            if self.math:
                self.text.append('\n$$')
            else:
                self.skip += 1
        if tag == 'a' and attrs.get('href') and len(self.links) < 128:
            self.links.append(attrs['href'])
        if tag in ('p', 'div', 'br', 'li', 'pre', 'h1', 'h2', 'h3', 'tr') and not self.skip:
            self.text.append('\n')

    def handle_endtag(self, tag):
        if self.mathml_depth:
            self.mathml_depth -= 1
            return
        if tag in ('script', 'style'):
            if self.math:
                self.text.append('$$\n')
                self.math = False
            elif self.skip:
                self.skip -= 1
        if tag in ('p', 'div', 'li', 'pre', 'h1', 'h2', 'h3', 'tr') and not self.skip:
            self.text.append('\n')

    def handle_data(self, data):
        if not self.skip and not self.mathml_depth:
            self.text.append(data)

    def readable(self):
        return re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+', '\n\n', ''.join(self.text)).strip() + '\n'


def fetch_page(url):
    url = public_url(url)
    request = Request(url, headers={'User-Agent': 'PIE-source-intake/0.1', 'Accept-Encoding': 'identity'})
    with build_opener(PublicRedirect()).open(request, timeout=45) as response:
        final = public_url(response.geturl())
        data = response.read(MAX_BYTES + 1)
        content_type = response.headers.get_content_type()
        charset = response.headers.get_content_charset() or 'utf-8'
    if len(data) > MAX_BYTES:
        raise ValueError('SOURCE_EXCEEDS_16_MIB_APERTURE')
    return data, final, content_type, charset


def object_put(home, data):
    identity = digest(data)
    immutable(home / 'objects' / identity, data)
    return identity


def object_get(home, identity):
    if not SHA.fullmatch(identity):
        raise ValueError('BIND_SOURCE_OBJECT_ID')
    data = (home / 'objects' / identity).read_bytes()
    if digest(data) != identity:
        raise ValueError('SOURCE_OBJECT_CHANGED')
    return data


def git(directory, *arguments):
    executable = shutil.which('git')
    if not executable:
        raise ValueError('INSTALL_GIT_FOR_SOURCE_INTAKE')
    environment = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    environment.update(GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    command = [executable, '-c', 'credential.helper=', '-c', 'protocol.file.allow=never',
               '-c', 'core.hooksPath='+str(directory / 'no-hooks'), '-c', 'gc.auto=0', '--git-dir', str(directory), *arguments]
    run = subprocess.run(command, env=environment, stdin=subprocess.DEVNULL,
                         capture_output=True, timeout=90, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if run.returncode:
        raise ValueError('GIT_SOURCE_RETURN: ' + run.stderr.decode('utf-8', 'replace')[-1200:])
    if len(run.stdout) > MAX_BYTES:
        raise ValueError('GIT_RETURN_EXCEEDS_SOURCE_APERTURE')
    return run.stdout


@contextmanager
def git_lock(home, key):
    path = home / 'git' / (key + '.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        stream = path.open('xb')
    except FileExistsError:
        raise ValueError('SOURCE_CAPTURE_BUSY_RETRY_EXPLICITLY')
    try:
        with stream:
            stream.write(str(os.getpid()).encode())
        yield
    finally:
        path.unlink(missing_ok=True)


def capture_git(arguments, home):
    url = public_url(arguments['url'])
    parsed = urlsplit(url)
    if parsed.query:
        raise ValueError('GIT_URL_QUERY_NOT_ADMITTED')
    revision = arguments.get('revision') or 'HEAD'
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./-]{0,180}', revision) or '..' in revision:
        raise ValueError('BIND_BRANCH_TAG_OR_COMMIT')
    key = digest(url.encode())
    directory = home / 'git' / key
    with git_lock(home, key):
        if not directory.exists():
            directory.mkdir()
            git(directory, 'init', '--bare', '--quiet')
        # A bare, filtered fetch never runs checkout filters, hooks or submodules.
        git(directory, 'config', 'remote.origin.url', url)
        git(directory, 'config', 'remote.origin.promisor', 'true')
        git(directory, 'config', 'remote.origin.partialclonefilter', 'blob:none')
        git(directory, 'fetch', '--quiet', '--depth=1', '--no-tags', '--no-recurse-submodules', '--filter=blob:none', 'origin', revision)
        commit = git(directory, 'rev-parse', 'FETCH_HEAD^{commit}').decode().strip()
        if not GIT_SHA.fullmatch(commit):
            raise ValueError('BIND_RESOLVED_GIT_COMMIT')
        git(directory, 'update-ref', 'refs/pie/captures/'+commit, commit)
        prefix = arguments.get('path_prefix')
        args = ['ls-tree', '-r', '-z', commit]
        if prefix:
            args += ['--', member(prefix)]
        records = git(directory, *args).split(b'\0')
    files = []
    for item in records:
        if not item:
            continue
        header, name = item.split(b'\t', 1)
        mode, kind, oid = header.decode('ascii').split()
        path = name.decode('utf-8')
        files.append({'path': path, 'mode': mode, 'kind': kind, 'git_object': oid})
    if not files or len(files) > MAX_FILES:
        raise ValueError('BIND_NARROWER_REPOSITORY_PATH_PREFIX')
    return {'schema': 'pie-remote-capture-v0.1', 'kind': 'git', 'url': url, 'commit': commit,
            'git_cache': key, 'files': files, 'source_policy': POLICY,
            'checkout_performed': False, 'submodules_fetched': False}


def capture_web(arguments, home, fetch=None):
    if arguments.get('revision') or arguments.get('path_prefix'):
        raise ValueError('GIT_REVISION_OR_PREFIX_APPLIED_TO_WEB_SOURCE')
    raw, final, kind, charset = (fetch or fetch_page)(arguments['url'])
    if len(raw) > MAX_BYTES:
        raise ValueError('SOURCE_EXCEEDS_16_MIB_APERTURE')
    raw_sha = object_put(home, raw)
    suffix = PurePosixPath(urlsplit(final).path).suffix.lower()
    links, projection = [], None
    if kind in ('text/html', 'application/xhtml+xml'):
        page = PageText()
        page.feed(raw.decode(charset, 'replace'))
        data = page.readable().encode('utf-8')
        name = 'page.md'
        links = [urljoin(final, link) for link in page.links]
        projection = 'HTML_TEXT_AND_MATH_TEX_PROJECTION; raw HTML retains markup and omitted content'
    elif kind == 'application/pdf' or suffix == '.pdf':
        data, name = raw, 'source.pdf'
    elif suffix == '.docx' or kind == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
        data, name = raw, 'source.docx'
    elif kind.startswith('text/') or suffix in ('.md', '.txt', '.tex', '.py', '.json', '.xml', '.csv', '.ts', '.js'):
        data = raw
        name = 'source' + (suffix if suffix else '.txt')
    else:
        raise ValueError('BIND_SUPPORTED_TEXT_HTML_PDF_OR_DOCX_SOURCE')
    body_sha = object_put(home, data)
    files = [{'path': name, 'sha256': body_sha, 'bytes': len(data), 'role': 'READABLE_PROJECTION' if projection else 'ORIGINAL_BYTES'}]
    if projection:
        files.append({'path': 'original.html', 'sha256': raw_sha, 'bytes': len(raw), 'role': 'ORIGINAL_BYTES'})
    return {'schema': 'pie-remote-capture-v0.1', 'kind': 'web', 'url': arguments['url'], 'final_url': final,
            'content_type': kind, 'raw_sha256': raw_sha, 'projection': projection, 'linked_sources': links,
            'files': files,
            'source_policy': POLICY}


def capture_read(home, identity):
    if not isinstance(identity, str) or not SHA.fullmatch(identity):
        raise ValueError('BIND_RETURNED_SOURCE_IDENTITY')
    path = home / 'captures' / (identity + '.json')
    data = path.read_bytes()
    if digest(data) != identity:
        raise ValueError('IMMUTABLE_CAPTURE_CHANGED')
    return json.loads(data), path


def inventory(arguments, *, state):
    if set(arguments) - {'source_identity', 'offset', 'limit'}:
        raise ValueError('CALLER_SOURCE_OVERRIDE_NOT_ADMITTED')
    home = Path(state) / 'remote-sources'
    record, source = capture_read(home, arguments['source_identity'])
    offset, limit = arguments.get('offset', 0), arguments.get('limit', 24)
    if not isinstance(offset, int) or not isinstance(limit, int) or offset < 0 or not 1 <= limit <= 64:
        raise ValueError('BIND_BOUNDED_INVENTORY_PAGE')
    files = record['files']
    return {'status': 'SOURCE_INVENTORY', 'source_identity': arguments['source_identity'],
            'source_manifest': {'path': str(source), 'sha256': arguments['source_identity']},
            'origin': {k: record[k] for k in ('url', 'commit', 'final_url', 'raw_sha256') if k in record},
            'files': files[offset:offset+limit], 'total_files': len(files),
            'next_offset': offset+limit if offset+limit < len(files) else None, 'source_policy': POLICY}


def retrieval_api():
    path = Path(__file__).with_name('pie_serena_retrieval_v0_1.py')
    spec = importlib.util.spec_from_file_location('remote_source_retrieval', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def select(arguments, *, state, root):
    if set(arguments) - {'source_identity', 'paths'}:
        raise ValueError('CALLER_SOURCE_OVERRIDE_NOT_ADMITTED')
    root, home = Path(root).resolve(), Path(state) / 'remote-sources'
    identity = arguments['source_identity']
    record, source_manifest = capture_read(home, identity)
    indexed = {row['path']: row for row in record['files']}
    paths = arguments.get('paths')
    if paths is None:
        preferred = ('README.md', 'README.rst', 'README', 'pyproject.toml', 'package.json', 'LICENSE')
        paths = [p for p in preferred if p in indexed][:4] if record['kind'] == 'git' else list(indexed)
    if not isinstance(paths, list) or len(paths) > 15 or not all(isinstance(p, str) for p in paths) or len(set(paths)) != len(paths):
        raise ValueError('SELECT_ZERO_TO_FIFTEEN_DISTINCT_SOURCE_PATHS')
    if any(p.casefold() in ('view.json', 'pie_source_index.md') for p in paths):
        raise ValueError('RESERVED_SOURCE_VIEW_PATH')
    if len({p.casefold() for p in paths}) != len(paths):
        raise ValueError('CASE_COLLIDING_SOURCE_PATHS')
    selected = []
    for name in paths:
        name = member(name)
        if name not in indexed:
            raise ValueError('PATH_NOT_IN_CAPTURE: '+name)
        row = indexed[name]
        if record['kind'] == 'git':
            if row['kind'] != 'blob' or row['mode'] not in ('100644', '100755'):
                raise ValueError('SOURCE_IS_SYMLINK_OR_SUBMODULE')
            with git_lock(home, record['git_cache']):
                data = git(home / 'git' / record['git_cache'], 'show', record['commit']+':'+name)
            algorithm = hashlib.sha1 if len(row['git_object']) == 40 else hashlib.sha256
            actual_oid = algorithm(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            if actual_oid != row['git_object']:
                raise ValueError('GIT_BLOB_DOES_NOT_MATCH_PINNED_TREE')
            if len(data) > MAX_BYTES:
                raise ValueError('SELECT_SMALLER_SOURCE_FILE')
            if b'\0' in data[:8192] and not name.lower().endswith(('.pdf', '.docx')):
                raise ValueError('SELECT_TEXT_OR_DOCUMENT_SOURCE')
            body_sha = object_put(home, data)
        else:
            body_sha = row['sha256']
            data = object_get(home, body_sha)
        selected.append({'path': name, 'sha256': body_sha, 'bytes': len(data), 'role': row.get('role', 'ORIGINAL_GIT_BLOB')})
    # Inventory is available before source bodies are chosen/opened.
    summary = ['# Captured source', '', 'URL: '+record['url'], 'Source identity: '+identity]
    if record.get('commit'):
        summary.append('Pinned commit: '+record['commit'])
    summary += ['', 'File inventory (first 64; use pie_source_inventory for subsequent pages):', '']
    summary += [row['path'] for row in record['files'][:64]]
    index_data = ('\n'.join(summary)+'\n').encode('utf-8')
    index_sha = object_put(home, index_data)
    selected.append({'path': 'PIE_SOURCE_INDEX.md', 'sha256': index_sha, 'bytes': len(index_data), 'role': 'CAPTURE_INVENTORY'})
    view_id = digest(encoded({'source_identity': identity, 'selected': selected}))
    parent = (root / 'PIE_v2.0/sources/remote' / identity).resolve()
    if not parent.is_relative_to(root):
        raise ValueError('SOURCE_VIEW_ESCAPES_FIELD')
    parent.mkdir(parents=True, exist_ok=True)
    view = parent / view_id
    view_record = {'schema': 'pie-remote-source-view-v0.1', 'source_identity': identity,
                   'view_identity': view_id, 'files': selected, 'source_policy': POLICY}
    if not view.exists():
        with tempfile.TemporaryDirectory(prefix='.source-view-', dir=parent) as temporary:
            stage = Path(temporary) / 'view'
            stage.mkdir()
            for row in selected:
                target = stage / row['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(object_get(home, row['sha256']))
            (stage / 'VIEW.json').write_bytes(encoded(view_record))
            try:
                stage.rename(view)
            except FileExistsError:
                pass
    if (view / 'VIEW.json').read_bytes() != encoded(view_record):
        raise ValueError('IMMUTABLE_VIEW_CHANGED')
    rows = []
    for row in selected:
        path = view / row['path']
        if digest(path.read_bytes()) != row['sha256']:
            raise ValueError('SOURCE_VIEW_CHANGED')
        rows.append({'source': {'path': str(home / 'objects' / row['sha256']), 'sha256': row['sha256']},
                     'role': row['role'], 'mapping': 'IDENTICAL_BYTES',
                     'serena_call': {'tool': 'search_for_pattern', 'arguments': {'relative_path': path.relative_to(root).as_posix()}}})
    cone = {'schema': 'pie-work-cone-v0.1', 'cell_identity': None, 'binding_origin': 'REMOTE_SOURCE_CAPTURE',
            'source_capture': {'path': str(source_manifest), 'sha256': identity},
            'source_view': {'path': str(view / 'VIEW.json'), 'sha256': digest(encoded(view_record))},
            'source_policy': POLICY, 'scope': 'REMOTE_SOURCE_READ_ONLY',
            'serena': {'endpoint': retrieval_api().ENDPOINT, 'project': retrieval_api().PROJECT, 'targets': rows}}
    bound = retrieval_api().bind_capture(cone, state=state, root=root)
    return {'status': 'SOURCE_VIEW_BOUND', 'source_identity': identity, 'view_identity': view_id,
            'view_manifest': {'path': str(view / 'VIEW.json'), 'sha256': digest(encoded(view_record))},
            'selected_files': selected, 'source_retrieval': bound, 'source_policy': POLICY,
            'next_action': bound.get('next_action'), 'unselected_files': len(record['files'])-len(paths)}


def ingest(arguments, *, state, root):
    if set(arguments) - {'url', 'kind', 'revision', 'path_prefix', 'paths'}:
        raise ValueError('CALLER_SOURCE_OVERRIDE_NOT_ADMITTED')
    home = Path(state) / 'remote-sources'
    kind = arguments.get('kind', 'auto')
    if kind == 'auto':
        parsed = urlsplit(arguments['url'])
        parts = [p for p in parsed.path.split('/') if p]
        kind = 'git' if parsed.path.endswith('.git') or parsed.hostname == 'github.com' and len(parts) == 2 else 'web'
    if kind not in ('git', 'web'):
        raise ValueError('BIND_GIT_OR_WEB_SOURCE_KIND')
    record = capture_git(arguments, home) if kind == 'git' else capture_web(arguments, home)
    data = encoded(record)
    identity = digest(data)
    immutable(home / 'captures' / (identity+'.json'), data)
    event = {'source_identity': identity, 'requested_revision': arguments.get('revision'),
             'observed_at': datetime.now(timezone.utc).isoformat(), 'scope': POLICY}
    immutable(home / 'events' / (digest(encoded(event))+'.json'), encoded(event))
    result = select({'source_identity': identity, 'paths': arguments.get('paths')}, state=state, root=root)
    result.update(origin={k: record[k] for k in ('url', 'commit', 'final_url', 'raw_sha256') if k in record},
                  inventory=inventory({'source_identity': identity}, state=state))
    return result

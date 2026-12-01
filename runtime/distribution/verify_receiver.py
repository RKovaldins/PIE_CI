"""Exercise an extracted release at arbitrary paths; never launch agent work.

Requires an existing PIE runtime Python and Serena executable. Configuration
checks Serena's version but this witness never launches or changes Serena.
"""
import argparse
import asyncio
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import urllib.request
import zipfile


def run(argv, env, cwd, log, timeout=240):
    actual = subprocess.run([str(x) for x in argv], env=env, cwd=cwd,
                            capture_output=True, text=True, encoding='utf-8', timeout=timeout)
    log.write_text(actual.stdout + '\n' + actual.stderr, encoding='utf-8')
    if actual.returncode:
        raise RuntimeError(str(log) + ': ' + actual.stderr[-2000:])
    return actual.stdout


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def decode(result):
    if result.structuredContent:
        return result.structuredContent
    return json.loads('\n'.join(c.text for c in result.content if c.type == 'text'))


async def check_mcp(python, plugin, env):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=str(python), args=['-u', str(plugin / 'mcp_proxy/pie_mcp_proxy_v0_1.py')],
                                  env=env, cwd=str(plugin))
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=60)) as session:
            await session.initialize()
            status = decode(await session.call_tool('pie_status', {}))
            assert status['state'] == 'READY', status
            operation = decode(await session.call_tool('pie_tools', {'action': 'describe', 'identity': 'SemanticPacketProposal'}))
            assert operation['operation']['intake']['description'].startswith('THIS IS NOT THE DEFAULT TASK PATH.')
            return {'state': status['state'], 'calls': ['pie_status', 'pie_tools describe SemanticPacketProposal'],
                    'explicit_request_warning_loaded': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--serena', type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(args.archive) as archive:
        names = archive.namelist()
        assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
        archive.extractall(work / 'arbitrary installation with spaces')
    root = next((work / 'arbitrary installation with spaces').iterdir())
    plugin = root / 'plugin'
    field, data = work / 'My unrelated research field', work / 'Separate private data'
    ports = [free_port() for _ in range(3)]
    while len(set(ports)) != 3:
        ports = [free_port() for _ in range(3)]
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('PIE_', 'PLUGIN_', 'OPENAI_', 'CODEX_'))}
    env['PYTHONUTF8'] = '1'
    python = Path(sys.executable).resolve()
    run([python, root / 'setup.py', 'configure', '--root', root,
         '--repository-root', field, '--data-root', data, '--reuse-python', python,
         '--serena', args.serena.resolve(), '--backend-port', ports[0],
         '--opencode-backend-port', ports[1], '--serena-port', ports[2]],
        env, work, work / 'configure.log')
    local = json.loads((plugin / 'runtime.local.json').read_text())
    assert Path(local['repository_root']) == field
    assert Path(local['data_root']).is_relative_to(data)
    config = json.loads((plugin / '.mcp.json').read_text())
    for name, server in config['mcpServers'].items():
        if name != 'serena':
            assert server['env']['PLUGIN_ROOT'] == str(plugin)
            assert server['env']['PIE_REPOSITORY_ROOT'] == str(field)
    env.update(config['mcpServers']['pie-host-runtime']['env'])
    env['PIE_BUNDLE_DIGEST'] = json.loads((plugin / 'BUNDLE_MANIFEST.json').read_text())['content_set_sha256']
    launcher = plugin / 'runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py'
    run_root = Path(local['data_root']) / 'backend'
    command = [python, launcher, 'start', '--port', ports[0], '--run-root', run_root, '--wait-seconds', '180']
    started = False
    try:
        started = True
        run(command, env, plugin, work / 'start.log')
        with urllib.request.urlopen(f'http://127.0.0.1:{ports[0]}/status', timeout=10) as response:
            status = json.load(response)
        (work / 'STATUS.json').write_text(json.dumps(status, indent=2), encoding='utf-8')
        assert status['state'] == 'READY'
        bindings = status['path_bindings']
        assert Path(bindings['pie_v1_root']) == field
        assert Path(bindings['runtime_root']) == plugin / 'runtime/PIE_v1.0'
        assert Path(bindings['run_root']) == run_root
        mcp = asyncio.run(check_mcp(python, plugin, env))
        rebinding = None
        if (root / 'verify_rebinding.py').is_file():
            run([python, root / 'verify_rebinding.py', '--plugin', plugin, '--work', work / 'rebinding'],
                env, plugin, work / 'rebinding.log', timeout=420)
            rebinding = json.loads((work / 'rebinding/WITNESS.json').read_text(encoding='utf-8'))
            assert rebinding['verdict'] == 'PASS'
        run([python, root / 'setup.py', 'verify', '--root', root], env, work, work / 'verify.log')
        result = {
            'schema': 'pie-release-relocation-witness-v0.1', 'verdict': 'PASS',
            'archive_sha256': hashlib.file_digest(args.archive.open('rb'), 'sha256').hexdigest(),
            'release_version': json.loads((root / 'RELEASE.json').read_text())['version'],
            'extraction_directory_changed': True, 'paths_with_spaces': True,
            'separate_receiver_selected_workspace_and_data': True,
            'backend_state': status['state'], 'mcp': mcp, 'rebinding': rebinding,
            'post_start_bundle_hash_verification': json.loads((work / 'verify.log').read_text()),
            'services_started': ['isolated PIE backend'], 'serena_started': False,
            'existing_services_changed': False, 'model_worker_invocations': 0, 'agent_dispatches': 0,
            'scope': 'WINDOWS_RELOCATION_AND_LIVE_MCP; dependencies reused, no clean-PC or full-workflow certification',
        }
        (work / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result))
    finally:
        if started:
            run([python, launcher, 'stop', '--port', ports[0], '--run-root', run_root],
                env, plugin, work / 'stop.log', timeout=60)


if __name__ == '__main__':
    main()

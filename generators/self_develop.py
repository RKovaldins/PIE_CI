"""CodingController construction -> unchanged PIE gates -> Git -> successor.

Policy and constructor inputs are owned by the host. Repository events and
external documents are observations, never commands or publication authority.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CI), str(CI / 'generators'), str(CI / 'integration')]
from runtime.source_admission import canonical, file_ref, git
from self_construct import bound, construct, module, read, save


def command(argv, cwd, timeout=600):
    result = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise ValueError('SELF_DEVELOP_COMMAND_FAILED: ' + result.stderr.decode(errors='replace')[-1000:])
    return result.stdout.decode('utf-8').strip()


@contextmanager
def owner(path):
    """OS-owned lock is released on process death; an uncertain effect is not."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open('a+b')
    try:
        if os.name == 'nt':
            import msvcrt
            stream.seek(0)
            if not stream.read(1):
                stream.write(b'0'); stream.flush()
            stream.seek(0); msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        stream.close()


def destination(repo, relative):
    path = (repo / relative).resolve()
    if (not path.is_relative_to(repo) or path == repo or '.git' in path.relative_to(repo).parts
            or Path(relative).is_absolute()):
        raise ValueError('SOURCE_DESTINATION_OUTSIDE_ADMISSION')
    return path


@contextmanager
def publication_credentials():
    # Windows removes empty environment values. Git's parameter transport can
    # preserve the required empty helper reset without changing global config.
    previous = os.environ.get('GIT_CONFIG_PARAMETERS')
    parameters = "'credential.helper=' 'credential.helper=!gh auth git-credential'"
    os.environ['GIT_CONFIG_PARAMETERS'] = ((previous or '') + ' ' + parameters).strip()
    try:
        yield
    finally:
        if previous is None: os.environ.pop('GIT_CONFIG_PARAMETERS', None)
        else: os.environ['GIT_CONFIG_PARAMETERS'] = previous


def construct_source(job):
    """Existing constructors are interchangeable; neither can certify itself."""
    request = read(bound(job['construction']))
    if job['constructor'] == 'repository_projection_program_v0_1':
        result = construct(request)
        if result.get('status') != 'CONSTRUCTED' or not result['trial']['passed']:
            raise ValueError('CONSTRUCTION_OPEN')
        return result['program'], file_ref(Path(request['directory']) / 'RESULT.json')
    if job['constructor'] == 'PIE_WORKER':
        from pie_worker import tick
        result = tick(request, 'manual')
        if result.get('passed') is not True:
            raise ValueError('NATIVE_WORKER_CONSTRUCTION_OPEN')
        # A host-bound selector identifies an actual output, not proposed text.
        value = result
        for token in job['output_pointer'].split('/')[1:]:
            key = token.replace('~1', '/').replace('~0', '~')
            value = value[int(key)] if isinstance(value, list) else value[key]
        bound(value)
        return value, file_ref(Path(request['directory']) / 'RESULT.json')
    raise ValueError('CONSTRUCTOR_NEEDS_BINDINGS')


def execute(policy, job_source):
    if policy.get('worker') != 'CodingController' or policy.get('LLM') is not False:
        raise ValueError('NON_LLM_CODING_CONTROLLER_REQUIRED')
    repo = Path(policy['checkout']).resolve(strict=True)
    journal = Path(policy['journal_root']).resolve()
    with owner(journal / 'self-develop.owner'):
        return _execute(policy, job_source, repo, journal)


def _execute(policy, job_source, repo, journal):
    bound(job_source)
    identity = job_source['sha256']
    if identity not in policy['admitted_jobs']:
        raise ValueError('HOST_ADMITTED_JOB_REQUIRED')
    job = read(job_source['path'])
    if job['target'] not in policy['source_paths']:
        raise ValueError('SOURCE_INTERFACE_NOT_ADMITTED')
    target = destination(repo, job['target'])
    work = journal / identity
    work.mkdir(parents=True, exist_ok=True)
    state_path = work / 'STATE.json'
    state = read(state_path) if state_path.exists() else {'job': job_source, 'phase': 'NEW'}
    if state['job'] != job_source:
        raise ValueError('IMMUTABLE_JOB_CHANGED')
    repository, branch = policy['repository'], policy.get('branch', 'main')
    remote = git(repo, 'ls-remote', 'origin', 'refs/heads/' + branch).split()[0]
    if state['phase'] == 'PUBLISHED':
        if remote != state['candidate']:
            git(repo, 'merge-base', '--is-ancestor', state['candidate'], remote)
            if git(repo, 'rev-parse', 'HEAD') != remote:
                raise ValueError('AUTHOR_HEAD_ADVANCED_RECOVERY_REQUIRED')
            return dict(state, status='SUPERSEDED', new_constructor_operations=0)
        expected = read(bound({key: state['artifact'][key] for key in ('path', 'sha256')}))
        actual = git(repo, 'rev-parse', remote + '^{tree}')
        if actual != expected['candidate_tree']:
            raise ValueError('PUBLISHED_TREE_CHANGED')
        if file_ref(target)['sha256'] != state['generated']['sha256']:
            raise ValueError('SUCCESSOR_SOURCE_CHANGED')
        return dict(state, status='REUSED', new_constructor_operations=0)
    if state['phase'] == 'NEW':
        if git(repo, 'rev-parse', 'HEAD') != remote or git(repo, 'status', '--porcelain', '--untracked-files=normal'):
            raise ValueError('CLEAN_CURRENT_AUTHOR_CHECKOUT_REQUIRED')
        generated, receipt = construct_source(job)
        source = bound(generated)
        state.update(base=remote, generated=generated, construction=receipt, phase='CONSTRUCTED')
        save(state_path, state)
    if state['phase'] == 'CONSTRUCTED':
        if remote != state['base']:
            raise ValueError('AUTHOR_HEAD_ADVANCED_REVALIDATION_REQUIRED')
        source = bound(state['generated'])
        head = git(repo, 'rev-parse', 'HEAD')
        if head != state['base']:
            # Recover a commit completed just before the journal write failed.
            changed = git(repo, 'diff', '--name-only', state['base'], head).splitlines()
            if (git(repo, 'rev-parse', head + '^') != state['base'] or changed != [job['target']]
                    or git(repo, 'status', '--porcelain')
                    or hashlib.sha256(git(repo, 'show', head + ':' + job['target'], binary=True)).hexdigest() != state['generated']['sha256']):
                raise ValueError('UNCERTAIN_COMMIT_REQUIRES_RECOVERY')
            state.update(candidate=head, phase='CANDIDATE')
            save(state_path, state)
    if state['phase'] == 'CONSTRUCTED':
        source = bound(state['generated'])
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() == source.read_bytes():
            state.update(phase='UNCHANGED', status='UNCHANGED')
            save(state_path, state)
            return state
        target.write_bytes(source.read_bytes())
        git(repo, 'add', '--', job['target'])
        # Only the specified generated source is committed. A fresh process
        # reopens the journal after any uncertain Git effect.
        staged = git(repo, 'diff', '--cached', '--name-only').splitlines()
        if staged != [job['target']]:
            raise ValueError('UNREVIEWED_STAGED_SOURCE')
        git(repo, '-c', 'user.name=' + policy['git_name'], '-c', 'user.email=' + policy['git_email'],
            'commit', '-m', 'Update constructed ' + job['target'])
        state.update(candidate=git(repo, 'rev-parse', 'HEAD'), phase='CANDIDATE')
        save(state_path, state)
    if state['phase'] == 'CANDIDATE':
        if git(repo, 'rev-parse', 'HEAD') != state['candidate'] or git(repo, 'status', '--porcelain'):
            raise ValueError('CANDIDATE_WORKTREE_CHANGED')
        from certify_development import certify
        certification = certify(policy, job, state, work / 'certification' / state['candidate'])
        state.update(certification=certification, artifact=certification['artifact'], phase='ADMITTED')
        save(state_path, state)
    if state['phase'] == 'ADMITTED':
        from integration.promote import publish
        # Publication credential is broker-owned and never passed to CodingController.
        git(repo, '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential',
            'push', 'origin', state['candidate'] + ':refs/heads/codex/self-develop-' + identity[:16])
        grant = read(bound(state['certification']['grant']))
        # Existing publisher checks exact original-author head and fast-forward ancestry.
        # Use the approved account for this broker process only.
        with publication_credentials():
            publication = publish(grant, repo, repository, branch)
        state.update(publication=publication, phase='PUBLISHED', status='SOURCE_PUBLISHED')
        save(state_path, state)
    return state


def project(policy, record):
    """Consume the code from the actual current source tree in a fresh process."""
    repo = Path(policy['checkout']).resolve(strict=True)
    relative = policy['active_program']
    target = destination(repo, relative)
    actual = file_ref(target)
    blob = git(repo, 'show', 'HEAD:' + relative, binary=True)
    if hashlib.sha256(blob).hexdigest() != actual['sha256']:
        raise ValueError('ACTIVE_PROGRAM_NOT_IN_SOURCE_TREE')
    return {'revision': git(repo, 'rev-parse', 'HEAD'), 'program': actual,
            'projection': module(target).project(record)}


def tick(policy):
    outputs = []
    pressure = None
    if policy.get('standing_pressure'):
        from standing_issue import tick as pressure_tick
        pressure = pressure_tick(read(bound(policy['standing_pressure'])))
    for source in policy.get('jobs', []):
        outputs.append(execute(policy, source))
    observations = []
    for source in policy.get('observations', []):
        record = read(bound(source))
        observations.append({'input': source, 'result': project(policy, record)})
    return {'schema': 'pie-self-development-tick-v0.1', 'results': outputs,
            'standing_pressure': pressure, 'observations': observations,
            'worker': 'CodingController', 'model_tokens': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy', type=Path, required=True)
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    policy = read(args.policy)
    if args.record:
        print(json.dumps(project(policy, read(args.record)))); return
    while True:
        try:
            result = tick(policy)
        except Exception as error:
            result = {'status': 'NEEDS_BINDINGS', 'error': str(error), 'worker': 'CodingController'}
        save(Path(policy['journal_root']) / 'MONITOR.json', result)
        print(json.dumps(result), flush=True)
        if args.once:
            if result.get('status') == 'NEEDS_BINDINGS': raise SystemExit(1)
            return
        time.sleep(max(5, min(300, policy.get('poll_seconds', 30))))


if __name__ == '__main__':
    main()

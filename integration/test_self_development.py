"""Adversarial broker controls; separate live runs supply native certificates."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CI), str(CI / 'generators'), str(CI / 'integration')]
import self_develop as dev
from certify_development import write, bound_read
from runtime.source_admission import file_ref


class SelfDevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve(); self.repo = self.root / 'repo'; self.repo.mkdir()
        self.git('init', '-q'); self.git('config', 'user.name', 'Fixture'); self.git('config', 'user.email', 'fixture@example.invalid')
        (self.repo / '.gitattributes').write_bytes(b'* -text\n')
        self.target = self.repo / 'frame.py'; self.target.write_bytes(b'def project(record): return record.get("a")\n')
        self.git('add', '--', '.gitattributes', 'frame.py'); self.git('commit', '-qm', 'base')
        self.base = self.git('rev-parse', 'HEAD')
        self.job = {'constructor': 'repository_projection_program_v0_1', 'target': 'frame.py'}
        self.job_path = self.root / 'job.json'; self.job_path.write_text(json.dumps(self.job))
        self.source = file_ref(self.job_path)
        self.policy = {'worker': 'CodingController', 'LLM': False, 'checkout': str(self.repo),
            'journal_root': str(self.root / 'journal'), 'repository': 'fixture/repo',
            'admitted_jobs': [self.source['sha256']], 'source_paths': ['frame.py'],
            'git_name': 'Fixture', 'git_email': 'fixture@example.invalid', 'active_program': 'frame.py'}

    def git(self, *args):
        return subprocess.check_output(['git', '-c', 'safe.directory=' + str(self.repo), '-C', str(self.repo), *args], stderr=subprocess.DEVNULL).decode().strip()

    def test_path_escape_refused(self):
        for path in ('../outside.py', '.git/config', str(self.root / 'absolute.py')):
            with self.assertRaises(ValueError): dev.destination(self.repo, path)

    def test_llm_substitution_refused(self):
        with self.assertRaisesRegex(ValueError, 'NON_LLM'): dev.execute(dict(self.policy, LLM=True), self.source)

    def test_unadmitted_job_refused(self):
        with self.assertRaisesRegex(ValueError, 'HOST_ADMITTED'): dev.execute(dict(self.policy, admitted_jobs=[]), self.source)

    def test_job_bytes_checked(self):
        self.job_path.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'stale'): dev.execute(self.policy, self.source)

    def test_source_interface_checked(self):
        with self.assertRaisesRegex(ValueError, 'SOURCE_INTERFACE'): dev.execute(dict(self.policy, source_paths=[]), self.source)

    def test_dirty_author_refused_before_construction(self):
        self.target.write_text('changed')
        original = dev.git
        def fake(repo, *args, **kwargs):
            return self.base + '\trefs/heads/main' if args[0] == 'ls-remote' else original(repo, *args, **kwargs)
        with patch.object(dev, 'git', fake), patch.object(dev, 'construct_source') as constructor:
            with self.assertRaisesRegex(ValueError, 'CLEAN_CURRENT'): dev.execute(self.policy, self.source)
            constructor.assert_not_called()

    def test_unknown_constructor_retained(self):
        path = self.root / 'request.json'; path.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'CONSTRUCTOR_NEEDS_BINDINGS'):
            dev.construct_source({'constructor': 'unknown', 'construction': file_ref(path)})

    def test_successor_is_committed_source(self):
        self.assertEqual(dev.project(self.policy, {'a': 3})['projection'], 3)
        self.target.write_text('def project(record): return 100\n')
        with self.assertRaisesRegex(ValueError, 'ACTIVE_PROGRAM_NOT_IN_SOURCE_TREE'): dev.project(self.policy, {})

    def test_immutable_evidence_refuses_overwrite(self):
        path = self.root / 'receipt.json'; write(path, {'actual': 1})
        with self.assertRaisesRegex(ValueError, 'IMMUTABLE'): write(path, {'actual': 2})

    def test_stale_evidence_refused(self):
        source = write(self.root / 'receipt.json', {'actual': 1})
        Path(source['path']).write_text('{}')
        with self.assertRaisesRegex(ValueError, 'STALE'): bound_read(source)

    def test_native_uncertain_effect_not_repeated(self):
        from certify_development import native
        directory = self.root / 'uncertain'; directory.mkdir()
        with self.assertRaisesRegex(ValueError, 'NATIVE_EFFECT_UNCERTAIN'): native({}, {}, directory)

    def test_published_reuse_checks_remote_and_source(self):
        work = Path(self.policy['journal_root']) / self.source['sha256']; work.mkdir(parents=True)
        artifact = write(self.root / 'artifact.json', {'candidate_tree': self.git('rev-parse', 'HEAD^{tree}')})
        state = {'job': self.source, 'phase': 'PUBLISHED', 'candidate': self.base,
                 'artifact': artifact, 'generated': file_ref(self.target)}
        dev.save(work / 'STATE.json', state)
        original = dev.git
        def fake(repo, *args, **kwargs):
            return self.base + '\trefs/heads/main' if args[0] == 'ls-remote' else original(repo, *args, **kwargs)
        with patch.object(dev, 'git', fake), patch.object(dev, 'construct_source') as constructor:
            result = dev.execute(self.policy, self.source)
            self.assertEqual(result['status'], 'REUSED'); constructor.assert_not_called()


if __name__ == '__main__': unittest.main()

"""Exercise the SEI workflow merge using disposable local Git repositories."""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[3]
BRANCH = 'sei500-8822cs'


class WorkflowSyncTests(unittest.TestCase):
    def git(self, directory, *args):
        return subprocess.check_output(['git', '-C', str(directory), *args], text=True).strip()

    def fixture(self, root, conflict):
        seed = root / 'seed'
        seed.mkdir()
        self.git(seed, 'init', '-q', '-b', BRANCH)
        self.git(seed, 'config', 'user.name', 'Sync test')
        self.git(seed, 'config', 'user.email', 'test@example.invalid')
        shared = seed / 'shared.txt'
        shared.write_text('original' + chr(10))
        tools = seed / 'tools/s905x2'
        tools.mkdir(parents=True)
        (tools / 'test.sh').write_text(chr(10).join(('#!/bin/sh', 'exit 0', '')))
        (tools / 'test.sh').chmod(0o755)
        media_tests = seed / 'tools/media/tests'
        media_tests.mkdir(parents=True)
        (media_tests / 'test_smoke.py').write_text(chr(10).join((
            'import unittest', '', 'class Smoke(unittest.TestCase):',
            '    def test_fixture(self):', '        self.assertTrue(True)', '')))
        self.git(seed, 'add', '.')
        self.git(seed, 'commit', '-qm', 'initial')
        initial = self.git(seed, 'rev-parse', 'HEAD')
        board_file = shared if conflict else seed / 'board.txt'
        board_file.write_text('board change' + chr(10))
        self.git(seed, 'add', '.')
        self.git(seed, 'commit', '-qm', 'board changes')
        self.git(root, 'clone', '-q', '--bare', str(seed), str(root / 'origin.git'))
        self.git(seed, 'switch', '-qc', 'coreelec-22', initial)
        shared.write_text('official update' + chr(10))
        self.git(seed, 'commit', '-qam', 'official update')
        self.git(root, 'clone', '-q', '--bare', str(seed), str(root / 'upstream.git'))
        self.git(root, 'clone', '-q', '--branch', BRANCH, str(root / 'origin.git'),
                 str(root / 'checkout'))
        return self.git(seed, 'rev-parse', 'HEAD')

    def exercise(self, conflict=False):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            upstream = self.fixture(root, conflict)
            remote = root / 'origin.git'
            checkout = root / 'checkout'
            before = self.git(remote, 'rev-parse', BRANCH)
            workflow = (ROOT / '.github/workflows/sei500-build.yml').read_text()
            block = workflow.split('        run: |', 1)[1].split('      - name:', 1)[0]
            script = textwrap.dedent(block).replace(
                'https://github.com/CoreELEC/CoreELEC.git', shlex.quote(str(root / 'upstream.git')))
            output = root / 'output'
            env = dict(os.environ, SYNC_UPSTREAM='true', VALIDATION_ONLY='true',
                       GITHUB_OUTPUT=str(output))
            result = subprocess.run(['bash', '-c', script], cwd=checkout,
                                    env=env, capture_output=True, text=True)
            self.assertEqual(self.git(remote, 'rev-parse', BRANCH), before)
            if conflict:
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('conflicts with the SEI500 branch', result.stdout)
                self.assertEqual(self.git(checkout, 'rev-parse', 'HEAD'), before)
                self.assertEqual(self.git(checkout, 'status', '--porcelain'), '')
            else:
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                after = self.git(checkout, 'rev-parse', 'HEAD')
                self.assertIn('sei_sha=' + after, output.read_text())
                self.assertNotIn('build=true', output.read_text())
                self.git(checkout, 'merge-base', '--is-ancestor', upstream, after)

    def test_validation_merges_directly_without_pushing(self):
        self.exercise()

    def test_conflict_preserves_device_branch(self):
        self.exercise(conflict=True)


if __name__ == '__main__':
    unittest.main()

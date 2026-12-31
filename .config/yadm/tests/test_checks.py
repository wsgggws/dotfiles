"""Exercise index snapshots and a real commit hook in a separate Git directory."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]


class CommitChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='yadm-checks-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'worktree'
        self.gitdir = self.root / 'repo.git'
        self.env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        self.env.update(HOME=str(self.root), GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
                        PRE_COMMIT_HOME=str(self.root / 'cache'))
        subprocess.run(['git', 'init', '-q', '-b', 'main', '--separate-git-dir',
                        str(self.gitdir), str(self.repo)], env=self.env, check=True)
        (self.repo / '.git').unlink()
        self.env.update(GIT_DIR=str(self.gitdir), GIT_WORK_TREE=str(self.repo))
        config = self.repo / '.config/yadm'
        config.mkdir(parents=True)
        for name in ('checks.py', 'pre-commit-config.yaml'):
            shutil.copy2(SOURCE / name, config / name)
        self.git('add', '.')
        self.git('commit', '-qm', 'fixture')

    def git(self, *args, check=True, **kwargs):
        return subprocess.run(
            ['git', '-c', 'user.name=Fixture', '-c', 'user.email=test@example.invalid',
             '-c', 'commit.gpgsign=false', *args], cwd=self.repo, env=self.env,
            check=check, text=True, capture_output=True, **kwargs,
        )

    def stage(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.git('add', '--', name)
        return path

    def run_check(self, check, *files):
        return subprocess.run(
            [sys.executable, str(self.repo / '.config/yadm/checks.py'), check, *files],
            cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=15,
        )

    def markers(self):
        return '<' * 7 + ' HEAD\nours\n' + '=' * 7 + '\ntheirs\n' + '>' * 7 + ' incoming\n'

    def test_conflicts_check_index_even_when_worktree_is_already_fixed(self):
        path = self.stage('.zshrc', self.markers())
        path.write_text('export FIXED=yes\n')
        result = self.run_check('conflicts')
        self.assertEqual(result.returncode, 1)
        self.assertIn('.zshrc:1:', result.stderr)
        self.git('add', '.zshrc')
        path.write_text(self.markers())
        result = self.run_check('conflicts')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_binary_and_symlink_targets_are_not_scanned_as_config(self):
        self.stage('binary.dat', b'\0' + self.markers().encode())
        outside = self.root / 'outside'
        outside.write_text(self.markers())
        (self.repo / 'link').symlink_to(outside)
        self.git('add', 'link')
        result = self.run_check('conflicts')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_crlf_diff3_conflict_markers_are_detected(self):
        content = ('|' * 7 + ' base\r\n' + '=' * 7 + '\r\n').encode()
        self.stage('config with spaces.zsh', content)
        result = self.run_check('conflicts')
        self.assertEqual(result.returncode, 1)
        self.assertIn('config with spaces.zsh:2:', result.stderr)

    def test_syntax_checks_staged_shell_python_json_and_plist(self):
        for name, bad in [('bad.zsh', 'if true; then\n'), ('bad.py', 'def broken(\n'),
                          ('bad.rb', 'def broken(\n'), ('bad.toml', '[broken\n'),
                          ('bad.json', '{broken'), ('bad.plist', '<plist><dict>')]:
            path = self.stage(name, bad)
            path.write_text('working copy is different\n')
        result = self.run_check('syntax')
        self.assertEqual(result.returncode, 1, result.stdout)
        for name in ('bad.zsh', 'bad.py', 'bad.rb', 'bad.toml', 'bad.json', 'bad.plist'):
            self.assertIn(name, result.stderr)

    def test_shell_checks_parse_without_executing_commands(self):
        sentinel = self.root / 'must-not-exist'
        self.stage('valid.zsh', f'touch "{sentinel}"\n')
        self.stage('valid.py', 'raise RuntimeError("must not execute")\n')
        self.stage('valid.rb', f'File.write("{sentinel}", "nope")\n')
        self.stage('valid.toml', 'key = "value"\n')
        result = self.run_check('syntax')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(sentinel.exists())

    def test_unmerged_index_is_rejected(self):
        self.stage('.zshrc', 'export SIDE=base\n')
        self.git('commit', '-qm', 'base')
        self.git('switch', '-qc', 'incoming')
        self.stage('.zshrc', 'export SIDE=incoming\n')
        self.git('commit', '-qm', 'incoming')
        self.git('switch', '-q', 'main')
        self.stage('.zshrc', 'export SIDE=local\n')
        self.git('commit', '-qm', 'local')
        merged = self.git('merge', 'incoming', check=False)
        self.assertNotEqual(merged.returncode, 0)
        result = self.run_check('conflicts')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Unmerged index entries: .zshrc', result.stderr)

    @unittest.skipUnless(shutil.which('pre-commit'), 'pre-commit is required')
    def test_real_hook_blocks_bad_commit_and_accepts_resolved_config(self):
        hook = self.gitdir / 'hooks/pre-commit'
        legacy = '#!/bin/sh\nprintf "legacy hook\\n" >> "$GIT_WORK_TREE/legacy.log"\n'
        hook.write_text(legacy)
        hook.chmod(0o755)
        for _ in range(2):
            result = subprocess.run(
                ['pre-commit', 'install', '--config', '.config/yadm/pre-commit-config.yaml'],
                cwd=self.repo, env=self.env, capture_output=True, text=True, check=True,
            )
        self.assertEqual((self.gitdir / 'hooks/pre-commit.legacy').read_text(), legacy)
        self.assertTrue(os.access(self.gitdir / 'hooks/pre-commit', os.X_OK), result.stdout)
        before = self.git('rev-parse', 'HEAD').stdout
        self.stage('.zshrc', self.markers())
        result = self.git('commit', '-m', 'must fail', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unresolved merge conflict marker', result.stdout + result.stderr)
        self.assertEqual(self.git('rev-parse', 'HEAD').stdout, before)
        self.stage('.zshrc', 'export RESOLVED=yes\n')
        result = self.git('commit', '-m', 'resolved', check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.repo / 'legacy.log').is_file())

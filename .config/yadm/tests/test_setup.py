"""在临时 HOME、伪工具和隔离 bat 缓存中验证恢复；不安装软件或修改本机设置。"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HOME = Path(__file__).resolve().parents[3]


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dotfiles-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / 'home'
        self.home.mkdir()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.log = self.root / 'calls'
        self.env = {
            'HOME': str(self.home), 'PATH': str(self.bin) + ':/usr/bin:/bin:/usr/sbin:/sbin',
            'TERM': 'dumb', 'TEST_LOG': str(self.log), 'LC_ALL': 'en_US.UTF-8',
            'DOTFILES_BREW_PREFIX': str(self.root / 'brew'),
        }

    def executable(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#!/bin/bash\n' + text)
        path.chmod(0o755)
        return path

    def run_script(self, path, *args, input=None):
        return subprocess.run(['/bin/bash', str(path), *args], env=self.env,
                              cwd=self.home, input=input, text=True,
                              capture_output=True, timeout=30)

    def mock_platform(self, arch):
        self.executable(self.bin / 'uname', f'case "$1" in -s) echo Darwin;; -m) echo {arch};; esac\n')
        self.executable(self.bin / 'sysctl', 'echo 0\n')

    def test_install_continues_after_failures_and_reports_them(self):
        self.mock_platform('arm64')
        self.executable(self.bin / 'curl', 'echo network-failed; exit 22\n')
        self.executable(self.bin / 'git', 'echo git >> "$TEST_LOG"; exit 1\n')
        self.executable(self.bin / 'bat', 'echo bat-cache >> "$TEST_LOG"; exit 0\n')
        result = self.run_script(HOME / '.config/yadm/install.sh')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('未完成，继续下一步', result.stderr)
        self.assertIn('同步结果', result.stdout)
        self.assertIn('安装或定位原生 Homebrew', result.stdout)
        self.assertIn('bat-cache', self.log.read_text())
        self.assertIn('git', self.log.read_text())

    def test_existing_machine_runs_idempotently_on_both_architectures(self):
        for arch in ('arm64', 'x86_64'):
            with self.subTest(arch=arch):
                self.mock_platform(arch)
                prefix = Path(self.env['DOTFILES_BREW_PREFIX'])
                self.executable(prefix / 'bin/brew', '''
case "$1" in
  shellenv) echo "export HOMEBREW_PREFIX='$DOTFILES_BREW_PREFIX'";;
  --prefix) echo "$DOTFILES_BREW_PREFIX";;
  *) echo unexpected-brew-install >> "$TEST_LOG"; exit 1;;
esac
''')
                self.executable(self.bin / 'yadm', '''
case "$1" in
  rev-parse) echo .git;; status) :;; pull) echo pull >> "$TEST_LOG";;
  *) exit 1;;
esac
''')
                for repo in ('.config/nvim', '.tmux', 'github/LuZhu.nvim',
                             'github/QingShan.nvim', 'github/HuangPao.nvim'):
                    (self.home / repo / '.git').mkdir(parents=True, exist_ok=True)
                (self.home / '.tmux/.tmux.conf').touch()
                (self.home / '.tmux.conf').unlink(missing_ok=True)
                self.executable(self.home / 'miniconda3/bin/conda', 'exit 0\n')
                self.executable(self.home / '.config/brew/brewsync.sh', 'exit 0\n')
                self.executable(self.home / '.config/yadm/install-pre-commit.sh', 'echo install-hooks >> "$TEST_LOG"\n')
                self.executable(self.bin / 'bat', 'echo cache >> "$TEST_LOG"\n')
                self.executable(self.home / '.zsh/bin/man-pager', 'cat\n')
                (self.home / '.zshrc').write_text('''
alias macsync=true
rgf() { :; }
y() { :; }
export MANPAGER="$HOME/.zsh/bin/man-pager"
''')
                for _ in range(2):
                    result = self.run_script(HOME / '.config/yadm/install.sh')
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((self.home / '.tmux.conf').is_symlink())
                self.assertNotIn('unexpected-brew-install', self.log.read_text())
                self.assertIn('install-hooks', self.log.read_text())

    def test_brewsync_does_not_stop_on_one_package_or_invalid_line(self):
        manifest = self.home / 'Brewfile'
        manifest.write_text('brew "bad"\nbrew "good"\nnot-supported\n')
        self.executable(self.bin / 'brew', '''
for arg in "$@"; do case "$arg" in --file=*) file=${arg#--file=};; esac; done
if grep -q '"bad"' "$file"; then exit 1; fi
if [[ "$2" == check ]]; then [[ -e "$HOME/good-installed" ]]; exit; fi
echo good >> "$TEST_LOG"
touch "$HOME/good-installed"
''')
        result = self.run_script(HOME / '.config/brew/brewsync.sh', str(manifest))
        self.assertEqual(result.returncode, 1)
        self.assertTrue((self.home / 'good-installed').exists())
        self.assertIn('bad', result.stderr)
        self.assertIn('最终核对', result.stdout)

    def test_man_rebuilds_real_incompatible_cache_without_losing_text(self):
        bat = shutil.which('bat') or '/opt/homebrew/bin/bat'
        if not Path(bat).exists():
            self.skipTest('bat not installed')
        (self.bin / 'bat').symlink_to(bat)
        cache = self.root / 'cache'
        self.env.update(BAT_CACHE_PATH=str(cache), BAT_THEME='ansi', BAT_CONFIG_PATH='/dev/null')
        subprocess.run([bat, 'cache', '--build'], env=self.env, capture_output=True, check=True)
        # bat checks the metadata version before attempting to load binary data.
        metadata = cache / 'metadata.yaml'
        metadata.write_text(metadata.read_text().replace('0.27.0', '0.1.0'))
        # Some versions store the cache format as a number instead of a semver.
        metadata.write_text('bat_version: "0.1.0"\n')
        broken = subprocess.run([bat, '-l', 'man', '-p'], input='TRASH(1)\nprobe\n',
                                env=self.env, text=True, capture_output=True)
        self.assertNotEqual(broken.returncode, 0)
        self.assertIn('not compatible', broken.stderr)
        result = self.run_script(HOME / '.zsh/bin/man-pager', input='TRASH(1)\nprobe\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('probe', result.stdout)
        self.assertNotIn('not compatible', result.stderr)
        self.assertNotEqual(metadata.read_text(), 'bat_version: "0.1.0"\n')

    def test_man_keeps_plain_text_when_rebuild_fails(self):
        self.executable(self.bin / 'bat', '''
echo 'binary caches are not compatible' >&2
exit 1
''')
        result = self.run_script(HOME / '.zsh/bin/man-pager', input='TRASH(1)\nprobe\n')
        self.assertEqual(result.returncode, 0)
        self.assertIn('probe', result.stdout)
        self.assertIn('纯文本', result.stderr)

    def test_new_clone_keeps_existing_files_and_still_runs_later_steps(self):
        yadm = shutil.which('yadm') or '/opt/homebrew/bin/yadm'
        if not Path(yadm).exists():
            self.skipTest('yadm not installed')
        self.mock_platform('arm64')
        prefix = Path(self.env['DOTFILES_BREW_PREFIX'])
        self.executable(prefix / 'bin/brew', '''
case "$1" in
  shellenv) echo "export HOMEBREW_PREFIX='$DOTFILES_BREW_PREFIX'";;
  --prefix) echo "$DOTFILES_BREW_PREFIX";;
  *) exit 1;;
esac
''')
        (self.bin / 'yadm').symlink_to(yadm)
        repo = self.root / 'dotfiles'
        repo.mkdir()
        (repo / '.zshrc').write_text('# incoming config\n')
        subprocess.run(['/usr/bin/git', 'init', '-q', str(repo)], check=True)
        subprocess.run(['/usr/bin/git', '-C', str(repo), 'add', '.zshrc'], check=True)
        subprocess.run(['/usr/bin/git', '-C', str(repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture'], check=True)
        self.env['DOTFILES_REPO'] = str(repo)
        (self.home / '.zshrc').write_text('# existing local config\n')
        self.executable(self.bin / 'git', '''
if [[ "$1" == clone && "$2" == --depth ]]; then exit 1; fi
exec /usr/bin/git "$@"
''')
        self.executable(self.bin / 'bat', 'echo cache-after-clone >> "$TEST_LOG"\n')
        result = self.run_script(HOME / '.config/yadm/install.sh')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual((self.home / '.zshrc').read_text(), '# existing local config\n')
        self.assertIn('cache-after-clone', self.log.read_text())
        self.assertIn('同步 dotfiles', result.stdout)

    def test_documented_one_command_downloads_runs_and_cleans_up(self):
        command = (HOME / '.zsh/README.md').read_text().split('```bash\n', 1)[1].split('\n```', 1)[0]
        self.executable(self.bin / 'curl', '''
while [[ $# -gt 0 ]]; do
  if [[ "$1" == -o ]]; then
    printf '#!/bin/bash\\necho downloaded-installer-ran\\n' > "$2"
    echo "$2" > "$TEST_LOG"
    exit 0
  fi
  shift
done
exit 1
''')
        result = subprocess.run(['/bin/bash', '-c', command], env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('downloaded-installer-ran', result.stdout)
        self.assertFalse(Path(self.log.read_text().strip()).exists())

    def test_real_zsh_config_loads_without_optional_tools_or_private_files(self):
        # Only copy public configuration; never copy secret.env or local.env.
        relative_files = ['.zshrc', '.fzf.zsh', '.zsh/env.zsh', '.zsh/aliases.zsh',
                          '.zsh/scripts/projects.sh', '.zsh/bin/man-pager',
                          '.config/fzf/theme.sh']
        relative_files += [str(p.relative_to(HOME)) for p in (HOME / '.config/fzf/themes').glob('*.sh')]
        relative_files += [str(p.relative_to(HOME)) for p in (HOME / '.zsh/config').glob('*.zsh')]
        relative_files += [str(p.relative_to(HOME)) for p in (HOME / '.zsh/functions').glob('*.zsh')
                           if p.name != 'deploy.zsh']
        for relative in relative_files:
            destination = self.home / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(HOME / relative, destination)
        self.env['HOMEBREW_PREFIX'] = str(self.root / 'not-installed')
        result = subprocess.run(['/bin/zsh', '-ic', '''
source ~/.zshrc
[[ $MANPAGER == "$HOME/.zsh/bin/man-pager" ]] || exit 11
[[ $HISTSIZE == 60000 ]] || exit 12
[[ -z ${HTTP_PROXY:-} ]] || exit 13
command -v macsync
command -v gsw
command -v proxy_enable
'''], env=self.env, cwd=self.home, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')


if __name__ == '__main__':
    unittest.main()

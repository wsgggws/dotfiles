"""Read yadm/Git's index so checks validate exactly what will be committed."""

import argparse
import ast
import io
import json
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None
from xml.parsers.expat import ExpatError


CONFLICT_MARKER = re.compile(
    rb'^(?:(?:<{7,}|>{7,}|\|{7,})(?:[ \t][^\r\n]*)?|={7,})[ \t\r]*$', re.MULTILINE,
)
SHELL_FILES = {'.zshrc': 'zsh', '.zprofile': 'zsh', '.zshenv': 'zsh',
               '.zlogin': 'zsh', '.bashrc': 'bash', '.bash_profile': 'bash'}


def git(*args, **kwargs):
    return subprocess.run(['git', *args], check=True, stdout=subprocess.PIPE, **kwargs).stdout


def indexed_files():
    """Fetch regular files in one batch; reject unresolved index entries."""
    entries = []
    unmerged = set()
    for record in git('ls-files', '--stage', '-z').split(b'\0'):
        if not record:
            continue
        metadata, raw_path = record.split(b'\t', 1)
        mode, object_id, stage = metadata.split()
        path = raw_path.decode('utf-8', errors='surrogateescape')
        if stage != b'0':
            unmerged.add(path)
        elif mode in (b'100644', b'100755'):
            # Skip symlinks and submodules; never read a target outside the repo.
            entries.append((path, object_id))
    if unmerged:
        raise ValueError('Unmerged index entries: ' + ', '.join(sorted(unmerged)))
    if not entries:
        return {}
    data = io.BytesIO(git('cat-file', '--batch', input=b'\n'.join(
        object_id for _, object_id in entries
    ) + b'\n'))
    files = {}
    for path, _ in entries:
        header = data.readline().split()
        if len(header) != 3 or header[1] != b'blob':
            raise ValueError('Cannot read indexed file: ' + path)
        files[path] = data.read(int(header[2]))
        if data.read(1) != b'\n':
            raise ValueError('Incomplete index data: ' + path)
    return files


def conflict_errors(files):
    errors = []
    for path, content in files.items():
        if b'\0' in content:
            continue
        for match in CONFLICT_MARKER.finditer(content):
            line = content.count(b'\n', 0, match.start()) + 1
            errors.append(f'{path}:{line}: unresolved merge conflict marker')
    return errors


def shell_for(path, content):
    name = Path(path).name
    if name in SHELL_FILES:
        return SHELL_FILES[name]
    if path.endswith('.zsh'):
        return 'zsh'
    first_line = content.split(b'\n', 1)[0]
    if first_line.startswith(b'#!'):
        match = re.search(rb'(?:/|\s)(bash|zsh|sh)(?:\s|$)', first_line)
        if match:
            return match[1].decode('ascii')
    if path.endswith('.sh'):
        return 'bash'
    return None


def syntax_errors(files):
    errors = []
    for path, content in files.items():
        shell = shell_for(path, content)
        try:
            if shell:
                # This source is used by both shells.
                shells = ('bash', 'zsh') if path == '.zsh/scripts/projects.sh' else (shell,)
                with tempfile.NamedTemporaryFile(suffix=Path(path).suffix) as snapshot:
                    snapshot.write(content)
                    snapshot.flush()
                    for interpreter in shells:
                        if not shutil.which(interpreter):
                            errors.append(f'{path}: required interpreter missing: {interpreter}')
                            continue
                        result = subprocess.run(
                            [interpreter, '-n', snapshot.name], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        )
                        if result.returncode:
                            message = result.stderr.strip().replace(snapshot.name, path)
                            errors.append(message or f'{path}: {interpreter} syntax check failed')
            elif path.endswith('.py'):
                ast.parse(content, filename=path)
            elif path.endswith('.rb'):
                ruby = shutil.which('ruby')
                if not ruby:
                    errors.append(f'{path}: required interpreter missing: ruby')
                else:
                    with tempfile.NamedTemporaryFile(suffix='.rb') as snapshot:
                        snapshot.write(content)
                        snapshot.flush()
                        result = subprocess.run(
                            [ruby, '-c', snapshot.name], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        )
                        if result.returncode:
                            message = result.stderr.strip().replace(snapshot.name, path)
                            errors.append(message or f'{path}: ruby syntax check failed')
            elif path.endswith('.toml') and tomllib is not None:
                tomllib.loads(content.decode('utf-8'))
            elif path.endswith(('.json', '.alfredappearance')):
                json.loads(content)
            elif path.endswith('.plist'):
                plistlib.loads(content)
        except SyntaxError as error:
            errors.append(f'{path}:{error.lineno}: {error.msg}')
        except json.JSONDecodeError as error:
            errors.append(f'{path}:{error.lineno}: {error.msg}')
        except (ValueError, UnicodeError, plistlib.InvalidFileException, ExpatError) as error:
            errors.append(f'{path}: invalid configuration ({type(error).__name__})')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check', choices=['conflicts', 'syntax'])
    parser.add_argument('files', nargs='*')
    args = parser.parse_args()
    try:
        files = indexed_files()
    except (ValueError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        return 1
    if args.check == 'syntax' and args.files:
        requested = set(args.files)
        files = {path: content for path, content in files.items() if path in requested}
    errors = conflict_errors(files) if args.check == 'conflicts' else syntax_errors(files)
    if errors:
        print('\n'.join(errors), file=sys.stderr)
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())

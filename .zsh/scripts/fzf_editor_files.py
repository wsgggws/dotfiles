"""Stream editable file candidates for fzf; policy and traversal live together."""

import argparse
import os
import stat


# Generated Python/tool caches are unhelpful in an editor's file picker.
SKIP_DIRECTORIES = {
    '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', '.venv', '.tox',
}
BINARY_SUFFIXES = {
    # Bytecode, native objects and serialized data.
    '.pyc', '.pyo', '.class', '.o', '.a', '.so', '.dylib', '.dll', '.exe', '.bin',
    '.pickle', '.pkl', '.npy', '.npz', '.parquet', '.db', '.sqlite', '.sqlite3',
    # Archives, disk images, media and fonts. SVG stays editable.
    '.zip', '.jar', '.tar', '.gz', '.bz2', '.xz', '.7z', '.rar', '.dmg', '.iso',
    '.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.bmp', '.tif', '.tiff', '.heic',
    '.pdf', '.mp3', '.mp4', '.wav', '.flac', '.ogg', '.mov', '.avi',
    '.woff', '.woff2', '.ttf', '.otf', '.eot',
}
SAMPLE_BYTES = 8192
TEXT_BYTES = bytes(range(32, 127)) + bytes(range(128, 256)) + b'\b\t\n\f\r\x1b'


def is_editable(filename):
    if os.path.splitext(filename)[1].lower() in BINARY_SUFFIXES:
        return False
    try:
        # Never open FIFOs/devices. Follow file symlinks as the native walker does.
        if not stat.S_ISREG(os.stat(filename).st_mode):
            return False
        with open(filename, 'rb') as stream:
            sample = stream.read(SAMPLE_BYTES)
    except OSError:
        return False
    # These text encodings legitimately contain NUL bytes.
    if sample.startswith((b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')):
        sample = sample.decode('utf-32', errors='ignore').encode('utf-8')
    elif sample.startswith((b'\xff\xfe', b'\xfe\xff')):
        sample = sample.decode('utf-16', errors='ignore').encode('utf-8')
    return not sample.translate(None, TEXT_BYTES)


def candidates(root, skipped):
    visited = set()
    for directory, directories, files in os.walk(root, followlinks=True):
        try:
            info = os.stat(directory)
        except OSError:
            directories[:] = []
            continue
        identity = info.st_dev, info.st_ino
        if identity in visited:
            directories[:] = []
            continue
        visited.add(identity)
        directories[:] = [name for name in directories if name not in skipped]
        for name in files:
            filename = os.path.join(directory, name)
            if is_editable(filename):
                yield filename[2:] if filename.startswith('./') else filename


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    parser.add_argument('--skip', default='.git,node_modules,.cache,.Trash')
    args = parser.parse_args()
    skipped = SKIP_DIRECTORIES | set(args.skip.split(','))
    try:
        for filename in candidates(args.root, skipped):
            print(filename, flush=True)
    except BrokenPipeError:
        # fzf owns this process and cancels it when the picker closes.
        os._exit(0)


if __name__ == '__main__':
    main()

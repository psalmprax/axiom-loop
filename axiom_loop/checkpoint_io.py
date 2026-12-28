"""Durable local single-file checkpoint replacement, under a writer lock.

The caller holds the lock for the entire stateful transaction. A killed
writer may leave an uncommitted hidden temporary file; readers ignore it.
"""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import tempfile


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _ensure_directory(path):
    path = Path(path)
    if path.is_dir():
        return
    _ensure_directory(path.parent)
    path.mkdir(exist_ok=True)
    # Persist a newly created directory entry as well as future file renames.
    _sync_directory(path.parent)


@contextmanager
def checkpoint_lock(path):
    path = Path(path)
    _ensure_directory(path.parent)
    with path.with_name(path.name + '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def atomic_bytes(path, data):
    path = Path(path)
    _ensure_directory(path.parent)
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
        # A file fsync alone does not make the rename durable after power loss.
        _sync_directory(path.parent)
    finally:
        try:
            os.unlink(name)
        except FileNotFoundError:
            pass

"""User installation layout. Check permissions without reading token contents."""
import os
import stat
from pathlib import Path

from .model import require


def state():
    return Path.home() / ".local/share/bst"


def private(path, mode):
    info = path.lstat()
    kind = stat.S_ISDIR if mode == 0o700 else stat.S_ISREG
    require(kind(info.st_mode) and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode)
    return path


def config(name):
    directory = private(Path.home() / ".config/bst", 0o700)
    return private(directory / name, 0o600)

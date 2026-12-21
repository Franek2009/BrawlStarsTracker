"""User installation layout. Check permissions without reading token contents."""
import os
import re
import stat
from pathlib import Path

from .model import require


def github_repository(url):
    """Validate an SSH target and return its exact GitHub owner/name."""
    require(isinstance(url, str))
    match = re.fullmatch(
        r"git@github\.com:([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9._-]{1,100})\.git",
        url,
    )
    require(match and match[2].strip(".") and not match[2].lower().endswith(".git"))
    return f"{match[1]}/{match[2]}"


def approved_repository(url, repository_id):
    require(type(repository_id) is int and repository_id > 0)
    return github_repository(url)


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

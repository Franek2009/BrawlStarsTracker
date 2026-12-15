import fcntl
import json
import os
import sqlite3
import tempfile
from contextlib import contextmanager, closing
from datetime import datetime, timezone

from .model import TAGS, encode, match, profile, require, roster

LIMIT = 64 * 1024**2


def atomic(path, content, shared=False):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        try:
            file.write(content)
            file.flush()
            if shared:
                os.fchmod(file.fileno(), 0o640)
            os.fsync(file.fileno())
            os.replace(file.name, path)
        finally:
            if os.path.exists(file.name):
                os.unlink(file.name)


@contextmanager
def locked(root):
    root.mkdir(exist_ok=True, parents=True)
    with (root / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS samples(t TEXT PRIMARY KEY, state TEXT);
    CREATE TABLE IF NOT EXISTS games(id TEXT, player INTEGER, t TEXT, data TEXT,
        PRIMARY KEY(id,player));
    CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
    """)
    return db


def ingest(db, raw, when):
    catalog = roster(raw["catalog"]["items"], True)
    require(not raw["catalog"].get("paging", {}).get("cursors", {}).get("after"))
    require(len(raw["profiles"]) == len(raw["logs"]) == 2)
    profiles = [profile(p, tag) for p, tag in zip(raw["profiles"], TAGS)]
    state = encode(profiles)
    last = db.execute("SELECT t,state FROM samples ORDER BY t DESC LIMIT 1").fetchone()
    previous = db.execute("SELECT value FROM meta WHERE key='checked'").fetchone()
    require(not previous or previous[0] <= when)
    if not last or last[1] != state:
        db.execute("INSERT INTO samples VALUES(?,?)", (when, state))
    for index, log in enumerate(raw["logs"]):
        require(isinstance(log["items"], list))
        games = dict(match(item, index) for item in log["items"])
        latest = db.execute("SELECT max(t) FROM games WHERE player=?", (index,)).fetchone()[0]
        gap = latest and games and min(g["time"] for g in games.values()) > latest
        for key, row in sorted(games.items(), key=lambda pair: pair[1]["time"]):
            if gap:
                row["gap"] = True
                gap = False
            db.execute("INSERT OR IGNORE INTO games VALUES(?,?,?,?)", (key, index, row["time"], encode(row)))
    db.executemany("INSERT OR REPLACE INTO meta VALUES(?,?)", [("catalog", encode(catalog)), ("checked", when)])


def validate(data, demo=False):
    require(type(demo) is bool and data["version"] == 1 and data["demo"] is demo and data["history"])
    require(roster(list(data["catalog"].values()), True) == data["catalog"])
    require(isinstance(data["history"], list))
    last = None
    for item in data["history"]:
        timestamp = datetime.fromisoformat(item["time"])
        require(timestamp.tzinfo and (not last or last < timestamp))
        last = timestamp
        require(isinstance(item["players"], list) and len(item["players"]) == 2)
        for tag, player in zip(TAGS, item["players"]):
            rebuilt = profile(player | {"brawlers": list(player["roster"].values()),
                                        "icon": {"id": player["icon"]} if "icon" in player else {},
                                        "club": {"name": player["club"]} if player.get("club") else {}}, tag)
            if "club" not in player:
                rebuilt.pop("club")
            require(rebuilt == player)
        require(set(item) == {"time", "players"})
    require(set(data) == {"version", "demo", "catalog", "history", "games"})
    require(isinstance(data["games"], list) and len(data["games"]) == 2)
    for games in data["games"]:
        require(isinstance(games, list))
        for g in games:
            require(datetime.fromisoformat(g["time"]).tzinfo)
            require(g["relation"] in ("together", "apart", "against", "unknown"))
            for k, v in g.items():
                if k in ("team", "enemies"):
                    require(isinstance(v, list) and all(type(i) is int for i in v))
                elif k in ("gap", "star"):
                    require(type(v) is bool)
                elif k in ("time", "relation", "map", "mode", "type", "result"):
                    require(isinstance(v, str) and len(v) <= 128)
                else:
                    require(k in "duration trophyChange rank pick other kills deaths damage healing".split() and type(v) is int)


def export(db, demo=False):
    size = sum(db.execute(f"SELECT coalesce(sum(length({field})),0) FROM {table}").fetchone()[0]
               for table, field in (("samples", "state"), ("games", "data")))
    require(size < LIMIT)
    data = dict(version=1, demo=demo,
                catalog=json.loads(db.execute("SELECT value FROM meta WHERE key='catalog'").fetchone()[0]),
                history=[dict(time=t, players=json.loads(s)) for t, s in db.execute("SELECT * FROM samples ORDER BY t")],
                games=[[json.loads(row[0]) for row in db.execute(
                    "SELECT data FROM games WHERE player=? ORDER BY t,id", (i,))] for i in range(2)])
    validate(data, demo)
    content = encode(data).encode()
    require(len(content) <= LIMIT)
    return content


def run(root, source=None, *, offline=False):
    with locked(root), closing(connect(root / "history.sqlite")) as db:
        with db:
            mode = db.execute("SELECT value FROM meta WHERE key='origin'").fetchone()
            if source:
                expected = "offline" if offline else "live"
                require(not mode or mode[0] == expected)
                db.execute("INSERT OR REPLACE INTO meta VALUES('origin',?)", (expected,))
                raw = source()
                when = datetime.now(timezone.utc).isoformat()
                ingest(db, raw, when)
            content = export(db, offline if source else bool(mode and mode[0] == "offline"))
        if source:
            atomic(root / "latest-private.json", encode(raw).encode())
            atomic(root / "checked", when.encode())
        target = root / "data.json"
        if not target.exists() or target.read_bytes() != content:
            atomic(target, content, shared=True)

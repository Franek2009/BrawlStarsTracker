import fcntl
import json
import os
import sqlite3
import tempfile
import sys
from contextlib import contextmanager, closing
from datetime import datetime, timezone

from .model import tags, encode, match, profile, require, roster

LIMIT = 64 * 1024**2


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        try:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
            os.replace(file.name, path)
        finally:
            if os.path.exists(file.name):
                os.unlink(file.name)


@contextmanager
def locked(root):
    root.mkdir(mode=0o700, exist_ok=True, parents=True)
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


def metadata(db):
    return dict(db.execute("SELECT key,value FROM meta"))


def migrate(db):
    """Add a stable slot registry without rewriting v1 rows or match keys."""
    meta = metadata(db)
    if "slots" in meta:
        return tags(json.loads(meta["slots"]))
    first = db.execute("SELECT state FROM samples ORDER BY t LIMIT 1").fetchone()
    if not first:
        require(not db.execute("SELECT 1 FROM games LIMIT 1").fetchone())
        return []
    legacy = tags([p["tag"] for p in json.loads(first[0])])
    require(len(legacy) == 2)
    for (state,) in db.execute("SELECT state FROM samples"):
        require([p["tag"] for p in json.loads(state)] == legacy)
    require(not db.execute("SELECT 1 FROM games WHERE player NOT IN (0,1)").fetchone())
    db.execute("INSERT INTO meta VALUES('slots',?)", (encode(legacy),))
    return legacy


def ingest(db, raw, when):
    catalog = roster(raw["catalog"]["items"], True)
    require(not raw["catalog"].get("paging", {}).get("cursors", {}).get("after"))
    partial = "tags" in raw
    active = tags(raw["tags"] if partial else [p["tag"] for p in raw["profiles"]])
    require(len(active) == len(raw["profiles"]) == len(raw["logs"]))
    slots = migrate(db)
    meta = metadata(db)
    checked = meta.get("checked")
    require(not checked or checked <= when)
    fresh = json.loads(meta.get("fresh", "{}"))
    if not fresh and checked:
        fresh = {tag: {"profile": checked, "log": checked} for tag in slots}
    slots.extend(tag for tag in active if tag not in slots)
    profiles, failures = [], 0
    for tag, raw_profile, log in zip(active, raw["profiles"], raw["logs"]):
        status = fresh.setdefault(tag, {})
        try:
            profiles.append(profile(raw_profile, tag))
            status["profile"] = when
        except (ValueError, KeyError, TypeError, AttributeError):
            if not partial:
                raise
            failures += 1
        try:
            require(isinstance(log["items"], list))
            games = dict(match(item, tag, active) for item in log["items"])
        except (ValueError, KeyError, TypeError, AttributeError):
            if not partial:
                raise
            failures += 1
            continue
        status["log"] = when
        slot = slots.index(tag)
        latest = db.execute("SELECT max(t) FROM games WHERE player=?", (slot,)).fetchone()[0]
        gap = latest and games and min(g["time"] for g in games.values()) > latest
        for key, row in sorted(games.items(), key=lambda pair: pair[1]["time"]):
            if gap:
                row["gap"] = True
                gap = False
            db.execute("INSERT OR IGNORE INTO games VALUES(?,?,?,?)", (key, slot, row["time"], encode(row)))
    require(profiles)
    last = db.execute("SELECT state FROM samples ORDER BY t DESC LIMIT 1").fetchone()
    state = encode(sorted(profiles, key=lambda x:x["tag"]))
    if not last or encode(sorted(json.loads(last[0]), key=lambda x:x["tag"])) != state:
        db.execute("INSERT INTO samples VALUES(?,?)", (when, state))
    info = dict(catalog=encode(catalog), checked=when, slots=encode(slots), active=encode(active),
                failures=str(failures), fresh=encode(fresh))
    if not failures:
        info["complete"] = when
    db.executemany("INSERT OR REPLACE INTO meta VALUES(?,?)", info.items())
    return failures


def upgrade_game(g, tag, slots, active):
    if "peers" not in g:
        other = slots[1] if tag == slots[0] else slots[0]
        g["peers"] = {other: {k:g.pop(k) for k in ("relation","other") if k in g}}
    g["peers"] = {t:v for t,v in g["peers"].items() if t in active}
    return g


def upgrade(data):
    """Convert an exported v1 snapshot in memory. Idempotent for v2."""
    if data["version"] == 2:
        validate(data, data["demo"])
        return data
    require(data["version"] == 1 and len(data["games"]) == 2)
    order = tags([p["tag"] for p in data["history"][0]["players"]])
    require(len(order) == 2 and all([p["tag"] for p in s["players"]] == order for s in data["history"]))
    result = dict(data, version=2, active=order, fresh={}, complete=None, failures=0,
                  games={t:[upgrade_game(dict(g),t,order,order) for g in a] for t,a in zip(order,data["games"])})
    validate(result, data["demo"])
    return result


def validate(data, demo=False):
    require(type(demo) is bool and data["version"] == 2 and data["demo"] is demo and data["history"])
    require(roster(list(data["catalog"].values()), True) == data["catalog"])
    require(isinstance(data["history"], list))
    active = tags(data["active"])
    require(type(data["failures"]) is int and data["failures"] >= 0)
    require(data["complete"] is None or datetime.fromisoformat(data["complete"]).tzinfo)
    require(data["fresh"].keys() <= set(active))
    for status in data["fresh"].values():
        require(status.keys() <= {"profile","log"})
        for value in status.values():
            require(datetime.fromisoformat(value).tzinfo)
    last = None
    for item in data["history"]:
        timestamp = datetime.fromisoformat(item["time"])
        require(timestamp.tzinfo and (not last or last < timestamp))
        last = timestamp
        require(isinstance(item["players"], list) and item["players"])
        require(set(tags([p["tag"] for p in item["players"]])) <= set(active))
        for player in item["players"]:
            tag = player["tag"]
            rebuilt = profile(player | {"brawlers": list(player["roster"].values()),
                                        "icon": {"id": player["icon"]} if "icon" in player else {},
                                        "club": {"name": player["club"]} if player.get("club") else {}}, tag)
            if "club" not in player:
                rebuilt.pop("club")
            require(rebuilt == player)
        require(set(item) == {"time", "players"})
    require(set(data) == {"version", "demo", "catalog", "history", "games", "active", "fresh", "complete", "failures"})
    require(set(data["games"]) == set(active))
    for tag, games in data["games"].items():
        require(isinstance(games, list))
        for g in games:
            require(datetime.fromisoformat(g["time"]).tzinfo)
            require(g["peers"].keys() <= set(active)-{tag})
            for peer in g["peers"].values():
                require(peer.keys() <= {"relation","other"} and peer["relation"] in ("together","apart","against","unknown"))
                require("other" not in peer or type(peer["other"]) is int)
            for k, v in g.items():
                if k == "peers":
                    continue
                if k in ("team", "enemies"):
                    require(isinstance(v, list) and all(type(i) is int for i in v))
                elif k in ("gap", "star"):
                    require(type(v) is bool)
                elif k in ("time", "map", "mode", "type", "result"):
                    require(isinstance(v, str) and len(v) <= 128)
                else:
                    require(k in "duration trophyChange rank pick kills deaths damage healing".split() and type(v) is int)


def export(db, demo=False):
    size = sum(db.execute(f"SELECT coalesce(sum(length({field})),0) FROM {table}").fetchone()[0]
               for table, field in (("samples", "state"), ("games", "data")))
    require(size < LIMIT)
    slots = migrate(db)
    meta = metadata(db)
    active = tags(json.loads(meta.get("active",encode(slots))))
    fresh = json.loads(meta.get("fresh","{}"))
    history = []
    for t,state in db.execute("SELECT * FROM samples ORDER BY t"):
        players = [p for p in json.loads(state) if p["tag"] in active]
        if players:
            history.append(dict(time=t, players=players))
    games = {tag:[upgrade_game(json.loads(row[0]), tag, slots, active) for row in db.execute(
        "SELECT data FROM games WHERE player=? ORDER BY t,id", (slots.index(tag),))] for tag in active}
    data = dict(version=2, demo=demo, catalog=json.loads(meta["catalog"]), active=active,
                history=history, games=games, fresh={t:fresh[t] for t in active if t in fresh},
                complete=meta.get("complete",meta.get("checked") if "failures" not in meta else None),
                failures=int(meta.get("failures",0)))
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
                failures = ingest(db, raw, when)
                if failures:
                    print(f"BST partial: {failures} missing responses", file=sys.stderr)
            content = export(db, offline if source else bool(mode and mode[0] == "offline"))
        if source:
            atomic(root / "latest-private.json", encode(raw).encode())
            atomic(root / "checked", when.encode())
        target = root / "data.json"
        if not target.exists() or target.read_bytes() != content:
            atomic(target, content)


def copy_archive(root, destination):
    """Create an independent v2 state directory with SQLite's online backup API."""
    source = root / "history.sqlite"
    require(source.is_file() and not source.is_symlink())
    destination.mkdir(mode=0o700, exist_ok=False)
    target = destination / "history.sqlite"
    with closing(sqlite3.connect(source.absolute().as_uri()+"?mode=ro", uri=True)) as db, \
            closing(connect(target)) as backup:
        db.backup(backup)
        require(backup.execute("PRAGMA integrity_check").fetchall() == [("ok",)])
        meta = metadata(backup)
        require(meta.get("origin") in ("live","offline"))
        with backup:
            content = export(backup, meta["origin"]=="offline")
        active = json.loads(content)["active"]
        atomic(destination/"players.json", encode({"players": active}).encode())
        atomic(destination/"data.json", content)
        if "checked" in meta:
            atomic(destination/"checked", meta["checked"].encode())

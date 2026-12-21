"""Pure allowlist transformations. No raw participants leave this module."""
import hashlib
import json
import re
from datetime import datetime, timezone

PEARL = 16000072
COUNTERS = "trophies highestTrophies expLevel expPoints 3vs3Victories soloVictories duoVictories bestRoboRumbleTime bestTimeAsBigBrawler powerPlayPoints highestPowerPlayPoints rankedRank highestRankedRank rankedPoints rankedSeasonId"
EQUIP = "gadgets starPowers gears hyperCharges"
DETAIL = "kills deaths damage healing"


def require(condition):
    if not condition:
        raise ValueError("Invalid BST input")


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def string(value):
    require(isinstance(value, str) and 0 < len(value) <= 128 and value.isprintable())
    return value


def number(value):
    require(type(value) is int and abs(value) < 2**53)
    return value


def fields(obj, keys):
    return {k: number(obj[k]) for k in keys.split() if type(obj.get(k)) is int}


def identity(row):
    return dict(id=number(row["id"]), name=string(row["name"]))


def equipment(row):
    out = {}
    for key in EQUIP.split():
        if isinstance(row.get(key), list):
            out[key] = sorted([identity(x) | fields(x, "level") for x in row[key]], key=lambda x: x["id"])
    return out


def roster(rows, catalog=False):
    require(isinstance(rows, list) and (rows or not catalog))
    data = {}
    for row in rows:
        item = identity(row) | equipment(row)
        key = str(item["id"])
        require(key not in data)
        if not catalog:
            item.update(fields(row, "power rank trophies highestTrophies"))
        elif item["id"] == PEARL:
            require(item["name"].upper() == "PEARL")
        data[key] = item
    return data


def profile(p, tag):
    require(p["tag"] == tag)
    out = fields(p, COUNTERS)
    require("trophies" in out)
    out.update(tag=tag, name=string(p["name"]), roster=roster(p["brawlers"]))
    qualification = p.get("isQualifiedFromChampionshipChallenge")
    if type(qualification) is bool:
        out["isQualifiedFromChampionshipChallenge"] = qualification
    if isinstance(p.get("icon"), dict) and type(p["icon"].get("id")) is int:
        out["icon"] = number(p["icon"]["id"])
    if isinstance(p.get("club"), dict) and (not p["club"] or p["club"].get("name")):
        out["club"] = string(p["club"]["name"]) if p["club"] else None
    return out


def tags(values, live=False):
    require(isinstance(values, list) and values)
    pattern = r"#[0289PYLQGRJCUV]{3,20}" if live else r"#[A-Z0-9]{3,24}"
    require(all(isinstance(tag, str) and re.fullmatch(pattern, tag) for tag in values))
    require(len(set(values)) == len(values))
    return values


def match(entry, own, tracked):
    time = datetime.fromisoformat(entry["battleTime"])
    require(time.tzinfo)
    time = time.astimezone(timezone.utc)
    battle = entry["battle"]
    event = entry.get("event") or {}
    mode = battle.get("mode") or event.get("mode")
    arena = event.get("map")
    teams = battle.get("teams") or []
    solo = mode == "soloShowdown"
    groups = teams or [[x] for x in battle.get("players") or []]
    locations, players, signature, lineups = {}, {}, [], []
    complete = True
    for i, group in enumerate(groups):
        ids, members = [], []
        for x in group:
            tag = x.get("tag")
            brawler = (x.get("brawler") or {}).get("id")
            if brawler is not None:
                ids.append(number(brawler))
            if tag:
                locations[tag] = i
                players[tag] = x
            else:
                complete = False
            members.append(encode([tag, brawler]))
        signature.append(sorted(members))
        lineups.append(sorted(ids))
    require(own in tracked)
    row = fields(battle, "duration trophyChange rank")
    row["time"] = time.isoformat()
    for key, value in (("mode", mode), ("map", arena), ("result", battle.get("result")), ("type", battle.get("type"))):
        if isinstance(value, str) and value:
            row[key] = string(value)
    if own in players:
        me = players[own]
        row.update(fields(me, DETAIL))
        if me.get("brawler") and me["brawler"].get("id") is not None:
            row["pick"] = number(me["brawler"]["id"])
        if teams or solo:
            row["team"] = lineups[locations[own]]
            row["enemies"] = sorted(v for i, g in enumerate(lineups) if i != locations[own] for v in g)
    star = (battle.get("starPlayer") or {}).get("tag")
    if star:
        row["star"] = star == own
    row["peers"] = {}
    for other in tracked:
        if other == own:
            continue
        peer = {"relation": "unknown"}
        if own in players and other in players and (teams or solo):
            peer["relation"] = "together" if locations[own] == locations[other] else "against"
            partner = (players[other].get("brawler") or {}).get("id")
            if partner is not None:
                peer["other"] = number(partner)
        elif own in players and other not in players and complete and len(players) > 1:
            peer["relation"] = "apart"
        row["peers"][other] = peer
    key = [row["time"], mode, event.get("id") or arena, sorted(signature)]
    if battle.get("battleId") not in (None, "", 0):
        key = ["id", battle["battleId"]]
    elif not signature:
        key.append(own)
    return hashlib.sha256(encode(key).encode()).hexdigest(), row

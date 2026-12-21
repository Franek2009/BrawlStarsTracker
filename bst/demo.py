"""Deterministic synthetic API responses. No production state."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from random import Random

from .history import connect, ingest, export
from .model import PEARL

TAGS = ["#DEMO01", "#DEMO02"]

START = datetime(2026, 9, 1, 16, tzinfo=timezone.utc)
NAMES = "Shelly Colt Bull Brock Rico Spike Barley Jessie Nita Dynamike El_Primo Mortis Crow Poco Bo Piper Pam Tara Darryl Penny Frank Gene Pearl Nova".split()
CAST = [dict(id=PEARL if name == "Pearl" else 16000000 + i if name != "Nova" else 16999999,
             name=name.replace("_", " "), gadgets=[dict(id=i, name="Pulse")],
             starPowers=[dict(id=200+i, name="Focus")]) for i, name in enumerate(NAMES)]


def fixture(d):
    catalog = CAST if d >= 34 else CAST[:-1]
    profiles = []
    for i, tag in enumerate(TAGS):
        picks = []
        for j, b in enumerate(catalog):
            if (j in ([9, 14] if i else [4, 17, 18]) or (j == 23 and (i or d < 38)) or (j == 12 and d < 9)):
                continue
            power = min(11, 5 + (j + i) % 7 + d // 18)
            score = 300 + (j*57+i*93) % 480 + d*(2-i) + Random(100*d+j+i).randrange(-35, 40)
            if j == 22 and not i:
                score = 912 + 6*d + (d*17 % 45)
                power = 11
            if d >= 26 and j % 3 == 0:
                score -= 110
            pick = dict(b, power=power, trophies=score, highestTrophies=score+124, rank=21,
                        gears=[dict(name="Shield", id=44)] if power > 9 else [])
            if power == 11:
                pick["hyperCharges"] = [dict(name="Burst", id=300+j)]
            if power < 9:
                pick["starPowers"] = []
            picks.append(pick)
        total = sum(x["trophies"] for x in picks)
        profiles.append(dict(tag=tag, name=["Pixel", "Vega"][i], icon={"id": 28+i},
                             trophies=total, highestTrophies=total+1150, brawlers=picks,
                             bestRoboRumbleTime=156+i*20, isQualifiedFromChampionshipChallenge=not i,
                             expPoints=45000+d*90+i*500, expLevel=120+i+d//16, soloVictories=333+d+i,
                             duoVictories=180+d*2-i, rankedRank=4+(d%26)//6+i, highestRankedRank=10,
                             rankedPoints=200+(d%26)*84+i*50, rankedSeasonId=1+d//26,
                             club={"name": "Orbit" if i or d > 16 else "Lunar"}, future=True,
                             **{"3vs3Victories": 1024+6*d-82*i}))
    logs = [[], []]
    for k in range(7):
        r = Random(31*d+k)
        mode, arena = r.choice([("gemGrab", "Hard Rock Mine"), ("brawlBall", "Sneaky Fields"),
                                ("knockout", "Belle’s Rock"), ("heist", "Safe Zone")])
        if k == 6:
            mode, arena = "soloShowdown", "Skull Creek"
        members = [dict(tag=t, brawler={"id": r.choice(p["brawlers"])["id"]})
                   for p, t in zip(profiles, TAGS)]
        if k % 2 == 0:
            members[0]["brawler"]["id"] = PEARL
        members[0].update(kills=r.randrange(9), damage=r.randrange(8000, 90000))
        bots = [dict(tag=f"#BOT{n}", name="private", brawler={"id": r.choice(CAST[:7])["id"]}) for n in range(9)]
        if k in (3, 5):
            members[0] = bots[6]
        if k in (4, 6):
            members[1] = bots[7]
        teams = [[*members, bots[0]], bots[1:4]]
        if k == 2:
            teams[0][1], teams[1][0] = teams[1][0], teams[0][1]
        stamp = START + timedelta(days=d, minutes=4*k-90)
        win = r.random() < .58
        for i, tag in enumerate(TAGS):
            if tag != members[i]["tag"]:
                continue
            b = dict(mode=mode, type="ranked", duration=r.randrange(40, 170))
            if k == 6:
                b.update(players=[members[0], *bots], rank=r.randrange(1, 11))
            else:
                won = win != (k == 2 and i == 1)
                draw = k == 1 and d % 6 == 0
                b.update(teams=teams[::-1] if i else teams, result="draw" if draw else "victory" if won else "defeat",
                         trophyChange=0 if draw else 8 if won else -6, starPlayer=r.choice(teams[0]))
            logs[i].append(dict(battleTime=stamp.strftime("%Y%m%dT%H%M%S.000Z"), event={"map": arena}, battle=b))
    return dict(catalog=dict(items=catalog), profiles=profiles, logs=[dict(items=x+[x[0]]) for x in logs])


def generate():
    with closing(connect(":memory:")) as db:
        prev = None
        for d in range(49):
            if d in (11, 12, 31):
                prev = None
                continue
            raw = fixture(d)
            for i, log in enumerate(raw["logs"]):
                if prev:
                    log["items"].append(prev["logs"][i]["items"][0])
            if d >= 10:
                from copy import deepcopy
                third = deepcopy(raw["profiles"][0])
                third.update(tag="#DEMO03", name="Echo" if d<30 else "Orbit", icon={"id":30})
                for n, b in enumerate(third["brawlers"]):
                    b["trophies"] -= (n+d)%75
                third["trophies"] = sum(b["trophies"] for b in third["brawlers"])
                raw["profiles"].append(third)
                raw["logs"].append({"items":[]})
            ingest(db, raw, (START+timedelta(days=d)).isoformat())
            prev = raw
        return export(db, True)

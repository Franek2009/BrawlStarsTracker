import json
import sqlite3
import unittest
from contextlib import closing
from datetime import timedelta
from unittest.mock import patch

from bst import client, history
from bst.demo import START, fixture
from bst.model import encode, tags


def packet(players, d=0):
    raw = fixture(d)
    raw["tags"] = players
    raw["profiles"] = [dict(raw["profiles"][0], tag=t, name="Same name") for t in players]
    raw["logs"] = [dict(items=[]) for _ in players]
    return raw


class ManyPlayers(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(history.connect(":memory:")))

    def store(self, raw, day):
        with self.db:
            history.ingest(self.db, raw, (START+timedelta(days=day)).isoformat())
            return json.loads(history.export(self.db))

    def test_change_membership(self):
        players = ["#PYY", "#LRG", "#JUG", "#C0Q", "#YGG"]
        for d, n in enumerate([1, 2, 3, 5]):
            result = self.store(packet(players[:n], d), d)
            self.assertEqual(len(result["games"]), n)
        self.assertEqual(len(self.store(packet(players[::-1], 3), 4)["history"]), 4)
        self.assertEqual(set(self.store(packet(players[2:], 5), 5)["games"]), set(players[2:]))
        raw = packet(players, 6)
        raw["profiles"][0]["name"] = "New"
        out = self.store(raw, 6)
        self.assertEqual(out["history"][0]["players"][0]["tag"], players[0])
        self.assertEqual(next(p for p in out["history"][-1]["players"] if p["tag"]==players[0])["name"],"New")

    def test_partial(self):
        players = ["#PYY","#LRG"]
        old = self.store(packet(players), 0)
        raw = packet(players, 1)
        raw["profiles"][0] = raw["logs"][1] = None
        new = self.store(raw, 1)
        self.assertEqual(new["complete"], old["complete"])
        self.assertEqual(new["fresh"]["#PYY"]["profile"], old["complete"])
        self.assertEqual(new["failures"], 2)
        self.assertEqual(len(new["history"][-1]["players"]), 1)
        raw["profiles"][1] = None
        with self.assertRaises(ValueError):
            self.store(raw, 2)
        self.assertEqual(json.loads(history.export(self.db)), new)

    def test_migration(self):
        original = self.store(fixture(1), 0)
        with self.db:
            self.db.execute("DELETE FROM meta WHERE key NOT IN ('checked','catalog')")
            for key, slot, row in self.db.execute("SELECT id,player,data FROM games").fetchall():
                game = json.loads(row)
                game.update(next(iter(game.pop("peers").values())))
                self.db.execute("UPDATE games SET data=? WHERE id=? AND player=?", (encode(game), key, slot))
        before = self.db.execute("SELECT * FROM games").fetchall()
        self.assertEqual(json.loads(history.export(self.db))["games"], original["games"])
        self.assertEqual(history.export(self.db), history.export(self.db))
        self.assertEqual(before, self.db.execute("SELECT * FROM games").fetchall())
        raw = fixture(1)
        raw["profiles"].reverse()
        raw["logs"].reverse()
        self.assertEqual(self.store(raw, 2)["games"], original["games"])

    def test_invalid_tags(self):
        for values in ([],["#PYQ","#PYQ"],["#X0Y"],["#PYQ/"]):
            with self.assertRaises(ValueError):
                tags(values, live=True)

    def test_rate_limit_stops_followups(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, patch.object(client,"os") as system, \
                patch.object(client,"get",side_effect=[{}, {}, client.Failure("HTTP 429")]) as get:
            system.environ={"CREDENTIALS_DIRECTORY":tmp}
            (Path(tmp)/"bst").write_text("synthetic-offline-test")
            result=client.collect(["#PYQ","#LGR","#PPU"])
            self.assertEqual(get.call_count,3)
            self.assertEqual(result["profiles"],[{},None,None])
            self.assertEqual(result["logs"],[None]*3)

    def test_backup_copy(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            history.run(root,lambda:fixture(0),offline=True)
            before=(root/"history.sqlite").read_bytes()
            history.copy_archive(root,root/"v2")
            self.assertEqual((root/"data.json").read_bytes(),(root/"v2/data.json").read_bytes())
            with self.assertRaises(FileExistsError):
                history.copy_archive(root,root/"v2")
            self.assertEqual((root/"history.sqlite").read_bytes(),before)

import json
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch, Mock

from bst import client, history, publish
from bst.demo import fixture, generate
from bst.model import match, profile
from bst.demo import TAGS


class Offline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "data.json"
        self.raw = fixture(2)

    def sync(self):
        history.run(self.root, lambda: self.raw)
        return json.loads(self.file.read_bytes())

    def test_demo(self):
        self.assertEqual(generate(), Path("docs/data.json").read_bytes() if json.loads(
            Path("docs/data.json").read_bytes())["demo"] else generate())
        data = json.loads(generate())
        self.assertEqual(len(data["history"]), 46)
        self.assertEqual(sum(bool(g.get("gap")) for g in data["games"][TAGS[0]]), 2)

    def test_origin(self):
        history.run(self.root, lambda: self.raw, offline=True)
        history.run(self.root)
        data = json.loads(self.file.read_bytes())
        self.assertTrue(data["demo"])
        with self.assertRaises(ValueError):
            history.validate(data)
        with self.assertRaises(ValueError):
            self.sync()

    def test_projection(self):
        p = self.raw["profiles"][0]
        del p["expPoints"]
        p["name"] = "<img onerror=alert()>"
        data = self.sync()
        public = data["history"][0]["players"][0]
        self.assertNotIn("expPoints", public)
        self.assertNotIn("future", public)
        self.assertNotIn("private", self.file.read_text())
        self.assertNotIn("BOT", self.file.read_text())
        self.assertEqual(public["name"], p["name"])
        self.assertFalse(data["demo"])
        with self.assertRaises(ValueError):
            profile(p, TAGS[1])

    def test_identity(self):
        left, right = [log["items"] for log in self.raw["logs"]]
        for j in range(3):
            right[j]["battle"]["teams"][0].reverse()
            a, b = match(left[j], TAGS[0], TAGS), match(right[j], TAGS[1], TAGS)
            self.assertEqual(a[0], b[0])
            self.assertEqual(a[1]["peers"][TAGS[1]]["relation"], "against" if j == 2 else "together")
            self.assertIn("+00:00", a[1]["time"])
        solo = match(left[-2], TAGS[0], TAGS)[1]
        self.assertEqual(solo["peers"][TAGS[1]]["relation"], "apart")
        self.assertNotIn("result", solo)
        left[0]["battle"]["battleId"] = right[0]["battle"]["battleId"] = 42
        right[0]["battle"].pop("teams")
        self.assertEqual(match(left[0], TAGS[0], TAGS)[0], match(right[0], TAGS[1], TAGS)[0])
        self.assertEqual(match(right[0], TAGS[1], TAGS)[1]["peers"][TAGS[0]]["relation"], "unknown")

    def test_archive(self):
        d = self.sync()
        self.assertEqual(len(d["games"][TAGS[0]]), 5)
        self.assertEqual(self.sync()["history"], d["history"])
        self.raw = fixture(39)
        new = self.sync()
        self.assertGreater(len(new["catalog"]), len(d["catalog"]))
        self.assertEqual(len(new["history"]), 2)
        self.assertEqual(len(new["games"][TAGS[0]]), 10)
        self.assertTrue(new["games"][TAGS[0]][5]["gap"])
        self.assertEqual(self.sync()["games"], new["games"])

    def test_rollback(self):
        d = self.sync()
        self.raw = fixture(4)
        self.raw["logs"][1] = {}
        with self.assertRaises(KeyError):
            self.sync()
        history.run(self.root)
        self.assertEqual(json.loads(self.file.read_bytes()), d)
        with history.locked(self.root), self.assertRaises(BlockingIOError):
            self.sync()
        self.raw = fixture(5)
        with patch.object(history, "atomic", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            self.sync()
        self.assertEqual(json.loads(self.file.read_bytes()), d)
        history.run(self.root)
        self.assertEqual(len(json.loads(self.file.read_bytes())["history"]), 2)

    def test_client(self):
        with patch.object(client.http.client, "HTTPSConnection") as https, patch.object(client.time, "sleep") as sleep:
            conn = https.return_value
            res = conn.getresponse.return_value
            res.getheader.return_value = "1"
            for status in (301, 302, 400, 401, 403, 404, 429, 503):
                conn.request.reset_mock()
                res.status = status
                with self.assertRaises(client.Failure) as failure:
                    client.get("players/%23test", "synthetic-only")
                self.assertNotIn("synthetic", str(failure.exception))
                self.assertEqual(conn.request.call_count, 3 if status in (429, 503) else 1)
            sleep.assert_called_with(1)
            self.assertEqual(https.call_args.args[0], "api.brawlstars.com")
            self.assertTrue(https.call_args.kwargs["context"].check_hostname)
            res.status = 200
            res.read.return_value = b"bad"
            with self.assertRaises(json.JSONDecodeError):
                client.get("x", "test")
            res.read.return_value = b'{"value":"synthetic-only"}'
            with self.assertRaises(ValueError):
                client.get("x", "synthetic-only")
            conn.getresponse.side_effect = TimeoutError
            with self.assertRaises(client.Failure):
                client.get("x", "test")

    def test_paths(self):
        with patch.object(client, "get", return_value={}) as get, patch.object(client, "os") as system:
            system.environ = {"CREDENTIALS_DIRECTORY": str(self.root)}
            (self.root / "bst").write_text("offline-placeholder-only")
            client.collect(["#PYQ","#LGR"])
            self.assertEqual(get.call_count, 5)
            self.assertEqual(get.call_args_list[1].args[0], "players/%23PYQ")

    def test_publish(self):
        self.sync()
        repo = self.root / "repo"
        repo.mkdir()
        bare = self.root / "local.git"
        git = publish.git
        with chdir(repo):
            git("init", "-b", "main")
            git("init", "--bare", "-b", "main", str(bare))
            Path("docs").mkdir()
            Path(publish.FILE).write_text("{}")
            git("add", publish.FILE)
            git("commit", "-m", "baseline")
            anchor = Path(".git/bst-approved")
            anchor.write_text(git("rev-parse", "HEAD"))
            # A local bundle transports objects without any remote or push/fetch.
            def receive(commit):
                bundle = str(self.root / "test.bundle")
                git("bundle", "create", bundle, "main")
                git("-C", str(bare), "bundle", "unbundle", bundle)
                git("-C", str(bare), "update-ref", "refs/heads/main", commit)
            Path("mine").touch()
            git("add", "mine")
            with self.assertRaises(ValueError):
                publish.publish(self.file, receive)
            git("commit", "-m", "local edit")
            with self.assertRaises(ValueError):
                publish.publish(self.file, receive)
            anchor.write_text(git("rev-parse", "HEAD"))
            with self.assertRaises(ConnectionError):
                publish.publish(self.file, Mock(side_effect=ConnectionError))
            head = git("rev-parse", "HEAD")
            publish.publish(self.file, receive)
            self.assertEqual(git("-C", str(bare), "rev-parse", "HEAD"), head)
            self.assertEqual(git("diff", "--name-only", "HEAD^", "HEAD"), publish.FILE)
            publish.publish(self.file, Mock(side_effect=AssertionError))
            self.assertEqual(git("rev-parse", "HEAD"), head)
            obj = json.loads(self.file.read_bytes())
            obj["raw"] = {}
            self.file.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):
                publish.publish(self.file, receive)

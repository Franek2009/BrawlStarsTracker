import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bst import access, release
from bst.history import validate

PROJECT = Path(__file__).resolve().parents[1]


def git(path, *args):
    return release.git(path,"-c","core.hooksPath=/dev/null",*args).decode().strip()


def commit(root):
    git(root,"add","--all")
    git(root,"commit","-qm","Synthetic release")
    return git(root,"rev-parse","HEAD")


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.public = self.root/"public"
        self.out = self.root/"out"

    def test_public_gate(self):
        clean = release.check_snapshot(PROJECT)
        release.write_new(self.public, clean)
        git(self.public,"init","-b","main")
        rev = commit(self.public)
        ledger = {rev: release.fingerprint(clean)}
        release.audit(self.public,ledger,self.out)
        (self.out/"extra").touch()
        with self.assertRaises(ValueError):
            release.audit(self.public,ledger,self.out)
        file = self.public/"docs/data.json"
        demo = file.read_bytes()
        file.write_bytes(demo.replace(b"Pixel", b"Altered"))
        with self.assertRaises(ValueError):
            release.check_snapshot(self.public)
        file.write_bytes(demo.replace(b'"demo":true',b'"demo":false'))
        with self.assertRaises(ValueError):
            release.check_snapshot(self.public)
        commit(self.public)
        file.write_bytes(demo)
        restored = commit(self.public)
        ledger[restored] = ledger[rev]
        with self.assertRaises(ValueError):
            release.audit(self.public,ledger,self.root/"second")

    def test_private_rollout(self):
        root = self.root/"private"
        root.mkdir()
        git(root,"init","-b","main")
        source = root/"source"
        release.write_new(source, release.check_snapshot(PROJECT))
        git(source,"init","-b","main")
        revision = commit(source)
        cfg = root/"private.json"
        cfg.write_text(json.dumps({"release":revision,"mode":"probe"}))
        commit(root)
        release.build(root,self.out)
        validate(json.loads((self.out/"data.json").read_bytes()), True)
        fake = (self.out/"data.json").read_bytes().replace(b'"demo":true',b'"demo":false')
        (root/"data.json").write_bytes(fake)
        cfg.write_text(json.dumps({"release":revision,"mode":"private"}))
        commit(root)
        with self.assertRaises(ValueError):
            release.build(root,self.root/"bad")
        release.build(root,self.root/"live",True)
        self.assertEqual((self.root/"live/data.json").read_bytes(), fake)
        self.assertFalse((self.root/"live/private.json").exists())
        (source/"README.md").write_text("update")
        next_rev = commit(source)
        with self.assertRaises(ValueError):
            release.build(root,self.root/"next", True)
        cfg.write_text(json.dumps({"release":next_rev,"mode":"private"}))
        commit(root)
        release.build(root,self.root/"next", True)
        self.assertEqual((root/"data.json").read_bytes(),fake)
        self.assertEqual((self.root/"next/data.json").read_bytes(),fake)

    def test_anonymous_redirects(self):
        with patch.object(access.http.client,"HTTPSConnection") as https:
            response = https.return_value.getresponse.return_value
            response.status = 302
            response.getheader.return_value = "https://fake.cloudflareaccess.com/cdn-cgi/access/login/example"
            access.check("demo","fake",["sample","branch"])
            self.assertEqual(https.call_count,3*(len(release.ASSETS)+1))
            response.status = 200
            with self.assertRaises(ValueError):
                access.check("demo","fake",["sample"])
            response.status = 302
            response.getheader.return_value = "https://wrong.invalid/"
            with self.assertRaises(ValueError):
                access.check("demo","fake",["sample"])

    def test_public_destination_denied(self):
        from bst import publish
        url = "git@github.com:example/demo-Private.git"
        with patch.object(publish,"os") as system, patch.object(publish.http.client,"HTTPSConnection") as https:
            system.environ={"CREDENTIALS_DIRECTORY":str(self.root)}
            (self.root/"visibility").write_text("synthetic-offline-only")
            res = https.return_value.getresponse.return_value
            res.status=200
            obj={"full_name":"example/demo-Private","private":False,"visibility":"public"}
            res.read.return_value=json.dumps(obj).encode()
            with self.assertRaises(ValueError):
                publish.verify_private(url)
            obj.update(private=True,visibility="private")
            res.read.return_value=json.dumps(obj).encode()
            publish.verify_private(url)
            for res.status in (302,403,404,429,500):
                with self.assertRaises(ValueError):
                    publish.verify_private(url)

    def test_big_assets(self):
        import gzip
        content = b"example synthetic data"*100
        files = release.split_data(content, 20)
        count = json.loads(files["data.json"])["parts"]
        self.assertEqual(gzip.decompress(b"".join(files[f"part-{i}.bin"] for i in range(count))),content)

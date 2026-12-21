"""No service startup, deployment, external API or real home configuration."""
import json
import os
import shlex
import shutil
import stat
import subprocess
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from bst import __main__ as cli, paths, publish
from bst.demo import fixture

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


class UserDeployment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.config = self.home / ".config/bst"
        self.config.mkdir(mode=0o700, parents=True)
        self.state = self.home / ".local/share/bst"
        self.state.mkdir(mode=0o700, parents=True)
        self.repo = self.home / ".local/share/bst-publish/repo"
        self.repo.mkdir(parents=True)
        self.token = self.config / "api-token"
        self.token.write_text("synthetic-offline-only")
        self.token.chmod(0o600)
        config = self.config / "players.json"
        config.write_text('{"players":["#PYQ","#LGR"]}')
        config.chmod(0o600)

    def test_permissions(self):
        self.assertEqual(paths.config("api-token"), self.token)
        for path, mode in [(self.token, 0o640), (self.config, 0o750)]:
            old = stat.S_IMODE(path.stat().st_mode)
            path.chmod(mode)
            with self.assertRaises(ValueError):
                paths.config("api-token")
            path.chmod(old)
        self.token.rename(self.config / "fake")
        self.token.symlink_to("fake")
        with self.assertRaises(ValueError):
            paths.config("api-token")

    def test_offline_sync_and_publisher_gate(self):
        previous = os.umask(0o077)
        self.addCleanup(os.umask, previous)
        with patch.object(cli.client, "collect", return_value=fixture(6)) as collect, \
                patch("sys.argv", ["bst", "sync"]):
            self.state.chmod(0o755)
            with self.assertRaises(ValueError):
                cli.main()
            collect.assert_not_called()
            self.state.chmod(0o700)
            cli.main()
            collect.assert_called_once()
        for filename in ["checked", "data.json", "latest-private.json", "history.sqlite", "lock"]:
            self.assertEqual(stat.S_IMODE((self.state / filename).stat().st_mode), 0o600)

        with patch.object(publish, "publish") as run:
            with chdir(self.repo), self.assertRaises(FileNotFoundError):
                publish.main()
            url = self.config / "private-url"
            url.write_text("invalid")
            with chdir(self.repo), self.assertRaises(ValueError):
                publish.main()
            url.write_text("git@github.com:example/offline-team.git")
            with self.assertRaises(ValueError):
                publish.main()
            run.assert_not_called()
            gate = self.config / "access-verified"
            gate.write_bytes(url.read_bytes())
            (self.config / "visibility-token").write_text("synthetic-offline-only")
            with chdir(self.repo), patch("bst.release.private_config",return_value={"mode":"private"}):
                with self.assertRaises(ValueError):
                    publish.main()  # Legacy URL-only approval cannot pin the repository ID.
                gate.write_text(json.dumps({"url":"git@github.com:example/other.git","repository_id":234}))
                with self.assertRaises(ValueError):
                    publish.main()
                run.assert_not_called()
                gate.write_text(json.dumps({"url":url.read_text(),"repository_id":234}))
                publish.main()
            self.assertEqual(run.call_args.args[0], self.state / "data.json")
            with patch.object(publish, "send") as send:
                run.call_args.args[1]("test-commit")
                send.assert_called_once_with("test-commit", url.read_text(), 234)

    def test_unit_contract(self):
        collector = (DEPLOY / "bst-sync.service").read_text()
        publisher = (DEPLOY / "bst-publish.service").read_text()
        timer = (DEPLOY / "bst-sync.timer").read_text()
        self.assertIn("LoadCredential=bst:%h/.config/bst/api-token", collector)
        self.assertIn("OnSuccess=bst-publish.service", collector)
        self.assertIn("WorkingDirectory=%h/.local/lib/bst/current", collector)
        self.assertIn("sync --root %h/.local/share/bst", collector)
        self.assertIn("ConditionPathExists=%h/.config/bst/private-url", publisher)
        self.assertIn("WorkingDirectory=%h/.local/share/bst-publish/repo", publisher)
        self.assertNotIn("LoadCredential=bst:", publisher)
        self.assertIn("LoadCredential=visibility:",publisher)
        self.assertIn("InaccessiblePaths=-%h/.config/bst/api-token", publisher)
        self.assertIn("OnCalendar=*-*-* 00,08,10,12,14,16,18,20,22:00:00 Europe/Warsaw", timer)
        self.assertIn("Persistent=true", timer)
        for unit in (collector, publisher):
            self.assertNotRegex(unit, r"(?m)^(User|Group|SupplementaryGroups)=")
            for option in ("UMask=0077", "NoNewPrivileges=yes", "ProtectSystem=strict",
                           "ProtectHome=read-only", "LimitCORE=0", "PrivateTmp=yes",
                           "PrivateDevices=yes", "PrivateUsers=yes"):
                self.assertIn(option, unit)
        # Exercise only the isolated Python bootstrap with dry-run, never the unit.
        cmd = shlex.split(collector.split("ExecStart=")[1].splitlines()[0])
        release = self.home / ".local/lib/bst/current"
        shutil.copytree(DEPLOY.parent / "bst", release / "bst")
        subprocess.run(cmd[:cmd.index("sync")] + ["dry-run"], cwd=release,
                       check=True, capture_output=True)
        self.assertFalse(any(self.state.iterdir()))

    @unittest.skipUnless(shutil.which("systemd-analyze"), "systemd tools unavailable")
    def test_user_units(self):
        subprocess.run(["systemd-analyze", "--user", "--man=no", "verify", *DEPLOY.glob("bst*")],
                       env={"HOME": str(self.home), "SYSTEMD_UNIT_PATH": f"{DEPLOY}:/usr/lib/systemd/user",
                            "XDG_RUNTIME_DIR": str(self.home)}, check=True)

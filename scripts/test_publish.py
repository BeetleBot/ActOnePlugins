import base64
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from publish import build, sign


class Publisher(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "Plugins/Official/Probe"
        self.folder.mkdir(parents=True)
        self.entry = self.folder / "Probe.actPlugin"
        self.manifest = dict(id="actone.probe", name="Test", version="1.0.0", minActOneVersion="0.9.0",
                             api=1, scope="script", permissions=[])

    def run_build(self, body=""):
        self.entry.write_text("/* actone\n" + json.dumps(self.manifest) + "\n*/\n" + body)
        return build(self.root / "Plugins", self.root / "Dist")[0]

    def test_repeatable_and_same_version(self):
        a = self.run_build()
        self.assertEqual(a, self.run_build())
        b = self.run_build("// updated")
        for key in ("sha256","digest"):
            self.assertNotEqual(a[key], b[key])

    def test_bad_metadata(self):
        for key, bad in [("id","example.probe"), ("version","01.0.1"), ("api",2),
                         ("assets",["../file"]), ("permissions",["network"]),
                         ("commands",[{"id":"BAD","title":"X"}])]:
            old = self.manifest.copy()
            self.manifest[key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_build()
            self.manifest = old

    def test_duplicate_and_symlink(self):
        self.run_build()
        shutil.copytree(self.folder, self.folder.parent / "Other")
        with self.assertRaisesRegex(ValueError, "duplicate plugin"):
            self.run_build()
        (self.folder / "link").symlink_to(self.entry)
        with self.assertRaisesRegex(ValueError, "symlinks"):
            self.run_build()

    def test_community_assets(self):
        self.folder = self.root / "Plugins/Community/Probe"
        self.folder.mkdir(parents=True)
        (self.root / "Plugins/Official/Probe").rmdir()
        self.entry = self.folder / self.entry.name
        self.manifest.update(id="example.probe",assets=["ui.html"])
        for name in ["ui.html","AUTHOR","LICENSE"]:
            (self.folder / name).write_text("Contributor")
        item = self.run_build()
        self.assertEqual(item["source"], "Community")
        with zipfile.ZipFile(self.root / "Dist/Packages" / (item["sha256"] + ".zip")) as z:
            self.assertEqual(z.namelist(), ["Probe.actPlugin","ui.html"])

    def test_signing(self):
        pem = subprocess.check_output(["openssl","genpkey","-algorithm","ED25519"])
        public = subprocess.check_output(["openssl","pkey","-pubout","-outform","DER"], input=pem)
        signature = sign(b"catalog", pem.decode(), base64.b64encode(public[-32:]))
        self.assertEqual(len(base64.b64decode(signature)),64)
        with self.assertRaises(ValueError):
            sign(b"catalog", pem.decode(), base64.b64encode(bytes(32)))

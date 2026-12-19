"""Updater checks on throwaway folders. No network, nothing is started."""
import hashlib
import io
import os
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch
import zipfile

import updater


def make_app(folder, text):
    os.makedirs(os.path.join(folder, "_internal"))
    for name in (updater.EXE, os.path.join("_internal", "lib.txt"), "INSTRUCTIONS.md"):
        with open(os.path.join(folder, name), "w") as f:
            f.write(text)


def read(*path):
    with open(os.path.join(*path)) as f:
        return f.read()


class UpdaterTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.old, self.new = os.path.join(self.dir, "installed"), os.path.join(self.dir, "new")
        make_app(self.old, "old")
        make_app(self.new, "new")

    def test_check(self):
        def ask(tag, current):
            reply = Mock()
            reply.json.return_value = {"tag_name": tag, "assets": [
                {"name": updater.ASSET, "digest": "sha256:ab", "browser_download_url": updater.DOWNLOADS + "x"}]}
            with patch.object(updater.requests, "get", return_value=reply):
                return updater.check(current)
        self.assertEqual(ask("v1.10.0", "1.9.0")["version"], "1.10.0")
        self.assertIsNone(ask("v1.4.0", "1.4.0"))
        self.assertIsNone(ask("v1.3.0", "1.4.0"))
        self.assertIsNone(ask("nightly", "1.4.0"))

    def test_download(self):
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as z:
            z.writestr("GameTranslateOverlay/" + updater.EXE, "exe")
            z.writestr("GameTranslateOverlay/_internal/lib.txt", "lib")
        data = blob.getvalue()
        reply = MagicMock()
        reply.__enter__.return_value.iter_content.return_value = [data]
        work = os.path.join(self.dir, "work")
        with patch.object(updater.requests, "get", return_value=reply):
            folder = updater.download({"url": "x", "sha256": hashlib.sha256(data).hexdigest()}, work)
            self.assertEqual(read(folder, "_internal", "lib.txt"), "lib")
            with self.assertRaises(updater.UpdateError):
                updater.download({"url": "x", "sha256": "0" * 64}, work)
        self.assertFalse(os.path.exists(work))

    def swap(self):
        with patch.object(updater.sys, "executable", os.path.join(self.new, updater.EXE)), \
                patch.object(updater, "_launch") as launch, patch.object(updater.time, "sleep"):
            ok = updater.finish_install(self.old, 0, Mock())
        return ok, launch.call_args[0][1]

    def test_install_keeps_other_files(self):
        with open(os.path.join(self.old, "mine.txt"), "w") as f:
            f.write("keep")
        self.assertEqual(self.swap(), (True, "--updated"))
        self.assertEqual(read(self.old, updater.EXE), "new")
        self.assertEqual(read(self.old, "_internal", "lib.txt"), "new")
        self.assertEqual(read(self.old, "mine.txt"), "keep")

    def test_failed_install_restores_old_version(self):
        with patch.object(updater.shutil, "copytree", side_effect=OSError("disk full")):
            self.assertEqual(self.swap(), (False, "--update-failed"))
        self.assertEqual(read(self.old, updater.EXE), "old")
        self.assertEqual(read(self.old, "_internal", "lib.txt"), "old")
        self.assertFalse([n for n in os.listdir(self.old) if n.endswith(".old")])

    def test_refuses_wrong_folder(self):
        with patch.object(updater.sys, "executable", os.path.join(self.new, updater.EXE)):
            with self.assertRaises(updater.UpdateError):
                updater.finish_install(os.path.join(self.dir, "nothing"), 0, Mock())


if __name__ == "__main__":
    unittest.main()

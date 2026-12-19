"""Tests a release the way a player gets it, including the update from an older version.

    python tools/test_release.py build  WORK              # once: build an "older version" from this source
    python tools/test_release.py local  WORK path\\to.zip  # before publishing: the zip, from a local server
    python tools/test_release.py github WORK              # after publishing: the real release on GitHub

WORK is an empty folder outside the project. The user's settings are not touched. Quit the app first.
Exit code 0 = pass. Needs internet, because the self-test translates.
"""
import ctypes
from ctypes import wintypes
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import updater  # noqa: E402

OLD = "0.9.0"
PORT = 8793
u32 = ctypes.WinDLL("user32", use_last_error=True)
failures = []


def expect(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name, detail if not ok else "", flush=True)
    if not ok:
        failures.append(name)


def version():
    with open(os.path.join(ROOT, "overlay.py"), encoding="utf-8") as f:
        return next(line for line in f if line.startswith("VERSION =")).split('"')[1]


def build(work):
    """Same code as the real app, except: version number, test server address, and it checks by itself."""
    src = os.path.join(work, "src")
    os.makedirs(src)
    for name in os.listdir(ROOT):
        if name.endswith(".py") or name in (
                "requirements.txt", "INSTRUCTIONS.md", "build.bat", "LICENSE", "THIRD_PARTY_NOTICES.md"):
            shutil.copy2(os.path.join(ROOT, name), src)
    for name in ("assets", "tools"):
        shutil.copytree(os.path.join(ROOT, name), os.path.join(src, name))

    def edit(name, *changes):
        path = os.path.join(src, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for old, new in changes:
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    edit("updater.py", ('ASSET = "', 'if os.environ.get("GTO_TEST_SERVER"):\n'
                        '    API = os.environ["GTO_TEST_SERVER"] + "latest"\n'
                        '    DOWNLOADS = os.environ["GTO_TEST_SERVER"]\nASSET = "'))
    edit("overlay.py", (f'VERSION = "{version()}"', f'VERSION = "{OLD}"'),
         ("        App(hello).run()", '        app = App(hello)\n'
          '        app.root.after(2500, lambda: app.cmds.put("update"))\n        app.run()'))
    subprocess.run(["cmd", "/c", os.path.join(src, "build.bat")], check=True,
                   env=dict(os.environ, SKIP_SELFTEST="1"))


def serve(zip_path):
    with open(zip_path, "rb") as f:
        data = f.read()
    base = f"http://127.0.0.1:{PORT}/"
    info = json.dumps({"tag_name": "v" + version(), "assets": [{
        "name": updater.ASSET, "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
        "browser_download_url": base + "app.zip"}]}).encode()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = info if self.path == "/latest" else data
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever,
                     daemon=True).start()
    return base


def message_box(pid):
    """(window, text) of an open message box of this process."""
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        owner, name = wintypes.DWORD(), ctypes.create_unicode_buffer(32)
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        u32.GetClassNameW(hwnd, name, 32)
        if owner.value == pid and name.value == "#32770" and u32.IsWindowVisible(hwnd):
            text = ctypes.create_unicode_buffer(1000)
            u32.GetDlgItemTextW(hwnd, 0xFFFF, text, 1000)
            found.append((hwnd, text.value))
        return True
    u32.EnumWindows(visit, 0)
    return found[0] if found else None


def running(folder):
    """Process ids of app copies started from this folder."""
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-Process GameTranslateOverlay -ErrorAction SilentlyContinue | "
                          "Where-Object { $_.Path -and $_.Path.StartsWith($env:GTO_DIR) } | "
                          "ForEach-Object { $_.Id }"], env=dict(os.environ, GTO_DIR=folder),
                         capture_output=True, text=True).stdout
    return [int(n) for n in out.split()]


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def wait(seconds, condition, every=0.2):
    end = time.time() + seconds
    while time.time() < end:
        value = condition()
        if value:
            return value
        time.sleep(every)
    return None


def test(work, zip_path):
    new = version()
    run = os.path.realpath(tempfile.mkdtemp(prefix="run with spaces ", dir=work))
    data = os.path.join(run, "appdata", "GameTranslateOverlay")
    os.makedirs(data)
    env = dict(os.environ, APPDATA=os.path.dirname(data))
    log = os.path.join(data, "log.txt")

    if zip_path:
        env["GTO_TEST_SERVER"] = serve(zip_path)
    else:
        # GitHub can name the previous release for a short while after publishing
        release = wait(120, lambda: (r := updater.check(OLD)) and r["version"] == new and r, 15) or updater.check(OLD)
        expect("GitHub offers this version", bool(release) and release["version"] == new, release)
        zip_path = os.path.join(run, "download.zip")
        with updater.requests.get(release["url"], timeout=60) as r, open(zip_path, "wb") as f:
            f.write(r.content)
        with open(zip_path, "rb") as f:
            expect("download matches GitHub's checksum",
                   hashlib.sha256(f.read()).hexdigest() == release["sha256"])
        expect("no update is offered to an up-to-date app", updater.check(new) is None)

    fresh = os.path.join(run, "fresh")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(fresh)
    fresh = os.path.join(fresh, "GameTranslateOverlay")
    expect("zip has only the app's files", sorted(os.listdir(fresh)) == sorted(updater.PARTS), os.listdir(fresh))
    licenses = os.path.join(fresh, "_internal", "licenses")
    expect("licence texts are included", all(os.path.isfile(os.path.join(licenses, *p)) for p in (
        ["GameTranslateOverlay.txt"], ["THIRD_PARTY_NOTICES.md"], ["PACKAGES.txt"], ["translators", "1-LICENSE"])))
    code = subprocess.run([os.path.join(fresh, updater.EXE), "--selftest"], env=env, timeout=180).returncode
    expect("new version passes its self-test", code == 0 and "icons: 21/21" in read(log), read(log))

    app = os.path.join(run, "My App")
    shutil.copytree(os.path.join(work, "src", "dist", "GameTranslateOverlay"), app)
    for path in (os.path.join(app, "my notes.txt"), os.path.join(app, "_internal", "old only.txt")):
        with open(path, "w") as f:
            f.write("x")
    settings = {"hotkey_toggle": "ctrl+shift+f7", "hotkey_region": "ctrl+shift+f8",
                "hotkey_reply": "ctrl+shift+f9", "reply_lang": "de"}
    with open(os.path.join(data, "config.json"), "w") as f:
        json.dump(settings, f)
    old = subprocess.Popen([os.path.join(app, updater.EXE)], env=env)
    try:
        box = wait(60, lambda: message_box(old.pid))
        expect("old version offers the update", bool(box) and f"Version {new} is available" in box[1],
               box or read(log))
        if not box:
            return
        expect("nothing is installed before the user agrees",
               os.path.exists(os.path.join(app, "_internal", "old only.txt"))
               and not os.path.exists(os.path.join(data, "update")))
        u32.PostMessageW(wintypes.HWND(box[0]), 0x111, 6, 0)  # click Yes
        expect("old version closes", wait(180, lambda: old.poll() is not None) is not None, read(log))
        started = wait(90, lambda: f"started v{new}" in read(log))
        expect("new version starts by itself", bool(started), read(log))
        expect("temporary files are removed", bool(wait(30, lambda: not os.path.exists(
            os.path.join(data, "update")) and not [n for n in os.listdir(app) if n.endswith(".old")])))
        same = all(read_bytes(app, p) == read_bytes(fresh, p) for p in files(fresh))
        expect("every installed file equals the release", same and files(fresh) | {"my notes.txt"} == files(app))
        with open(os.path.join(data, "config.json"), encoding="utf-8") as f:
            kept = json.load(f)
        expect("settings are kept", all(kept[k] == v for k, v in settings.items()))
        time.sleep(3)
        expect("new version keeps running without errors", len(running(app)) >= 1
               and "ERROR" not in read(log) and "Traceback" not in read(log), read(log))
    finally:
        for pid in running(run):  # only copies this test started
            subprocess.run(["taskkill", "/f", "/pid", str(pid)], capture_output=True)


def files(folder):
    return {os.path.relpath(os.path.join(d, n), folder) for d, _, names in os.walk(folder) for n in names}


def read_bytes(folder, name):
    with open(os.path.join(folder, name), "rb") as f:
        return f.read()


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("build", "local", "github") or \
            (sys.argv[1] == "local") != (len(sys.argv) == 4):
        sys.exit(__doc__)
    folder = os.path.abspath(sys.argv[2])
    if sys.argv[1] == "build":
        build(folder)
    else:
        test(folder, os.path.abspath(sys.argv[3]) if sys.argv[1] == "local" else None)
        print("FAILED: " + ", ".join(failures) if failures else "RELEASE TEST PASSED")
    sys.exit(1 if failures else 0)

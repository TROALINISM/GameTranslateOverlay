"""Finds and installs new versions from this project's GitHub releases.

Nothing is downloaded or installed unless the user agrees. Steps:
check() -> download() -> start_install() launches the NEW exe, which waits for the old app to close,
swaps the files (finish_install) and starts the installed app again. A running exe cannot replace
itself, which is why the new one does the work.
"""
import ctypes
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

import requests

REPO = "TROALINISM/GameTranslateOverlay"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
DOWNLOADS = f"https://github.com/{REPO}/releases/download/"
PAGE = f"https://github.com/{REPO}/releases/latest"
ASSET = "GameTranslateOverlay-windows.zip"
EXE = "GameTranslateOverlay.exe"
PARTS = (EXE, "_internal", "INSTRUCTIONS.md")  # everything else in the app's folder is left alone
HEADERS = {"User-Agent": "GameTranslateOverlay-updater", "Accept": "application/vnd.github+json"}


class UpdateError(Exception):
    """Message is shown to the user."""


def parse(version):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version.strip())
    return tuple(map(int, m.groups())) if m else None


def check(current):
    """{"version", "url", "sha256"} of a newer release, or None if this is the newest."""
    r = requests.get(API, headers=HEADERS, timeout=10)
    r.raise_for_status()
    data = r.json()
    latest = parse(data["tag_name"])
    if not latest or latest <= parse(current):
        return None
    asset = next((a for a in data["assets"] if a["name"] == ASSET), {})
    digest = asset.get("digest") or ""
    return {"version": ".".join(map(str, latest)), "url": asset.get("browser_download_url", ""),
            "sha256": digest[7:] if digest.startswith("sha256:") else ""}


def install_dir():
    """Folder of the installed app, or None when running from source."""
    return os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else None


def can_install(release):
    """Whether the app can replace itself. If not, send the user to PAGE."""
    folder = install_dir()
    if not folder or not release["sha256"] or not release["url"].startswith(DOWNLOADS):
        return False
    probe = os.path.join(folder, ".update-test")
    try:
        with open(probe, "w"):
            pass
        os.remove(probe)
        return True
    except OSError:
        return False


def download(release, work):
    """Downloads, verifies and unpacks into `work`. Returns the folder with the new app."""
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    path, digest = os.path.join(work, ASSET), hashlib.sha256()
    with requests.get(release["url"], headers={"User-Agent": HEADERS["User-Agent"]}, stream=True, timeout=20) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_content(1 << 18):
                digest.update(chunk)
                f.write(chunk)
    if digest.hexdigest() != release["sha256"].lower():
        shutil.rmtree(work, ignore_errors=True)
        raise UpdateError("The download was damaged, so it was not installed.")
    with zipfile.ZipFile(path) as z:
        z.extractall(work)
    os.remove(path)
    folder = os.path.join(work, "GameTranslateOverlay")
    if not all(os.path.exists(os.path.join(folder, p)) for p in (EXE, "_internal")):
        raise UpdateError("The download is incomplete, so it was not installed.")
    return folder


def _launch(exe, *args):
    # a fresh environment, or the new exe would look for its files in the old one's folder
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([exe, *args], env=env, cwd=os.path.expanduser("~"), close_fds=True)


def start_install(new_folder):
    """Starts the swap. The caller must quit the app right after this."""
    _launch(os.path.join(new_folder, EXE), "--finish-update", install_dir(), str(os.getpid()))


def _retry(action, *args):
    """Antivirus and Explorer can hold a file for a moment."""
    for attempt in range(20):
        try:
            return action(*args)
        except OSError:
            if attempt == 19:
                raise
            time.sleep(0.5)


def finish_install(target, pid, log):
    """Runs inside the new exe. On any failure the old version is put back. Returns success."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = ctypes.c_void_p
    handle = k32.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE
    if handle:
        waited = k32.WaitForSingleObject(ctypes.c_void_p(handle), 30000)
        k32.CloseHandle(ctypes.c_void_p(handle))
        if waited:
            raise UpdateError("The old version did not close, so the update was not installed.")
    source, ok = os.path.dirname(sys.executable), False
    if not os.path.isfile(os.path.join(target, EXE)) or os.path.samefile(source, target):
        raise UpdateError("The installed app was not found, so the update was not installed.")
    moved, copied = [], []
    try:
        for part in PARTS:
            new, old = os.path.join(source, part), os.path.join(target, part)
            if not os.path.exists(new):
                continue
            if os.path.exists(old):
                _remove(old + ".old")
                _retry(os.rename, old, old + ".old")
                moved.append(old)
            copied.append(old)
            (shutil.copytree if os.path.isdir(new) else shutil.copy2)(new, old)
        ok = True
        log.info("update installed in %s", target)
    except Exception as e:
        log.exception("update failed, restoring the old version: %s", e)
        for path in copied:
            _remove(path)
        for path in moved:
            _retry(os.rename, path + ".old", path)
    _launch(os.path.join(target, EXE), "--updated" if ok else "--update-failed")
    return ok


def _remove(path):
    if os.path.isdir(path):
        shutil.rmtree(path, ignore_errors=True)
    elif os.path.exists(path):
        os.remove(path)


def clean_up(work):
    """Removes leftovers of an earlier update."""
    leftovers = [os.path.join(install_dir(), p + ".old") for p in PARTS] if install_dir() else []
    for path in [work, *leftovers]:
        for _ in range(10):  # the installer may still be closing
            try:
                _remove(path)
            except OSError:
                pass
            if not os.path.exists(path):
                break
            time.sleep(1)

"""
Game Translate Overlay - live translation of in-game chat.

Runs in the system tray.
  Ctrl+Shift+R  select the chat area on screen (drag a box)
  Ctrl+Shift+T  show / hide the translation overlay
  Ctrl+Shift+Y  type a message, it gets translated and typed into the game chat

Chat text is read with the OCR built into Windows, translated by the first
working service out of 21 free translators (automatic fallback), and shown in
an always-on-top, click-through box.
"""
import asyncio
import ctypes
import hashlib
import json
import logging
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

import keyboard
import mss
import pystray
import winocr
from PIL import Image, ImageDraw, ImageOps

import engines
import key_capture
import updater
from branding import icon, MINT, NAVY, WHITE
from panel import Panel, CARD, HOTKEYS, MUTED
from languages import COMMON, LANGS, RTL, rtl_layout
from provider_icons import provider_icon

APP_NAME = "GameTranslateOverlay"
VERSION = "1.5.1"

# ---------------------------------------------------------------- setup
try:  # make tkinter and screen-capture coordinates agree on scaled displays
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_NAME)
os.makedirs(DATA_DIR, exist_ok=True)
CFG_PATH = os.path.join(DATA_DIR, "config.json")
LOG_PATH = os.path.join(DATA_DIR, "log.txt")
UPDATE_DIR = os.path.join(DATA_DIR, "update")

logging.basicConfig(
    filename=LOG_PATH, filemode="w", level=logging.WARNING, encoding="utf-8",
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger(APP_NAME)
log.setLevel(logging.INFO)  # our messages at INFO, third-party libraries only WARNING+

# default translator order shipped in v1.0.0; saved configs still using it get the new ranking
OLD_ENGINE_ORDER = ["google", "bing", "yandex", "google_alt", "alibaba", "sogou", "youdao", "caiyun", "iciba",
                    "reverso", "systran", "languagewire", "lara", "xunjie", "lingvanex", "itranslate",
                    "argos", "apertium", "elia", "translatecom", "mymemory"]

DEFAULT_CFG = {
    "region": None,               # [x, y, w, h] of the game chat, set with the region hotkey
    "target_lang": "en",          # your language: chat is translated into this
    "source_lang": "auto",        # language of the chat ("auto" = detect; fewer translators support auto)
    "reply_lang": "es",           # your typed replies are translated into this
    "ocr_lang": "auto",           # Windows OCR language tag, e.g. "en-US"; "auto" = best installed match
    "engines": [e[0] for e in engines.ENGINES],  # enabled translators, tried in this order
    "interval": 0.8,              # seconds between screen captures
    "position": "below",          # over | below | above | right
    "font_size": 13,
    "opacity": 0.85,
    "max_lines": 12,
    "hotkey_toggle": "ctrl+shift+t",
    "hotkey_region": "ctrl+shift+r",
    "hotkey_reply": "ctrl+shift+y",
    "reply_chat_key": "",         # key that opens the game's chat box first, e.g. "enter" or "t"; "" = none
    "reply_send": True,           # press Enter after typing the reply
    "start_visible": False,       # show the overlay right away when the app starts
    "check_updates": True,        # look for a new version on GitHub at start and once a day
}


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    if os.path.exists(CFG_PATH):
        try:
            with open(CFG_PATH, encoding="utf-8") as f:
                user = json.load(f)
            cfg.update({k: v for k, v in user.items() if k in DEFAULT_CFG})
        except Exception as e:
            log.error("config unreadable, using defaults: %s", e)
    if cfg["engines"] == [e for e in OLD_ENGINE_ORDER if e in cfg["engines"]]:
        cfg["engines"] = [e for e in DEFAULT_CFG["engines"] if e in cfg["engines"]]
    # keep only engine ids that exist
    cfg["engines"] = [e for e in cfg["engines"] if e in engines.ENGINE_BY_ID] or DEFAULT_CFG["engines"]
    return cfg


def save_cfg(cfg):
    tmp = CFG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(tmp, CFG_PATH)


def installed_ocr_langs():
    try:
        from winrt.windows.media.ocr import OcrEngine
        return [l.language_tag for l in OcrEngine.available_recognizer_languages]
    except Exception as e:
        log.error("cannot list OCR languages: %s", e)
        return []


def make_click_through(win):
    add_window_flags(win, 0x80000 | 0x20 | 0x80 | 0x08000000)  # LAYERED | TRANSPARENT | TOOLWINDOW | NOACTIVATE


def add_window_flags(win, flags):
    GWL_EXSTYLE = -20
    hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
    style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | flags)


def hide_from_capture(win, hide):
    """Keeps a window visible to the user but out of screen captures. False if Windows cannot (before 10 2004)."""
    u32 = ctypes.windll.user32
    return bool(u32.SetWindowDisplayAffinity(ctypes.c_void_p(u32.GetAncestor(win.winfo_id(), 2)),
                                             0x11 if hide else 0))  # WDA_EXCLUDEFROMCAPTURE


MODIFIERS = {"ctrl", "alt", "shift", "windows"}
# Typing keys need a modifier, or the hotkey would fire while chatting
NEEDS_MODIFIER = {"space", "enter", "tab", "backspace", "delete", "caps lock", "up", "down", "left", "right"}


def unshifted(scan_code, name):
    """The key's own name, as printed on it, instead of the character Shift makes."""
    try:
        import keyboard._winkeyboard as table
        table._setup_name_tables()
        names = table.to_name.get(next(k for k in table.to_name if k[0] == scan_code and k[3] == ()), [])
        return next(n.lower() for n in names if n.isprintable() and n.strip())
    except Exception:
        return name


class HotkeyRecorder:
    """Turns key events into a hotkey such as "ctrl+shift+k". feed() returns the hotkey,
    "cancel" (Esc), or None while keys are still coming."""

    def __init__(self):
        self.held = set()

    def feed(self, down, name, scan_code=None):
        name = (name or "unknown").lower()
        if "shift" in self.held and len(name) == 1 and scan_code is not None:
            name = unshifted(scan_code, name)  # Shift+1 arrives as "!"
        name = keyboard.get_hotkey_name([name])
        if name in MODIFIERS:
            (self.held.add if down else self.held.discard)(name)
            return None
        if not down:
            return None
        if name == "esc" and not self.held:
            return "cancel"
        return keyboard.get_hotkey_name([*self.held, name])


def check_hotkey(cfg, key, value):
    """Problem with a new hotkey, as a message, or None if it can be used."""
    parts = value.split("+")
    if not set(parts) & MODIFIERS and (len(parts[-1]) == 1 or parts[-1] in NEEDS_MODIFIER):
        return f"{value.upper()} would fire while you type. Add Ctrl, Alt or Shift."
    for other, label in HOTKEYS.items():
        if other != key and cfg[other] == value:
            return f"{value.upper()} is already used for {label}."
    try:
        keyboard.parse_hotkey(value)
    except Exception:
        return f"{value.upper()} cannot be used as a hotkey."
    return None


def focus_window(hwnd):
    """Bring a window to the front. Windows only lets the foreground thread change focus,
    so temporarily attach our input queue to it (no fake key presses needed)."""
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    fg = u32.GetForegroundWindow()
    if fg == hwnd:
        return
    fg_thread = u32.GetWindowThreadProcessId(fg, None)
    me = k32.GetCurrentThreadId()
    attached = fg_thread and fg_thread != me and u32.AttachThreadInput(me, fg_thread, True)
    try:
        u32.ShowWindow(hwnd, 5)  # SW_SHOW
        u32.BringWindowToTop(hwnd)
        u32.SetForegroundWindow(hwnd)
        u32.SetFocus(hwnd)
    finally:
        if attached:
            u32.AttachThreadInput(me, fg_thread, False)


async def _await(op):
    return await op


# ---------------------------------------------------------------- worker
class Worker(threading.Thread):
    """Capture -> OCR -> translate loop; pushes lists of translated lines to app.out."""

    def __init__(self, app):
        super().__init__(daemon=True)
        self.app = app
        self.cache = {}
        self.last_hash = None
        self.loop = asyncio.new_event_loop()
        self.last_error_note = 0

    def reset(self):
        self.cache.clear()
        self.last_hash = None

    def ocr_lang(self):
        cfg = self.app.cfg
        avail = self.app.ocr_langs
        if cfg["ocr_lang"] != "auto" and cfg["ocr_lang"] in avail:
            return cfg["ocr_lang"]
        src = cfg["source_lang"]
        if src != "auto":
            want = {"zh-CN": "zh-hans", "zh-TW": "zh-hant", "no": "nb"}.get(src, src.split("-")[0].lower())
            for tag in avail:
                if (tag.lower() + "-").startswith(want + "-"):
                    return tag
        for tag in avail:  # English OCR reads most Latin-script languages fine
            if tag.lower().startswith("en"):
                return tag
        return avail[0] if avail else "en-US"

    def ocr(self, img):
        # small chat text: grayscale + 2x upscale improves OCR a lot
        img = ImageOps.grayscale(img).resize((img.width * 2, img.height * 2), Image.LANCZOS)
        res = self.loop.run_until_complete(_await(winocr.recognize_pil(img, self.ocr_lang())))
        return [ln.text.strip() for ln in res.lines if len(ln.text.strip()) > 1]

    def translate(self, lines):
        cfg = self.app.cfg
        todo = list(dict.fromkeys(l for l in lines if l not in self.cache))
        if todo:
            try:
                out, name = engines.translate_chain(todo, cfg["source_lang"], cfg["target_lang"],
                                                    cfg["engines"], log=log.info)
                self.app.engine_used = name
                self.cache.update(zip(todo, out))
                log.info("translated %d line(s) via %s: %r", len(todo), name, out[:3])
            except Exception as e:
                log.error("%s", e)
                if time.time() - self.last_error_note > 60:
                    self.last_error_note = time.time()
                    self.app.notify("All translators failed. Check your internet connection, "
                                    "or set the chat language in the tray menu.")
                return [f"⚠ {l}" for l in lines]
        if len(self.cache) > 3000:
            self.cache.clear()
        return [self.cache.get(l, l) for l in lines]

    def run(self):
        sct = None
        last_err = None
        while not self.app.quitting:
            cfg = self.app.cfg
            if not self.app.enabled or not cfg["region"]:
                time.sleep(0.2)
                continue
            x, y, w, h = cfg["region"]
            try:
                if sct is None:
                    sct = mss.MSS()
                shot = sct.grab({"left": x, "top": y, "width": w, "height": h})
                img = Image.frombytes("RGB", shot.size, shot.rgb)
                digest = hashlib.md5(img.tobytes()).hexdigest()
                if digest != self.last_hash:
                    self.last_hash = digest
                    lines = self.ocr(img)[-cfg["max_lines"]:]
                    self.app.out.put(self.translate(lines) if lines else [])
                last_err = None
            except Exception as e:
                # e.g. screen locked / display asleep: retry quietly, log each new error once
                if str(e) != last_err:
                    last_err = str(e)
                    log.exception("worker error (will keep retrying): %s", e)
                try:
                    sct and sct.close()
                except Exception:
                    pass
                sct = None
                time.sleep(2)
            time.sleep(max(0.2, float(cfg["interval"])))


# ---------------------------------------------------------------- self-test
def self_test(cfg):
    """Checks OCR + translation without needing the screen. Returns (ok, report)."""
    report, ok = [], True
    langs = installed_ocr_langs()
    report.append(f"OCR languages installed: {', '.join(langs) or 'NONE'}")
    try:
        img = Image.new("RGB", (520, 60), "white")
        ImageDraw.Draw(img).text((10, 12), "Hola amigos, buena suerte", fill="black", font_size=30)
        tag = next((t for t in langs if t.lower().startswith("en")), langs[0] if langs else "en-US")
        res = asyncio.run(_await(winocr.recognize_pil(img, tag)))
        text = " ".join(l.text for l in res.lines)
        report.append(f"OCR ({tag}): {text!r}")
        ok &= "amigos" in text.lower()
    except Exception as e:
        ok = False
        report.append(f"OCR FAILED: {e}")
    try:
        out, name = engines.translate_chain(["Hola amigos, buena suerte"], "es", cfg["target_lang"],
                                            cfg["engines"], log=log.info)
        report.append(f"Translation via {name}: {out[0]!r}")
    except Exception as e:
        ok = False
        report.append(f"TRANSLATION FAILED: {e}")
    icons = sum(provider_icon(e[0]) is not None for e in engines.ENGINES)
    report.append(f"Translator icons: {icons}/{len(engines.ENGINES)}")
    ok &= icons > 0  # none at all means they were not packaged
    report.insert(0, "SELF-TEST " + ("PASSED" if ok else "FAILED"))
    log.info("\n".join(report))
    return ok, "\n".join(report)


def test_engines(cfg):
    """Tries every translator once (Spanish -> your language). Returns (n_ok, report)."""
    from concurrent.futures import ThreadPoolExecutor

    def one(e):
        eid, name, fn = e
        t0 = time.time()
        try:
            out = fn(["Hola amigos, buena suerte"], "es", cfg["target_lang"])[0].strip()
            return bool(out) and out != "None", f"OK    {name} ({time.time() - t0:.1f}s): {out[:40]}"
        except Exception as ex:
            return False, f"FAIL  {name}: {type(ex).__name__} {str(ex)[:60]}"

    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(one, engines.ENGINES))
    n_ok = sum(r[0] for r in results)
    rep = f"{n_ok}/{len(results)} translators working\n" + "\n".join(r[1] for r in results)
    log.info(rep)
    return n_ok, rep


# ---------------------------------------------------------------- app
class App:
    def __init__(self, hello=None):
        self.cfg = load_cfg()
        self.check_auto()
        save_cfg(self.cfg)
        self.ocr_langs = installed_ocr_langs()
        self.enabled = False
        self.quitting = False
        self.engine_used = "-"
        self.reply_win = None
        self.panel = None
        self.recording = None       # hotkey setting being recorded
        self.update_info = None          # a newer release, see updater.check
        self.update_busy = threading.Lock()
        self.update_wake = threading.Event()
        self.out = queue.Queue()
        self.cmds = queue.Queue()

        self.root = tk.Tk()
        self.root.withdraw()
        self.build_overlay()

        self.tray = pystray.Icon(APP_NAME, self.icon_image(), f"Game Translate Overlay {VERSION}", self.menu())
        self.tray.run_detached()
        self.register_hotkeys()

        self.worker = Worker(self)
        self.worker.start()
        self.root.after(50, self.pump)
        if self.cfg["start_visible"] and self.cfg["region"]:
            self.root.after(500, lambda: self.cmds.put("toggle"))
        threading.Thread(target=self.watch_updates, daemon=True).start()
        self.root.after(1500, lambda: self.notify(
            hello or f"Running in the tray. {self.cfg['hotkey_region'].upper()} = select chat, "
            f"{self.cfg['hotkey_toggle'].upper()} = show/hide, {self.cfg['hotkey_reply'].upper()} = reply."))
        log.info("started v%s, OCR languages: %s", VERSION, self.ocr_langs)

    # ---------- updates
    def watch_updates(self):
        """Automatic check: only ever tells the user, never installs."""
        updater.clean_up(UPDATE_DIR)
        told = None
        while not self.quitting:
            if self.cfg["check_updates"]:
                try:
                    self.update_info = updater.check(VERSION)
                    if self.update_info and self.update_info["version"] != told:
                        told = self.update_info["version"]
                        self.cmds.put("updatefound")
                except Exception as e:
                    log.warning("automatic update check failed: %s", e)
            self.update_wake.wait(24 * 3600)
            self.update_wake.clear()

    def ask(self, text, flags):
        """Message box in front of everything. Never call this on the main thread."""
        return ctypes.windll.user32.MessageBoxW(None, text, "Game Translate Overlay", flags | 0x10000 | 0x40000)

    def run_update(self):
        """Manual check. Installs only after the user says yes."""
        if not self.update_busy.acquire(blocking=False):
            return
        try:
            release = self.update_info = updater.check(VERSION)
            self.cmds.put("refresh")
            if not release:
                self.ask(f"You have the newest version ({VERSION}).", 0x40)
                return
            new = release["version"]
            if not updater.can_install(release):
                if self.ask(f"Version {new} is available. You have {VERSION}.\n\n"
                            "Open the download page?", 0x24) == 6:
                    os.startfile(updater.PAGE)
                return
            if self.ask(f"Version {new} is available. You have {VERSION}.\n\n"
                        "Download and install it now? The app will restart. Your settings are kept.", 0x24) != 6:
                return
            self.notify(f"Downloading version {new}...")
            updater.start_install(updater.download(release, UPDATE_DIR))
            self.cmds.put("quit")
        except updater.UpdateError as e:
            log.error("update: %s", e)
            self.ask(str(e), 0x30)
        except Exception as e:
            log.exception("update failed: %s", e)
            self.ask("Could not check for or download the update. Check your internet connection and try again.", 0x30)
        finally:
            self.update_busy.release()

    # ---------- ui pieces
    def build_overlay(self):
        self.text = ""  # as translated; place_overlay lays it out
        self.overlay = tk.Toplevel(self.root)
        self.overlay.overrideredirect(True)
        self.overlay.attributes("-topmost", True)
        self.overlay.attributes("-alpha", float(self.cfg["opacity"]))
        self.overlay.configure(bg=NAVY)
        self.stripe = tk.Frame(self.overlay, bg=MINT, width=3)
        self.stripe.pack(side="left", fill="y")
        self.label = tk.Label(self.overlay, text="", fg=WHITE, bg=NAVY, justify="left",
                              anchor="nw", font=("Segoe UI", int(self.cfg["font_size"])), padx=10, pady=7)
        self.label.pack(fill="both", expand=True)
        self.overlay.withdraw()
        self.overlay.update_idletasks()
        make_click_through(self.overlay)

    def notify(self, msg):
        try:
            self.tray.notify(msg, "Game Translate Overlay")
        except Exception:
            pass

    def record_hotkey(self, key):
        """Next key combination becomes the hotkey. Keys are kept from other programs meanwhile."""
        if self.recording:
            self.stop_recording()
        for h in getattr(self, "_hotkeys", []):  # the old hotkeys must not fire now
            keyboard.remove_hotkey(h)
        self._hotkeys = []
        self.recording = key
        recorder = HotkeyRecorder()

        def on_key(event):
            result = recorder.feed(event.event_type == "down", event.name, event.scan_code)
            if result:
                self.cmds.put(("bound", key, result))
            return False  # swallow the key
        self._record_hook = keyboard.hook(on_key, suppress=True)
        # A stuck hook would block the whole keyboard, so give up after a while
        self._record_timer = self.root.after(15000, lambda: self.cmds.put(("bound", key, "cancel")))

    def stop_recording(self):
        if not self.recording:
            return
        self.recording = None
        self.root.after_cancel(self._record_timer)
        try:
            self._record_hook()  # removes the hook
        except Exception as e:
            log.error("could not remove the recording hook: %s", e)
        self.register_hotkeys()

    def register_hotkeys(self):
        if self.recording:
            return
        for h in getattr(self, "_hotkeys", []):
            try:
                keyboard.remove_hotkey(h)
            except Exception:
                pass
        self._hotkeys = []
        for key, cmd in (("hotkey_toggle", "toggle"), ("hotkey_region", "region"), ("hotkey_reply", "reply")):
            try:
                self._hotkeys.append(keyboard.add_hotkey(self.cfg[key], lambda c=cmd: self.cmds.put(c)))
            except Exception as e:
                log.error("bad hotkey %s=%r: %s", key, self.cfg[key], e)
                self.notify(f"Invalid hotkey in settings: {key} = {self.cfg[key]}")

    def icon_image(self):
        return icon(24, self.enabled)  # Sight-only variant for the notification area

    def menu(self):
        put = lambda c: (lambda *_: self.cmds.put(c))

        def lang_menu(key, with_auto=False):
            def item(code, name):
                return pystray.MenuItem(name, put(("set", key, code)),
                                        checked=lambda _: self.cfg[key] == code, radio=True)
            items = [item("auto", "Auto-detect")] if with_auto else []
            items += [item(c, n) for c, n in LANGS[:len(COMMON)]]
            items.append(pystray.Menu.SEPARATOR)
            rest = LANGS[len(COMMON):]
            for i in range(0, len(rest), 25):  # alphabetical pages short enough for the screen
                page = rest[i:i + 25]
                items.append(pystray.MenuItem(
                    f"{page[0][1]} – {page[-1][1]}", pystray.Menu(*[item(c, n) for c, n in page]),
                    checked=lambda _, codes=frozenset(c for c, _ in page): self.cfg[key] in codes))
            return pystray.Menu(*items)

        def choice_menu(key, options):
            return pystray.Menu(*[
                pystray.MenuItem(label, put(("set", key, val)),
                                 checked=(lambda val: lambda _: self.cfg[key] == val)(val), radio=True)
                for val, label in options])

        engine_items = [
            pystray.MenuItem(name, put(("engine", eid)),
                             checked=(lambda eid: lambda _: eid in self.cfg["engines"])(eid))
            for eid, name, _ in engines.ENGINES]

        return pystray.Menu(
            pystray.MenuItem("Control panel…", put("panel")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda _: f"Show overlay ({self.cfg['hotkey_toggle']})", put("toggle"),
                             checked=lambda _: self.enabled, default=True),
            pystray.MenuItem(lambda _: f"Select chat area ({self.cfg['hotkey_region']})", put("region")),
            pystray.MenuItem(lambda _: f"Type a translated reply ({self.cfg['hotkey_reply']})", put("reply")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("My language (translate chat into)", lang_menu("target_lang")),
            pystray.MenuItem("Chat language", lang_menu("source_lang", with_auto=True)),
            pystray.MenuItem("Send my replies in", lang_menu("reply_lang")),
            pystray.MenuItem("Screen-reading (OCR) language", choice_menu(
                "ocr_lang", [("auto", "Auto")] + [(t, t) for t in self.ocr_langs])),
            pystray.MenuItem("Overlay position", choice_menu(
                "position", [("below", "Below chat"), ("above", "Above chat"),
                             ("right", "Right of chat"), ("over", "Cover chat")])),
            pystray.MenuItem("Translators (tried top to bottom)", pystray.Menu(*engine_items)),
            pystray.MenuItem(lambda _: f"Last used: {self.engine_used}", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Open settings file", put("config")),
            pystray.MenuItem("Reload settings file", put("reload")),
            pystray.MenuItem("Run self-test", put("selftest")),
            pystray.MenuItem("Test all translators", put("testengines")),
            pystray.MenuItem("Open log", put("log")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda _: f"Update to version {self.update_info['version']}…" if self.update_info
                             else "Check for updates…", put("update")),
            pystray.MenuItem("Check for updates automatically",
                             lambda *_: self.cmds.put(("set", "check_updates", not self.cfg["check_updates"])),
                             checked=lambda _: self.cfg["check_updates"]),
            pystray.MenuItem("Quit", put("quit")),
        )

    # ---------- main-thread command pump (tkinter must only be touched here)
    def pump(self):
        try:
            while True:
                self.handle(self.cmds.get_nowait())
                if self.quitting:
                    return
        except queue.Empty:
            pass
        except Exception as e:
            log.exception("command failed: %s", e)
        try:
            while True:
                lines = self.out.get_nowait()
                if self.enabled:
                    self.stripe.config(bg="#FEBC2E" if lines and lines[0].startswith("⚠") else MINT)
                    self.text = "\n".join(lines)
                    self.show_overlay()
        except queue.Empty:
            pass
        self.root.after(50, self.pump)

    def handle(self, cmd):
        log.info("command: %s", cmd)
        if cmd == "panel":
            if self.panel:
                self.panel.win.lift()
                self.panel.win.focus_force()
            elif not self.reply_win and not getattr(self, "sel_win", None):
                self.panel = Panel(self, VERSION)
        elif cmd in ("config", "log"):
            os.startfile(CFG_PATH if cmd == "config" else LOG_PATH)
        elif cmd == "update":
            threading.Thread(target=self.run_update, daemon=True).start()
        elif cmd in ("updatefound", "refresh"):
            self.tray.update_menu()
            if cmd == "updatefound":
                self.notify(f"Version {self.update_info['version']} is available. "
                            "Right-click the tray icon to update.")
        elif cmd == "toggle":
            self.toggle()
        elif cmd == "region":
            self.select_region()
        elif cmd == "reply":
            self.open_reply()
        elif cmd == "selftest":
            def run():
                ok, rep = self_test(self.cfg)
                ctypes.windll.user32.MessageBoxW(None, rep, "Game Translate Overlay self-test", 0x40 if ok else 0x30)
            threading.Thread(target=run, daemon=True).start()
        elif cmd == "testengines":
            self.notify("Testing all translators, this takes up to a minute...")
            def run():
                _, rep = test_engines(self.cfg)
                ctypes.windll.user32.MessageBoxW(None, rep, "Game Translate Overlay - translators", 0x40)
            threading.Thread(target=run, daemon=True).start()
        elif isinstance(cmd, tuple) and cmd[0] == "bind":
            self.record_hotkey(cmd[1])
        elif isinstance(cmd, tuple) and cmd[0] == "bound":
            self.stop_recording()
            key, value = cmd[1:]
            problem = value != "cancel" and check_hotkey(self.cfg, key, value)
            if problem:
                self.notify(problem)
            elif value != "cancel":
                self.cfg[key] = value
                self.apply_cfg()
                self.notify(f"{HOTKEYS[key]}: {value.upper()}")
        elif cmd == "reload":
            self.cfg = load_cfg()
            self.apply_cfg()
            self.notify("Settings reloaded.")
        elif cmd == "quit":
            self.quit()
        elif isinstance(cmd, tuple) and cmd[0] == "set":
            _, key, val = cmd
            self.cfg[key] = val
            self.apply_cfg()
            if key == "check_updates" and val:
                self.update_wake.set()  # check right away
        elif isinstance(cmd, tuple) and cmd[0] == "engine":
            eid, cur = cmd[1], self.cfg["engines"]
            if eid in cur:
                if len(cur) == 1:
                    self.notify("At least one translator must stay enabled.")
                    return
                cur.remove(eid)
            else:  # re-insert keeping the generosity order
                order = [e[0] for e in engines.ENGINES]
                cur.append(eid)
                cur.sort(key=order.index)
            self.apply_cfg()

        if self.panel:
            self.panel.render()

    def check_auto(self):
        """Auto-detect needs an enabled translator that can do it. If there is none, switch it
        off and tell the user. Returns the message, or None if all is well."""
        cfg = self.cfg
        usable = lambda src: any(engines.supports(e, src, cfg["target_lang"]) for e in cfg["engines"])
        if cfg["source_lang"] != "auto" or usable("auto"):
            return None
        # Best guess for the chat: the language the user replies in.
        mine = cfg["target_lang"]
        cfg["source_lang"] = next(c for c in (cfg["reply_lang"], "en", "es") if c != mine)
        names = dict(LANGS)
        chat = names[cfg["source_lang"]]
        msg = (f"None of the translators you have switched on can auto-detect the chat language "
               f"and translate it into {names[mine]}.\n\n"
               f"Auto-detect has been switched off and Chat language is now {chat}. "
               f"If the chat is in another language, change Chat language.\n\n"
               f"To use Auto-detect, switch on a translator that supports it, such as Google or Bing.")
        if not usable(cfg["source_lang"]):
            msg += f"\n\nThe translators switched on cannot translate {chat} into {names[mine]} either."
        log.warning("auto-detect switched off: no enabled translator supports it")
        threading.Thread(target=ctypes.windll.user32.MessageBoxW, daemon=True, args=(
            None, msg, "Game Translate Overlay", 0x30 | 0x10000 | 0x40000)).start()  # warning, front, topmost
        return msg

    def apply_cfg(self):
        self.check_auto()
        save_cfg(self.cfg)
        self.worker.reset()
        self.overlay.attributes("-alpha", float(self.cfg["opacity"]))
        self.label.config(font=("Segoe UI", int(self.cfg["font_size"])))
        self.register_hotkeys()
        self.place_overlay()
        self.tray.update_menu()

    def toggle(self):
        if not self.cfg["region"]:
            self.select_region(then_enable=True)
            return
        self.enabled = not self.enabled
        if self.enabled:
            self.worker.last_hash = None
            self.stripe.config(bg=MINT)
            self.text = ""  # hidden until the first text is found
            self.show_overlay()
        else:
            self.overlay.withdraw()
        self.tray.icon = self.icon_image()
        self.tray.update_menu()

    def show_overlay(self):
        """Shows the overlay while there is text, and hides it while there is none."""
        if self.enabled and self.text:
            self.place_overlay()
            self.overlay.deiconify()
            self.overlay.attributes("-topmost", True)
        else:
            self.overlay.withdraw()

    def place_overlay(self):
        if not self.cfg["region"]:
            return
        x, y, w, h = self.cfg["region"]
        w = max(w, 220)
        text, rtl = self.text, self.cfg["target_lang"] in RTL
        if rtl:
            text = rtl_layout(text, tkfont.Font(font=self.label["font"]).measure, w - 25)
        self.label.config(text=text, wraplength=w - 25, justify="right" if rtl else "left",
                          anchor="ne" if rtl else "nw")
        self.overlay.update_idletasks()
        ch = max(self.label.winfo_reqheight(), 30)
        pos = self.cfg["position"]
        # Covering the chat, the overlay would read its own text. Elsewhere it stays visible in
        # screenshots and streams.
        if not hide_from_capture(self.overlay, pos == "over") and pos == "over":
            pos = "below"
        if pos == "over":
            geo = (w, max(h, ch), x, y)
        elif pos == "above":
            geo = (w, ch, x, y - ch - 4)
        elif pos == "right":
            geo = (w, max(h, ch), x + self.cfg["region"][2] + 4, y)
        else:
            geo = (w, ch, x, y + h + 4)
        self.overlay.geometry("%dx%d%+d%+d" % geo)

    # ---------- region selection
    def select_region(self, then_enable=False):
        if getattr(self, "sel_win", None):
            return
        if self.panel:
            self.panel.close()
        was_on = self.enabled
        self.overlay.withdraw()
        u32 = ctypes.windll.user32
        game = u32.GetForegroundWindow()
        vx, vy, vw, vh = (u32.GetSystemMetrics(i) for i in (76, 77, 78, 79))  # whole virtual desktop
        sel = self.sel_win = tk.Toplevel(self.root)
        sel.overrideredirect(True)
        sel.geometry(f"{vw}x{vh}{vx:+d}{vy:+d}")
        sel.attributes("-topmost", True)
        sel.attributes("-alpha", 0.48)
        sel.configure(bg=NAVY, cursor="cross")
        c = tk.Canvas(sel, bg=NAVY, highlightthickness=0, cursor="cross")
        c.pack(fill="both", expand=True)
        cx, cy = -vx + u32.GetSystemMetrics(0) // 2, -vy + 60
        c.create_text(cx, cy-12, fill=MINT, font=("Segoe UI", 15, "bold"), text="Select chat area")
        c.create_text(cx, cy+21, fill=WHITE, font=("Segoe UI", 11),
                      text="Drag around the game chat     •     Esc to cancel")
        st = {}

        def finish(region):
            sel.destroy()
            self.sel_win = None
            if region:
                self.cfg["region"] = region
                save_cfg(self.cfg)
                self.worker.reset()
            if game:
                focus_window(game)
            if region and (then_enable or was_on):
                self.enabled = False
                self.toggle()
            elif was_on:
                self.show_overlay()

        def down(e):
            st["x"], st["y"] = e.x, e.y
            st["r"] = c.create_rectangle(e.x, e.y, e.x, e.y, outline=MINT, width=3)
            st["size"] = c.create_text(e.x, e.y, anchor="sw", fill=WHITE, font=("Segoe UI", 11, "bold"))

        def move(e):
            if "r" in st:
                c.coords(st["r"], st["x"], st["y"], e.x, e.y)
                c.coords(st["size"], min(st["x"], e.x), max(24, min(st["y"], e.y)-5))
                c.itemconfigure(st["size"], text=f'{abs(e.x-st["x"])} × {abs(e.y-st["y"])} px')

        def up(e):
            if "x" not in st:
                return
            x0, y0 = min(st["x"], e.x), min(st["y"], e.y)
            w, h = abs(e.x - st["x"]), abs(e.y - st["y"])
            finish([x0 + vx, y0 + vy, w, h] if w > 20 and h > 10 else None)

        c.bind("<ButtonPress-1>", down)
        c.bind("<B1-Motion>", move)
        c.bind("<ButtonRelease-1>", up)
        sel.bind("<Escape>", lambda _: finish(None))
        sel.update()
        focus_window(u32.GetParent(sel.winfo_id()))
        sel.focus_force()

    # ---------- reply box
    def open_reply(self):
        if self.reply_win:
            return
        if self.panel:
            self.panel.close()
        u32 = ctypes.windll.user32
        game = u32.GetForegroundWindow()
        owner = ctypes.c_ulong()
        u32.GetWindowThreadProcessId(game, ctypes.byref(owner))
        # Normally the box leaves the focus alone, so chat boxes and popups such as Windows Search
        # stay open, and key_capture brings the typing here.
        capture = None
        if game and owner.value != os.getpid() and not key_capture.needs_focus():
            capture = key_capture.KeyCapture(game)
        win = self.reply_win = tk.Toplevel(self.root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=NAVY, highlightthickness=1, highlightbackground="#394A60")
        sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
        width = min(sw-32, round(560 * win.winfo_fpixels("1i") / 96))
        name = dict(LANGS).get(self.cfg["reply_lang"], self.cfg["reply_lang"])
        bar = tk.Frame(win, bg=NAVY)
        bar.pack(fill="x", padx=13, pady=7)
        tk.Label(bar, text=f"Reply  →  {name}", bg=NAVY, fg=MINT,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Label(bar, text="Enter  Send     Esc  Cancel", bg=NAVY, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="right")
        e = tk.Entry(win, font=("Segoe UI", 14), bg=CARD, fg=WHITE, insertbackground=MINT,
                     relief="flat")
        e.pack(fill="x", padx=13, ipady=6, pady=(0, 12))
        win.update_idletasks()
        # Windows draws Search and Start above every normal window, so stay clear of them.
        kind = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(game, kind, 64)
        top = 12 if kind.value == "Windows.UI.Core.CoreWindow" else int(sh*0.7)
        win.geometry(f"{width}x{win.winfo_reqheight()}+{(sw-width)//2}+{top}")

        def close():
            if capture:
                capture.stop()
            win.destroy()
            self.reply_win = None
            if game and not capture:
                focus_window(game)

        def send(_=None):
            text = e.get().strip()
            close()
            if text:
                threading.Thread(target=self.send_reply, args=(text, game), daemon=True).start()

        e.bind("<Return>", send)
        e.bind("<Escape>", lambda _: close())

        def pump(away=0):
            while not capture.events.empty():
                event = capture.events.get()
                if event[0] == "enter":
                    return send()
                if event[0] == "escape":
                    return close()
                key_capture.apply(e, event)
            # the user went to another window: there is nothing left to reply to
            away = 0 if u32.GetForegroundWindow() == game else away + 1
            if away > 20:
                return close()
            win.after(15, pump, away)

        if capture:
            add_window_flags(win, 0x80 | 0x08000000)  # TOOLWINDOW | NOACTIVATE
            if capture.start():
                win.deiconify()
                e.event_generate("<FocusIn>")  # only draws the text cursor; the real focus stays put
                pump()
                return
            log.error("keyboard hook refused, the reply box will take the focus instead")
            capture = None
        win.deiconify()
        win.update()
        focus_window(u32.GetParent(win.winfo_id()))
        e.focus_force()

    def send_reply(self, text, game):
        src = self.cfg["target_lang"]  # you write in your own language
        try:
            out, name = engines.translate_chain([text], src, self.cfg["reply_lang"],
                                                self.cfg["engines"], log=log.info)
            msg = out[0] or text
            log.info("reply via %s: %r -> %r", name, text, msg)
        except Exception as ex:
            log.error("reply translation failed: %s", ex)
            self.notify("Could not translate your reply; nothing was sent.")
            return
        if game:
            focus_window(game)
        time.sleep(0.15)
        if game and ctypes.windll.user32.GetForegroundWindow() != game:
            log.error("reply not typed: the window it was meant for is no longer in front")
            self.notify("The window you were replying in was closed or changed; nothing was sent.")
            return
        if self.cfg["reply_chat_key"]:
            keyboard.press_and_release(self.cfg["reply_chat_key"])
            time.sleep(0.15)
        keyboard.write(msg, delay=0.005)
        if self.cfg["reply_send"]:
            time.sleep(0.05)
            keyboard.press_and_release("enter")

    # ---------- lifecycle
    def quit(self):
        self.quitting = True
        self.stop_recording()
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        self.tray.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def already_running():
    ctypes.windll.kernel32.CreateMutexW(None, False, f"Local\\{APP_NAME}_single_instance")
    return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def main():
    if "--selftest" in sys.argv:  # used by build checks; exit code 0 = pass
        ok, _ = self_test(load_cfg())
        sys.exit(0 if ok else 1)
    if "--test-engines" in sys.argv:
        n_ok, _ = test_engines(load_cfg())
        sys.exit(0 if n_ok else 1)
    if "--finish-update" in sys.argv:  # started by the previous version, see updater.py
        target, pid = sys.argv[sys.argv.index("--finish-update") + 1:][:2]
        try:
            updater.finish_install(target, int(pid), log)
        except updater.UpdateError as e:
            log.error("update: %s", e)
            ctypes.windll.user32.MessageBoxW(None, str(e), "Game Translate Overlay", 0x30)
        return
    if already_running():
        ctypes.windll.user32.MessageBoxW(None, "Game Translate Overlay is already running (see the tray).",
                                         "Game Translate Overlay", 0x40)
        return
    try:
        hello = None
        if "--updated" in sys.argv:
            hello = f"Updated to version {VERSION}."
        elif "--update-failed" in sys.argv:
            hello = f"The update could not be installed. You still have version {VERSION}."
        App(hello).run()
    except Exception as e:
        log.exception("fatal: %s", e)
        ctypes.windll.user32.MessageBoxW(None, f"Game Translate Overlay crashed:\n{e}\n\nLog: {LOG_PATH}",
                                         "Game Translate Overlay", 0x10)


if __name__ == "__main__":
    main()

"""Windows UI smoke checks. No global hotkeys, network, tray or game input."""
import copy
import queue
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from types import SimpleNamespace

import os
import tempfile

# Importing the application opens a log. Keep test logs away from the player profile.
with tempfile.TemporaryDirectory() as profile, patch.dict(os.environ, APPDATA=profile):
    import logging
    with patch.object(logging, "basicConfig"):
        import overlay
import key_capture
import panel


class UiTest(unittest.TestCase):
    def setUp(self):
        app = self.app = overlay.App.__new__(overlay.App)
        app.root = tk.Tk()
        app.root.withdraw()
        self.addCleanup(app.root.destroy)
        app.cfg = copy.deepcopy(overlay.DEFAULT_CFG)
        app.enabled = False
        app.panel = app.reply_win = app.recording = None
        app.engine_used = "-"
        app.update_info = None
        app.update_busy = overlay.threading.Lock()
        app.update_wake = overlay.threading.Event()
        app.ocr_langs = ["en-US", "ar-SA"]
        app.cmds, app.out, app.quitting = queue.Queue(), queue.Queue(), False
        app.tray = Mock()
        app.worker = Mock()
        app.notify = Mock()
        app.register_hotkeys = Mock()
        app.build_overlay()
        for target in ("overlay.save_cfg", "overlay.focus_window", "tkinter.Toplevel.focus_force",
                       "tkinter.Entry.focus_force", "tkinter.Toplevel.deiconify"):
            mock = patch(target)
            mock.start()
            self.addCleanup(mock.stop)

    def test_panel(self):
        app = self.app
        for scale in (1, 1.5):
            with patch.object(tk.Toplevel, "winfo_fpixels", return_value=96*scale):
                app.handle("panel")
            p = app.panel
            self.assertEqual(p.photo.width(), round(panel.WIDTH*scale))
            for i in range(4):
                p.activate(("page", i))
                for offset in range(0, p.maximum+1, 3):
                    p.scroll(3)
                p.scroll(1000)
                if i == 2:
                    self.assertIn(("engine", panel.engines.ENGINES[-1][0]), dict(p.art.hits).values())
            for key in panel.LABELS:
                p.navigate(key)
                p.scroll(1000)
                last = panel.options(app, key)[-1][0]
                self.assertIn(("set", key, last), dict(p.art.hits).values())
            p.navigate("reply_lang")
            p.query.set("Japanese")
            p.select_first(None)
            app.handle(app.cmds.get_nowait())
            self.assertEqual(app.cfg["reply_lang"], "ja")
            p.activate(("page", 1))
            before = app.cfg["reply_send"]
            p.activate(("flip", "reply_send"))
            app.handle(app.cmds.get_nowait())
            self.assertNotEqual(before, app.cfg["reply_send"])
            errors = []
            app.root.tk.createcommand("bgerror", lambda *a: errors.append(a))
            p.close()
            self.assertIsNone(app.panel)
            app.root.after(600, app.root.quit)  # longer than the panel's repeating timer
            app.root.mainloop()
            self.assertEqual(errors, [])

    def test_overlay(self):
        app = self.app
        app.cfg["region"] = [50, 70, 320, 80]
        shown = []
        with patch.object(app.overlay, "deiconify", lambda: shown.append(True)), \
                patch.object(app.overlay, "withdraw", lambda: shown.append(False)):
            app.toggle()
            self.assertEqual(shown, [False])  # on, but nothing to show yet
            for lines, visible in ((["Hello"], True), ([], False), (["Hi", "GG"], True)):
                app.out.put(lines)
                with patch.object(app.root, "after"):
                    app.pump()
                self.assertEqual(shown[-1], visible, lines)
            self.assertEqual(app.label["text"], "Hi\nGG")
            self.assertNotIn("\u2026", app.label["text"])
        for position, _ in panel.POSITIONS:
            app.handle(("set", "position", position))
        user = overlay.ctypes.windll.user32
        style = user.GetWindowLongW(user.GetParent(app.overlay.winfo_id()), -20)
        self.assertEqual(style & 0x080800A0, 0x080800A0)
        app.toggle()
        self.assertEqual(app.overlay.state(), "withdrawn")

    def test_numeric_controls(self):
        app = self.app
        app.handle("panel")
        p = app.panel
        p.activate(("page", 1))
        for key, (step, minimum, maximum) in panel.STEPS.items():
            app.cfg[key] = minimum
            p.scroll(0 if key in ("font_size", "opacity") else 3)
            actions = [action for _, action in p.art.hits if action[:2] == ("set", key)]
            self.assertEqual(len(actions), 1)
            self.assertAlmostEqual(actions[0][2], minimum+step)
            p.activate(actions[0])
            app.handle(app.cmds.get_nowait())
            self.assertAlmostEqual(app.cfg[key], minimum+step)
            if maximum is not None:
                app.cfg[key] = maximum
                p.render()
                self.assertNotIn(("set", key, maximum+step), dict(p.art.hits).values())
        p.close()

    def test_picker_and_reply(self):
        app = self.app
        app.cfg["region"] = [30, 40, 80, 90]
        bindings = {}

        def capture(widget, event, fn):
            bindings[event] = fn

        # Exercise Tk callbacks without mapping a fullscreen window or typing.
        with patch.object(key_capture, "needs_focus", return_value=True), patch.object(tk.Misc, "bind", capture), patch.object(tk.Misc, "update"), \
                patch.object(tk.Misc, "update_idletasks"), patch.object(overlay.threading, "Thread") as thread:
            app.select_region()
            bindings["<Escape>"](None)
            self.assertIsNone(app.sel_win)
            app.select_region()
            bindings["<ButtonPress-1>"](SimpleNamespace(x=12, y=20))
            bindings["<B1-Motion>"](SimpleNamespace(x=32, y=30))
            bindings["<ButtonRelease-1>"](SimpleNamespace(x=32, y=30))
            self.assertEqual(app.cfg["region"], [30, 40, 80, 90])
            for event in ("<Escape>", "<Return>"):
                app.open_reply()
                bindings[event](None)
                self.assertIsNone(app.reply_win)
            thread.assert_not_called()
            app.open_reply()
            entry = next(w for w in app.reply_win.winfo_children() if isinstance(w, tk.Entry))
            entry.insert(0, "hello")
            bindings["<Return>"](None)
            self.assertIsNone(app.reply_win)
            thread.return_value.start.assert_called_once()

    def test_auto_detect_needs_a_capable_translator(self):
        app, eng = self.app, panel.engines
        for eid, _, fn in eng.ENGINES:
            self.assertEqual(fn.auto_ok, "auto-detect" in eng.INFO[eid]["tags"], eid)
        app.cfg["engines"] = ["google", "lingvanex"]
        with patch.object(overlay.threading, "Thread") as box:
            app.handle(("set", "source_lang", "auto"))
            self.assertEqual(app.cfg["source_lang"], "auto")
            box.assert_not_called()
            app.handle(("engine", "google"))  # last one that can auto-detect
            self.assertEqual(app.cfg["source_lang"], app.cfg["reply_lang"])
            box.assert_called_once()
            app.handle(("set", "source_lang", "auto"))  # refused again
            self.assertEqual(app.cfg["source_lang"], app.cfg["reply_lang"])
            self.assertEqual(box.call_count, 2)
            # Yandex can auto-detect, but not into Arabic. Never pick the user's own language.
            app.cfg.update(engines=["yandex"], target_lang="ar", reply_lang="ar", source_lang="auto")
            self.assertIn("either", app.check_auto())
            self.assertEqual(app.cfg["source_lang"], "en")

    def test_key_capture(self):
        """Feeds keys to the hook's logic directly. No real hook is installed."""
        count = key_capture.user32.GetKeyboardLayoutList(0, None)
        layouts = (key_capture.ctypes.c_void_p * count)()
        key_capture.user32.GetKeyboardLayoutList(count, layouts)
        english = next((h for h in layouts if h and h & 0xFFFF == 0x409), None)
        if not english:
            self.skipTest("no US English keyboard layout")
        held = set()
        api = Mock(wraps=key_capture.user32)
        api.GetAsyncKeyState = lambda vk: -1 if vk in held else 0
        api.GetForegroundWindow = lambda: 7
        with patch.object(key_capture, "user32", api), patch.object(key_capture, "foreground_layout", lambda: english):
            k = key_capture.KeyCapture(7)
            entry = tk.Entry(self.app.root)

            def tap(vk):
                down = k.handle(vk, 0, True)
                self.assertEqual(k.handle(vk, 0, False), down)  # press and release go the same way
                while not k.events.empty():
                    event = k.events.get()
                    if event[0] not in ("enter", "escape"):
                        key_capture.apply(entry, event)
                return down

            k.already_down = {0x59}                   # Y of the hotkey is still held
            self.assertTrue(k.handle(0x59, 0, True))  # its auto-repeat is not typed
            self.assertFalse(k.handle(0x59, 0, False))  # other programs see it released
            for vk in (0x48, 0x49, 0x20, 0x59, 0x4F):
                self.assertTrue(tap(vk))
            self.assertEqual(entry.get(), "hi yo")
            held.add(key_capture.SHIFT)
            tap(0x41)
            tap(0x31)
            held.clear()
            self.assertEqual(entry.get(), "hi yoA!")
            held.add(key_capture.CTRL)
            tap(0x08)
            self.assertEqual(entry.get(), "hi ")
            tap(0x41)
            held.clear()
            tap(0x42)
            self.assertEqual(entry.get(), "b")        # typing replaces the selection
            tap(0x08)
            self.assertEqual(entry.get(), "")
            self.assertFalse(tap(key_capture.SHIFT))
            held.add(key_capture.ALT)
            self.assertFalse(tap(0x09))               # Alt+Tab
            held.clear()
            api.GetForegroundWindow = lambda: 8
            self.assertFalse(tap(0x41))               # another window is in front
            api.GetForegroundWindow = lambda: 7
            self.assertTrue(k.handle(0x0D, 0, True))
            self.assertFalse(k.active)
            self.assertFalse(k.handle(0x41, 0, True))  # typing works normally again
            self.assertTrue(k.handle(0x0D, 0, False))  # the release of Enter stays hidden

    def test_updates(self):
        app, up = self.app, overlay.updater
        release = {"version": "9.0.0", "url": up.DOWNLOADS + "x", "sha256": "0"}
        with patch.object(up, "check") as check, patch.object(up, "can_install", return_value=True), \
                patch.object(up, "download") as download, patch.object(up, "start_install") as install:
            app.ask = Mock(return_value=7)        # No
            check.return_value = None
            app.run_update()
            self.assertIn("newest", app.ask.call_args[0][0])
            check.return_value = release
            app.run_update()
            download.assert_not_called()
            download.side_effect = up.UpdateError("damaged")
            app.ask = Mock(return_value=6)        # Yes
            app.run_update()
            self.assertEqual(app.ask.call_args[0][0], "damaged")
            install.assert_not_called()
            download.side_effect = None
            while not app.cmds.empty():
                app.cmds.get()
            app.run_update()
            install.assert_called_once()
            self.assertEqual([app.cmds.get_nowait(), app.cmds.get_nowait()], ["refresh", "quit"])
        app.handle("updatefound")
        self.assertIn("9.0.0", app.notify.call_args[0][0])
        app.handle(("set", "check_updates", False))
        self.assertFalse(app.update_wake.is_set())
        app.handle(("set", "check_updates", True))
        self.assertTrue(app.update_wake.is_set())

    def test_panel_updates(self):
        app = self.app
        app.handle("panel")
        p = app.panel
        p.activate(("page", 3))
        manual, automatic = list(panel.rows(app, 3))[:2]
        self.assertEqual(manual[0], "Check for updates")
        self.assertIn(automatic[2], dict(p.art.hits).values())
        p.activate(automatic[2])
        self.assertEqual(app.cmds.get_nowait(), ("set", "check_updates", False))
        app.handle(("set", "check_updates", False))
        self.assertIn(manual[2], dict(p.art.hits).values())
        p.activate(manual[2])
        self.assertEqual(app.cmds.get_nowait(), "update")
        app.update_info = {"version": "9.0.0"}
        app.handle("updatefound")
        self.assertEqual(next(panel.rows(app, 3))[0], "Update to version 9.0.0")
        p.close()

    def test_cover_chat_does_not_read_itself(self):
        """Real screen, capture and OCR. Needs an unlocked desktop."""
        app = self.app
        game = tk.Toplevel(app.root)
        game.overrideredirect(True)
        game.attributes("-topmost", True)
        game.geometry("560x90+40+40")
        tk.Label(game, text="Hello friends, good luck", font=("Segoe UI", 20), bg="white", fg="black").pack(
            fill="both", expand=True)
        app.root.update()
        app.cfg.update(region=[40, 40, 560, 90], position="over", interval=0.2)
        app.enabled, app.quitting, app.out = True, False, queue.Queue()
        app.text = "\u2026"
        app.place_overlay()
        app.overlay.wm_deiconify()
        app.overlay.lift()
        app.root.update()
        seen = []

        def translate(lines, *args, **kwargs):
            seen.extend(lines)
            return ["\u0645\u0631\u062d\u0628\u0627 \u0623\u0635\u062f\u0642\u0627\u0621"] * len(lines), "fake"
        with patch.object(overlay.engines, "translate_chain", translate):
            worker = overlay.Worker(app)
            worker.start()
            end = overlay.time.time() + 4
            while overlay.time.time() < end:
                try:
                    app.text = "\n".join(app.out.get_nowait())
                    app.place_overlay()
                except queue.Empty:
                    pass
                app.root.update()
                overlay.time.sleep(0.02)
            app.quitting = True
            worker.join(5)
        self.assertEqual(seen, ["Hello friends, good luck"])
        self.assertTrue(app.overlay.winfo_viewable())

    def test_right_to_left_text(self):
        app = self.app
        arabic = ("\u0634\u063a\u0651\u0644 GameTranslateOverlay.exe. \u062a\u0638\u0647\u0631 "
                  "\u0623\u064a\u0642\u0648\u0646\u062a\u0647 (\u0642\u0631\u0628 \u0627\u0644\u0633\u0627\u0639\u0629).")
        app.cfg.update(region=[40, 40, 300, 90], target_lang="ar")
        app.text = arabic + "\nGG"
        app.place_overlay()
        *lines, last = app.label["text"].split("\n")
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(l[0] == "\u202b" and l[-1] == "\u202c" for l in lines))
        self.assertEqual(" ".join(l[1:-1] for l in lines), arabic)
        self.assertEqual(last, "GG")
        # Tk must not wrap any line again, or the rest of it would lose its direction
        self.assertEqual(app.label.winfo_reqheight(), tk.Label(
            app.overlay, text="x\n" * len(lines) + "x", font=app.label["font"], pady=7).winfo_reqheight())
        self.assertEqual(str(app.label["justify"]), "right")
        app.cfg["target_lang"] = "en"
        app.text = "Hello"
        app.place_overlay()
        self.assertEqual((app.label["text"], str(app.label["justify"])), ("Hello", "left"))

    def test_cover_chat_without_capture_support(self):
        app = self.app
        app.cfg.update(region=[40, 40, 560, 90], position="over")
        with patch.object(overlay, "hide_from_capture", return_value=False):
            app.place_overlay()
        app.root.update_idletasks()
        self.assertGreaterEqual(int(app.overlay.geometry().split("+")[2]), 130)

    def test_hotkey_recorder(self):
        def record(*events):
            rec = overlay.HotkeyRecorder()
            return [r for r in (rec.feed(*e) for e in events) if r]
        self.assertEqual(record((True, "left ctrl"), (True, "shift"), (True, "K")), ["ctrl+shift+k"])
        self.assertEqual(record((True, "alt"), (False, "alt"), (True, "f8")), ["f8"])
        self.assertEqual(record((True, "shift"), (True, "!", 2)), ["shift+1"])
        self.assertEqual(record((True, "esc")), ["cancel"])
        self.assertEqual(record((True, "ctrl"), (True, "esc")), ["ctrl+esc"])
        cfg = overlay.DEFAULT_CFG
        self.assertIsNone(overlay.check_hotkey(cfg, "hotkey_toggle", "f8"))
        self.assertIsNone(overlay.check_hotkey(cfg, "hotkey_toggle", "ctrl+t"))
        self.assertIn("type", overlay.check_hotkey(cfg, "hotkey_toggle", "k"))
        self.assertIn("type", overlay.check_hotkey(cfg, "hotkey_toggle", "space"))
        self.assertIn("already used", overlay.check_hotkey(cfg, "hotkey_toggle", "ctrl+shift+r"))
        self.assertIsNone(overlay.check_hotkey(cfg, "hotkey_toggle", "ctrl+shift+t"))

    def test_change_hotkey(self):
        app = self.app
        app.handle("panel")
        app.panel.activate(("page", 3))
        bind = ("bind", "hotkey_reply")
        for _ in range(app.panel.maximum + 1):  # every row can be reached by scrolling
            if bind in dict(app.panel.art.hits).values():
                break
            app.panel.scroll(1)
        self.assertIn(bind, dict(app.panel.art.hits).values())
        app.panel.activate(bind)
        hooks = []
        with patch.object(overlay.keyboard, "hook", lambda f, suppress: hooks.append(f) or Mock()), \
                patch.object(overlay.keyboard, "remove_hotkey"):
            app.handle(app.cmds.get_nowait())
        self.assertEqual(app.recording, "hotkey_reply")
        self.assertIn("Press the new keys", str(list(panel.rows(app, 3))))
        event = lambda down, name: SimpleNamespace(event_type="down" if down else "up", name=name, scan_code=None)
        self.assertFalse(hooks[0](event(True, "ctrl")))  # swallowed
        hooks[0](event(True, "f9"))
        app.handle(app.cmds.get_nowait())
        self.assertEqual((app.recording, app.cfg["hotkey_reply"]), (None, "ctrl+f9"))
        app.register_hotkeys.assert_called()
        # a clash is refused and the old hotkey stays
        with patch.object(overlay.keyboard, "hook", lambda f, suppress: hooks.append(f) or Mock()), \
                patch.object(overlay.keyboard, "remove_hotkey"):
            app.handle(("bind", "hotkey_toggle"))
        hooks[-1](event(True, "ctrl")), hooks[-1](event(True, "f9"))
        app.handle(app.cmds.get_nowait())
        self.assertEqual(app.cfg["hotkey_toggle"], "ctrl+shift+t")
        self.assertIn("already used", app.notify.call_args[0][0])
        # closing the panel while recording cancels
        with patch.object(overlay.keyboard, "hook", return_value=Mock()), patch.object(overlay.keyboard, "remove_hotkey"):
            app.handle(("bind", "hotkey_region"))
        app.panel.close()
        app.handle(app.cmds.get_nowait())
        self.assertIsNone(app.recording)
        self.assertEqual(app.cfg["hotkey_region"], "ctrl+shift+r")

    def test_provider_icons(self):
        from provider_icons import provider_icon
        for eid, _, _ in panel.engines.ENGINES:
            self.assertEqual(provider_icon(eid, 40).size, (40, 40), eid)
        self.assertIsNone(provider_icon("missing"))
        art = panel.Artwork(2, 578, None)
        with patch.object(panel, "provider_icon", wraps=provider_icon) as load:
            for row in panel.rows(self.app, 2):
                art.row(240, *row)
                load.assert_called_with(row[2][1], art.p(22))
        with patch.object(panel, "provider_icon", return_value=None):
            art.row(240, "Missing", "", ("engine", "missing"), None, False)
            self.assertIn(("engine", "missing"), dict(art.hits).values())

    def test_failures(self):
        app = self.app
        app.cfg["engines"] = ["google"]
        app.handle(("engine", "google"))
        self.assertEqual(app.cfg["engines"], ["google"])
        app.notify.assert_called_once()
        with patch.object(overlay.engines, "translate_chain", side_effect=RuntimeError("offline")), \
                patch.object(overlay, "keyboard") as keys:
            app.send_reply("test", None)
            self.assertFalse(keys.mock_calls)
            worker = overlay.Worker(app)
            self.assertEqual(worker.translate(["chat"]), ["⚠ chat"])
            worker.loop.close()


if __name__ == "__main__":
    unittest.main()

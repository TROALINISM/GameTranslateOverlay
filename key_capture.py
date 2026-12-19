"""Types into our reply box while another window keeps the focus.

Popups such as Windows Search close as soon as they lose focus, so the reply box never takes it.
A low-level keyboard hook diverts the keys instead. Windows only calls the hook on the thread that
installed it, and drops hooks that answer slowly, so the hook just queues events for the Tk thread.
"""
import ctypes
from ctypes import wintypes as w
import queue
import threading
import time
import unicodedata

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, w.WPARAM, w.LPARAM)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", w.DWORD), ("scanCode", w.DWORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, w.HINSTANCE, w.DWORD]
user32.SetWindowsHookExW.restype = w.HHOOK
user32.CallNextHookEx.argtypes = [w.HHOOK, ctypes.c_int, w.WPARAM, w.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [w.HHOOK]
user32.GetForegroundWindow.restype = w.HWND
user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
user32.GetKeyboardLayout.argtypes = [w.DWORD]
user32.GetKeyboardLayout.restype = ctypes.c_void_p
user32.ToUnicodeEx.argtypes = [w.UINT, w.UINT, ctypes.c_char_p, w.LPWSTR, ctypes.c_int, w.UINT, ctypes.c_void_p]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetKeyState.restype = ctypes.c_short
kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]
kernel32.GetModuleHandleW.restype = w.HMODULE

SHIFT, CTRL, ALT, CAPS = 0x10, 0x11, 0x12, 0x14
# Shift, Ctrl, Alt (plain, left and right), Win, Caps/Num/Scroll Lock, volume and media keys
PASS = {SHIFT, CTRL, ALT, CAPS, 0x5B, 0x5C, 0x90, 0x91, *range(0xA0, 0xA6), *range(0xAD, 0xB8)}
NAMED = {0x0D: "enter", 0x1B: "escape", 0x08: "backspace", 0x2E: "delete",
         0x25: "left", 0x27: "right", 0x24: "home", 0x23: "end"}
CTRL_KEYS = {0x41: "select_all", 0x43: "copy", 0x56: "paste", 0x58: "cut"}
DEAD = dict(zip("´`^¨~°¸ˇ˘˙˝˛", "\u0301\u0300\u0302\u0308\u0303\u030a\u0327\u030c\u0306\u0307\u030b\u0328"))
DEAD["'"], DEAD['"'] = "\u0301", "\u0308"
IME_LANGUAGES = {0x04, 0x11, 0x12}  # Chinese, Japanese, Korean


def foreground_layout():
    return user32.GetKeyboardLayout(user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)) or 0


def needs_focus():
    """Chinese, Japanese and Korean are composed by Windows inside the focused text box."""
    return (foreground_layout() & 0x3FF) in IME_LANGUAGES


class KeyCapture:
    """events receives ("char", text), ("enter"|"escape"|..., shift, ctrl) and so on."""

    def __init__(self, target):
        self.target = target          # window that keeps the focus
        self.events = queue.SimpleQueue()
        self.active = True
        self.swallowed = set()        # keys whose press we hid: hide the release too
        self.already_down = set()     # the hotkey itself: its release must reach other programs
        self.dead = None
        self.caps = False
        self.ok = False
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        """False if Windows refused the hook."""
        self.thread.start()
        self.ready.wait(2)
        return self.ok

    def stop(self):
        self.active = False           # the thread ends once swallowed keys are released

    # everything below runs on the hook thread
    def _run(self):
        self.already_down = {vk for vk in range(8, 255) if vk not in PASS and user32.GetAsyncKeyState(vk) < 0}
        self.caps = bool(user32.GetKeyState(CAPS) & 1)
        proc = HOOKPROC(self._proc)
        hook = user32.SetWindowsHookExW(13, proc, kernel32.GetModuleHandleW(None), 0)
        self.ok = bool(hook)
        self.ready.set()
        if not hook:
            return
        msg, deadline = w.MSG(), None
        try:
            while True:
                while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    pass
                if not self.active:
                    deadline = deadline or time.monotonic() + 1.5
                    if not self.swallowed or time.monotonic() > deadline:
                        return
                user32.MsgWaitForMultipleObjects(0, None, False, 30, 0x04FF)
        finally:
            user32.UnhookWindowsHookEx(hook)

    def _proc(self, code, wparam, lparam):
        try:
            if code == 0:
                k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if self.handle(k.vkCode, k.scanCode, wparam in (0x100, 0x104)):
                    return 1
        except Exception:
            self.active = False       # never leave the keyboard blocked
        return user32.CallNextHookEx(None, code, wparam, lparam)

    def handle(self, vk, scan, down):
        """True = hide this key from every other program."""
        if not down:
            self.already_down.discard(vk)
            if vk in self.swallowed:
                self.swallowed.discard(vk)
                return True
            return False
        if vk == CAPS:
            self.caps = not self.caps
        if not self.active or vk in PASS or user32.GetForegroundWindow() != self.target:
            return False
        held = lambda key: user32.GetAsyncKeyState(key) < 0
        shift, ctrl, alt = held(SHIFT), held(CTRL), held(ALT)
        if held(0x5B) or held(0x5C) or (alt and not ctrl):
            return False              # Win+Space, Alt+Tab and friends keep working
        if vk in self.already_down:
            return True               # auto-repeat of the hotkey
        self.swallowed.add(vk)
        if vk in NAMED:
            self.dead = None
            name = NAMED[vk]
            self.events.put((name, shift, ctrl))
            if name in ("enter", "escape"):
                self.active = False
        elif ctrl and not alt:
            if vk in CTRL_KEYS:
                self.events.put((CTRL_KEYS[vk], shift, ctrl))
        elif vk == 0xE7:              # text sent by the emoji panel or touch keyboard
            self.events.put(("char", chr(scan)))
        else:
            self._text(vk, scan, shift, ctrl, alt)
        return True

    def _text(self, vk, scan, shift, ctrl, alt):
        state = bytearray(256)
        for key, on in ((SHIFT, shift), (CTRL, ctrl), (ALT, alt)):
            state[key] = 0x80 if on else 0
        state[CAPS] = int(self.caps)
        buf = ctypes.create_unicode_buffer(9)
        # flag 4: do not disturb the accent state of the program that has the focus
        n = user32.ToUnicodeEx(vk, scan, bytes(state), buf, 8, 4, foreground_layout())
        if n < 0:
            self.dead = buf[0]
            return
        text = "".join(c for c in buf[:n] if c.isprintable()) if n else ""
        if not text:
            return
        if self.dead:
            joined = unicodedata.normalize("NFC", text + DEAD.get(self.dead, ""))
            text = self.dead if text == " " else joined if len(joined) == 1 and joined != text else self.dead + text
            self.dead = None
        self.events.put(("char", text))


def apply(entry, event):
    """Performs one captured event on a tkinter Entry."""
    name = event[0]
    selected = entry.selection_present()
    if name == "char":
        if selected:
            entry.delete("sel.first", "sel.last")
        entry.insert("insert", event[1])
    elif name in ("backspace", "delete"):
        pos = entry.index("insert")
        if selected:
            entry.delete("sel.first", "sel.last")
        elif name == "delete":
            entry.delete(pos, "end" if event[2] else pos + 1)
        elif pos:
            start = entry.get()[:pos].rstrip().rfind(" ") + 1 if event[2] else pos - 1
            entry.delete(start, pos)
    elif name in ("left", "right", "home", "end"):
        key = {"left": "PrevWord" if event[2] else "PrevChar", "right": "NextWord" if event[2] else "NextChar",
               "home": "LineStart", "end": "LineEnd"}[name]
        entry.event_generate(f"<<{'Select' if event[1] else ''}{key}>>")
    elif name == "select_all":
        entry.selection_range(0, "end")
        entry.icursor("end")
    elif name in ("copy", "cut"):
        if selected:
            text = entry.selection_get()
            entry.clipboard_clear()
            entry.clipboard_append(text)
            if name == "cut":
                entry.delete("sel.first", "sel.last")
    elif name == "paste":
        try:
            text = " ".join(entry.clipboard_get().split())
        except Exception:
            return                    # clipboard holds no text
        apply(entry, ("char", text))
    entry.xview("insert") if entry.index("insert") < entry.index("@0") else None
    if entry.index("insert") == entry.index("end"):
        entry.xview_moveto(1)

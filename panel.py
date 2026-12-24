"""On-demand tray panel. Artwork uses logical pixels, input runs on the Tk thread."""
from functools import lru_cache
import math
import time
import tkinter as tk

from PIL import Image, ImageDraw, ImageFont, ImageTk

import engines
from branding import icon, MINT, NAVY, WHITE
from languages import LANGS

HOTKEYS = {"hotkey_toggle": "Show / hide translation", "hotkey_region": "Select chat area",
           "hotkey_reply": "Type a translated reply"}
from provider_icons import provider_icon

WIDTH = 416
CARD = "#1D2532"
EDGE = "#2C3646"
MUTED = "#AAB7CA"
HOVER = "#2B384B"
KEY = "#010203"
PAGES = [("Languages", "\ue774"), ("Overlay", "\ue7f4"),
         ("Translators", "\ue8fd"), ("Tools", "\ue90f")]
POSITIONS = [("below", "Below chat"), ("above", "Above chat"),
             ("right", "Right of chat"), ("over", "Cover chat")]
LABELS = {"source_lang": "Chat language", "target_lang": "My language",
          "reply_lang": "Send replies in", "ocr_lang": "Screen reading (OCR)",
          "position": "Overlay position"}
STEPS = {"font_size": (1, 1, None), "opacity": (0.05, 0, 1),
         "max_lines": (1, 1, None), "interval": (0.1, 0.2, None)}


def options(app, key):
    if key == "position":
        return POSITIONS
    if key == "ocr_lang":
        return [("auto", "Auto")] + [(t, t) for t in app.ocr_langs]
    return ([("auto", "Auto-detect")] if key == "source_lang" else []) + list(LANGS)


@lru_cache(maxsize=80)
def font(face, size):
    return ImageFont.truetype(face + ".ttf", size)


@lru_cache(maxsize=2)
def backdrop(enabled):
    # Two low, overlapping washes behind the crosshair and language pair.
    im = Image.new("RGB", (WIDTH, 184), NAVY)
    pixels = im.load()
    for y in range(184):
        for x in range(WIDTH):
            a = math.exp(-((x-324)/128)**2 - ((y-99)/49)**2)
            b = math.exp(-((x-115)/159)**2 - ((y-124)/36)**2)
            r, g, blue = (0, 89, 72) if enabled else (27, 48, 88)
            pixels[x, y] = (9+int(a*r+20*b), 15+int(a*g+22*b), 25+int(a*blue+56*b))
    return im


@lru_cache(maxsize=4)
def panel_icon(size, active):
    # The same supersampled artwork is reused during hover and switch animation.
    return icon(size, active)


class Artwork:
    """Render a frame and collect the matching logical hit rectangles."""
    def __init__(self, scale, height, hover):
        self.scale = scale
        self.hover = hover
        self.hits = []
        self.image = Image.new("RGB", (self.p(WIDTH), self.p(height)), KEY)
        self.draw = ImageDraw.Draw(self.image)
        self.box((0, 0, WIDTH-1, height-1), NAVY, 14, EDGE)

    def p(self, n):
        return round(n * self.scale)

    def coords(self, values):
        return tuple(map(self.p, values))

    def box(self, rect, fill, radius=8, edge=None):
        self.draw.rounded_rectangle(self.coords(rect), self.p(radius), fill, edge, self.p(1))

    def text(self, x, y, value, size=13, color=WHITE, face="segoeui", anchor="lm", limit=None):
        f = font(face, self.p(size))
        if limit and f.getlength(value) > self.p(limit):
            while value and f.getlength(value + "…") > self.p(limit):
                value = value[:-1]
            value += "…"
        self.draw.text(self.coords((x, y)), value, color, font=f, anchor=anchor)

    def glyph(self, x, y, value, color=MUTED, size=16):
        self.text(x, y, value, size, color, "segmdl2", "mm")

    def hit(self, rect, action):
        self.hits.append((rect, action))
        return self.hover == action

    def header(self, app, version):
        cfg = app.cfg
        on = app.enabled
        self.image.paste(backdrop(on).resize(self.coords((412, 178))), self.coords((2, 12)))
        self.draw.polygon(self.coords((2, 14, 13, 2, 302, 2, 271, 49, 263, 53, 2, 53)), "#101824")
        self.draw.line(self.coords((2, 53, 263, 53, 271, 49, 302, 2)), EDGE, self.p(1))
        mark = panel_icon(self.p(34), on)
        self.image.paste(mark, self.coords((18, 11)), mark)
        self.text(62, 27, "Game Translate", 18, face="seguisb")
        self.text(205, 29, "v" + version, 11, MUTED)
        close = self.hit((368, 4, 412, 48), "close")
        self.box((374, 11, 404, 41), HOVER if close else CARD, 15)
        self.glyph(389, 26, "\ue711", WHITE, 12)
        self.box((20, 69, 65, 90), MINT if on else "#394454", 11)
        self.text(42, 79, "ON" if on else "OFF", 11, NAVY if on else WHITE, "segoeuib", "mm")
        self.text(76, 79, cfg["hotkey_toggle"].upper(), 11, MUTED, "seguisb", limit=201)
        src = dict(LANGS).get(cfg["source_lang"], "Auto")
        split = min(148, 22 + font("seguisb", self.p(21)).getlength(src)/self.scale)
        for key, left, right, face in [("source_lang", 20, split, "seguisb"),
                                       ("target_lang", split+36, 304, "segoeuil")]:
            name = dict(LANGS).get(cfg[key], "Auto")
            hot = self.hit((left-4, 97, right, 138), ("choose", key))
            self.text(left, 116, name, 21, MINT if hot else WHITE, face, limit=right-left)
        self.glyph(split+17, 118, "\ue72a", MINT)
        hot = self.hit((314, 58, 398, 142), "toggle")
        self.box((315, 59, 397, 141), None, 41, MINT if hot or on else "#60799A")
        self.box((321, 65, 391, 135), MINT if on or hot else WHITE, 35)
        self.glyph(356, 100, "\ue7e8", NAVY, 31)
        hot = self.hit((12, 144, 234, 182), "region")
        self.glyph(29, 162, "\ue740", MINT if hot else MUTED)
        area = cfg["region"]
        label = f"Chat area   {area[2]} × {area[3]}" if area else "Select chat area"
        self.text(47, 161, label + "   ›", 13, MINT if hot else WHITE)
        self.text(396, 161, "Last used   " + app.engine_used, 12, MUTED, anchor="rm", limit=166)
        self.draw.line(self.coords((1, 189, 119, 189, 139, 176, 414, 176)), EDGE, self.p(1))

    def rail(self, page):
        for i, (_, symbol) in enumerate(PAGES):
            y = 215 + i*51
            hot = self.hit((9, y-21, 56, y+21), ("page", i))
            self.box((14, y-18, 50, y+18), WHITE if page == i else HOVER if hot else CARD, 18)
            self.glyph(32, y, symbol, NAVY if page == i else WHITE if hot else MUTED, 17)

    def row(self, y, name, detail, action, symbol, checked=None):
        stepper = action[0] == "adjust"
        hot = not stepper and self.hit((66, y, 397, y+62), action)
        self.box((66, y, 397, y+62), HOVER if hot else CARD, 10, EDGE)
        if action[0] == "engine":
            mark = provider_icon(action[1], self.p(22))
            self.box((76, y+17, 104, y+45), "#FFFFFF", 7)
            if mark is not None:
                self.image.paste(mark, self.coords((79, y+20)), mark)
            else:
                self.text(90, y+31, name[:1].upper(), 16, NAVY, "segoeuib", "mm")
        else:
            self.glyph(90, y+22, symbol, MINT if hot else WHITE)
        self.text(110, y+20, name, 13, face="seguisb", limit=218)
        self.text(110, y+42, detail, 12, MUTED, limit=222)
        if stepper:
            key, value = action[1:]
            step, low, high = STEPS[key]
            for x, direction, glyph in [(323, -1, "\ue738"), (368, 1, "\ue710")]:
                change = round(value+direction*step, 6)
                change = max(low, change) if high is None else min(high, max(low, change))
                enabled = change != value
                hover = enabled and self.hit((x-20, y+10, x+20, y+52), ("set", key, change))
                self.box((x-16, y+15, x+16, y+47), HOVER if hover else NAVY, 16)
                self.glyph(x, y+31, glyph, MINT if enabled else EDGE, 13)
        elif checked is None:
            self.glyph(366, y+31, "\ue76c", WHITE if hot else MUTED, 13)
        else:
            track = tuple(round(a+(b-a)*checked) for a, b in zip((246, 250, 255), (23, 233, 173)))
            self.box((342, y+20, 382, y+42), track, 11)
            x = 344 + 18*checked
            self.box((x, y+22, x+18, y+40), "#18222F", 9)

def rows(app, page):
    cfg = app.cfg
    if page == 0:
        for key, symbol in zip(list(LABELS)[:4], ("\ue8bd", "\ue77b", "\ue724", "\ue722")):
            yield LABELS[key], dict(options(app, key)).get(cfg[key], cfg[key]), ("choose", key), symbol
    elif page == 1:
        yield "Overlay position", dict(POSITIONS).get(cfg["position"], cfg["position"]), ("choose", "position"), "\ue7f4"
        yield "Select chat area", cfg["hotkey_region"].upper(), "region", "\ue740"
        yield "Text size", f"{cfg['font_size']} pt", ("adjust", "font_size", cfg["font_size"]), "\ue8d2"
        yield "Overlay opacity", f"{cfg['opacity']*100:g}%", ("adjust", "opacity", cfg["opacity"]), "\ue793"
        yield "Chat lines", str(cfg["max_lines"]), ("adjust", "max_lines", cfg["max_lines"]), "\ue8fd"
        interval = max(0.2, cfg["interval"])
        yield "Read interval", f"{interval:g} seconds", ("adjust", "interval", interval), "\ue823"
        yield "Show overlay at launch", "Requires a selected chat area", ("flip", "start_visible"), "\ue7e8", cfg["start_visible"]
        yield "Send reply automatically", "Press Enter after typing", ("flip", "reply_send"), "\ue724", cfg["reply_send"]
    elif page == 2:
        for eid, name, _ in engines.ENGINES:
            info = engines.INFO[eid]
            yield (name, f"Benchmark   •   Tier {info['tier']}    /    {info['score']} points",
                   ("engine", eid), None, eid in cfg["engines"])
    else:
        release = app.update_info
        title = f"Update to version {release['version']}" if release else "Check for updates"
        yield title, "Check the latest GitHub release", "update", "\ue895"
        yield ("Check for updates automatically", "At startup and daily • Notify only",
               ("flip", "check_updates"), "\ue823", cfg["check_updates"])
        for key, label in HOTKEYS.items():
            waiting = app.recording == key
            yield (label, "Press the new keys    •    Esc cancels" if waiting else cfg[key].upper() + "    •    Click to change",
                   ("bind", key), "\ue765" if not waiting else "\ue7c8")
        yield "Open settings file", "Edit config.json", "config", "\ue713"
        yield "Reload settings file", "Apply manual edits", "reload", "\ue72c"
        yield "Run self-test", "Check OCR and translation", "selftest", "\ue73e"
        yield "Test all translators", "May take up to a minute", "testengines", "\ue9d9"
        yield "Open log", "View log.txt", "log", "\ue8a5"


class Panel:
    def __init__(self, app, version):
        self.app, self.version = app, version
        self.win = w = tk.Toplevel(app.root)
        w.withdraw()
        w.title("Game Translate Overlay")
        w.overrideredirect(True)
        w.attributes("-transparentcolor", KEY)
        self.scale = max(1, w.winfo_fpixels("1i") / 96)
        self.height = max(440, min(578, int((w.winfo_screenheight()-64)/self.scale)))
        width, height = round(WIDTH*self.scale), round(self.height*self.scale)
        w.geometry(f"{width}x{height}+{(w.winfo_screenwidth()-width)//2}+{max(0,(w.winfo_screenheight()-height)//2)}")
        self.canvas = tk.Canvas(w, highlightthickness=0, bg=NAVY)
        self.canvas.pack(fill="both", expand=True)
        self.item = self.canvas.create_image(0, 0, anchor="nw")
        self.query = tk.StringVar(w)
        self.search = tk.Entry(w, bg=CARD, fg=WHITE, insertbackground=MINT,
                               font=("Segoe UI", -round(14*self.scale)), relief="flat",
                               textvariable=self.query, highlightthickness=0)
        self.query.trace_add("write", self.filter)
        self.page = self.offset = 0
        self.choice = self.hover = self.drag = None
        self.switches = {}
        self.animation = None
        self.pressed = None
        self.canvas.bind("<Motion>", self.motion)
        self.canvas.bind("<Button-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        w.bind("<Escape>", lambda _: self.navigate() if self.choice else self.close())
        w.bind("<MouseWheel>", lambda e: self.scroll(-1 if e.delta > 0 else 1))
        w.bind("<Up>", lambda _: self.scroll(-1))
        w.bind("<Down>", lambda _: self.scroll(1))
        w.bind("<Return>", self.select_first)
        w.bind("<Tab>", lambda e: self.cycle(-1 if e.state & 1 else 1))
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.render()
        w.deiconify()
        w.lift()
        w.focus_force()
        self.poll()

    def close(self):
        if self.animation:
            self.win.after_cancel(self.animation)
        self.win.after_cancel(self.poll_id)  # or Tk reports an error once the window is gone
        if self.app.recording:  # nothing left on screen to say what the keys are for
            self.app.cmds.put(("bound", self.app.recording, "cancel"))
        self.app.panel = None
        self.win.destroy()

    def poll(self):
        if self.last != self.app.engine_used:
            self.render()
        self.poll_id = self.win.after(400, self.poll)

    def filter(self, *_):
        self.hover = None
        self.offset = 0
        self.render()

    def navigate(self, choice=None):
        self.choice = choice
        self.hover = None
        self.search.place_forget()
        self.query.set("")
        if choice:
            self.search.place(x=round(104*self.scale), y=round(247*self.scale),
                              width=round(274*self.scale), height=round(26*self.scale))
            self.search.focus_set()
        else:
            self.canvas.focus_set()

    def animate(self):
        self.animation = None
        self.render()

    def switch_value(self, action, value):
        now = time.monotonic()
        old, goal, start = self.switches.get(action, (value, value, now))
        if goal != value:
            old, goal, start = goal, value, now
        self.switches[action] = old, goal, start
        progress = min(1, (now-start)/0.15)
        if old != goal and progress < 1 and not self.animation:
            self.animation = self.win.after(16, self.animate)
        return old + (goal-old)*progress

    def render(self):
        a = self.art = Artwork(2, self.height, self.hover)
        self.last = self.app.engine_used
        a.header(self.app, self.version)
        a.rail(self.page)
        if self.choice:
            hot = a.hit((66, 191, 395, 235), "back")
            a.glyph(83, 215, "\ue72b", MINT if hot else WHITE)
            a.text(105, 214, LABELS[self.choice], 17, face="seguisb")
            a.box((66, 240, 396, 280), CARD, 9, EDGE)
            a.glyph(86, 260, "\ue721")
            query = self.query.get().strip().casefold()
            items = [(k, v) for k, v in options(self.app, self.choice)
                     if query in f"{k} {v}".casefold()]
            start, step = 288, 38
        else:
            a.text(67, 214, PAGES[self.page][0], 18, face="seguisb")
            items = list(rows(self.app, self.page))
            if self.page == 2:
                a.text(397, 215, "Tried top to bottom", 12, MUTED, anchor="rm")
            start, step = 240, 72
        end = self.height-43
        count = max(1, (end-start+(0 if self.choice else 10))//step)
        self.maximum = max(0, len(items)-count)
        self.offset = min(self.offset, self.maximum)
        if not items:
            a.text(78, 310, "No matches", 14, MUTED)
        for i, row in enumerate(items[self.offset:self.offset+count]):
            y = start + i*step
            if self.choice:
                code, name = row
                hot = a.hit((66, y, 397, y+37), ("set", self.choice, code))
                selected = self.app.cfg[self.choice] == code
                if hot or selected:
                    a.box((66, y, 397, y+36), HOVER if hot else CARD)
                a.text(78, y+18, name, 14, MINT if selected else WHITE, limit=275)
                if selected:
                    a.glyph(373, y+18, "\ue73e", MINT)
            else:
                if len(row) == 5:
                    row = (*row[:4], self.switch_value(row[2], row[4]))
                a.row(y, *row)
        if self.maximum:
            length = end-start
            thumb = max(22, length*count/len(items))
            self.track = start, length-thumb, thumb
            top = start + (length-thumb)*self.offset/self.maximum
            a.box((403, start, 407, end), CARD, 2)
            a.box((403, top, 407, top+thumb), MUTED, 2)
            a.hit((398, start, 414, end), "scroll")
        a.draw.line(a.coords((18, end+5, 398, end+5)), EDGE, a.p(1))
        a.glyph(28, end+23, "\ue765", MINT)
        a.text(49, end+23, "Reply    " + self.app.cfg["hotkey_reply"].upper(), 12, MUTED, limit=310)
        if self.hover and self.hover not in (action for _, action in a.hits):
            self.hover = None
        size = round(WIDTH*self.scale), round(self.height*self.scale)
        image = a.image.resize(size, Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(image, master=self.win)
        self.canvas.itemconfigure(self.item, image=self.photo)

    def scroll(self, delta):
        self.offset = max(0, min(self.maximum, self.offset+delta))
        self.hover = None
        self.render()

    def target(self, e):
        x, y = e.x/self.scale, e.y/self.scale
        return next((action for (l, t, r, b), action in self.art.hits if l <= x <= r and t <= y <= b), None)

    def motion(self, e):
        self.keyboard_focus = False
        action = self.target(e)
        if action != self.hover:
            self.hover = action
            self.canvas.configure(cursor="hand2" if action else "")
            self.render()

    def press(self, e):
        self.pressed = self.target(e)
        if self.pressed == "scroll":
            self.move(e)
        elif not self.pressed and e.y < 54*self.scale:
            self.drag = e.x, e.y

    def move(self, e):
        if self.drag:
            x, y = self.drag
            self.win.geometry(f"+{e.x_root-x}+{e.y_root-y}")
        elif self.pressed == "scroll":
            start, travel, thumb = self.track
            pos = round((e.y/self.scale-start-thumb/2)*self.maximum/travel)
            self.scroll(pos-self.offset)

    def release(self, e):
        self.drag = None
        action = self.target(e)
        if action and action == self.pressed and action != "scroll":
            self.activate(action)

    def cycle(self, direction):
        self.keyboard_focus = True
        actions = [action for _, action in self.art.hits if action != "scroll"]
        index = actions.index(self.hover) if self.hover in actions else (-1 if direction > 0 else 0)
        self.hover = actions[(index+direction) % len(actions)]
        self.render()
        return "break"

    def select_first(self, _):
        if getattr(self, "keyboard_focus", False) and self.hover and self.hover != "scroll":
            self.activate(self.hover)
            return
        if self.choice:
            for _, action in self.art.hits:
                if action[0] == "set":
                    self.activate(action)
                    break

    def activate(self, action):
        if action == "close":
            self.close()
        elif action == "back":
            self.navigate()
        elif action[0] == "page":
            self.page = action[1]
            self.navigate()
        elif action[0] == "choose":
            self.navigate(action[1])
        else:
            if action[0] == "flip":
                action = ("set", action[1], not self.app.cfg[action[1]])
            self.app.cmds.put(action)
            if action[0] == "set" and self.choice:
                self.navigate()

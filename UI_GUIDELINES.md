# UI guidelines: what exists, what it does, what must not be invented

This file defines **function only**. It says nothing about colours, fonts, layout, spacing, icons,
animation or style: the project owner specifies those separately. If a visual decision is missing,
ask the owner. If a functional question is not answered here, read the code. Do not guess.

## 1. The three rules

1. **Nothing missing.** Every item in sections 3 to 7 must still exist and work after a redesign.
2. **Nothing invented.** Do not show a control, label, number, status or page that has no working
   code behind it. No placeholders, no "coming soon", no sample data. See section 10.
3. **Nothing changed silently.** Moving or regrouping items is fine. Renaming a config key, changing
   a default, or changing what an action does is not, unless the owner asks.

If the owner's design includes something that does not exist yet, say so and ask whether to build the
feature. Never draw it as a dead control.

## 2. What the app is

A Windows tray app with no main window today. The user selects the chat area of a game, the app reads
it with Windows OCR, translates it, and shows the result in an overlay. The user can also type a reply
that is translated and typed into the game. It is used **while a game is running**, so nothing may
take focus, cover the game, or open by itself, except where stated below.

## 3. Surfaces that exist

| Surface | Code | Opens when | Closes when | Takes focus |
|---|---|---|---|---|
| Tray icon and menu | `App.menu`, `App.icon_image` | App start | Quit | Menu only |
| Control panel | `panel.Panel` | Tray → Control panel | Close, Esc, picker or reply | Yes |
| Translation overlay | `App.build_overlay`, `place_overlay` | Toggle on | Toggle off | **Never** |
| Chat-area picker | `App.select_region` | Hotkey, menu, or toggle with no area set | Drag finished or Esc | Yes |
| Reply box | `App.open_reply` | Hotkey or menu | Enter, Esc, or switching to another window | **No**, see section 8 |
| Notifications | `App.notify` | See section 7 | Windows handles it | No |
| Message boxes | `MessageBoxW` calls | Test results, already running, crash | OK | Yes |

The control panel opens only on request. Existing tray actions remain available. Settings marked
Menu are also in the panel. The panel additionally exposes interval, font_size, opacity, max_lines,
reply_send, start_visible and the three hotkeys. `reply_chat_key` remains file-only.

## 4. Actions (complete list)

All UI triggers an action by putting a command on `App.cmds`. `App.handle` runs it on the main thread.

| Action | Command | Default hotkey | Notes |
|---|---|---|---|
| Open control panel | `"panel"` | | Reuses the existing panel |
| Show / hide overlay | `"toggle"` | Ctrl+Shift+T | Has an on/off state: `App.enabled`. With no area set, it opens the picker first, then turns on. Also the tray icon's default action |
| Select chat area | `"region"` | Ctrl+Shift+R | |
| Type a translated reply | `"reply"` | Ctrl+Shift+Y | Ignored if the reply box is already open |
| Change one setting | `("set", key, value)` | | Applied and saved at once. There is no Save or Cancel |
| Turn a translator on or off | `("engine", engine_id)` | | Flips the state. The last enabled one cannot be turned off |
| Run self-test | `"selftest"` | | Takes seconds. Result in a message box |
| Test all translators | `"testengines"` | | Up to about a minute. Notification first, then a message box |
| Change a hotkey | `("bind", key)` | | `key` is `hotkey_toggle`, `hotkey_region` or `hotkey_reply`. The next key combination becomes the hotkey; Esc cancels, and so do closing the panel or 15 seconds without a key. While it waits, `App.recording` holds `key`, other programs get no keys and no hotkey fires. A clash or a single typing key is refused with a notification. Do not record keys in UI code |
| Reload settings file | `"reload"` | | Re-reads `config.json` after a manual edit |
| Check for updates | `"update"` | | Always available, also when the automatic check is off. Asks GitHub, then shows a message box: newest version, or a question whether to install. Label it "Update to version X" while `App.update_info` is set |
| Quit | `"quit"` | | |
| Open settings file | `"config"` | | Opens `config.json` in the default editor |
| Open log | `"log"` | | |

Hotkeys can be changed, so always show the value from the config, never a hard-coded one.

## 5. Settings (complete list)

The defaults are in `DEFAULT_CFG` in `overlay.py`. "Menu" means it can be changed in the tray menu
today. "File" means it works but can only be changed in `config.json`; a new UI may expose it.

| Key | Type and allowed values | Default | Where | Meaning |
|---|---|---|---|---|
| `target_lang` | code from `languages.LANGS` | `en` | Menu | The user's language. Chat is translated into it, and replies are written in it |
| `source_lang` | `auto` or a code from `LANGS` | `auto` | Menu | Language of the game chat |
| `reply_lang` | code from `LANGS` | `es` | Menu | Language replies are sent in |
| `ocr_lang` | `auto` or a tag from `App.ocr_langs` | `auto` | Menu | Screen-reading language. Offer **only installed** ones |
| `position` | `below`, `above`, `right`, `over` | `below` | Menu | Overlay position relative to the chat area. There is no free dragging. With `over`, the overlay is hidden from screen capture so the app does not read itself, so it is missing from screenshots too |
| `engines` | list of ids from `engines.ENGINES` | all | Menu | Enabled translators. At least one |
| `region` | `[x, y, w, h]` or `null` | `null` | Picker | Screen pixels. Can be negative on multi-monitor setups. There is only one area |
| `interval` | seconds; below 0.2 is treated as 0.2 | `0.8` | Panel | Time between screen reads |
| `font_size` | whole number above 0 | `13` | Panel | Overlay text size |
| `opacity` | 0 to 1 (near 0 is invisible) | `0.85` | Panel | Whole overlay, text included |
| `max_lines` | whole number, 1 or more | `12` | Panel | Most recent chat lines kept |
| `hotkey_toggle` | `keyboard` library format | `ctrl+shift+t` | Panel | Set with the `("bind", key)` action, not `("set", …)` |
| `hotkey_region` | same | `ctrl+shift+r` | Panel | same |
| `hotkey_reply` | same | `ctrl+shift+y` | Panel | same |
| `reply_chat_key` | key name, or `""` for none | `""` | File | Pressed to open the game's chat before typing |
| `reply_send` | true / false | `true` | Panel | Press Enter after typing the reply |
| `start_visible` | true / false | `false` | Panel | Show the overlay at launch. Needs an area already set |
| `check_updates` | true / false | `true` | Menu | Automatic check at start and once a day. It only notifies, it never installs. Switching it on checks at once |

Rules for settings:
- Apply changes through `("set", key, value)`. Do not write `config.json` from UI code.
- Check values before sending them: numbers as numbers, within the limits above.
- `target_lang`, `source_lang` and `reply_lang` are three different settings. Never merge them.
- A new setting must be added to `DEFAULT_CFG`, or `load_cfg` drops it.

## 6. Data the UI can show

Only these values are real. Read them live; do not copy them into UI code.

| Data | Source |
|---|---|
| Overlay on or off | `App.enabled` |
| Translator used last | `App.engine_used` (`"-"` before the first translation; not updated by replies) |
| Languages and names | `languages.LANGS`. Common ones come first (`languages.COMMON`), then A to Z |
| Newer version | `App.update_info`: `None`, or a dict whose `version` is the new one, such as `"1.5.0"` |
| Translators in order | `engines.ENGINES`: `(id, name, function)` |
| Translator rank, tags and facts | `engines.INFO[id]`: `tier` (S to D), `score`, `usage`, `quality` (0 to 100), `tags`. Fixed benchmark results, not live readings |
| Translator icon | `provider_icons.provider_icon(id, size)`, or `None`. See section 9 |
| Whether a translator supports a language | `languages.service_pair`, which raises `NotSupported` |
| Installed OCR languages | `App.ocr_langs`, read once at start |
| Version | `VERSION` in `overlay.py` |

Long lists need care:
- There are **249 languages**. Any language picker needs a way to find one quickly, such as search,
  and must keep all of them reachable.
- There are **21 translators**. Show them in `ENGINES` order, because that is the order they are tried.
  Users can turn them on and off but cannot reorder them in the UI.
- Language names may be in any length; translated text may be in any script, including right-to-left.

## 7. States and messages that must be handled

**Overlay**
- Just turned on, or no text found: the overlay is hidden (`App.show_overlay`). Only the tray icon shows it is on
- Working: one translated line per chat line, newest last
- Every translator failed: the original lines, each starting with `⚠`
- Off: not on screen at all

**Reply box**
- Shows the language the reply will be sent in
- Enter sends. Esc cancels. Enter with no text closes it without sending
- It closes as soon as Enter is pressed, and the translation happens afterwards. There is no preview
- If translation fails, **nothing is typed into the game** and a notification says so

**Picker**
- Covers all monitors. Drag to select. Esc cancels and keeps the old area
- A box of 20 x 10 pixels or smaller counts as cancelled
- The overlay is hidden while picking and comes back if it was on

**Notifications that exist:** app started (with the hotkeys), hotkey changed, hotkey refused, settings reloaded, invalid hotkey, last
translator cannot be turned off, all translators failed (at most once a minute), reply could not be
translated, reply target window closed or changed, translator test started, new version available, update downloading, updated, update failed.

**Message boxes that exist:** update check results and questions, Auto-detect switched off (below), self-test result, translator test result, already running, crash with
the log path.

**Auto-detect check** (`App.check_auto`): if `source_lang` is `auto` and no enabled translator can
auto-detect into `target_lang`, a message explains it and `source_lang` becomes the reply language (or
English or Spanish if that is the user's own language). It runs at start, on reload and after every
setting or translator change, so the UI must redraw from `App.cfg` instead of assuming its change was
kept. `engines.supports(id, src, dst)` tells whether a translator can do a pair; `src` may be `auto`.

**Updates** (`updater.py`, `App.run_update`, `App.watch_updates`)
- Two separate controls are needed: the `"update"` action and the `check_updates` switch. Both are in the
  tray menu and the control panel’s Tools page.
- All questions and results are message boxes made by the app. The UI only sends the command. Do not
  build a second confirmation, and do not call `updater.py` from UI code.
- There is no progress value. After the user agrees, the app downloads, closes and starts again by itself.
- `"updatefound"` and `"refresh"` are internal commands. The UI must not send them, but it is redrawn after them.

## 8. Behaviour that must not break

- The overlay is click-through, always on top, has no taskbar button, and never takes focus. Any
  interactive control must live on another surface, because the overlay cannot receive clicks.
- If the overlay window is rebuilt, call `make_click_through` on it again.
- The reply box does not take focus, or popups such as Windows Search would close. `key_capture.py`
  hides the keys from other programs and `key_capture.apply` types them into the `Entry`. Keep that
  widget a plain `tk.Entry`, and do not call `focus_force` or rely on `<Key>` bindings for it. With a
  Chinese, Japanese or Korean keyboard, or if it is opened over the app itself, it takes focus as a
  normal window. Both ways must work.
- The reply is not typed if its target window is no longer in front; a notification says so.
- After the picker or reply box closes, focus returns to the game window that had it before.
- Touch tkinter only on the main thread. Use `App.cmds` and `App.out` from everywhere else.
- Never run translation, OCR or network calls on the main thread; the UI would freeze.
- Do not simulate the Alt key to change focus. Use `focus_window`.
- Overlay text goes through `App.text` and `place_overlay`, never straight into the label. Right-to-left
  languages (`languages.RTL`) are wrapped, marked and right-aligned there, or mixed text gets scrambled.
- Sizes and positions are real pixels (the app is DPI-aware). Check at 100% and 150% scaling.
- Closing a settings window, if one is added, must not quit the app. Only Quit does.
- Only one copy of the app runs at a time.
- Changing the UI toolkit affects packaging and size. Ask the owner first.

## 9. Translator icons: where they are and how to use them

The files are already in the project. **Do not download, redraw, recolour or rename them.**

| What | Where |
|---|---|
| Image files | `assets/providers/<id>.png`, such as `assets/providers/bing.png` |
| Where each came from | `assets/providers/SOURCES.md` |
| Function to load them | `provider_icon(engine_id, size)` in `provider_icons.py` |

`<id>` is the first value of each entry in `engines.ENGINES`: google, bing, lingvanex, google_alt, lara,
systran, alibaba, reverso, xunjie, sogou, youdao, iciba, yandex, caiyun, translatecom, mymemory, elia,
itranslate, languagewire, argos, apertium. `google_alt` has no file of its own; the function returns
Google's icon for it.

Always go through the function. It finds the files both from source and in the built app, where the
folder is different:

```python
from provider_icons import provider_icon

mark = provider_icon(eid, a.p(22))      # a is the panel's Artwork; a.p() turns logical into real pixels
if mark:
    a.image.paste(mark, position, mark)  # third argument keeps the transparency
else:
    ...                                  # fallback, for example the first letter of the name
```

- On the Translators page, `Artwork.row()` reads the engine id from the `("engine", eid)` action
  and draws the icon on a white tile. A missing file falls back to the first letter of the name.
- Images are square with a transparent background, and cached. Call `.copy()` before changing one.
- The files are 32 to 128 px wide. Larger than about 32 logical pixels looks blurred.
- **Dark logos:** MyMemory is black, Argos is partly black and SYSTRAN is dark grey, so they vanish on a
  dark card. They need a light area behind them. Bing, Reverso, Caiyun and Apertium already have a
  white square background.
- A switched-off translator must still be recognisable.
- `python test_ui.py` checks that every translator has an icon.
- `assets/control-panel.png` is the screenshot on the project's front page. Replace it when the icons are in.

## 10. Things that do not exist: do not add them to the UI

Accounts, sign-in, profiles, API keys, subscriptions, donations, ads, translation history, chat log
export, search in chat, copy button on the overlay, multiple chat areas, per-game profiles, automatic
game detection, player names as separate data, message timestamps, detected-language labels,
confidence scores, usage counters or remaining quota, live translator speed or health, choosing one
translator per message, reply preview, quick phrases, voice or text-to-speech, dragging or resizing
the overlay, themes, start with Windows, download progress, release notes inside the app, installing
updates without asking, skipping a version, beta versions, and translated versions of the app's own
interface (it is English only).

## 11. Checklist before finishing a UI change

- [ ] Every action in section 4 can be reached and does what the table says
- [ ] Every "Menu" setting in section 5 can still be changed without editing the file
- [ ] Every control shown is connected to a command, setting or value in this file
- [ ] Nothing from section 10 appears, unless the owner asked for it and it really works
- [ ] All languages and all translators are reachable
- [ ] All states and messages in section 7 were checked, including failures
- [ ] The overlay still lets clicks through and does not take focus
- [ ] `python overlay.py --selftest` exits with code 0
- [ ] `python test_ui.py` passes
- [ ] Work is committed on a `codex/` branch and pushed. Claude Code merges and builds (see `AGENTS.md`)
- [ ] This file was updated if a feature was really added or removed

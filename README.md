# Game Translate Overlay

Translates in-game chat live, on top of your game. It also lets you type a reply in your own language, translates it, and types it into the game chat for you.

- Lives in the **system tray** (bottom-right, near the clock)
- Reads the chat with the **OCR built into Windows**: nothing to install
- **21 free translators**, no accounts or API keys. If one is down or rate-limited, it automatically moves to the next.

## Quick start (for players)

1. Download `GameTranslateOverlay-windows.zip` and **extract it** (right-click → Extract All).
2. Open the folder and run **`GameTranslateOverlay.exe`**. A blue/grey **Tr** icon appears in the tray.
   - Windows may say "Windows protected your PC": click **More info → Run anyway**. The app isn't code-signed, so Windows shows this for any new unsigned program.
3. In the game, press **Ctrl+Shift+R** and drag a box around the chat.
4. Press **Ctrl+Shift+T** to show or hide the translation.
5. Right-click the tray icon → **My language** and choose the language you want to read.

| Hotkey | What it does |
|---|---|
| **Ctrl+Shift+R** | Select the chat area (drag a box; Esc cancels) |
| **Ctrl+Shift+T** | Show / hide the translation overlay |
| **Ctrl+Shift+Y** | Type a reply → it's translated and typed into the game chat |

### Replying in another language
Right-click the tray icon → **Send my replies in** → pick the language the other players speak.
Press **Ctrl+Shift+Y**, type in your own language, and press **Enter**. The app switches back to the game, types the translation and presses Enter.
If your game needs a key to open chat first (for example `Enter` or `T`), set `"reply_chat_key"` in the settings file.

## Tips and troubleshooting

- **Use Borderless or Windowed mode** in the game. In exclusive fullscreen, no overlay can draw over the game.
- **Hotkeys don't work in the game?** The game is probably running as administrator. Right-click `GameTranslateOverlay.exe` → *Run as administrator*.
- **Text is translated badly or not at all:** set **Chat language** in the tray menu instead of *Auto-detect*. Several translators only work when they know the source language, and OCR is more accurate too.
- **Chat isn't in a Latin alphabet** (Russian, Arabic, Japanese, ...): install that language's OCR pack. Windows Settings → Time & language → Language & region → Add a language. Then choose it in the tray menu under **Screen-reading (OCR) language**.
- **Something's wrong?** Tray menu → **Run self-test** or **Test all translators**. Details are in **Open log**.
- The reply feature simulates keyboard typing. A few anti-cheat systems block that, so it may not work in every game. The overlay itself only reads the screen.

## Translators (tried top to bottom)

Ordered from the most generous free usage to the least. You can switch any of them on or off in the tray menu (**Translators**).

1. Google Translate
2. Bing Translator
3. Yandex Translate
4. Google (alternate endpoint)
5. Alibaba Translate *
6. Sogou Translate
7. Youdao Translate *
8. Caiyun Xiaoyi
9. iCIBA (Kingsoft) *
10. Reverso *
11. SYSTRAN *
12. LanguageWire *
13. Lara (Translated)
14. Xunjie *
15. Lingvanex *
16. iTranslate *
17. Argos (open source)
18. Apertium * (European languages, rule-based)
19. Elia * (Basque/Spanish/French/English only)
20. Translate.com
21. MyMemory * (about 5,000 characters/day)

\* Needs a set **Chat language**; it is skipped when the chat language is *Auto-detect*.

These are free public web services used without accounts. They may change or limit usage at any time, which is why the app falls back automatically.

## Settings

All settings are in `%APPDATA%\GameTranslateOverlay\config.json` (tray menu → **Open settings file**, then **Reload settings file**).

| Setting | Default | Meaning |
|---|---|---|
| `target_lang` | `en` | Your language: chat is translated into this |
| `source_lang` | `auto` | Language of the chat |
| `reply_lang` | `es` | Language your replies are sent in |
| `ocr_lang` | `auto` | Windows OCR language tag, e.g. `en-US`, `ar-SA` |
| `engines` | all 21 | Enabled translators, in order |
| `interval` | `0.8` | Seconds between screen checks |
| `position` | `below` | `below`, `above`, `right`, `over` |
| `font_size` / `opacity` | `13` / `0.85` | Overlay look |
| `max_lines` | `12` | Most recent chat lines shown |
| `hotkey_toggle` / `hotkey_region` / `hotkey_reply` | `ctrl+shift+t` / `r` / `y` | Hotkeys |
| `reply_chat_key` | `""` | Key pressed to open the game's chat before typing |
| `reply_send` | `true` | Press Enter after typing the reply |
| `start_visible` | `false` | Show the overlay as soon as the app starts |

## Building from source (developers)

Requires Windows 10/11 and Python 3.10+.

```
pip install -r requirements.txt
python overlay.py              # run from source
build.bat                      # builds dist\GameTranslateOverlay-windows.zip (runs a self-test)
```

Command-line checks: `GameTranslateOverlay.exe --selftest` and `--test-engines` (results in the log).

Files: `overlay.py` (app, tray, overlay, OCR, hotkeys), `engines.py` (translators and fallback chain), `build.bat` (packaging).

### Publishing an update

1. Change `VERSION` in `overlay.py`, then commit and push.
2. Tag it and push the tag: `git tag v1.0.1` then `git push origin v1.0.1`.
3. GitHub Actions builds the exe and creates a **Release** with `GameTranslateOverlay-windows.zip`. Send your friends the Releases page link.

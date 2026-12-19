# Game Translate Overlay

Translates in-game chat live, on top of your game. It also lets you type a reply in your own language, translates it, and types it into the game chat for you.

- Lives in the **system tray** (bottom-right, near the clock)
- Reads the chat with the **OCR built into Windows**: nothing to install
- **249 languages** to read chat in or reply in (see the OCR note under Tips)
- **21 free translators**, no accounts or API keys. If one is down or rate-limited, it automatically moves to the next.

## Quick start (for players)

1. Download `GameTranslateOverlay-windows.zip` and **extract it** (right-click → Extract All).
2. Open the folder and run **`GameTranslateOverlay.exe`**. An **OCR** chat bubble appears in the tray. The sight turns mint when the overlay is on.
   - Windows may say "Windows protected your PC": click **More info → Run anyway**. The app isn't code-signed, so Windows shows this for any new unsigned program.
3. In the game, press **Ctrl+Shift+R** and drag a box around the chat.
4. Press **Ctrl+Shift+T** to show or hide the translation.
5. Right-click the tray icon → **My language** and choose the language you want to read.

| Hotkey | What it does |
|---|---|
| **Ctrl+Shift+R** | Select the chat area (drag a box; Esc cancels) |
| **Ctrl+Shift+T** | Show / hide the translation overlay |
| **Ctrl+Shift+Y** | Type a reply → it's translated and typed into the game chat |

### Control panel

Right-click the OCR tray icon and choose **Control panel**. Click the power button to show or hide the overlay. Drag the header to move the panel. Closing it leaves the app running.

- **Languages** lets you search by language name or code. Choose the game's chat language, your reading language, the language for outgoing replies and an installed OCR language separately.
- **Overlay** controls placement, chat area, text size, opacity, line count, read interval, visibility at launch and automatic reply sending. Scroll for more options. Opacity affects text too.
- **Translators** lists services in fallback order. Scores come from a fixed benchmark. At least one service must stay enabled.
- **Tools** opens the settings file or log, reloads manual edits and runs tests.

Changes apply immediately. Scroll with the wheel or arrow keys. Press Esc to leave a list or close the panel. The in-game overlay stays click-through.

### Replying in another language
Right-click the tray icon → **Send my replies in** → pick the language the other players speak.
Press **Ctrl+Shift+Y**, type in your own language, and press **Enter**. The app types the translation into the game and presses Enter. The box is ready for typing right away and the game's chat box stays open behind it. Switching to another window cancels the reply.
If your game needs a key to open chat first (for example `Enter` or `T`), set `"reply_chat_key"` in the settings file.

## Tips and troubleshooting

- **Use Borderless or Windowed mode** in the game. In exclusive fullscreen, no overlay can draw over the game.
- **Hotkeys don't work in the game?** The game is probably running as administrator. Right-click `GameTranslateOverlay.exe` → *Run as administrator*.
- **Text is translated badly or not at all:** set **Chat language** in the tray menu instead of *Auto-detect*. Several translators only work when they know the source language, and OCR is more accurate too.
- **Chat isn't in a Latin alphabet** (Russian, Arabic, Japanese, ...): install that language's OCR pack. Windows Settings → Time & language → Language & region → Add a language. Restart the app, then choose it in the tray menu under **Screen-reading (OCR) language**. Windows does not offer OCR for every language: without it the app cannot read that chat, but you can still translate *into* that language and reply in it.
- **Something's wrong?** Tray menu → **Run self-test** or **Test all translators**. Details are in **Open log**.
- The reply feature simulates keyboard typing. A few anti-cheat systems block that, so it may not work in every game. The overlay itself only reads the screen.

## Translators, best to worst

Tried from top to bottom. Services that do not support your language pair are skipped, and those
marked "no" under Auto-detect are skipped when **Chat language** is *Auto-detect*. You can switch any
of them on or off in the tray menu (**Translators**).

| # | Translator | Tier | Score | Usage | Quality | Languages | Auto-detect | Tags |
|---|---|---|---|---|---|---|---|---|
| 1 | Google Translate | **S** | 96 | 100 | 91 | 249 | yes | `all-languages` `auto-detect` |
| 2 | Bing Translator | **S** | 96 | 100 | 91 | 159 | yes | `many-languages` `auto-detect` |
| 3 | Lingvanex | **S** | 96 | 100 | 92 | 109 | no | `many-languages` `fast` |
| 4 | Google (alt. endpoint) | **S** | 96 | 100 | 92 | 249 | yes | `all-languages` `auto-detect` `backup-for-google` |
| 5 | Lara (Translated) | **A** | 93 | 95 | 91 | 159 | yes | `many-languages` `auto-detect` `fast` |
| 6 | SYSTRAN | **A** | 92 | 98 | 87 | 68 | no | `fast` |
| 7 | Alibaba Translate | **A** | 91 | 98 | 84 | 172 | no | `many-languages` |
| 8 | Reverso | **A** | 90 | 93 | 88 | 41 | no | `slow` |
| 9 | Xunjie | **B** | 89 | 86 | 92 | 64 | no | `best-quality-tie` `rate-limited` |
| 10 | Sogou Translate | **B** | 88 | 93 | 82 | 20 | yes | `auto-detect` `few-languages` |
| 11 | Youdao Translate | **B** | 86 | 93 | 80 | 104 | no | `many-languages` `no-turkish` |
| 12 | iCIBA (Kingsoft) | **B** | 86 | 100 | 73 | 143 | no | `many-languages` `loose-wording` |
| 13 | Yandex Translate | **B** | 85 | 79 | 91 | 34 | yes | `auto-detect` `fast` `european-languages` |
| 14 | Caiyun Xiaoyi | **C** | 78 | 69 | 87 | 19 | yes | `auto-detect` `few-languages` `rate-limited` |
| 15 | Translate.com | **C** | 65 | 40 | 90 | 35 | yes | `auto-detect` `fast` `strict-limit` |
| 16 | MyMemory | **C** | 60 | 30 | 90 | not published | no | `daily-cap` |
| 17 | Elia | **D** | 58 | 29 | 88 | 6 | no | `few-languages` |
| 18 | iTranslate | **D** | 58 | 24 | 92 | 93 | no | `best-quality-tie` `strict-limit` |
| 19 | LanguageWire | **D** | 53 | 21 | 85 | 8 | no | `few-languages` |
| 20 | Argos (open source) | **D** | 49 | 24 | 74 | 49 | yes | `auto-detect` `strict-limit` |
| 21 | Apertium | **D** | 40 | 14 | 67 | 37 | no | `few-pairs` `literal-wording` |

**How this was scored** (2026-12-19, `tools/benchmark.py`): every service got the same 42 short
game-chat lines, one request each, in 14 language pairs.

- **Usage:** share of the 42 requests it answered. Unsupported languages count as unanswered. MyMemory
  and Translate.com are lowered by hand: the first has a reported cap of 5,000 characters a day, the
  second stopped after 40 requests and stayed blocked.
- **Quality:** similarity to reference translations, 0 to 100. The sample is small, so a gap of a few
  points is a tie.
- **Score:** the average of both. Near-ties at the top are ordered by number of languages.

Most of these services publish no limit for free use, so nobody can promise how much they allow. Even
Google has temporarily blocked heavy use.

If no translator you have switched on can auto-detect, the app tells you, switches *Auto-detect* off and
sets **Chat language** to the language you send replies in.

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

Files: `overlay.py` (app, tray, overlay, OCR, hotkeys), `engines.py` (translators, ranking and fallback chain), `languages.py` and `language_data.py` (languages and service codes), `tools/benchmark.py` (scores the translators), `build.bat` (packaging).

### Publishing an update

1. Change `VERSION` in `overlay.py`, then commit and push.
2. Tag it and push the tag: `git tag v1.0.1` then `git push origin v1.0.1`.
3. GitHub Actions builds the exe and creates a **Release** with `GameTranslateOverlay-windows.zip`. Send your friends the Releases page link.

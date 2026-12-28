# Instructions

[Install](#install) · [First setup](#first-setup) · [Reading chat](#reading-chat) · [Replying](#replying) · [Control panel](#control-panel) · [Translators](#translators) · [Troubleshooting](#troubleshooting) · [All settings](#all-settings) · [Privacy](#privacy) · [Update or remove](#update-or-remove)

## Install

1. Download `GameTranslateOverlay-windows.zip` from the [latest release](https://github.com/TROALINISM/GameTranslateOverlay/releases/latest).
2. Right-click it → **Extract All**. Running it from inside the zip does not work.
3. Open the extracted folder and run **`GameTranslateOverlay.exe`**. Keep it in its folder, because it needs the `_internal` folder next to it.

If Windows shows "Windows protected your PC", choose **More info → Run anyway**. Windows warns about new apps that are not code-signed.

The app has no main window. Look for its icon in the tray near the clock, behind the **^** arrow if it is hidden. The tray icon shows a sight inside a chat bubble. The bubble is mint when the overlay is on and grey when it is off.

## First setup

1. Right-click the tray icon → **Control panel…** → **Languages**.
2. **My language:** the language you want to read. You also write your replies in it.
3. **Chat language:** the language the other players use. *Auto-detect* works, but choosing the language gives better results and lets more translators help.
4. **Send replies in:** the language your replies are translated into.

## Reading chat

1. Set the game to **borderless** or **windowed** mode.
2. Press **Ctrl+Shift+R** and drag a box around the chat. Include only the chat. Esc cancels. The area is remembered.
3. Press **Ctrl+Shift+T** to show or hide the translation.

If you move the chat or change the game's resolution, select the area again.

### Chat in a non-Latin alphabet

To read Russian, Arabic, Japanese and similar chat, Windows needs OCR for that language:

1. Open Windows **Settings → Time & language → Language & region → Add a language** and add it.
2. Restart the app.
3. Choose it in **Control panel → Languages → Screen reading (OCR)**, or leave that on *Auto* and set **Chat language**.

Windows does not offer OCR for every language. Without it the app cannot read that chat, but you can still translate into that language and reply in it.

## Replying

1. Open the game's chat box, then press **Ctrl+Shift+Y**.
2. Type in your own language. You do not have to click the box.
3. Press **Enter**. The translation is typed into the game and sent. **Esc** cancels.

- Switching to another window cancels the reply.
- To check the text before it is sent, turn off **Send reply automatically** under **Overlay** in the control panel. Then press Enter in the game yourself.
- If you want the app to open the game's chat for you, set `reply_chat_key` in the settings file, for example to `"enter"` or `"t"`.
- With a Chinese, Japanese or Korean keyboard, the reply box takes the focus from the game while you type.

## Control panel

Right-click the chat bubble tray icon and choose **Control panel**. Click the power button to show or hide the overlay. Drag the header to move the panel. Closing it leaves the app running.

- **Languages** lets you search by language name or code. Choose the game's chat language, your reading language, the language for outgoing replies and an installed OCR language separately.
- **Overlay** controls placement, chat area, text size, opacity, line count, read interval, visibility at launch and automatic reply sending. Scroll for more options. Opacity affects text too.
- **Translators** lists services in fallback order. Scores come from a fixed benchmark. At least one service must stay enabled.
- **Tools** lets you check for updates and switch automatic checks on or off. It also opens the settings file or log, reloads manual edits and runs tests.

Changes apply immediately. Scroll with the wheel or arrow keys. Press Esc to leave a list or close the panel. The in-game overlay stays click-through.

## Translators

Leave them all on. The app uses the first one in the list that works for your languages. The others are backups: when one fails, the next is tried, and the failed one is used only as a last resort for 2 minutes. **Last used** shows which one translated the latest chat.

To prefer a certain translator, switch off the ones above it. If no translator you have switched on can auto-detect, the app tells you, switches *Auto-detect* off and sets **Chat language** to the language you send replies in.

See [the full list, scores and limits](TRANSLATORS.md).

## Troubleshooting

| Problem | What to do |
|---|---|
| The overlay is not visible in the game | Use borderless or windowed mode. Check that the tray icon is mint |
| The tray icon is mint but no overlay appears | No text was found. The overlay only appears when there is text. Select a tighter area around the chat, and check the OCR language |
| Lines start with `⚠` | Every translator failed. Check your internet connection, set **Chat language**, or wait a few minutes if you were rate-limited |
| The translation is nonsense | Set **Chat language** instead of *Auto-detect*, and check the OCR language |
| Hotkeys do nothing in the game | The game probably runs as administrator. Close the app, then right-click it → **Run as administrator** |
| A hotkey clashes with the game | Change it in **Control panel → Tools** (below) |
| The reply is not typed | The game may block simulated typing. Also check that its chat box was open |
| "Failed to load Python DLL" | The app was moved out of its folder or run from inside the zip. Extract it again |
| It says it is already running | Look for the icon behind the **^** arrow in the tray |

**Control panel → Tools** has **Run self-test** and **Test all translators**. **Open log** shows details. The log can contain chat text, so read it before you share it.

## All settings

Most settings are in the control panel. Update controls are in **Tools** and the tray menu.

**Hotkeys:** open **Control panel → Tools**, click the hotkey to change, then press the new keys, such as **Ctrl+Alt+F8**. Esc cancels. A combination that is already used, or a single typing key such as a letter or Space, is refused. **Ctrl+Shift+T** (show / hide translation) can be changed the same way.

`reply_chat_key` can only be changed in the settings file: **Tools → Open settings file**, edit, save, then **Reload settings file**. The file is `%APPDATA%\GameTranslateOverlay\config.json`.

| Setting | Default | Meaning |
|---|---|---|
| `target_lang` | `en` | Your language: chat is translated into this |
| `source_lang` | `auto` | Language of the chat |
| `reply_lang` | `es` | Language your replies are sent in |
| `ocr_lang` | `auto` | Windows OCR language tag, e.g. `en-US`, `ar-SA` |
| `engines` | all 21 | Enabled translators, in order |
| `interval` | `0.8` | Seconds between screen checks |
| `position` | `below` | `below`, `above`, `right`, `over`. With `over` (Cover chat) the overlay does not appear in screenshots, recordings or streams |
| `font_size` / `opacity` | `13` / `0.85` | Overlay look |
| `max_lines` | `12` | Most recent chat lines shown |
| `hotkey_toggle` / `hotkey_region` / `hotkey_reply` | `ctrl+shift+t` / `r` / `y` | Hotkeys |
| `reply_chat_key` | `""` | Key pressed to open the game's chat before typing |
| `reply_send` | `true` | Press Enter after typing the reply |
| `start_visible` | `false` | Show the overlay as soon as the app starts |
| `check_updates` | `true` | Look for a new version at start and once a day |

## Privacy

- The app takes pictures only of the area you selected, and only while the overlay is on. Windows reads them on your PC. They are not saved or uploaded.
- The recognised text, and the replies you type, are sent to the translation services you have switched on. Each service has its own privacy rules, and several are based outside your country. Do not use the app on private conversations.
- While the reply box is open, the app catches your key presses so they go into the box. It stops when the box closes.
- The update check asks GitHub for the newest version. GitHub sees your IP address, as with any website. You can switch off the automatic check.
- The app has no account, ads or tracking. Settings and one log file stay in `%APPDATA%\GameTranslateOverlay`. The log is cleared each time the app starts. It can contain translated chat and your replies.

## Update or remove

- **Update (1.4.0 and newer):** choose **Control panel → Tools → Check for updates** or use the tray menu. If a newer version is available, the button shows its version. Confirm to install. The app downloads the new version from its GitHub page, checks the file, installs it and restarts. Your settings are kept.
- **Automatic check:** at start and once a day the app looks for a new version and notifies you. It never installs without asking. Switch it off with **Check for updates automatically** in **Tools** or the tray menu.
- **Update by hand, or from 1.3.0 and older:** quit the app from the tray, extract the new zip to a new folder, and run it.
- **Remove:** quit the app, then delete its folder and `%APPDATA%\GameTranslateOverlay`.

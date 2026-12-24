<p align="center"><img src="assets/icon.png" width="96" alt="Game Translate Overlay icon"></p>

<h1 align="center">Game Translate Overlay</h1>

<p align="center">Read foreign game chat in your own language, live on top of your game, and reply in theirs.</p>

<p align="center">
<a href="https://github.com/TROALINISM/GameTranslateOverlay/actions/workflows/release.yml"><img src="https://img.shields.io/github/actions/workflow/status/TROALINISM/GameTranslateOverlay/release.yml?label=Build&amp;logo=github" alt="Build status"></a>
<a href="https://github.com/TROALINISM/GameTranslateOverlay/releases/latest"><img src="https://img.shields.io/github/v/release/TROALINISM/GameTranslateOverlay?label=release" alt="Latest release"></a>
<a href="LICENSE"><img src="https://img.shields.io/github/license/TROALINISM/GameTranslateOverlay?label=license&amp;color=blue" alt="License: MIT"></a>
<a href="#good-to-know"><img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-blue" alt="Platform: Windows 10 and 11"></a>
<a href="#what-it-does"><img src="https://img.shields.io/badge/languages-249-blue" alt="249 languages"></a>
</p>

<p align="center">
<b><a href="https://github.com/TROALINISM/GameTranslateOverlay/releases/latest">Download for Windows</a></b> ·
<a href="INSTRUCTIONS.md">Instructions</a> ·
<a href="TRANSLATORS.md">Translators</a> ·
<a href="CHANGELOG.md">What's new</a>
</p>

![The control panel: languages, overlay and translators](assets/control-panel.png)

## What it does

- **Translates chat live.** Pick the chat area once, and translations appear next to it while you play.
- **Translates your replies.** Press a hotkey, type in your language, and the translation is typed into the game chat.
- **249 languages** to translate into and reply in. Reading chat needs Windows OCR for that language ([details](INSTRUCTIONS.md#chat-in-a-non-latin-alphabet)).
- **21 free translators.** No account or API key. If one stops working, the next one takes over.
- **Stays out of the way.** It sits in the system tray, and clicks go through the overlay to the game.

## Quick start

1. Get `GameTranslateOverlay-windows.zip` from the [latest release](https://github.com/TROALINISM/GameTranslateOverlay/releases/latest) and **extract all of it**.
2. Run `GameTranslateOverlay.exe`. Its icon appears in the tray, near the clock.
3. Right-click the icon, open **Control panel…**, and set your language under **Languages**.
4. In your game, press **Ctrl+Shift+R** and drag a box around the chat.
5. Press **Ctrl+Shift+T** to turn the translation on.

| Hotkey | Action |
|---|---|
| **Ctrl+Shift+R** | Select the chat area |
| **Ctrl+Shift+T** | Show or hide the translation |
| **Ctrl+Shift+Y** | Write a reply that is translated and typed into the game |

You can change these in **Control panel → Tools**.

Windows may show "Windows protected your PC", because the app is not code-signed. If you downloaded it from this page, choose **More info → Run anyway**.

## Good to know

- **Windows 10 or 11**, 64-bit. The game must run in **borderless or windowed** mode.
- **Privacy:** the picture of your chat is read on your PC and is not uploaded. The **text** of the chat and of your replies is sent to online translation services, so do not select areas that show private information. [More](INSTRUCTIONS.md#privacy)
- **Anti-cheat:** the app reads the screen and simulates typing. It does not touch the game's files or memory. Some games may still forbid or block tools like this, so check the rules of your game.
- Translations are made by free public services. They can be wrong, slow or unavailable.

## Help

Start with [Troubleshooting](INSTRUCTIONS.md#troubleshooting). If that does not help, [report a problem](https://github.com/TROALINISM/GameTranslateOverlay/issues/new/choose).

To build the app or change the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

The source code is under the [MIT licence](LICENSE). The packaged app also contains GPLv3 software, so the download as a whole is under GPLv3. [Details](THIRD_PARTY_NOTICES.md)

<sub>Not affiliated with or endorsed by any game or translation service. Names and logos belong to their owners.</sub>

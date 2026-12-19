# Game Translate Overlay: notes for coding agents

Windows-only Python tray app. It captures a chosen screen area, reads it with Windows OCR,
translates it, and shows the result in a click-through overlay. It can also translate a typed
reply and type it into the game. User documentation: `README.md` (front page), `INSTRUCTIONS.md`,
`TRANSLATORS.md` and `CHANGELOG.md`. Update them when behaviour changes.

## Who does what

**Only Claude Code merges and builds.** This is the owner's rule. If you are Codex or any other agent:

- Work on your own branch, named `codex/<topic>`, created from the latest `origin/main`. Never commit to,
  merge into, or push `main`.
- **Always commit your work before you stop**, then push your branch. Uncommitted work counts as not
  delivered. Check with `git status`: it must show nothing of yours left over.
- If you are Codex, end every commit message with a blank line and then
  `Co-authored-by: Codex <noreply@openai.com>`, so GitHub lists you as a contributor.
- Do not run `build.bat` or PyInstaller, change anything in `dist/`, change `VERSION`, create tags or
  publish releases.
- Run `python test_ui.py` and `python overlay.py --selftest` before handing over.
- Finish by telling the owner the branch name, the commit hash, what changed, and what was not tested.

Claude Code reviews the branch, runs the checks, fixes or reports problems, merges into `main`, builds,
and pushes. Only one agent edits this folder at a time. To work at the same time, use a separate
`git worktree` or clone.

UI and visual work: read `UI_GUIDELINES.md` first. It lists every action, setting, state and message
that exists, and what must not be invented. The owner decides how things look.

## Layout

- `overlay.py`: the app (config, tray menu, hotkeys, overlay, region picker, reply box, worker thread, self-tests)
- `engines.py`: the translators, the ordered `ENGINES` list, and `translate_chain` (fallback and cooldown)
- `languages.py`, `language_data.py`: the 249 languages, and the codes each service uses for them
- `tools/benchmark.py`: scores the translators. It uses up free limits, so run it only when needed
- `tools/test_release.py`: tests a release zip and a real update from an older version, before and after
  publishing. Claude Code runs it for every release
- `tools/collect_licenses.py`: puts the licence texts of all bundled libraries into the build
- `panel.py`: the control panel. `branding.py`: colours and the app icon, drawn in code
- `key_capture.py`: lets the reply box receive typing without taking the focus
- `updater.py`: finds and installs new GitHub releases. The release zip must keep its name and its
  `GameTranslateOverlay` folder, or installed copies can no longer update. Tests: `python test_updater.py`
- `provider_icons.py`, `assets/providers/`: translator icons, one `<id>.png` each (origins in `SOURCES.md`).
  Claude Code adds or replaces the files. Never download them at run time
- `test_ui.py`: UI checks. No network, hotkeys, tray or game input
- `build.bat`: PyInstaller build, self-test and zip. Output goes to `dist/`, which is not in git
- `.github/workflows/release.yml`: builds and publishes a Release when a `v*` tag is pushed
- User config and log: `%APPDATA%\GameTranslateOverlay\config.json` and `log.txt`

## Commands

```
pip install -r requirements.txt
python overlay.py                  # run
python overlay.py --selftest       # OCR + translation, no screen needed; exit code 0 = pass
python overlay.py --test-engines   # tries every translator; exit code 0 = at least one works
python test_ui.py                  # UI checks
build.bat                          # Claude Code only: build the exe and zip
```

`--selftest` and `--test-engines` print nothing: read `log.txt` for results. They need internet access.
Quit the running app before building, or its files are locked.

## Rules that prevent known bugs

- Touch tkinter only from the main thread. Other threads and tray callbacks put commands on
  `App.cmds` or results on `App.out`; `App.pump` handles them.
- Do not tap Alt to steal focus. It was the suspected cause of a freeze when the reply box opened.
  Use `focus_window`, which uses `AttachThreadInput`.
- Do not call `keyboard.unhook_all_hotkeys()`: it crashes if no hotkey was registered yet.
  `register_hotkeys` tracks and removes its own.
- Screen capture fails while the PC is locked or asleep. The worker must keep retrying and log
  each new error only once.
- `winocr.recognize_pil` returns a WinRT operation, not a coroutine. Wrap it in `_await`.
- Simulated key presses need scan codes to trigger the hotkeys, and may not arrive at all
  depending on which window has focus. Do not treat that alone as an app bug.

## Adding or changing a translator

- An engine is `f(texts, src, dst) -> list[str]`, with one output per input. Raise on failure.
- Keep `ENGINES` and `INFO` in the same order: best to worst by benchmark score.
- Use `service_pair` for language codes and raise `NotSupported` for pairs a service cannot do, so the
  chain skips it without a cooldown. Add its codes to `language_data.SUPPORTED`.
- Set `auto_ok=False` if auto-detect is unsupported or gives wrong output (Youdao and iCIBA
  returned Chinese).
- Check the actual text returned. Some services return an error message as if it were a translation.
- No API keys or accounts. Update the list in `TRANSLATORS.md` and the count in `README.md` and `overlay.py`.

## Licences

Our code is MIT. The packaged app is GPLv3 because of `translators`. Do not copy code from GPL projects into
this repository, and only add libraries whose licence is compatible with GPLv3. See `THIRD_PARTY_NOTICES.md`.

## Releasing (Claude Code only)

Update `VERSION` in `overlay.py`, commit, push, then push a matching tag such as `v1.0.1`.
Only tag a release when the user asks. Never commit `dist/`, `build/`, logs or user config.

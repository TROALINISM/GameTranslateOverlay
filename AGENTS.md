# Game Translate Overlay: notes for coding agents

Windows-only Python tray app. It captures a chosen screen area, reads it with Windows OCR,
translates it, and shows the result in a click-through overlay. It can also translate a typed
reply and type it into the game. User documentation is in `README.md`.

## Who does what

UI and visual work: read `UI_GUIDELINES.md` first. It lists every action, setting, state and message
that exists, and what must not be invented. The owner decides how things look.

## Layout

- `overlay.py`: the app (config, tray menu, hotkeys, overlay, region picker, reply box, worker thread, self-tests)
- `engines.py`: the translators, the ordered `ENGINES` list, and `translate_chain` (fallback and cooldown)
- `languages.py`, `language_data.py`: the 249 languages, and the codes each service uses for them
- `tools/benchmark.py`: scores the translators. It uses up free limits, so run it only when needed
- `build.bat`: PyInstaller build, self-test and zip. Output goes to `dist/`, which is not in git
- `.github/workflows/release.yml`: builds and publishes a Release when a `v*` tag is pushed
- User config and log: `%APPDATA%\GameTranslateOverlay\config.json` and `log.txt`

## Commands

```
pip install -r requirements.txt
python overlay.py                  # run
python overlay.py --selftest       # OCR + translation, no screen needed; exit code 0 = pass
python overlay.py --test-engines   # tries every translator; exit code 0 = at least one works
build.bat                          # build the exe and zip
```

The two test commands print nothing: read `log.txt` for results. They need internet access.
There is no unit test suite. Quit the running app before building, or its files are locked.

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
- No API keys or accounts. Update the list and the count in `README.md` and `overlay.py`.

## Releasing

Update `VERSION` in `overlay.py`, commit, push, then push a matching tag such as `v1.0.1`.
Only tag a release when the user asks. Never commit `dist/`, `build/`, logs or user config.

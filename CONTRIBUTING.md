# Building and contributing

You need Windows 10 or 11 and Python 3.10 or newer.

```
pip install -r requirements.txt
python overlay.py              # run from source
python test_ui.py              # UI checks
python overlay.py --selftest   # OCR and translation; results are in the log
build.bat                      # builds dist\GameTranslateOverlay-windows.zip
```

- [AGENTS.md](AGENTS.md): what each file does, and rules that prevent known bugs. Useful for people too.
- [UI_GUIDELINES.md](UI_GUIDELINES.md): every action, setting and state the UI must cover.
- `tools/benchmark.py` scores the translators. It uses up their free limits, so run it only when needed.

## Licence

Contributions are accepted under the [MIT licence](LICENSE). Before adding a library, check that its licence is compatible with GPLv3 and add it to [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) if needed.

## Publishing a release

1. Change `VERSION` in `overlay.py`, add the changes to `CHANGELOG.md`, commit and push.
2. Push a matching tag: `git tag v1.4.0`, then `git push origin v1.4.0`.
3. GitHub Actions builds the app and publishes the release with the zip.

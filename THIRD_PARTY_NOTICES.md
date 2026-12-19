# Licences and third-party parts

**The source code in this repository** is under the [MIT licence](LICENSE), except the logos described below.

**The packaged app** (`GameTranslateOverlay-windows.zip`) also contains other people's libraries. One of
them, [`translators`](https://pypi.org/project/translators/), is under the GNU General Public License
version 3 (GPLv3). The packaged app as a whole is therefore distributed under **GPLv3**, without any
warranty. If you share the app, or a changed version that still contains that library, follow GPLv3.

| Part | Licence |
|---|---|
| `translators` | GPLv3 |
| `pystray` | LGPLv3 |
| `certifi`, `tqdm` | MPL 2.0 (`tqdm` also MIT) |
| Python | PSF License |
| Others, such as `keyboard`, `mss`, `winocr`, `requests`, `Pillow` | MIT, BSD, Apache 2.0 and similar |

From version 1.4.3, the full licence texts are in the app's `_internal\licenses` folder. `PACKAGES.txt`
there lists every library with its exact version and where to get its source code.

**Source code of the app:** https://github.com/TROALINISM/GameTranslateOverlay, under the tag of each
release. `build.bat` builds the app from it.

**Logos:** the images in `assets/providers` are trademarks of their owners and are not covered by the MIT
licence. They only identify each translation service. Where they came from is listed in
[SOURCES.md](assets/providers/SOURCES.md).

"""Collects the licence texts of everything packaged into the app. Run by build.bat.

    python tools/collect_licenses.py OUTPUT_FOLDER

Reads the installed packages, so the result always matches the build. Stops if a text is missing.
"""
import importlib.metadata as metadata
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Packages that do not ship their licence text. Check the licence before adding one.
NO_TEXT = {"pyjsparser": "MIT licence, according to the package's own metadata."}


def collect(out):
    shutil.copy2(os.path.join(ROOT, "LICENSE"), os.path.join(out, "GameTranslateOverlay.txt"))
    shutil.copy2(os.path.join(ROOT, "THIRD_PARTY_NOTICES.md"), out)
    shutil.copy2(os.path.join(sys.base_prefix, "LICENSE.txt"), os.path.join(out, "Python.txt"))

    with open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8") as f:
        todo = [line for line in f.read().split("\n") if line.strip()] + ["pyinstaller"]
    packages = {}
    while todo:
        requirement = todo.pop()
        name = re.match(r"[\w.-]+", requirement)[0]
        key = re.sub(r"[-_.]+", "-", name).lower()
        if key in packages or "extra ==" in requirement:
            continue
        try:
            packages[key] = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue  # only needed on other systems or Python versions
        todo += packages[key].requires or []

    index = []
    for key, package in sorted(packages.items()):
        index.append(f"{key} {package.version}   https://pypi.org/project/{key}/{package.version}/")
        texts = [f for f in package.files or [] if re.search(r"licen[cs]e|copying|notice", f.name, re.I)
                 and not f.name.endswith((".py", ".pyc"))]
        folder = os.path.join(out, key)
        os.makedirs(folder)
        for number, text in enumerate(texts):
            # numbered, because one package can have several files with the same name
            shutil.copy2(package.locate_file(text), os.path.join(folder, f"{number + 1}-{text.name}"))
        if not texts:
            if key not in NO_TEXT:
                sys.exit(f"No licence text found for {key} {package.version}")
            with open(os.path.join(folder, "note.txt"), "w", encoding="utf-8") as f:
                f.write(NO_TEXT[key] + "\n")
    with open(os.path.join(out, "PACKAGES.txt"), "w", encoding="utf-8") as f:
        f.write("Libraries used to build this app. Each page links to the source code.\n\n" + "\n".join(index) + "\n")

    with open(os.path.join(out, "translators", "1-LICENSE"), encoding="utf-8") as f:
        if "GNU GENERAL PUBLIC LICENSE" not in f.read():
            sys.exit("The GPLv3 text is missing")
    print(f"Licences of {len(packages)} packages collected")


if __name__ == "__main__":
    os.makedirs(sys.argv[1])  # must not exist yet, so nothing old is packaged
    collect(sys.argv[1])

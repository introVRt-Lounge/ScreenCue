"""Build ScreenCue PyInstaller --onedir output for Velopack packing.

End-user distribution is Velopack Setup.exe only (see scripts/build-velopack.ps1).
This script produces the onedir folder consumed by vpk pack - not a ZIP release.
"""
from __future__ import annotations

import os
import re
import runpy
import shutil
import sys
from pathlib import Path

# Prevent unrelated application DLLs on the machine PATH from entering this build.
windows_folder = Path(os.environ["SystemRoot"])
os.environ["PATH"] = str(windows_folder / "System32") + ";" + str(windows_folder)
os.environ.pop("PYTHONPATH", None)

import PyInstaller.__main__  # noqa: E402

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from screencue.app_version import APP_VERSION  # noqa: E402
from prune_beta_runtime import prune  # noqa: E402
packaging_dir = root / "packaging"
icon = packaging_dir / "ScreenCue.ico"
if not icon.exists():
    runpy.run_path(str(packaging_dir / "make_icon.py"), run_name="__main__")
    if not icon.exists():
        raise SystemExit(f"Missing icon after generation: {icon}")

version = APP_VERSION
match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
if not match:
    raise SystemExit(f"APP_VERSION must be MAJOR.MINOR.PATCH for Velopack (got {version!r})")
parts = tuple(int(p) for p in match.groups()) + (0,)

output = root / "artifacts" / "publish-raw"
stage = root / "artifacts" / "pyinstaller-work" / version
stage.mkdir(parents=True, exist_ok=True)

version_info = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={parts},
    prodvers={parts},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          u'040904B0',
          [
            StringStruct(u'CompanyName', u'introVRt Lounge'),
            StringStruct(u'FileDescription', u'ScreenCue'),
            StringStruct(u'FileVersion', u'{version}'),
            StringStruct(u'InternalName', u'ScreenCue'),
            StringStruct(u'LegalCopyright', u'MIT License'),
            StringStruct(u'OriginalFilename', u'ScreenCue.exe'),
            StringStruct(u'ProductName', u'ScreenCue'),
            StringStruct(u'ProductVersion', u'{version}'),
          ]
        )
      ]
    ),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""
(stage / "version_info.txt").write_text(version_info, encoding="utf-8")

if output.exists():
    shutil.rmtree(output)
output.mkdir(parents=True, exist_ok=True)

args = [
    "--clean",
    "--noconfirm",
    "--onedir",
    "--windowed",
    "--name",
    "ScreenCue",
    "--collect-submodules",
    "screencue",
    "--icon",
    str(icon),
    "--version-file",
    str(stage / "version_info.txt"),
    "--distpath",
    str(output),
    "--workpath",
    str(root / "artifacts" / "pyinstaller-build" / version),
    "--specpath",
    str(stage),
]
for file, destination in [
    ("wordmark-original-readability-v4.png", "assets"),
    ("cinema-stage-plate.jpg", "assets"),
    ("discord.svg", "assets"),
    ("fonts/oxanium/Oxanium-Medium.ttf", "assets/fonts/oxanium"),
    ("fonts/oxanium/OFL.txt", "assets/fonts/oxanium"),
]:
    args += ["--add-data", f'{root / "assets" / file};{destination}']
for module in [
    "tkinter",
    "PySide6.QtWebEngineCore",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtNetwork",
    "PySide6.QtMultimedia",
]:
    args += ["--exclude-module", module]
args += ["--collect-all", "velopack"]
# Package lives at repo root; entrypoint imports screencue.app.
args += ["--paths", str(root)]
args.append(str(root / "packaging" / "entrypoint.py"))
PyInstaller.__main__.run(args)

publish_dir = output / "ScreenCue"
prune(publish_dir)
print(f"PyInstaller onedir ready: {publish_dir}")

"""Local allowlisted ScreenCue beta build; no settings, previews, or environment are bundled."""
from pathlib import Path
import sys
import os
# Prevent unrelated application DLLs on the machine PATH from entering this build.
windows_folder = Path(os.environ['SystemRoot'])
os.environ['PATH'] = str(windows_folder/'System32')+';'+str(windows_folder)
os.environ.pop('PYTHONPATH',None)
import PyInstaller.__main__
root=Path(__file__).resolve().parent
version='0.1.1-beta'
output=root/'release'/version
stage=root/'package-staging'/version
stage.mkdir(parents=True,exist_ok=True)
assert (output/'ScreenCue').resolve().is_relative_to(root.resolve())
metadata=(root/'package-staging/version_info.txt').read_text(encoding='utf-8').replace('0.1.0-beta',version).replace('(0,1,0,0)','(0,1,1,0)')
(stage/'version_info.txt').write_text(metadata,encoding='utf-8')
args=['--clean','--noconfirm','--onedir','--windowed','--name','ScreenCue',
      '--icon',str(root/'package-staging/ScreenCue.ico'),
      '--version-file',str(stage/'version_info.txt'),
      '--distpath',str(output),'--workpath',str(root/'package-build'/version),
      '--specpath',str(stage)]
for file,destination in [('wordmark-original-readability-v4.png','assets'),('discord.svg','assets'),
                         ('fonts/oxanium/Oxanium-Medium.ttf','assets/fonts/oxanium'),
                         ('fonts/oxanium/OFL.txt','assets/fonts/oxanium')]:
    args+=['--add-data',f'{root/"assets"/file};{destination}']
for module in ['tkinter','PySide6.QtWebEngineCore','PySide6.QtQml','PySide6.QtQuick','PySide6.QtNetwork','PySide6.QtMultimedia']:
    args+=['--exclude-module',module]
args.append(str(root/'app.py'))
PyInstaller.__main__.run(args)

from prune_beta_runtime import prune
prune(output/'ScreenCue')

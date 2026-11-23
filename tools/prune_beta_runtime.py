"""Remove optional Qt PDF/virtual-keyboard plugin dependency trees not used by this Widgets app."""
from pathlib import Path
import pefile
def prune(root):
    root=Path(root).resolve()
    excluded={'qt6pdf.dll','qt6qml.dll','qt6qmlmeta.dll','qt6qmlmodels.dll','qt6qmlworkerscript.dll','qt6quick.dll','qt6virtualkeyboard.dll','qtvirtualkeyboardplugin.dll','qpdf.dll'}
    removed=[]
    for path in root.rglob('*'):
        if path.is_file() and path.name.lower() in excluded:
            assert path.resolve().is_relative_to(root.resolve())
            path.unlink();removed.append(path.name)
    for path in root.rglob('*'):
        if path.suffix.lower() not in ('.exe','.dll','.pyd'):continue
        pe=pefile.PE(str(path),fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
        for entry in getattr(pe,'DIRECTORY_ENTRY_IMPORT',[]):
            assert entry.dll.decode().lower() not in excluded, f'Needed dependency removed from {path.name}'
        pe.close()
    print(f'Pruned {len(removed)} unused PDF/virtual-keyboard runtime files; remaining PE import dependencies verified')

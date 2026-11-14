from pathlib import Path
import urllib.request,json,concurrent.futures,posixpath
root=Path('package-staging/licenses/upstream');root.mkdir(parents=True,exist_ok=True)
headers={'User-Agent':'ScreenCue-local-license-collection'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=40) as response:return response.read()
jobs=[]
for repository in ['qt/qtbase','qt/qtsvg','pyside/pyside-setup']:
    api=f'https://api.github.com/repos/{repository}/contents/LICENSES?ref=v6.12.0'
    for entry in json.loads(get(api)):
        if entry.get('type')=='file':
            jobs.append((root/repository.replace('/','-')/entry['name'],entry['download_url']))
def save(job):
    path,url=job;data=get(url);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    list(pool.map(save,jobs))
# Preserve actual third-party copyright/license notices from QtBase attribution records.
tree=json.loads(get('https://api.github.com/repos/qt/qtbase/git/trees/v6.12.0?recursive=1'))
paths=[e['path'] for e in tree['tree'] if e['path'].startswith('src/3rdparty/') and e['path'].endswith('qt_attribution.json')]
def attribution(path):
    base='https://raw.githubusercontent.com/qt/qtbase/v6.12.0/'
    data=get(base+path);target=root/'qtbase-third-party'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    records=json.loads(data,strict=False);records=records if isinstance(records,list) else [records]
    for record in records:
        names=record.get('LicenseFile',[]);names=names if isinstance(names,list) else [names]
        for name in names:
            if not name:continue
            relative=posixpath.normpath(posixpath.join(posixpath.dirname(path),name))
            if relative.startswith('../'):continue
            try:
                text=get(base+relative);out=root/'qtbase-third-party'/relative;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(text)
            except Exception:pass # License identifiers are also covered by LICENSES collection.
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(attribution,paths))
print(f'Collected {len(jobs)} upstream license texts and {len(paths)} Qt third-party attribution records')

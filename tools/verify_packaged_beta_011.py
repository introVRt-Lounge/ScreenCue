import os,subprocess,json,time
from pathlib import Path
root=Path.cwd();exe=(root/'package-verification/0.1.1-beta/extracted/ScreenCue/ScreenCue.exe').resolve()
profile=(root/'package-verification/0.1.1-beta/test-profile/settings.ini').resolve();profile.parent.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['PATH']=str(Path(os.environ['SystemRoot'])/'System32')+';'+os.environ['SystemRoot']
for key in ['PYTHONHOME','PYTHONPATH','VIRTUAL_ENV','QT_PLUGIN_PATH','QML2_IMPORT_PATH','QML_IMPORT_PATH']:
    env.pop(key,None)
for phase in ['first','relaunch']:
    report=(root/f'package-verification/0.1.1-beta/{phase}-report.json').resolve()
    result=subprocess.run([str(exe),'--package-check',phase,str(profile),str(report)],cwd=exe.parent,env=env,timeout=90)
    if not report.exists():raise RuntimeError(f'Packaged {phase} produced no report (exit {result.returncode})')
    data=json.loads(report.read_text(encoding='utf-8'))
    print(phase,':','PASS' if data['passed'] else 'FAIL',';',len(data['checks']),'checks;',data.get('error',''))
    assert result.returncode==0 and data['passed']
print('PASS: extracted executable passed both launches using only Windows system folders on PATH')

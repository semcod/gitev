import json, pathlib, re, subprocess
root=pathlib.Path(__file__).resolve().parent
rows=json.loads((root/'repositories.lock').read_text())['repositories']
for r in rows:
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',r['path']) or any(x in ('.','..') for x in r['path'].split('/')) or not re.fullmatch(r'[0-9a-f]{40}',r['revision'] or '') or r['url'] != 'https://github.com/'+r['path']+'.git':
        raise SystemExit('Unresolved or invalid dependency: '+r['path'])
for r in rows:
    p=root/r['path']
    if p.exists(): raise SystemExit('Refusing to overwrite '+str(p))
    p.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['git','clone','--no-checkout',r['url'],str(p)],check=True)
    subprocess.run(['git','-C',str(p),'checkout','--detach',r['revision']],check=True)

"""Local inventory and advisory epoch guard. No execution authority."""
import hashlib
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from .discovery import digest


def git(repo, *args):
    p = subprocess.run(['git','-C',str(repo),*args], capture_output=True, timeout=30)
    return p.stdout.decode(errors='replace').strip() if p.returncode == 0 else None


def identity(repo, org):
    if not (repo/'.git').exists():
        return {'status':'unverified','head':None,'remote_identity':None}
    remote = git(repo,'config','--get','remote.origin.url') or ''
    if remote.startswith('git@github.com:'):
        path = remote.split(':',1)[1]
    else:
        u = urlsplit(remote)
        path = u.path.lstrip('/') if u.hostname == 'github.com' and u.scheme in ('https','ssh') else ''
    name = path.removesuffix('.git').rstrip('/')
    valid = name.lower() == f'{org}/{repo.name}'.lower()
    return {'status':'remote_matches' if valid else 'unverified', 'head':git(repo,'rev-parse','HEAD'), 'remote_identity':name.lower() if valid else None}


def projects(root):
    for org in sorted(Path(root).iterdir()):
        if org.is_symlink() or not org.is_dir() or not re.fullmatch('[a-z0-9][a-z0-9-]*',org.name): continue
        if org.name in {"registry", "registry-preview", "federation"}: continue
        for repo in sorted(org.iterdir()):
            if repo.is_symlink() or not repo.is_dir() or not re.fullmatch('[a-z0-9][a-z0-9-]*',repo.name): continue
            yield org, repo


def inventory(root):
    rows=[]
    for org, repo in projects(root):
        files=[]
        for folder, dirs, names in os.walk(repo, followlinks=False):
            dirs[:]=sorted(d for d in dirs if not d.startswith('.') and d not in {'node_modules','vendor','build','dist','__pycache__'} and not (Path(folder)/d).is_symlink())
            for name in sorted(names):
                p=Path(folder)/name
                if p.is_symlink() or not p.is_file(): continue
                h=hashlib.sha256()
                with p.open('rb') as f:
                    for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
                files.append([p.relative_to(repo).as_posix(),h.hexdigest()])
        rows.append({'project':f'{org.name}/{repo.name}', **identity(repo,org.name), 'tree_digest':digest(files),'files':len(files)})
    return rows


def validate_epoch(snapshot, decision_revision, root):
    if snapshot.get('revision') != decision_revision: raise ValueError('STALE_DECISION')
    payload={k:v for k,v in snapshot.items() if k!='revision'}
    if digest(payload)!=decision_revision: raise ValueError('REGISTRY_DRIFT')
    if inventory(root)!=snapshot.get('inventory'): raise ValueError('WORKSPACE_CHANGED')
    return {'epoch_valid':True,'execution_authorized':False}

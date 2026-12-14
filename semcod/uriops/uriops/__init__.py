"""Read-only operational planning; no shell execution from model output."""
import argparse, json, subprocess, hashlib, shutil
from pathlib import Path
REGISTRY={
 'urn:uriops:git:inspect': ['git','status','--porcelain'],
 'urn:uriops:git:tree': ['git','ls-tree','-r','--name-only','HEAD'],
 'urn:uriops:code:context': ['code2llm','--help'],
 'urn:uriops:nlp:translate': ['nlp2cmd','--help'],
}
def inspect(repo, operation):
    if operation not in REGISTRY: raise ValueError('unknown operation')
    return subprocess.run(REGISTRY[operation],cwd=repo,check=True,capture_output=True,text=True,timeout=60).stdout

def plan(source, target, paths):
    source,target=Path(source).resolve(),Path(target).resolve()
    if source==target or source in target.parents or target in source.parents: raise ValueError('overlapping repositories')
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
    items=[]
    for name in sorted(set(paths)):
        p=Path(name)
        if p.is_absolute() or '..' in p.parts or '.git' in p.parts or not p.parts: raise ValueError('invalid path')
        data=subprocess.check_output(['git','show',f'{head}:{p.as_posix()}'],cwd=source)
        items.append({'path':p.as_posix(),'sha256':hashlib.sha256(data).hexdigest()})
    return {'source_head':head,'source':str(source),'target':str(target),'files':items,'authorized':False,'steps':['validate_governance','allocate_worktrees','copy_verified_blobs','repair_imports','test_target','test_consumers','review','publish_target','migrate_consumers']}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--registry',action='store_true'); p.add_argument('--source'); p.add_argument('--target'); p.add_argument('paths',nargs='*'); a=p.parse_args()
    print(json.dumps(REGISTRY if a.registry else plan(a.source,a.target,a.paths),indent=2))

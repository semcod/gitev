"""Read-only source extraction into a disposable new directory."""
import argparse, hashlib, json, os, shutil, subprocess, tempfile, time
from pathlib import Path

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],timeout=60)

def rewrite_imports(text, old, new):
    import libcst as cst
    class Rewrite(cst.CSTTransformer):
        def replace(self,node):
            name=cst.Module([]).code_for_node(node)
            if name==old or name.startswith(old+'.'):
                return cst.parse_expression(new+name[len(old):])
            return node
        def leave_ImportFrom(self, original_node, updated_node):
            if updated_node.relative or updated_node.module is None: return updated_node
            return updated_node.with_changes(module=self.replace(updated_node.module))
    return cst.parse_module(text).visit(Rewrite()).code

def extract(source, destination, paths):
    source=Path(source).resolve(); destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink(): raise ValueError('destination must not exist')
    if source in destination.resolve().parents: raise ValueError('destination inside source')
    head=git(source,'rev-parse','HEAD').decode().strip(); t=time.monotonic(); files=[]
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage=Path(tmp)/'candidate'; stage.mkdir()
        for name in sorted(set(paths)):
            p=Path(name)
            if not p.parts or p.is_absolute() or any(x.lower() in ('.git','..') for x in p.parts): raise ValueError('unsafe path')
            entry=git(source,'ls-tree','-z',head,'--',p.as_posix()).split(b'\0')
            if len(entry)!=2 or not entry[0]: raise ValueError('not a single tracked file')
            meta,actual=entry[0].split(b'\t',1); mode,kind,oid=meta.split()
            if actual!=os.fsencode(p.as_posix()) or kind!=b'blob' or mode not in (b'100644',b'100755'): raise ValueError('unsupported file')
            data=git(source,'cat-file','blob',oid.decode()); target=stage/p; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(data); target.chmod(0o755 if mode==b'100755' else 0o644)
            files.append({'path':p.as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':oid.decode()})
        if not files: raise ValueError('empty selection')
        if destination.exists(): raise ValueError('destination appeared')
        stage.rename(destination)
    return {'source_head':head,'files':files,'elapsed_ms':round((time.monotonic()-t)*1000,3),'authorized':False,'history_preserved':False}

def main():
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('destination'); p.add_argument('paths',nargs='+'); a=p.parse_args(); print(json.dumps(extract(a.source,a.destination,a.paths),indent=2))

"""Static Python symbol lineage. Matches are hypotheses, never URI aliases."""
import ast
import hashlib
import os
from pathlib import Path
from collections import defaultdict
from .epoch import projects
from .discovery import digest
from .semantic import fingerprint, candidates


def collect(root, only=None):
    rows, errors = [], []
    for org, repo in projects(root):
        project = f'{org.name}/{repo.name}'
        if only is not None and project not in only:
            continue
        for folder, dirs, names in os.walk(repo, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in {'node_modules','vendor','build','dist','__pycache__'} and not (Path(folder)/d).is_symlink())
            for name in sorted(names):
                p = Path(folder)/name
                if p.is_symlink() or p.suffix != '.py' or not p.is_file(): continue
                rel = p.relative_to(repo).as_posix()
                try:
                    if p.stat().st_size > 2_000_000: raise ValueError('size')
                    raw = p.read_bytes(); tree = ast.parse(raw)
                except (SyntaxError, ValueError, OSError, UnicodeError) as exc:
                    errors.append({'project':project,'path':rel,'error':type(exc).__name__}); continue
                def visit(nodes, prefix=''):
                    for n in nodes:
                        if isinstance(n, ast.ClassDef): visit(n.body, prefix+n.name+'.')
                        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            symbol = prefix+n.name
                            rows.append({'project':project,'path':rel,'symbol':symbol,'id':digest([project,rel,symbol,n.lineno]),'ast':digest(ast.dump(n,include_attributes=False)), 'contract':digest([type(n).__name__,ast.dump(n.args),ast.dump(n.returns) if n.returns else None]),'body_fingerprint':fingerprint(n),'blob':hashlib.sha256(raw).hexdigest()})
                visit(tree.body)
    return sorted(rows,key=lambda r:r['id']), errors


def compare(old, new):
    # Match exact AST only; duplicates anywhere in either snapshot are ambiguous.
    a,b=defaultdict(list),defaultdict(list)
    for r in old: a[r['ast']].append(r)
    for r in new: b[r['ast']].append(r)
    moves=[]
    for key in sorted(a.keys() & b.keys()):
        if len(a[key]) != 1 or len(b[key]) != 1: continue
        x,y=a[key][0],b[key][0]
        if x['project']==y['project'] or x['contract']!=y['contract']: continue
        moves.append({'source':x,'target':y,'status':'candidate','execution_allowed':False,'alias_allowed':False})
    groups=defaultdict(set)
    for m in moves: groups[m['source']['project']].add(m['target']['project'])
    return {'moves':moves,'structural_candidates':candidates(old,new),'split_candidates':[{'source':k,'targets':sorted(v)} for k,v in sorted(groups.items()) if len(v)>1]}

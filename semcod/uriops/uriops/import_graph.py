"""Static import evidence, never imports or executes discovered code."""
import ast
import os
from collections import defaultdict
from pathlib import Path
from .epoch import projects


def graph(root):
    providers = defaultdict(set)
    files = []
    unknown = set()
    for org, repo in projects(root):
        key = f'{org.name}/{repo.name}'
        for folder, dirs, names in os.walk(repo, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in {'node_modules','vendor','build','dist','__pycache__'} and not (Path(folder)/d).is_symlink())
            for name in sorted(names):
                p = Path(folder)/name
                if p.is_symlink() or p.suffix != '.py' or not p.is_file(): continue
                rel = p.relative_to(repo)
                parts = rel.parts[1:] if rel.parts[0] == 'src' else rel.parts
                module = list(parts[:-1]) + ([p.stem] if p.stem != '__init__' else [])
                if module and all(x.isidentifier() for x in module) and module[0] not in {'tests','test','examples','scripts'}:
                    providers['.'.join(module)].add(key)
                    # Namespace packages can have multiple providers.
                    for i in range(1,len(module)): providers['.'.join(module[:i])].add(key)
                files.append((key,p,rel))
    evidence = set()
    ambiguous = set()
    for key,p,rel in files:
        try:
            if p.stat().st_size > 2_000_000: raise ValueError('size')
            tree = ast.parse(p.read_bytes())
        except (OSError,ValueError,SyntaxError,UnicodeError):
            unknown.add(key); continue
        for n in ast.walk(tree):
            if isinstance(n,ast.Import): names = [a.name for a in n.names]
            elif isinstance(n,ast.ImportFrom) and not n.level and n.module:
                names = [n.module+'.'+a.name if n.module+'.'+a.name in providers else n.module for a in n.names]
            else: continue
            for name in names:
                matches = providers.get(name,set())
                if len(matches)>1: ambiguous.add(name)
                for provider in matches - {key}:
                    evidence.add((key,provider,rel.as_posix(),n.lineno,name))
    return {'edges':[list(x) for x in sorted({(e[0],e[1]) for e in evidence})], 'evidence':[dict(zip(('consumer','provider','path','line','module'),e)) for e in sorted(evidence)], 'unknown':sorted(unknown),'ambiguous':sorted(ambiguous),'complete':False}

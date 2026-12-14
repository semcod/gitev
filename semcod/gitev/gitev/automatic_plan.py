"""Review-only extraction proposals using the existing executor and compiler."""
import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from .four_state import inventory
from .multi_repo import prepare
from .recipe_execute import move
from .extraction import generate
from uriops.discovery import digest
from uriops.refresh import refresh


def propose(config, target_file, compiler, out):
    root = Path(config['root']).resolve()
    source, target = (Path(config[k]).resolve() for k in ('source','target'))
    projects = {p.relative_to(root).as_posix(): str(p) for p in (source,target)}
    if len(projects) != 2 or any(not re.fullmatch(r'[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*', k) for k in projects):
        raise ValueError('two org/repo projects required')
    src, dst = projects
    rel = Path(target_file)
    if rel.is_absolute() or '..' in rel.parts or rel.suffix != '.py' or not (target/rel.parent).is_dir():
        raise ValueError('invalid target file')
    out = Path(out).resolve()
    if out.is_relative_to(root) or root.is_relative_to(out):
        raise ValueError('output must be separate from workspace')
    before = {k: inventory(v) for k,v in projects.items()}
    candidates = []
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        prepare(projects,temp/'snapshot')
        base = temp/'snapshot/candidate'
        revision = refresh(base,temp/'registry')['revision']
        for path in sorted(before[src]):
            if not path.endswith('.py'): continue
            try:
                text = (base/src/path).read_text()
                tree = ast.parse(text)
            except (UnicodeError,SyntaxError): continue
            for node in tree.body:
                if not isinstance(node,ast.FunctionDef): continue
                a,b = temp/'source.py',temp/'target.py'
                a.write_text(text)
                original = base/dst/rel
                b.write_text(original.read_text() if original.exists() else '')
                try: move(a,b,node.name)
                except (ValueError,SyntaxError): continue
                candidates.append(src+'/'+path+'::'+node.name)
        if not candidates: raise ValueError('no supported extraction candidates')
        if before != {k: inventory(v) for k,v in projects.items()}: raise ValueError('workspace drift')
        baselines = {k:'urn:sha256:'+digest(v) for k,v in before.items()}
        report = {'snapshot_id':digest(before),'candidates':[{'status':'review_hypothesis','entities':[c]} for c in candidates]}
        proposal = generate(report,0,dst+'/'+rel.as_posix(),revision,baselines)
        dsl = temp/'plan.refactor'; dsl.write_text(proposal['dsl'])
        plan = json.loads(subprocess.check_output([sys.executable,str(Path(compiler).resolve()),str(dsl)],text=True,timeout=30))
    out.mkdir(parents=True,exist_ok=False)
    result = dict(proposal,candidates=candidates,selected=candidates[0],status='review_only',publication_authorized=False)
    for name,value in [('proposal.json',result),('plan.json',plan)]:
        (out/name).write_text(json.dumps(value,indent=2))
    (out/'plan.refactor').write_text(proposal['dsl'])
    return result

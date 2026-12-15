"""Disposable, operator-approved native container demonstration."""
import argparse
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from gitev.extraction import generate
from gitev.four_state import inventory
from gitev.multi_repo import prepare
from gitev.fingerprints import digest_json_strict
from gitev.operator_grant import issue, write_new
from gitev.grant_files import load_credentials
from gitev.sandbox_transaction import execute_granted
from gitev.container_runtime import probe
from gitev.session_export import export
from uriops.discovery import digest
from uriops.refresh import refresh


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--image', required=True)
    p.add_argument('--engine', choices=['docker','podman'], default='podman')
    p.add_argument('--prepare-only', action='store_true')
    p.add_argument('--gif', action='store_true')
    a = p.parse_args(argv)
    if not isinstance(a.image, str) or a.image.startswith('-') or not re.fullmatch(r'[^\s,]+@sha256:[0-9a-f]{64}', a.image):
        print('digest-pinned image required', flush=True); return 2
    out = a.out.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    root = out/'repos'
    projects = {}
    for name in ('old','new'):
        folder = root/'demo'/name
        folder.mkdir(parents=True)
        projects['demo/'+name] = str(folder)
        (folder/'pyproject.toml').write_text('[project]\nname="'+name+'"\nversion="1.0"\n')
        (folder/(name+'.py')).write_text('def parse(x):\n    return x+1\n' if name=='old' else '')
        if name=='old':
            (folder/'consumer.py').write_text('from old import parse\n')
        subprocess.run(['git','init','-q',str(folder)],check=True)
        subprocess.run(['git','-C',str(folder),'add','.'],check=True)
        subprocess.run(['git','-C',str(folder),'-c','user.name=Demo','-c','user.email=demo@example.invalid','commit','-qm','baseline'],check=True)
    before = {k:inventory(v) for k,v in projects.items()}
    prepare(projects,out/'preview')
    rev = refresh(out/'preview/candidate',out/'preview-registry')['revision']
    proposal = generate({'snapshot_id':'demo','candidates':[{'status':'review_hypothesis','entities':['demo/old/old.py::parse']}]},0,'demo/new/new.py',rev,{k:'urn:sha256:'+digest(v) for k,v in before.items()},consumers=[{'source':'demo/old/consumer.py','old_module':'old','new_module':'new'}])
    dsl=out/'plan.refactor'; dsl.write_text(proposal['dsl'])
    compiler=Path(__file__).resolve().parents[1]/'wellmanifest/refactoring/compiler.py'
    plan=json.loads(subprocess.check_output([sys.executable,str(compiler),str(dsl)],text=True))
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=sorted({s['operation'] for s in plan['steps']}))
    roots={k:'.' for k in projects}
    config=dict(root=str(root),source=projects['demo/old'],target=projects['demo/new'],engine=a.engine)
    for name,value in [('plan',plan),('policy',policy),('roots',roots),('config',config)]:
        write_new(out/(name+'.json'),value)
    suite=out/'suite'; suite.mkdir(); os.chmod(suite, 0o755)
    (suite/'test_behavior.py').write_text('import unittest\nfrom consumer import parse\nclass Test(unittest.TestCase):\n    def test_parse(self):\n        self.assertEqual(parse(4),5)\n')
    os.chmod(suite/'test_behavior.py', 0o644)
    print(dsl.read_text(),flush=True)
    if a.prepare_only:
        print('Prepared only; no authorization issued.'); return 0
    if not probe(a.engine)['ready']:
        print('Container engine unavailable; execution blocked.'); return 2
    if input('Review plan and policy. Type APPROVE to execute disposable demo: ')!='APPROVE':
        return 2
    secure=out/'secure'; secure.mkdir(mode=0o700)
    trust=secure/'trust.json'; grant=secure/'grant.json'
    write_new(trust,{'demo':secrets.token_hex(32)})
    issue(config,plan,policy,suite,roots,a.image,trust,'demo',grant)
    result=execute_granted(plan,projects,out/'session',a.image,suite,roots,policy=policy,engine=a.engine,record_replay=True,**load_credentials(grant,trust,secure))
    report={'execution':result,'originals_preserved':all(inventory(v)==before[k] for k,v in projects.items()),'production_ready':False}
    try:
        export(out/'session',out/'export',gif=a.gif)
        report['export']='complete'
    except Exception as exc:
        report['export']='failed: '+type(exc).__name__
    write_new(out/'demo-report.json',report)
    print(json.dumps(report,indent=2))
    return 0 if result['status']=='sandbox_candidate' and report['originals_preserved'] and report['export']=='complete' else 1

if __name__=='__main__':
    raise SystemExit(main())

import json, os, subprocess, sys
from pathlib import Path
import pytest
from gitev.extraction import generate
from gitev.recipe_execute import execute
from gitev.four_state import inventory
from uriops.discovery import digest
from uriops.refresh import refresh
from uriops.epoch import inventory as registry_inventory

@pytest.mark.parametrize('success',[True,False])
def test_recipe_e2e(tmp_path, success):
    root=tmp_path/'repos'; projects={}
    for repo in ('old','new','consumer'):
        p=root/'org'/repo; p.mkdir(parents=True); projects['org/'+repo]=str(p)
        (p/'pyproject.toml').write_text('[project]\nname="'+repo+'"\nversion="1.0"\n')
        (p/(repo+'.py')).write_text('def parse(x):\n    return x+1\n' if repo=='old' else 'from old import parse\n' if repo=='consumer' else '')
        subprocess.run(['git','init','-q',str(p)],check=True)
        subprocess.run(['git','-C',str(p),'add','.'],check=True)
        subprocess.run(['git','-C',str(p),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','baseline'],check=True)
    before={k:inventory(v) for k,v in projects.items()}
    # Include consumer in plan via a separate observation-only step, not an import rewrite.
    from gitev.multi_repo import prepare
    prepare(projects,tmp_path/'preview')
    revision=refresh(tmp_path/'preview/candidate',tmp_path/'registry')['revision']
    proposal=generate({'snapshot_id':'fixture','candidates':[{'status':'review_hypothesis','entities':['org/old/old.py::parse']}]},0,'org/new/new.py',revision,{k:'urn:sha256:'+digest(v) for k,v in before.items()},consumers=[{'source':'org/consumer/consumer.py','old_module':'old','new_module':'new'}])
    # Explicit, signed rewrite; negative case intentionally targets a missing module.
    dsl=tmp_path/'plan.refactor'; dsl.write_text(proposal['dsl'] if success else proposal['dsl'].replace('"new_module": "new"','"new_module": "missing"'))
    compiler=Path(__file__).resolve().parents[3]/'wellmanifest/refactoring/compiler.py'
    plan=json.loads(subprocess.check_output([sys.executable,str(compiler),str(dsl)],text=True))
    suite=tmp_path/'suite'; suite.mkdir(); (suite/'test_behavior.py').write_text('import unittest\nfrom consumer import parse\nclass Test(unittest.TestCase):\n    def test_parse(self):\n        self.assertEqual(parse(4),5)\n')
    observed=[]
    def runner(cmd, **kwargs):
        # Only execute our own trusted synthetic fixture, not arbitrary repository code.
        phase=next(x.split('src=',1)[1].split(',dst=',1)[0] for x in cmd if x.startswith('type=bind,src=') and ',dst=/workspace,' in x)
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(phase)/k) for k in sorted(projects)),PYTHONDONTWRITEBYTECODE='1')
        p=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(suite),'-v'],cwd=suite,env=env,capture_output=True,text=True,timeout=10)
        observed.append((Path(phase).name,p.returncode))
        return p
    out=tmp_path/'session'
    from gitev.sandbox_transaction import execute_granted
    from gitev.execution_authorization import binding
    from gitev.fingerprints import digest_json_strict
    from gitev.mesh_auth import sign
    import secrets, time
    image='fixture@sha256:'+'a'*64
    roots={k:'.' for k in projects}
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=sorted({s['operation'] for s in plan['steps']}))
    key=secrets.token_bytes(32)
    grant=sign({'binding':binding(plan,projects,policy,image,suite,roots,'docker'),'nonce':secrets.token_hex(32)},key,'fixture','recipe-executor','execution-grant',int(time.time()))
    result=execute_granted(plan,projects,out,image,suite,roots,runner=runner,policy=policy,envelope=grant,trust={'fixture':key},state=tmp_path/'secure')
    assert result['status']==('sandbox_candidate' if success else 'rolled_back'),result
    assert ('candidate',1) in observed
    assert all(inventory(v)==before[k] for k,v in projects.items())
    assert not result['publication_authorized']
    snapshot=json.loads((out/'registry/current.json').read_text())
    assert snapshot['inventory']==registry_inventory(out/'candidate')
    if success:
        assert 'from new import parse' in (out/'candidate/org/consumer/consumer.py').read_text()
        assert 'def parse' in (out/'candidate/org/new/new.py').read_text()
        assert any(s['operation']=='refactor.rewrite_import' and s['id'] in result['completed'] for s in plan['steps'])
    else:
        assert all(inventory(out/'candidate'/k)==v for k,v in before.items())
        assert (out/'failed-candidate').exists()

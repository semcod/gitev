import subprocess
import pytest
from gitev.semantic_duplication import analyze
from gitev.consolidation import propose


def test_consolidation(tmp_path):
    for name in ('a','b'):
        p=tmp_path/'org'/name; p.mkdir(parents=True)
        def git(*args): subprocess.run(['git','-C',str(p),*args],check=True,capture_output=True)
        git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
        (p/'core.py').write_text(f'def {name}(x, /): return x + 1\n')
        git('add','.'); git('commit','-m','initial')
    report=analyze(tmp_path,['org']); group=report['candidates'][0]
    args=(tmp_path,report,group['sha256'],group['occurrences'][0],'a'*64,{'org/a':'urn:sha256:'+'b'*64,'org/b':'urn:sha256:'+'c'*64})
    result=propose(*args)
    assert not result['execution_authorized'] and len(result['alternatives'])==1
    assert 'refactor.remove_duplication' not in result['evidence_dsl']
    from pathlib import Path
    import json, sys
    compiler=Path(__file__).resolve().parents[3]/'wellmanifest/refactoring/compiler.py'
    dsl=tmp_path/'evidence.refactor'; dsl.write_text(result['evidence_dsl'])
    compiled=json.loads(subprocess.check_output([sys.executable,str(compiler),str(dsl)]))
    assert len(compiled['steps'])==8 and not compiled['execution_authorized']
    group['occurrences'][1]['line']=99
    with pytest.raises(ValueError): propose(*args)

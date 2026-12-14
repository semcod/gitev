import json
from pathlib import Path
from gitev.automatic_plan import propose


def test_proposal(tmp_path):
    root=tmp_path/'repos'; a=root/'org/a'; b=root/'org/b'
    for p in (a,b): p.mkdir(parents=True); (p/'pyproject.toml').write_text('[project]\nname="'+p.name+'"\nversion="1.0"\n')
    text='def add(x):\n    return x+1\n\ndef unsafe(x):\n    return other(x)\n'
    (a/'core.py').write_text(text)
    compiler=Path(__file__).resolve().parents[3]/'wellmanifest/refactoring/compiler.py'
    result=propose(dict(root=str(root),source=str(a),target=str(b)), 'core.py',compiler,tmp_path/'out')
    assert result['candidates']==['org/a/core.py::add']
    assert not result['execution_authorized']
    assert (a/'core.py').read_text()==text and not (b/'core.py').exists()
    plan=json.loads((tmp_path/'out/plan.json').read_text())
    assert any(s['operation']=='refactor.extract_function' for s in plan['steps'])

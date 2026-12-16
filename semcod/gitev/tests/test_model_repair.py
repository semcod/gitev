import json
import pytest
from gitev.multi_repo import prepare
from gitev.model_repair import repair
from gitev.typed_patch import digest

@pytest.mark.parametrize('success',[True,False])
def test_model_repair(tmp_path,success):
    a=tmp_path/'a'; a.mkdir(); original='def f():\n    return 0\n'; (a/'a.py').write_text(original)
    b=tmp_path/'b'; b.mkdir(); (b/'b.py').write_text('pass'); out=tmp_path/'session'; prepare({'org/a':str(a),'org/b':str(b)},out)
    path=out/'candidate/org/a/a.py'
    def probe():
        ok=success and 'return 1' in path.read_text()
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression'}]}}
    def selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen3.5:4b','registry_revision':json.loads(registry.read_text())['revision']}
    seen=[]
    def generator(prompt,*args,**kwargs):
        seen.append(prompt)
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'return 0','new':'return 1'})}
    result=repair(out,'org/a/a.py',probe,selector=selector,generator=generator)
    assert result['status']==('sandbox_repaired' if success else 'repair_reverted')
    assert path.read_text()==(original.replace('return 0','return 1') if success else original)
    assert (a/'a.py').read_text()==original
    assert result['llm_calls']==2 and not result['publication_authorized']
    assert seen and {'module':'a','symbol':'f'} in json.loads(seen[0].splitlines()[-1])['available_symbols']

def test_model_repair_passes_relocated_symbols(tmp_path):
    a=tmp_path/'a'/'pkg'; a.mkdir(parents=True)
    b=tmp_path/'b'/'pkg'; b.mkdir(parents=True)
    original='def run():\n    from .utils import module_of\n    return module_of("a.b.c")\n'
    (a/'calls.py').write_text(original)
    (b/'module_utils.py').write_text('def module_of(x):\n    return x\n')
    out=tmp_path/'session'
    prepare({'org/a':str(tmp_path/'a'),'org/b':str(tmp_path/'b')},out)
    path=out/'candidate/org/a/pkg/calls.py'
    def probe():
        ok='from pkg.module_utils import module_of' in path.read_text()
        diag='' if ok else "ImportError: cannot import name 'module_of' from 'pkg.utils'"
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression','diagnostic':diag}]}}
    def selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen3.5:4b','registry_revision':json.loads(registry.read_text())['revision']}
    seen=[]
    def generator(prompt,*args,**kwargs):
        seen.append(prompt)
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'    from .utils import module_of','new':'    from pkg.module_utils import module_of'})}
    result=repair(out,'org/a/pkg/calls.py',probe,selector=selector,generator=generator)
    assert result['status']=='sandbox_repaired'
    payload=json.loads(seen[0].splitlines()[-1])
    assert payload['relocated_symbols']==[{'module':'pkg.module_utils','symbol':'module_of'}]
    assert payload['available_symbols']==[{'module':'pkg.module_utils','symbol':'module_of'}]

def test_model_repair_src_layout_and_mixed_import_split(tmp_path):
    a=tmp_path/'a'/'src'/'usbc'; a.mkdir(parents=True)
    b=tmp_path/'b'/'src'/'fixop'; b.mkdir(parents=True)
    original='from .pd import decode_pdo, max_power_w\n\ndef f():\n    return decode_pdo(0), max_power_w([])\n'
    (a/'cli.py').write_text(original)
    (b/'usb_pd.py').write_text('def max_power_w(pdos):\n    return 0.0\n')
    out=tmp_path/'session'
    prepare({'org/a':str(tmp_path/'a'),'org/b':str(tmp_path/'b')},out)
    path=out/'candidate/org/a/src/usbc/cli.py'
    def probe():
        ok='from .pd import decode_pdo\nfrom fixop.usb_pd import max_power_w' in path.read_text()
        diag='' if ok else "ImportError: cannot import name 'max_power_w' from 'usbc.pd'"
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression','diagnostic':diag}]}}
    def selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen3.5:4b','registry_revision':json.loads(registry.read_text())['revision']}
    seen=[]
    def generator(prompt,*args,**kwargs):
        seen.append(prompt)
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'from .pd import decode_pdo, max_power_w','new':'from .pd import decode_pdo\nfrom fixop.usb_pd import max_power_w'})}
    result=repair(out,'org/a/src/usbc/cli.py',probe,selector=selector,generator=generator,roots={'org/a':'src','org/b':'src'})
    assert result['status']=='sandbox_repaired'
    payload=json.loads(seen[0].splitlines()[-1])
    assert payload['relocated_symbols']==[{'module':'fixop.usb_pd','symbol':'max_power_w'}]
    assert payload['import_repairs']==[{'old_line':'from .pd import decode_pdo, max_power_w','keep_import':'from .pd import decode_pdo','add_import':'from fixop.usb_pd import max_power_w','replacement':'from .pd import decode_pdo\nfrom fixop.usb_pd import max_power_w'}]

def test_model_repair_name_error_same_file_insertion(tmp_path):
    a=tmp_path/'a'/'src'/'retire'; a.mkdir(parents=True)
    b=tmp_path/'b'/'src'/'content'; b.mkdir(parents=True)
    original='import urllib.request\n\ndef publish(entry):\n    return dsl_for(entry)\n'
    (a/'publish.py').write_text(original)
    (b/'uribus_dsl.py').write_text('def dsl_for(entry):\n    return str(entry)\n')
    out=tmp_path/'session'
    prepare({'org/a':str(tmp_path/'a'),'org/b':str(tmp_path/'b')},out)
    path=out/'candidate/org/a/src/retire/publish.py'
    def probe():
        ok='from content.uribus_dsl import dsl_for' in path.read_text()
        diag='' if ok else "NameError: name 'dsl_for' is not defined"
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression','diagnostic':diag}]}}
    def selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen3.5:4b','registry_revision':json.loads(registry.read_text())['revision']}
    seen=[]
    def generator(prompt,*args,**kwargs):
        seen.append(prompt)
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'import urllib.request','new':'import urllib.request\nfrom content.uribus_dsl import dsl_for'})}
    result=repair(out,'org/a/src/retire/publish.py',probe,selector=selector,generator=generator,roots={'org/a':'src','org/b':'src'})
    assert result['status']=='sandbox_repaired'
    payload=json.loads(seen[0].splitlines()[-1])
    assert payload['relocated_symbols']==[{'module':'content.uribus_dsl','symbol':'dsl_for'}]
    assert payload['import_repairs']==[{'old_line':'import urllib.request','keep_import':'import urllib.request','add_import':'from content.uribus_dsl import dsl_for','replacement':'import urllib.request\nfrom content.uribus_dsl import dsl_for'}]

def test_model_repair_bounds_large_file_and_diagnostics_for_small_ctx(tmp_path):
    a=tmp_path/'a'/'src'/'content'; a.mkdir(parents=True)
    b=tmp_path/'b'/'src'/'portalmenu'; b.mkdir(parents=True)
    padding='x' * 11500
    original=(
        'from . import __version__, views\n\n'
        f'PAGE = "{padding}"\n\n'
        'def decide():\n    return is_loopback("127.0.0.1")\n'
    )
    (a/'server.py').write_text(original)
    (b/'net.py').write_text('def is_loopback(ip):\n    return ip == "127.0.0.1"\n')
    out=tmp_path/'session'
    prepare({'org/a':str(tmp_path/'a'),'org/b':str(tmp_path/'b')},out)
    path=out/'candidate/org/a/src/content/server.py'
    long_diag=('header\n' * 600) + "NameError: name 'is_loopback' is not defined\n"
    def probe():
        ok='from portalmenu.net import is_loopback' in path.read_text()
        diag='' if ok else long_diag
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression','diagnostic':diag}]}}
    def selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen3.5:4b','registry_revision':json.loads(registry.read_text())['revision']}
    seen=[]
    def generator(prompt,*args,**kwargs):
        seen.append(prompt)
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'from . import __version__, views','new':'from . import __version__, views\nfrom portalmenu.net import is_loopback'})}
    result=repair(out,'org/a/src/content/server.py',probe,selector=selector,generator=generator,roots={'org/a':'src','org/b':'src'})
    assert result['status']=='sandbox_repaired'
    payload=json.loads(seen[0].splitlines()[-1])
    assert payload['before_sha256']==digest(original.encode())
    assert len(payload['code'])<=3000
    assert 'from . import __version__, views' in payload['code']
    assert len(payload['sensor_changes'][0]['diagnostic'])<=1200
    assert "NameError: name 'is_loopback' is not defined" in payload['sensor_changes'][0]['diagnostic']
    assert payload['import_repairs'][0]['replacement']=='from . import __version__, views\nfrom portalmenu.net import is_loopback'

def test_model_repair_respects_custom_generator_allowlist(tmp_path):
    a=tmp_path/'a'; a.mkdir(); original='def f():\n    return 0\n'; (a/'a.py').write_text(original)
    b=tmp_path/'b'; b.mkdir(); (b/'b.py').write_text('pass'); out=tmp_path/'session'; prepare({'org/a':str(a),'org/b':str(b)},out)
    path=out/'candidate/org/a/a.py'
    def probe():
        ok='return 1' in path.read_text()
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression'}]}}
    asked=[]
    def selector(diag,registry,root,events,strategies,*args,**kwargs):
        asked.append(list(strategies))
        return {'status':'advisory','strategy':strategies[0],'registry_revision':json.loads(registry.read_text())['revision']}
    def bad_selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen2.5-coder:3b','registry_revision':json.loads(registry.read_text())['revision']}
    def generator(prompt,events,*args,model='qwen3.5:4b',**kwargs):
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'return 0','new':'return 1'})}
    with pytest.raises(ValueError,match='unsupported generator allowlist'):
        repair(out,'org/a/a.py',probe,selector=selector,generator=generator,generators=['qwen2.5-coder:3b'])
    blocked=repair(out,'org/a/a.py',probe,selector=bad_selector,generator=generator,generators=['qwen3.5:4b'])
    assert blocked['status']=='blocked'
    res=repair(out,'org/a/a.py',probe,selector=selector,generator=generator,generators=['qwen3.5:4b'])
    assert res['status']=='sandbox_repaired' and res['model']=='qwen3.5:4b'
    assert asked==[['qwen3.5:4b']]


def test_multi_session_rejects_broken_json_without_writing(tmp_path):
    root = tmp_path / 'package'
    root.mkdir()
    original = 'def f():\n    return 0\n'
    (root / 'a.py').write_text(original)
    other = tmp_path / 'other'
    other.mkdir()
    (other / 'b.py').write_text('pass')
    out = tmp_path / 'session'
    prepare({'org/a': str(root), 'org/b': str(other)}, out)

    def probe():
        return {'results': {'baseline': {}, 'candidate': {}}, 'suite_passed': False,
                'diff': {'changes': [{'before': 'pass', 'after': 'fail', 'classification': 'regression'}]}}

    def choose(diag, registry, *args, **kwargs):
        return {'status': 'advisory', 'strategy': 'qwen3.5:4b',
                'registry_revision': json.loads(registry.read_text())['revision']}

    result = repair(out, 'org/a/a.py', probe, selector=choose,
                    generator=lambda *args, **kwargs: {'content': '{"private"'})
    assert result['status'] == 'proposal_rejected' and result['reason'] == 'invalid_json'
    assert result['llm_calls'] == 2
    assert not result['publication_authorized'] and not result['execution_authorized']
    assert (out / 'candidate/org/a/a.py').read_text() == original
    assert 'private' not in (out / 'events.jsonl').read_text()

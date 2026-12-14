import hashlib
import json
import importlib
import pytest

@pytest.mark.parametrize('module,strict', [(m,True) for m in ['architecture_decision','architecture_history','distributed_cache']]+[(m,False) for m in ['mesh_analysis','migration_scheduler','registry_evolution']])
def test_json_legacy(module,strict):
    digest=importlib.import_module('gitev.'+module).digest
    for value in [None, {'z':'żółć','a':[1,True,None]}, -0.0, [], {'x':1e100}]:
        assert digest(value)==hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=not strict).encode()).hexdigest()
    if strict:
        with pytest.raises(ValueError): digest(float('nan'))
    else:
        assert digest(float('nan'))==hashlib.sha256(b'NaN').hexdigest()

@pytest.mark.parametrize('module',['duplication','promotion','typed_patch'])
def test_bytes_legacy(module):
    digest=importlib.import_module('gitev.'+module).digest
    for data in [b'',b'abc',bytes(range(256))]:
        assert digest(data)==hashlib.sha256(data).hexdigest()

import pytest
from gitev.mesh_auth import sign, verify

KEY = b'a'*32

def test_authenticated_envelope():
    e = sign({'job': 1}, KEY, 'coordinator', 'worker', 'job', 100)
    assert verify(e, {'coordinator': KEY}, 'worker', 'job', 101) == {'job': 1}
    for changed in [dict(e, payload={'job':2}), dict(e, sender='other'), dict(e, mac='0'*64)]:
        with pytest.raises(ValueError):
            verify(changed, {'coordinator': KEY}, 'worker', 'job', 101)

@pytest.mark.parametrize('audience,kind,now', [('other','job',101),('worker','receipt',101),('worker','job',161),('worker','job',99)])
def test_reject_context(audience,kind,now):
    e = sign({}, KEY, 'coordinator','worker','job',100)
    with pytest.raises(ValueError):
        verify(e, {'coordinator':KEY}, audience,kind,now)

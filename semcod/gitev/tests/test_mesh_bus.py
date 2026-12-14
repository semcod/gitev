import pytest
from gitev import mesh_bus
from gitev.mesh_analysis import digest

class Bus:
    def register_handler(self, uri, handler, allowed_roles):
        assert uri == mesh_bus.URI
        assert allowed_roles == (mesh_bus.ROLE,)
        self.handler = handler
    def call(self, uri, arguments, **kwargs):
        assert kwargs['roles'] == (mesh_bus.ROLE,)
        return dict(result=self.handler(arguments, None), plan_event_id='p', log_event_id='l')

def test_bridge(tmp_path, monkeypatch):
    job = dict(project='org/repo', commit='abc', operation=mesh_bus.URI)
    job['job_id'] = digest(job)
    body = dict(project='org/repo', commit='abc', job_id=job['job_id'], rows=[])
    monkeypatch.setattr(mesh_bus, 'execute', lambda root, job: dict(body, sha256=digest(body)))
    bus = Bus(); mesh_bus.register(bus, tmp_path)
    assert mesh_bus.dispatch(bus, job, 'operator')['log_event_id'] == 'l'
    with pytest.raises(ValueError): mesh_bus.dispatch(bus, dict(job, operation='bad'), 'operator')
    with pytest.raises(ValueError): bus.handler({'job':job,'root':'bad'}, None)
    monkeypatch.setattr(mesh_bus, 'execute', lambda root, job: dict(body, sha256='bad'))
    with pytest.raises(ValueError): mesh_bus.dispatch(bus, job, 'operator')

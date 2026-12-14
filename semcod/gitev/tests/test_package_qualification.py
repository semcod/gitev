import hashlib
from gitev.package_qualification import qualify


def test_qualification(tmp_path):
    p = tmp_path / 'demo.whl'
    p.write_bytes(b'demo')
    c = dict(name='demo', version='1.0', license_expression='MIT', requires_python='>=3.11', artifacts=[dict(filename=p.name, sha256=hashlib.sha256(b'demo').hexdigest(), yanked=False)])
    def run(**kw):
        return qualify(c,p,'3.11',['MIT'],**kw)
    assert run()['status']=='blocked'
    r=run(online=True,query=lambda *a:{})
    assert r['status']=='review_only' and not r['execution_authorized']
    assert run(online=True,query=lambda *a:{'vulns':[{'id':'OSV-test'}]})['status']=='blocked'
    assert run(online=True,query=lambda *a:{'vulns':[{}]})['status']=='blocked'
    p.write_bytes(b'changed')
    assert run(online=True,query=lambda *a:{})['status']=='blocked'

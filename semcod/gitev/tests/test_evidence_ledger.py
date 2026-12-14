import hashlib
from concurrent.futures import ThreadPoolExecutor
from gitev.evidence_ledger import assess_once
from gitev.mesh_auth import sign
from gitev.release_gate import REQUIRED


def test_ledger(tmp_path):
    key=b'x'*32
    challenge=dict(transaction='tx', source_sha256='a'*64, registry_epoch='b'*64, nonce='c'*64)
    artifacts={k:k.encode() for k in REQUIRED}
    envelopes=[sign(dict(challenge,check=k,status='PASS',artifact_sha256=hashlib.sha256(v).hexdigest()),key,'sensor','release-review','qualification',100) for k,v in artifacts.items()]
    def run(db, data=artifacts):
        return assess_once(envelopes, {'sensor':key}, {'sensor':REQUIRED}, challenge, db=db, now=101, artifacts=data)
    db=tmp_path/'ledger.sqlite'
    assert run(db, {})['status']=='blocked'
    assert run(db)['nonce_consumed']
    assert run(db)['errors']==['nonce_already_consumed']
    assert run(tmp_path/'missing'/'db')['status']=='blocked'
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:run(tmp_path/'race.sqlite'),range(2)))
    assert sum(r['authenticated_complete'] for r in results)==1

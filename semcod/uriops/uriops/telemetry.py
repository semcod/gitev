"""Optional native URTLog adapter. No fallback ledger or execution authority."""
from hashlib import sha256
import json
from uuid import uuid4

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()

def record_call(state, uri, inputs, operation, *, principal, source='uriops', client_factory=None):
    if not principal: raise ValueError('explicit principal required')
    if client_factory is None:
        from urtlog import UrtClient
        client_factory=UrtClient
    run=uuid4().hex
    # Only digests enter telemetry; raw repository paths and prompts stay local.
    with client_factory(state,source=source) as client:
        with client.span(uri,inputs={'urn:'+source+':input:'+run:{'sha256':digest(inputs)}},commissioned_by=principal,executed_by=principal) as span:
            result=operation()
            span.commit_output('urn:'+source+':output:'+run,{'sha256':digest(result),'status':'returned','authorized':False})
    return result

def bus_api():
    from uribus import UriBus, CommandEnvelope, DataRef, OperationUri
    return UriBus, CommandEnvelope, DataRef, OperationUri

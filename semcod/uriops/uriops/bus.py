"""Native UriBus adapter for read-only operations. Paths stay in local closure."""
from contextlib import closing
from uuid import uuid4
from .api import dispatch
from .telemetry import digest

ROUTES = {'uriops://git/plan':'proc://uriops/git/plan/v1',
          'uriops://registry/list':'proc://uriops/registry/list/v1'}

def call(uri, params, *, state, principal, runtime=None):
    if uri not in ROUTES or not isinstance(principal,str) or not principal.strip():
        raise ValueError('registered read-only route and explicit principal required')
    if runtime is None:
        from uribus import UriBus, UrtLogStore
        runtime = (UriBus, UrtLogStore)
    Bus, Store = runtime
    fingerprint = digest(params)
    result_box = []
    def handler(arguments, envelope):
        if arguments != {'input_sha256': fingerprint}:
            raise ValueError('input digest mismatch')
        result = dispatch(uri, params)
        result_box.append(result)
        return {'sha256': digest(result), 'status': result['status'], 'authorized': False}
    with closing(Store(state)) as store, closing(Bus(store)) as bus:
        bus.register_handler(ROUTES[uri], handler, allowed_roles=('reader',))
        receipt = bus.call(ROUTES[uri], {'input_sha256': fingerprint}, actor=principal,
                           roles=('reader',), idempotency_key=uuid4().hex)
        if len(result_box) != 1 or not receipt.get('plan_event_id') or not receipt.get('log_event_id'):
            raise RuntimeError('missing execution evidence')
        if receipt.get('result') != {'sha256':digest(result_box[0]), 'status':result_box[0]['status'], 'authorized':False}:
            raise RuntimeError('receipt mismatch')
        return {'result':result_box[0], 'plan_event_id':receipt['plan_event_id'], 'log_event_id':receipt['log_event_id']}

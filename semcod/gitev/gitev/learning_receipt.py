"""Publish terminal observations without treating them as qualified training data."""
from .urt_receipt import publish


def observe_execution(report, state, principal, *, factory=None):
    try:
        receipt = publish(report, state, principal, factory=factory)
    except Exception as exc:
        return {'status': 'delivery_unknown', 'error_type': type(exc).__name__,
                'retry_requires_reconciliation': True, 'learning_authorized': False}
    return {'status': 'recorded', 'receipt': receipt, 'learning_authorized': False}

"""Authenticated release review; never grants publication rights."""
import hashlib
import json
from .evidence_ledger import assess_once
from .release_gate import REQUIRED


def review_authenticated(manifest, expected_digest, envelopes, trust, scopes,
                         challenge, artifacts, *, db, now, max_age=300):
    def blocked(reason):
        return dict(status='blocked', blockers=[reason], production_ready=False,
                    publication_authorized=False)
    if not isinstance(manifest, bytes) or not isinstance(challenge, dict):
        return blocked('invalid_evidence')
    if hashlib.sha256(manifest).hexdigest() != expected_digest or challenge.get('source_sha256') != expected_digest:
        return blocked('manifest_binding_mismatch')
    try:
        parsed = json.loads(manifest)
        if parsed['schema'] != 'gitev.release-manifest.v1' or not parsed['files']:
            return blocked('invalid_manifest')
        for check in REQUIRED:
            report = json.loads(artifacts[check])
            if (report['check'] != check or report['status'] != 'PASS'
                    or report['manifest_sha256'] != expected_digest
                    or report['registry_epoch'] != challenge['registry_epoch']):
                return blocked('report_binding_or_result_mismatch')
        result = assess_once(envelopes, trust, scopes, challenge, db=db,
                             now=now, max_age=max_age, artifacts=artifacts)
    except (ValueError, TypeError, KeyError, AttributeError):
        return blocked('invalid_evidence')
    return dict(result, manifest_sha256=expected_digest,
                production_ready=False, publication_authorized=False)

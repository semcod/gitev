"""Read paired graph publications without granting execution authority."""
import hashlib
import json
from pathlib import Path
from .grapholog_bridge import project_graph


def projection(state_path, projects, planned):
    path = Path(state_path)
    result = {'status': 'unavailable', 'execution_authorized': False}
    try:
        raw = path.read_bytes()
        state = json.loads(raw)
        if state['status'] != 'ready':
            return {**result, 'status': state['status'] if state['status'] in ('failed', 'refreshing') else 'invalid'}
        sha = state['graph_sha256']
        if len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
            raise ValueError('digest')
        name = 'graph-' + sha + '.json'
        if state['graph_file'] != name:
            raise ValueError('filename')
        graph_path = path.parent / name
        if graph_path.is_symlink():
            raise ValueError('symlink')
        data = graph_path.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('digest mismatch')
        graph = json.loads(data)
        if graph['snapshot_id'] != state['snapshot_id']:
            raise ValueError('snapshot mismatch')
        registry = json.loads((path.parent / 'registry/current.json').read_text())
        from uriops.discovery import digest
        revision = registry['revision']
        if revision != state['registry_revision'] or digest({k:v for k,v in registry.items() if k != 'revision'}) != revision:
            raise ValueError('registry mismatch')
        result = project_graph(graph, projects, planned)
        if path.read_bytes() != raw:
            raise ValueError('publication changed')
        return {**result, 'status':'published', 'registry_revision':revision, 'graph_sha256':sha, 'workspace_freshness':'not_verified'}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {'status':'unavailable', 'execution_authorized':False}

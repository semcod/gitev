"""Fixed inference profile bound by the signed plan's local policy digest."""
PROFILE = dict(endpoint='http://127.0.0.1:11434', decision='d1:3b',
               generators=['qwen3:4b','qwen3:8b'], decision_tokens=128,
               generation_tokens=2048, decision_timeout=90,
               generation_timeout=120, attempts=1)


def validate_profile(policy, steps, port):
    if not any(s['operation']=='refactor.model_repair' for s in steps):
        if 'model_profile' in policy:
            raise ValueError('unused model profile')
        return
    from .fingerprints import digest_json_strict
    if port != 11434 or digest_json_strict(policy.get('model_profile')) != digest_json_strict(PROFILE):
        raise ValueError('explicit supported model profile required')

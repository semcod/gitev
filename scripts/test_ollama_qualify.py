import json
from ollama_qualify import qualify
from gitev.typed_patch import digest


def test_missing():
    assert qualify(discovery=lambda p: {})['status']=='blocked'


def test_valid():
    models={m:'digest' for m in ('d1:3b','qwen3:4b','qwen3:8b')}
    def generate(*args,**kwargs):
        return {'content':json.dumps({'before_sha256':digest(b'def increment(x):\n    return x - 1\n'),'old':'x - 1','new':'x + 1'})}
    result=qualify(discovery=lambda p:models,selector=lambda *a,**k:{'status':'advisory','strategy':'qwen3:4b'},generator=generate)
    assert result['status']=='review_only' and not result['production_ready']


def test_abstain():
    assert qualify(discovery=lambda p:{m:'digest' for m in ('d1:3b','qwen3:4b','qwen3:8b')},selector=lambda *a,**k:{'status':'blocked'})['status']=='blocked'

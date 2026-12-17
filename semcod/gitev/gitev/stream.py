"""OQLLM streaming observer; never applies generated code."""
import argparse
import json
from http.client import IncompleteRead
import time
import urllib.request
from pathlib import Path
from uuid import uuid4
from . import oqllm
from .decision import _NoRedirect
from .live import Events

MODELS = ('qwen3.5:4b', 'qwen3:4b', 'qwen3:8b')
PATCH_SCHEMA = {
    'type': 'object',
    'additionalProperties': False,
    'required': ['before_sha256', 'old', 'new'],
    'properties': {
        'before_sha256': {'type': 'string'},
        'old': {'type': 'string'},
        'new': {'type': 'string'},
    },
}

class IncompleteGeneration(ValueError):
    """The model did not deliver a complete response."""


def _emit_result(events, call, model, content, metrics, native):
    events.emit('models','Model call finished',kind='MODEL_CALL_FINISHED',call_id=call,model=model,
                provenance='local_http' if native else 'injected',**metrics)
    events.emit('policy','Qwen3 proposal NOT VALIDATED; execution NOT GRANTED')
    return {'content': content, 'metrics': metrics, 'authorized': False, 'validated': False}


def generate(prompt, events, model='qwen3.5:4b', port=11434, show_content=False,
             timeout=120, opener=None, response_format=None, endpoint=None):
    if model not in MODELS or not 1 <= port <= 65535:
        raise ValueError('unsupported model or port')
    if not isinstance(prompt, str) or len(prompt.encode()) > 65536:
        raise ValueError('prompt exceeds 64 KiB')
    call = uuid4().hex[:12]
    def emit(message): events.emit('models', f'{call} {model} {message}')
    emit('REQUEST; content preview='+str(show_content))
    events.emit('models','Model call started',kind='MODEL_CALL_STARTED',call_id=call,model=model,
                provenance='local_http' if opener is None else 'injected')
    if show_content: emit('PROMPT '+prompt[:1200])
    origin = oqllm.resolve_origin(endpoint, port=port)
    if oqllm.is_cloud(origin):
        try:
            reply = oqllm.chat_json(origin, model, [dict(role='user',content=prompt)],
                                    timeout=timeout, opener=opener, max_tokens=2048,
                                    temperature=0, seed=42, response_format=response_format,
                                    reasoning_effort='none')
            if reply['stop'] != 'stop':
                raise IncompleteGeneration('generation stopped early')
            metrics = {k: v for k, v in (('eval_count', reply.get('output')),
                                         ('prompt_eval_count', reply.get('input')))
                       if type(v) is int and v >= 0}
        except IncompleteGeneration:
            emit('ERROR; details withheld')
            events.emit('policy','Qwen3 output unavailable; execution NOT GRANTED')
            raise
        except oqllm.InvalidResponse:
            emit('ERROR; details withheld')
            events.emit('policy','Qwen3 output unavailable; execution NOT GRANTED')
            raise IncompleteGeneration('incomplete stream') from None
        except (TimeoutError, IncompleteRead, ConnectionError):
            emit('ERROR; details withheld')
            events.emit('policy','Qwen3 output unavailable; execution NOT GRANTED')
            raise IncompleteGeneration('stream interrupted') from None
        except Exception:
            emit('ERROR; details withheld')
            events.emit('policy','Qwen3 output unavailable; execution NOT GRANTED')
            raise
        emit(f'STREAM bytes={len(reply["content"].encode())} elapsed_ms=0')
        if show_content and reply['content']:
            emit('CONTENT '+reply['content'][:1200])
        emit('COMPLETE '+json.dumps(metrics))
        return _emit_result(events, call, model, reply['content'], metrics, opener is None)
    body = dict(model=model, stream=True, think=False, keep_alive='30m', messages=[dict(role='user',content=prompt)], options=dict(temperature=0,num_predict=2048,num_ctx=8192))
    if response_format is not None:
        body['format'] = response_format
    req = urllib.request.Request(origin + '/api/chat', data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
    native = opener is None
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    start=time.monotonic(); chunks=[]; size=0; last=0; pending=''; done=False; metrics={}
    try:
        with opener.open(req,timeout=timeout) as response:
            while True:
                if time.monotonic()-start > timeout: raise TimeoutError('stream deadline')
                line=response.readline(262145)
                if not line: break
                if len(line)>262144: raise IncompleteGeneration('oversized frame')
                try:
                    frame=json.loads(line)
                except (ValueError, RecursionError):
                    raise IncompleteGeneration('invalid stream frame') from None
                if not isinstance(frame, dict) or frame.get('error'):
                    raise ValueError('backend error')
                if frame.get('model') != model:
                    raise ValueError('unexpected generator model')
                message = frame.get('message', {})
                if not isinstance(message, dict):
                    raise IncompleteGeneration('invalid message')
                content=message.get('content','')
                if not isinstance(content,str): raise IncompleteGeneration('invalid content')
                try:
                    size+=len(content.encode())
                except UnicodeEncodeError:
                    raise IncompleteGeneration('invalid stream encoding') from None
                if size>262144 or len(chunks)>=16384: raise IncompleteGeneration('output limit')
                if content: chunks.append(content); pending+=content
                now=time.monotonic()
                if now-last>=0.2 or frame.get('done') is True:
                    emit(f'STREAM bytes={size} elapsed_ms={int((now-start)*1000)}')
                    if show_content and pending: emit('CONTENT '+pending[:1200])
                    pending=''; last=now
                if frame.get('done') is True:
                    if frame.get('done_reason', 'stop') != 'stop':
                        raise IncompleteGeneration('generation stopped early')
                    done=True
                    metrics={k:frame[k] for k in ('eval_count','prompt_eval_count','total_duration') if type(frame.get(k)) is int and frame[k]>=0}
                    break
        if not done: raise IncompleteGeneration('incomplete stream')
    except Exception as exc:
        emit('ERROR; details withheld')
        events.emit('policy','Qwen3 output unavailable; execution NOT GRANTED')
        if isinstance(exc, (TimeoutError, IncompleteRead, ConnectionError)):
            raise IncompleteGeneration('stream interrupted') from None
        raise
    emit('COMPLETE '+json.dumps(metrics))
    return _emit_result(events, call, model, ''.join(chunks), metrics, native)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('prompt','events','trace'): p.add_argument('--'+key,required=True)
    p.add_argument('--model',choices=MODELS,default=MODELS[0]); p.add_argument('--port',type=int,default=11434)
    p.add_argument('--endpoint',help='OQLLM origin (default: api.oqllm.com)')
    p.add_argument('--show-content',action='store_true',help='Persist bounded raw prompt/output previews in local event file; may expose secrets')
    a=p.parse_args()
    with Path(a.prompt).open('rb') as f: prompt=f.read(65537).decode()
    result=generate(prompt,Events(a.events,a.trace),a.model,a.port,a.show_content,endpoint=a.endpoint)
    print(json.dumps({k:v for k,v in result.items() if k!='content'}))

if __name__=='__main__': main()

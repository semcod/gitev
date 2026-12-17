"""Shared OQLLM gateway origins and credentials for model calls."""
import json
import os
from pathlib import Path

ORIGIN = 'https://api.oqllm.com'
LOCAL_ORIGIN = 'http://127.0.0.1:11434'
LOCAL_HOSTS = ('localhost', '127.0.0.1', '::1')


def config_dir():
    explicit = os.environ.get('OQLLM_CONFIG_DIR')
    if explicit:
        return Path(explicit).expanduser()
    base = os.environ.get('XDG_CONFIG_HOME') or str(Path.home() / '.config')
    return Path(base).expanduser() / 'oqllm'


def credentials():
    path = config_dir() / 'credentials.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def api_key():
    explicit = os.environ.get('OQLLM_API_KEY')
    if explicit:
        return explicit
    credentials_file = credentials()
    value = credentials_file.get('api_key')
    return value if isinstance(value, str) and value else ''


def _parsed(url):
    import urllib.parse
    if not isinstance(url, str) or not url:
        raise ValueError('OQLLM origin must be a non-empty string')
    try:
        return urllib.parse.urlsplit(url)
    except ValueError:
        raise ValueError('invalid OQLLM origin') from None


def normalize_origin(url):
    parsed = _parsed(url)
    if (parsed.username is not None or parsed.password is not None or parsed.query
            or parsed.fragment or parsed.path not in ('', '/', '/v1', '/v1/')):
        raise ValueError('OQLLM origin must be a bare origin without credentials or query')
    if parsed.scheme == 'https' and parsed.hostname == 'api.oqllm.com' and parsed.port in (None, 443):
        return ORIGIN
    if parsed.scheme == 'http' and parsed.hostname in LOCAL_HOSTS and parsed.port not in (None, 0):
        authority = '[::1]' if parsed.hostname == '::1' else parsed.hostname
        return f'http://{authority}:{parsed.port}'
    raise ValueError('OQLLM origin must be api.oqllm.com or a loopback OQLLM proxy')


def is_cloud(url):
    return normalize_origin(url) == ORIGIN


def resolve_origin(url=None, port=None):
    if url:
        return normalize_origin(url)
    env_url = os.environ.get('OQLLM_URL')
    if env_url:
        return normalize_origin(env_url)
    if port is not None and port != 11434:
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError('invalid OQLLM port')
        return f'http://127.0.0.1:{port}'
    configured = credentials().get('api')
    if isinstance(configured, str) and configured:
        return normalize_origin(configured)
    return ORIGIN


def headers(url, key=None, json_body=True):
    result = {'Content-Type': 'application/json'} if json_body else {}
    if is_cloud(url):
        token = api_key() if key is None else key
        if not token:
            raise ValueError('OQLLM_API_KEY or ~/.config/oqllm/credentials.json is required')
        result['Authorization'] = 'Bearer ' + token
    return result


class _NoRedirect:
    pass


def _no_redirect_opener():
    import urllib.request
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


MAX_REPLY = 1024 * 1024


class ModelMismatchError(ValueError):
    """The gateway answered with a different model than requested."""


class BackendError(ValueError):
    """The gateway reported a backend error."""


class InvalidResponse(ValueError):
    """The gateway response could not be parsed as a chat completion."""


def chat_json(origin, model, messages, *, timeout=300, opener=None, max_tokens=2048,
              temperature=0, seed=None, response_format=None, reasoning_effort='none', api_key=None):
    """Send one OpenAI-compatible chat request to api.oqllm.com and validate the answer."""
    import urllib.request
    origin = normalize_origin(origin)
    if not is_cloud(origin):
        raise ValueError('chat_json requires the api.oqllm.com gateway')
    payload = {'model': model, 'messages': messages, 'stream': False,
               'max_tokens': max_tokens, 'temperature': temperature}
    if seed is not None:
        payload['seed'] = seed
    if reasoning_effort:
        payload['reasoning_effort'] = reasoning_effort
    if response_format is not None:
        payload['response_format'] = {
            'type': 'json_schema',
            'json_schema': {'name': 'response', 'strict': True, 'schema': response_format},
        }
    req = urllib.request.Request(origin + '/v1/chat/completions', data=json.dumps(payload).encode(),
                                 headers=headers(origin, api_key))
    opener = opener or _no_redirect_opener()
    with opener.open(req, timeout=timeout) as response:
        raw = response.read(MAX_REPLY + 1)
    if len(raw) > MAX_REPLY:
        raise ValueError('oversized response')
    try:
        reply = json.loads(raw)
    except (ValueError, RecursionError):
        raise InvalidResponse('invalid chat response') from None
    if not isinstance(reply, dict) or reply.get('error') or reply.get('ok') is False:
        raise BackendError('OQLLM chat backend error')
    if reply.get('model') != model:
        raise ModelMismatchError('unexpected generator model')
    choices = reply.get('choices')
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise InvalidResponse('invalid chat response')
    choice = choices[0]
    message = choice.get('message')
    if not isinstance(message, dict) or not isinstance(message.get('content'), str):
        raise InvalidResponse('invalid chat message')
    usage = reply.get('usage') if isinstance(reply.get('usage'), dict) else {}
    return {
        'content': message['content'],
        'model': reply.get('model'),
        'stop': choice.get('finish_reason'),
        'input': usage.get('prompt_tokens'),
        'output': usage.get('completion_tokens'),
    }

"""One real HTTP-style response binds the explicit route and the model."""

import io
import json
from email.message import Message

import pytest
from gitev import oqllm
from gitev.slm import plan, run

MODEL = "deepseek/deepseek-v4.1-flash-1214"
URL = "https://api.oqllm.com/v1/chat/completions"
CODE = "def positive(x):\n    return x > 0\n"
PROVIDER = "X-Subactor-Provider"
ORDER = "X-subllm-provider-order"


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    monkeypatch.setenv("OQLLM_API_KEY", "local-test-value")
    monkeypatch.delenv("GITEV_OQLLM_PROVIDER", raising=False)
    monkeypatch.delenv("OQLLM_URL", raising=False)


class Endpoint:
    def __init__(self, *, headers=("openrouter",), url=URL, status=200, **extra):
        self.body = {
            "model": MODEL,
            "choices": [{"message": {"content": CODE}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 9},
            **extra,
        }
        self.headers = Message()
        for value in headers:
            self.headers[PROVIDER] = value
        self.url = url
        self.status = status
        self.posts = []
        self.raw = None

    def open(self, request, timeout):
        if request.full_url.endswith("/v1/models/"):
            assert request.get_header(ORDER) is None
            return io.BytesIO(json.dumps({"data": [{"id": MODEL}, {"id": "fallback"}]}).encode())
        assert request.full_url == URL
        self.posts.append(request)
        response = io.BytesIO(self.raw or json.dumps(self.body).encode())
        response.headers = self.headers
        response.status = self.status
        response.geturl = lambda: self.url
        return response


def send(endpoint, model=MODEL, **kwargs):
    return oqllm.chat_json(oqllm.ORIGIN, model, [{"role": "user", "content": "test"}], opener=endpoint, **kwargs)


@pytest.mark.parametrize("env", [False, True])
def test_confirmation_is_bound_to_the_same_post(monkeypatch, env):
    endpoint = Endpoint(provider="openrouter", wire_model=MODEL)
    if env:
        monkeypatch.setenv("GITEV_OQLLM_PROVIDER", "openrouter")
    result = send(endpoint, **({} if env else {"provider": "openrouter"}))
    assert result == {
        "provider": "openrouter", "provider_verified": True,
        "content": CODE, "model": MODEL, "stop": "stop", "input": 10, "output": 9,
    }
    request, = endpoint.posts
    assert request.get_header(ORDER) == "openrouter"
    assert request.get_header("Authorization") == "Bearer local-test-value"
    assert ORDER not in request.headers and "Authorization" not in request.headers
    payload = json.loads(request.data)
    assert payload["model"] == MODEL and payload["stream"] is False
    assert "provider" not in payload and "openrouter" not in str(payload)


def test_php_relay_may_omit_body_provider():
    endpoint = Endpoint()
    endpoint.headers["X-Subactor-Model"] = MODEL.split("/", 1)[1]
    assert send(endpoint, provider="openrouter")["provider_verified"]


@pytest.mark.parametrize("options", [
    {"headers": ()}, {"headers": (), "provider": "openrouter"},
    {"headers": ("openrouter", "openrouter")}, {"headers": ("openrouter", "other")},
    {"headers": ("other",)}, {"headers": ("openrouter, other",)},
    {"provider": "other"}, {"provider": None}, {"wire_model": "other"},
    {"url": "https://other.invalid/v1/chat/completions"}, {"status": 201},
])
def test_missing_or_conflicting_proof_rejected(options):
    endpoint = Endpoint(**options)
    with pytest.raises(oqllm.ProviderMismatchError):
        send(endpoint, provider="openrouter")
    assert len(endpoint.posts) == 1


@pytest.mark.parametrize("declared", [["other"], [MODEL, MODEL]])
def test_conflicting_model_header_rejected(declared):
    endpoint = Endpoint()
    for model in declared:
        endpoint.headers["X-Subactor-Model"] = model
    with pytest.raises(oqllm.ProviderMismatchError):
        send(endpoint, provider="openrouter")


def test_unexpected_content_model_is_never_accepted():
    with pytest.raises(oqllm.ModelMismatchError):
        send(Endpoint(model="other"), provider="openrouter")


def test_duplicate_json_provider_rejected():
    endpoint = Endpoint()
    endpoint.raw = ('{"provider":"other","provider":"openrouter",' + json.dumps(endpoint.body)[1:]).encode()
    with pytest.raises(oqllm.InvalidResponse):
        send(endpoint, provider="openrouter")


@pytest.mark.parametrize("provider,model", [
    ("unknown", MODEL), ("openrouter", "fallback"), ("openrouter ", MODEL),
    ("openrouter\n", MODEL), ("", MODEL), (True, MODEL),
])
def test_unsupported_selection_stops_before_transmission(provider, model):
    endpoint = Endpoint()
    with pytest.raises(oqllm.ProviderMismatchError):
        send(endpoint, model, provider=provider)
    assert endpoint.posts == []


def test_strict_process_policy_cannot_be_downgraded(monkeypatch):
    monkeypatch.setenv("GITEV_OQLLM_PROVIDER", "unknown")
    endpoint = Endpoint()
    with pytest.raises(oqllm.ProviderMismatchError):
        send(endpoint, provider="openrouter")
    assert not endpoint.posts


def test_default_does_not_send_or_claim_provider():
    endpoint = Endpoint(headers=(), provider="openrouter")
    reply = send(endpoint)
    assert "provider" not in reply and "provider_verified" not in reply
    assert endpoint.posts[0].get_header(ORDER) is None


@pytest.mark.parametrize("confirmed", [True, False])
def test_normal_runner_never_keeps_an_unconfirmed_new_answer(tmp_path, monkeypatch, confirmed):
    monkeypatch.setenv("GITEV_OQLLM_PROVIDER", "openrouter")
    (tmp_path / "calc.py").write_text("def positive(x):\n    if x > 0:\n        return True\n    return False\n")
    bundle = tmp_path / "jobs"
    pin = plan(tmp_path, bundle, [("calc.py", "Simplify")])["pin"]
    endpoint = Endpoint(headers=("openrouter",) if confirmed else ())
    replies = tmp_path / "answers"
    args = (tmp_path, bundle, pin, replies)
    if confirmed:
        receipt = run(*args, model=MODEL, url=oqllm.ORIGIN, opener=endpoint)
        assert [row["status"] for row in receipt["jobs"]] == ["written"]
        assert next(replies.glob("*.txt")).read_text().strip() == CODE.strip()
        assert "local-test-value" not in json.dumps(receipt)
    else:
        with pytest.raises(oqllm.ModelMismatchError):
            run(*args, model=MODEL, url=oqllm.ORIGIN, opener=endpoint, escalate=("fallback",))
        assert not list(replies.glob("*.txt"))
    assert len(endpoint.posts) == 1 and endpoint.posts[0].get_header(ORDER) == "openrouter"

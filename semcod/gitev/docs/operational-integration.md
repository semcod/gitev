# GitEv + URIOps integration preview

Install Python 3.11+ in an isolated environment: `pip install -e './uriops[runtime]' -e './gitev[operations]'` (requires published dependencies or independently pinned source builds). Native URTLog adapter uses UrtClient.span and commit_output as documented at https://github.com/uritime/urtlog. No native bus dispatch yet; bus_api only exposes imports. Telemetry contains digests, not raw paths or prompts. No repository mutation. Principal is a caller label, not authorization. Tests use a fake UrtClient. Existing governance adoption remains pending. Next: verify pinned SDK, register handlers, causal PLAN/LOG, durable experience projection, D1 replay, Qwen3 repairs.

```python
from gitev.operations import migration_plan
result = migration_plan('./repo-a','./repo-b',['src/parser.py'],state='./local-state',principal='local-operator')
```

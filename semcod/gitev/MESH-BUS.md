# URIBus mesh adapter (v0.59)
Uses public uribus 0.1.0 SDK: UriBus, UrtLogStore, register_handler, call.
Source: https://github.com/uritime/uribus/blob/main/docs/usage.md
Install on Python >=3.11 with `pip install uribus` and local GitEv.
Generate a job with gitev-mesh plan, then select one job JSON.
Run `gitev-mesh-bus --root ~/github --job job.json --state ./bus-state --actor operator`.
The output wraps the existing mesh receipt and PLAN/LOG IDs. Extract `.receipt` for gitev-mesh collect.
Local trusted operator only: actor and role are not network authentication. No remote server is exposed. URIBus records arguments and results; history may contain sensitive information. Use trusted storage. Native SDK not tested here; fake bus test only. Idempotency is bounded by the SDK, not a distributed exactly-once guarantee. No cache transfer or mutation handlers registered. Future network transport must authenticate callers and enforce scope externally.

# Experience preview
Read-only ranking over trusted, ACL-filtered URIBus JSONL exports using the native uribus.records reader. No new event store. The proposed domain metadata `experience` is not an upstream contract. Only completed evaluation LOGs with verified outcomes are counted; verified is an assertion from the trusted evaluator, not cryptographic proof. Do not feed untrusted exports. Duplicate attempt IDs count once; conflicting attempts are excluded. Match exact problem and environment. The Beta(1,1) posterior mean is descriptive, not a causal estimate. No execution authorization. Export producer, attestation verification, D1 integration and long-term retention remain pending.

`gitev-experience --path exported.jsonl --problem import --environment py311`

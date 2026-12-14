# URTLog receipt producer (preview)

Install a trusted, pinned release of uritime-urtlog in the same environment.

    gitev-urt-receipt --report /tmp/gitev-execution-001/recipe-execution.json --state ~/gitev-runtime/urtlog --principal operator
    urtlog --state ~/gitev-runtime/urtlog --principal operator query --source gitev --stage completed
    urtlog --state ~/gitev-runtime/urtlog verify-chain

Uses UrtClient.span and commit_output, as documented in uritime/urtlog README.
The receipt records observation of a terminal report, not proof of its claims.
A rolled_back result is an observed rollback, not a successful refactoring.
No code or error text is exported. Repeated publication can create separate spans.
Native dependency is unavailable in the test environment; tests use an injected client.
Automatic executor emission, authenticated sensor evidence and learning import are pending.

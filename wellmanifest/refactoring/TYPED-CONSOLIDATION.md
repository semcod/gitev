# Typed consolidation contracts (draft)

Eight existing catalog operations now have strict argument contracts. No new operation names or execution permissions are introduced. The example consolidation.refactor is inert and uses synthetic evidence references. Its scope header is not authorization for the target repository. Independent source and target authorization, verified evidence, epoch rebinding and executable providers remain mandatory.

Dependency updates accept a deliberately restricted exact version pin, not arbitrary package specifications. The evidence gate requires contract, behavior, license and registry claims for consolidation mutations; these claims are not independently authenticated. Registry refresh is required after mutations and rollback, before further decisions. The example illustrates refresh for both repositories; it is not an executable transaction.

Run: `python compiler.py examples/consolidation.refactor` and `PYTHONPATH=. python -m unittest discover -s tests` from this directory.

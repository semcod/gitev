# RC1 - release review preview

Run `gitev-release-review --report qualification-preview6/report.json` after installation. Exit 1 is expected. The historical report uses an older unstructured format, so no checks are recognized as PASS. The new qualification runner produces a checks mapping. Even all PASS claims cannot authorize release: an authenticated evidence verifier is not implemented.

This is a release-review gate only, not enforcement in the recipe executor. Existing trusted-local preview execution remains unchanged. Policy DSL enforcement, epoch binding, authenticated evidence, native integration and supply chain qualification remain blockers. No remote repositories were changed.

Tests: see rc1-tests.txt. Historical regression results are retained, not rerun.

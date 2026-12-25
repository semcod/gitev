# Code DSL symbols as slice targets

`gitev.code_dsl_targets` reads a [Code DSL](https://github.com/wellmanifest/code-dsl) document set and returns
targets for `gitev.slm.plan`. A language server can report a symbol that is old or wrong, so a symbol becomes a
target only when the pinned commit confirms it.

```bash
python -m gitev.code_dsl_targets symbols.json --root . --revision "$(git rev-parse HEAD)"
```

The exit code is 0 when every symbol was confirmed and there is at least one.

- The file is read from the Git commit, not from the working folder. Its digest, the function name and its line must
  match the document. A name defined twice is refused.
- `confirmed` has the evidence: file, function, lines, digest of the file and the `target`. `rejected` has the reason.
- The target contains the digest, so the plan refuses a checkout in which the file has other content.
- `conformance`, `confirmed` and `code_test` are separate results. The command has no Code DSL validator and reports
  `NOT_RUN`. In Python pass `validate=lambda doc: Validator().validate(doc)` with the validator of the standard.
  A document with findings gives no targets.
- `timing` has the cold pass, which reads Git and parses, and the warm pass, which uses the parsed files.

Limits: only Python functions and methods of the module level, as in `gitev.slm`. Nothing here runs code or a model,
and a confirmed symbol says nothing about the quality of generated code.

Checked with the validator of `wellmanifest/code-dsl` at commit `0c873f0251cc31602a2ff9d6d20cd56851037cea`: a real
function of this repository was confirmed, an invented one was rejected.

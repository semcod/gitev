# Structural similarity (v0.61)

Run `gitev-semantic-duplicates --root ~/github --org semcod --org wellmanifest`.
Reads committed Python blobs, groups conservative normalized AST fingerprints across repositories and organizations. Only top-level functions with positional-only parameters (or no parameters), without calls, assignments, decorators, annotations on parameters or return annotations, and certain nested constructs are eligible. Preserves globals, literals, attributes and operators. Function names and positional parameter names are normalized. Results are advisory, not behavioral equivalence or execution authority. No native Code2Logic or URIOps integration yet. Existing exact duplicate analyzer remains unchanged.

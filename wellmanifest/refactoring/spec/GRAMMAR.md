# Refactoring DSL v1 draft

Line-oriented grammar; shell-like quoting is lexical only, never executed.

    REFACTOR identifier
    VERSION 1
    SCOPE scope-uri
    REGISTRY sha256
    STEP identifier catalog-operation [AFTER identifier[,identifier...]]
    ...
    END

Steps reference earlier steps only. Unknown operations and duplicate identifiers are rejected. The compiler emits inert JSON, not Policy IR. The dynamic menu accepts externally qualified operation IDs and completed step IDs; these are claims, not verified evidence. STOP is always available. Registry revision mismatch blocks projection. Operation arguments, URI bindings, evidence attestations and official Policy DSL evaluation remain pending.

Version 2 extends STEP with mandatory WITH followed by a shell-quoted JSON object (no shell execution), before optional AFTER. Unknown, missing and duplicate argument fields are rejected. The contract catalog is defined in contracts.py. Version 1 is retained for legacy inert plans.

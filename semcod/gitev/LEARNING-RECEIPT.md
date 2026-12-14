# Automatic URTLog observation

Add `--urt-state PATH --urt-principal OPERATOR` to gitev-recipe-execute.
The terminal report is persisted first; delivery status is written separately to
learning-receipt.json. Failed delivery does not undo a successful sandbox result.
Unknown delivery requires reconciliation before retry. No automatic recipe promotion,
training authorization, native SDK verification or exactly-once guarantee.

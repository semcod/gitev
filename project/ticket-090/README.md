# Ticket 090: Expose bounded GitEv natural language status and Planfile intake

- **ID**: ticket-090
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under PLF-013 and the user request to implement sequential ApiFit and WellManifest NL adoption. Add bounded Polish/English status, queue and task request commands with a machine-readable NL-API profile, optional ApiFit parity, and a direct, explicitly selected local Planfile submission. Keep existing session execution and controller ownership intact.

## Acceptance criteria

- [x] AC-01: Native and optional ApiFit match the same bounded operations, with validated arguments.
- [x] AC-02: Read active session/queue state via existing runtime and Planfile.
- [x] AC-03: Prepare or explicitly submit a deduplicated refactoring request in the bound repository store.
- [x] AC-04: Reject ambiguous or unsafe prompts and mismatched repository/API bindings.

## Verification and usage

Full `make check`: 685 passed, 10 skipped, 10 subtests passed. The optional profile suite ran with real ApiFit and Planfile: 23 passed. The generated registry validates against the live NL-API schema. A real queue read returned PLF-013 in progress; the integration test submitted and deduplicated a request in a synthetic repository.

Examples (supply trusted paths to the existing runtime or Planfile project):

```sh
gitev ask "pokaż sesje" --config runtime.json --run
gitev ask "pokaż aktualnie wykonywane zadania" --project /path/to/project --run
gitev ask "zleć refaktoryzację semcod/example"
gitev ask "zleć refaktoryzację semcod/example" --project /path/to/example --submit
gitev api-registry
```

The optional test requirements pin the qualified ApiFit and Planfile versions. Task submission creates a deduplicated local planning request; the existing controller remains responsible for claiming and executing it.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 53 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

# Ticket 089: Verify explicit OpenRouter routing for oqllm DeepSeek 1214

- **ID**: ticket-089
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under continuation of the GitEv evaluation.
A fresh, synthetic Koru request to api.oqllm.com confirmed the DeepSeek model
ID and OpenRouter response header in the same HTTP response. Expose that
check at the GitEv cloud client boundary. Do not edit the CLI, ticket 084,
the concurrent SLM implementation, or any of the earlier pilot checkouts.
No application source may be sent for the diagnostic. No external publication.

## Acceptance criteria

- [x] AC-01: Select the explicit DeepSeek 1214 route through a keyword or trusted process environment.
- [x] AC-02: Reject missing, duplicate, contradictory or redirected provider evidence before accepting generated code.
- [x] AC-03: Verify failure and normal operation through SLM and preserve legacy calls without the opt-in.
- [x] AC-04: Confirm a bounded new synthetic request, scoped tests and local gates.

## Operator use and evidence

Use `GITEV_OQLLM_PROVIDER=openrouter` in the trusted process that calls
`gitev.oqllm.chat_json`, or pass `provider="openrouter"` directly with
`deepseek/deepseek-v4.1-flash-1214`. No other model is accepted in this
mode. The client sends the provider order and requires the gateway to
confirm it in the same response as the exact model. This is a gateway
observation, not an independent provider billing audit.

The guarantee applies to fresh calls. A previously saved answer does not
gain provider evidence on replay. Start a new series with an empty private
state and keep that same state for the series. Reconcile interrupted calls
before changing state. Legacy wrappers may omit the provider fields from
their own reports.

One synthetic diagnostic and three subsequent synthetic Willman requests
returned the expected model and provider. Two proposals passed four and
five paired comparisons respectively. The middle answer was unchanged.
Willman still admitted the next task and repeated runs issued no extra
requests. The aggregate status retains that previous failure. No application
code was sent to the model. The isolated suite passed 617 tests and ten
subtests. A separate local check loading the extraction module from ticket
087 and this client passed 239 tests.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->

# Preview 5: cooperative session control

`gitev status --config runtime.json` reports observed_status separately from the persisted status. Linux process identity includes PID, start ticks, boot ID and hostname. Older records are unknown.

`gitev stop --config runtime.json --session-id UUID` creates a cancellation marker. The executor checks it before DSL operations, before integration probes and before accepting a candidate. Cancellation within the execution try block uses the existing rollback path. No PID is signalled. Stop is a request, not confirmation; an in-flight model or container call must return first. A race with completion is possible. No automatic resume, heartbeat, or orphan cleanup is implemented. Use a private trusted runtime directory.

Seven targeted tests passed; native containers and full regression were not run.

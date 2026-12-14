# Live refactoring dashboard (preview)

Install GitEv and URIOps as before. In a separate terminal run:

    gitev-live-refactor --session /tmp/gitev-execution-001

Start the recipe executor with the same output directory. The observer waits for snapshots. Use 1-4 to focus, arrows to scroll, Space to pause, R to reload events, Q to exit. `--dump` exports the current projection as JSON.

SOURCE is the immutable baseline; TARGET is the observed candidate, not a planned target. Green +, red -, yellow ~ indicate differences. Move candidates are inferred from matching AST fingerprints, not proof of identity. Existing sanitized model events and new DSL/sensor summaries are displayed; raw prompts are not exposed. Polling can miss intermediate states. Reload replays event summaries, not historical snapshots. No GIF export or native URTLog query yet. Use only trusted local sessions; observer scans files repeatedly and is not an atomic snapshot.

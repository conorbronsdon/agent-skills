---
name: skill-eval
description: Design and score reproducible trigger and behavior tests for an agent skill. Use when changing instructions, comparing runtimes or investigating a regression.
---

# Evaluate a skill revision

Record the target package digest or commit, runtime, model, tool permissions and evaluation date. Freeze expectations before collecting results. Use sanitized fixtures in disposable projects without external side effects.

Build positive, neighboring negative and ambiguous requests. Include missing inputs, conflicting evidence and repeated runs. Give each case an ID, prompt, expected activation, required and forbidden literal fragments, and a human criterion. For negative tests check routing separately from output. Do not reveal the answer key to the agent under test.

Run each prompt in a fresh session and record actual skill activation from the runtime trace. If activation is hidden, omit that observation and report missing coverage. Never infer activation from prose. Store the exact reply. Use the bundled [score.py](scripts/score.py) with a case file and a separate observation file, both JSON arrays.

Example case and observation in separate files

~~~json
[{"id":"absence","prompt":"Check this unsourced claim","active":true,"require":["unresolved"],"forbid":["verified fact"]}]
~~~

~~~json
[{"id":"absence","active":true,"text":"Unresolved pending a source."}]
~~~

The scorer compares case-insensitive substrings and activation. Exit 0 means mechanical checks passed, 1 means failures or missing evidence, 2 means invalid data. Review factual accuracy, attribution and unintended actions separately. A substring pass cannot certify those properties.

Report cases passed, failed and missing, false activations and missed triggers. Compare revisions on the same cases, preserving each failure and a minimal reproduction. Separate fixture tests from live behavior tests.

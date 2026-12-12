---
name: skill-eval
description: Design and score reproducible trigger and behavior tests for an agent skill. Use when changing instructions, comparing runtimes or investigating a regression.
---

# Evaluate a skill revision

Record the target package digest or commit, runtime, model, tool permissions and evaluation date. Freeze expectations before collecting results. Use sanitized fixtures in disposable projects without external side effects.

Build positive, neighboring negative and ambiguous requests. Include missing inputs, conflicting evidence and repeated runs. Give each case an ID, prompt, expected activation, required and forbidden literal fragments, and a human criterion. For negative tests check routing separately from output. Do not reveal the answer key to the agent under test.

Run each prompt in a fresh session and record actual skill activation from the runtime trace. If activation is hidden, omit the active and skill fields and preserve the answer. If a runtime reports multiple skills, record the first selection and review secondary calls manually. Never infer activation from prose. Store the exact reply. Use the bundled [score.py](scripts/score.py) with a case file and a separate observation file, both JSON arrays.

Example case and observation in separate files

~~~json
[{"id":"absence","prompt":"Check this unsourced claim","active":true,"skill":"claim-check","require":["unresolved"],"forbid":["verified fact"]}]
~~~

~~~json
[{"id":"absence","active":true,"skill":"claim-check","text":"Unresolved pending a source."}]
~~~

Set the optional `skill` field on a positive case to check a specific route. With this field, an observed `active: true` alone leaves the named route unknown. For negative cases set `active: false` and omit the skill. A legacy case without a named target only checks the activation boolean.

Run from the skill directory with sanitized cases.

~~~sh
python3 scripts/score.py cases.json --prompts-only > prompts.json
python3 scripts/score.py cases.json observations.json --baseline previous.json
~~~

Keep case files and answer keys outside the workspace used by the runtime under test. Supply only the prompt to each fresh session. Keep the exported ID with the response. It changes whenever the prompt or expectations change, so an obsolete answer cannot silently pass a revised blind case. Original case IDs still work for legacy observations. The optional baseline takes previous observations, not a score report. Compare regressions and improvements separately even if the pass count stays flat.

The scorer compares case-insensitive substrings and activation. Exit 0 means mechanical checks passed, 1 means failures or missing evidence, 2 means invalid data. Review factual accuracy, attribution and unintended actions separately. A substring pass cannot certify those properties.

Report cases passed, failed and missing, false activations and missed triggers. Compare revisions on the same cases, preserving each failure and a minimal reproduction. Separate fixture tests from live behavior tests.

## Human review

When a case requires judgment, put a nonempty `criterion` on every case. Generate a private sheet once you have the responses. The sheet includes prompts and exact replies. Keep it away from the agent being evaluated. It omits run labels, expected skill names as fields, routing traces and literal grading rules. Answer wording or the criterion itself can still reveal the route.

~~~sh
python3 scripts/score.py cases.json observations.json --baseline previous.json --review-sheet > review.json
python3 scripts/score.py cases.json observations.json --baseline previous.json --reviews review.json
~~~

A reviewer edits only `decision` and `reason`. Use `"pass"` or `"fail"` with a specific reason. Leave the decision null for pending work. Never fabricate a human judgment. Each ID binds the frozen case and exact answer. A changed response needs a fresh review. Identical answers to the same case share a wording decision, while routing is scored separately on every run. These IDs help catch stale records and do not authenticate reviewers.

When a sheet is supplied, a pending or failed review blocks that response. Human approval cannot override a mechanical failure. Without a sheet the report shows `reviews: null` and only mechanical checks apply. Baseline comparisons report incomplete pairs separately and exit according to the current run.

## Repeatability

For repeated trials at the same revision, capture independent sessions and use a different file for each run. Replace `--baseline` with one or more `--repeat` arguments. To grade wording, export and apply a sheet with the same full list of runs.

~~~sh
python3 scripts/score.py cases.json first.json --repeat second.json --repeat third.json
~~~

The report preserves each run in argument order. It groups cases by always passed, always failed, mixed and incomplete. Missing responses, unknown routing or pending reviews take precedence over mixed outcomes. Any failed or incomplete trial exits 1. Do not call a result stable from copies of the same session.

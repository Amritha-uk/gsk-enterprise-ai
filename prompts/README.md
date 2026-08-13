# Prompt Library

Every LLM-calling agent node's system prompt lives here as plain text, not
inlined in `agents/src/nodes/*.py` — loaded at runtime via
[`agents/src/prompts/loader.py`](../agents/src/prompts/loader.py)
`load_prompt(name)`. This keeps prompt changes reviewable in PRs
independent of code changes, and is the version that
`prompts/evaluation/` scores against.

```
prompts/
  agents/        — one file per node, filename matches load_prompt("<name>")
    planner.md
    drafting_agent.md
    verification_agent.md
    compliance_agent.md
    risk_assessment_agent.md
    reviewer_preparation.md
  system/        — cross-cutting platform guardrails (reserved for future use)
  evaluation/    — the LLM-as-judge prompt used by tests/rag_evaluation/run_suite.py
```

`nodes/supervisor.py` and `nodes/router.py` have no entry here — both are
deterministic Python logic with no LLM call (see
`docs/architecture/agents-and-langgraph.md`).

Changing a prompt is a normal PR: edit the `.md` file, then re-run
`tests/rag_evaluation/run_suite.py` locally against a dev environment before
merging, since prompt changes are exactly what that suite is designed to
catch regressions in.

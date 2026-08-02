# Security Campaign Agent — Milestone 1 (gym implementation)

Working implementation of Milestone 1 from `docs/design/complete-design.html` — the hypothesis-loop core, proven against two disposable local gym targets (DVWA, Juice Shop) before anything AWS/cloud is involved. Plan: `~/.claude/plans/parallel-scribbling-island.md`.

## What's here

- `tools/` — Python CLIs (no shell scripts, no pip dependencies): `gym.py` (stand up/tear down a gym, including full DVWA auto-provisioning), `ledger.py` / `decision_log.py` (the state a campaign reads/writes every round), `score.py` (the literal "100%" check), `campaign.py` (bootstrap a new campaign run).
- `security/gyms/registry.json` — the gym library (design doc §I.9), tier `easy`, both entries real and running.
- `security/gyms/<id>/known-issues.json` — the ground truth each gym is scored against. DVWA is hand-curated (no live API); Juice Shop is scored live against its own `/api/Challenges/` solved-state.
- `security/scope/<id>.toml` — the boundary. Read by `.grok/hooks/scripts/scope_hook.py` via the `GYM_SCOPE` env var; unset means the hook fails closed on anything network-shaped.
- `AGENTS.md` — the orchestrator's instructions (the main session picks this up automatically). Adapted from the design's original `.grok/agents/security-campaign.md` concept — the main session doesn't take a subagent-style role file, `AGENTS.md` is the confirmed real mechanism for project-level system prompt injection.
- `.grok/agents/security-verifier.md` — the verifier subagent role, spawned once per hypothesis.

## Running a campaign

```
python tools/campaign.py start dvwa
# prints the exact grok invocation, including GYM_SCOPE
GYM_SCOPE=security/scope/dvwa.toml grok
# then tell it to begin the printed campaign

python tools/score.py dvwa <campaign-id>   # check progress any time
```

`targets/dvwa` and `targets/juice-shop` are gitignored read-only clones of each target's own source, used for source-informed discovery — re-clone with `git clone --depth 1 <repo> targets/<id>` if missing.

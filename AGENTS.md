# BPMN skill: instructions for coding and agent harnesses

This folder is an Agent Skill (open `SKILL.md` format). If your harness loads skills from a directory, install this folder as `bpmn/`
and you are done; the harness will read `SKILL.md`. If it does not, do the following instead.

1. Read `SKILL.md` in full before any BPMN task. It is the single source of truth for behaviour; `README.md` is the human guide.
2. Run `python3 scripts/bpmn.py doctor` once. Install what it reports as REQUIRED (`pip install -r requirements.txt`).
3. Load files from `references/` only when `SKILL.md` points to them (progressive disclosure keeps the context small).
4. Deliverables go in the host's outputs folder, else `./out/`. Never write inside this skill folder.
5. No shell tool? Register the function schemas in `adapters/tool-definitions.<style>.json` and route calls to
   `python3 scripts/tool_bridge.py --call '<json>'` (or `--workdir <dir>`). See `README.md`, section "Portability".
6. No tools at all? Paste `adapters/system-prompt.md` as the system prompt; the model then authors BPMN XML and asks the user to validate it
   (README, "No code execution").

Do not claim certification; say "validated against the official OMG BPMN 2.0 XSD and structural rules" and name the conformance level.

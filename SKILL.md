---
name: bpmn
description: Expert BPMN 2.0.2 process modelling. Investigates any written, visual or audio-transcript source (documents, SOPs, emails, interview transcripts, screenshots, whiteboard photos, flowcharts, swimlanes, existing BPMN) for explicit, observable and inferable processes, then produces conformant BPMN diagrams as PNG/SVG plus .bpmn XML validated against the official OMG XSD and the spec's structural rules, with soundness checks. Corrects and converts informal or malformed drawings into formal BPMN unless the user EXPLICITLY asks for an informal "pidgin" sketch. Supports Descriptive/Analytic/Executable/Full levels, hierarchy (sub-process, call activity, drill-down), collaboration, conversation and choreography. Use whenever the user mentions BPMN, process maps/models, swimlanes, workflows, as-is/to-be, SOP visualisation, or shares material describing how work flows, even without saying BPMN. Foundation for Lean/Six Sigma, ArchiMate, value-stream and APQC work.
compatibility: Needs a shell (or function-calling bridge) with Python 3.9+ and lxml. Pillow and an SVG rasteriser (cairosvg, rsvg-convert or Inkscape) are recommended for PNG output. Optional poppler, tesseract, ffmpeg for source ingestion. Works offline.
metadata:
  version: "1.1"
  standard: "OMG BPMN 2.0.2 (formal/2013-12-09)"
  guide: "README.md"
---

# BPMN skill

Turns *any* source into a formally correct BPMN 2.0.2 model, then draws it. Correctness comes
from tools, not from memory: the model is written as BPMN XML, repaired by a normaliser,
checked by a validator, and drawn by a renderer that implements the notation rules.
`README.md` (next to this file) is the full guide: what the skill can and cannot do, usage, portability.

**Be honest about the claim.** Conformance is a property of tools and of what they emit. Say
"validated against the official BPMN 2.0 XSD and the specification's structural rules" and
name the conformance level. Never say "100% certified". Validation proves the diagram is
well-formed BPMN; it cannot prove the process matches reality. That part rests on the evidence.

## Conventions used in this file (harness-neutral)

* `<skill-dir>` is the folder that contains this `SKILL.md`. Call scripts by absolute path or from there; never assume the current directory.
  Use `python3` (or `python`, whichever is Python 3.9+).
* `<outdir>` is where deliverables go: the host's designated outputs folder if it has one, otherwise `./out/`. Create it.
* "Look at an image" means: use the host's image-viewing ability (vision / image-read tool). If the host cannot show images
  to you, say so in the delivery note and rely on `validate` and `info`; do not claim a visual check you did not do.
* "Hand over files" means: use the host's file-return mechanism (attachment, artifact, download link, or just the path).
* No shell at all? Use the function-calling bridge (`scripts/tool_bridge.py`, schemas in `adapters/`), or see *No code execution* in `README.md`.

## Setup (once per session)

```bash
python3 <skill-dir>/scripts/bpmn.py doctor        # checks dependencies, runs a self-test, says what is missing and how to fix it
pip install -r <skill-dir>/requirements.txt       # only if doctor reports something missing (add --break-system-packages on locked-down system Pythons)
python3 <skill-dir>/scripts/bpmn.py --help
```
Commands: `render`, `validate`, `normalize`, `extract`, `info`, `doctor`. Source ingestion helper: `scripts/ingest.py`.
Missing optional pieces only reduce features (no PNG, no OCR); validation, `.bpmn` and SVG output always work.

## Workflow

### 0. Decide what is being asked
Pick the mode from the request, ask a question only if the answer changes the model materially.

| User gives / wants | Mode | Read |
|---|---|---|
| a description, document, transcript, screenshots, "map this process" | **Discover and model** | `references/source-analysis.md` |
| an existing diagram (image, Visio-ish flowchart, BPMN file) to fix or convert | **Correct / convert** | `references/convert-and-correct.md` |
| explicitly "informal", "rough sketch", "pidgin", "don't need proper BPMN" | **Pidgin** (see below) | |
| "improve", "waste", "lean", "six sigma", "ArchiMate", "value stream", "APQC" | model first, then | `references/extensions/README.md` |

State the **purpose** and **conformance level** you will target. Default: *Analytic* for
business-facing models, *Descriptive* for a first high-level pass, *Executable* only if an
engine is named, *Full* when you need manual/script/business-rule tasks, event sub-processes,
compensation, conversations or choreography. See `references/conformance-and-levels.md`.

### 1. Ingest every source
`python3 <skill-dir>/scripts/ingest.py <file>... -o work/` extracts text from PDF, DOCX, PPTX, XLSX/CSV, HTML,
SRT/VTT, images (OCR plus tiles for large diagrams) and video (frames plus subtitles). Then **look at
images yourself**; OCR is only a helper.

**Audio / video with no transcript:** this skill has no speech-to-text. Say so, ask for a
transcript, or fetch one from a connected meeting or transcription tool if the host offers one. Never
invent content from an audio file you could not hear.

### 2. Extract the process (evidence first)
Build an **evidence ledger** before modelling (`references/source-analysis.md` has the template):
every actor, activity, trigger, decision, outcome, exception, hand-off, message, data item and system,
each tagged **stated / observed / inferred / assumed** with a source pointer and confidence. Inferred
means a reasonable implication (e.g. a rejection path implied by "if it fails, we go back"). Assumed means
you filled a gap; list these as **open questions** for the user. Do not present assumptions as facts.

Resolve scope and hierarchy now: which process level is this (see `references/hierarchy-and-levels.md`),
what are the pool/participant boundaries, what triggers it and what ends it (named outcomes).

### 3. Author the BPMN XML (semantic model only)

**Pools and lanes are mandatory in every deliverable.** A process drawn without a pool, or a pool without lanes, reads as an informal flowchart
even though bare processes are valid BPMN. So, for every diagram including overviews and drill-downs:
1. wrap the process in a `collaboration` with a `participant` (pool) named after the **organisation, team or system that owns it** (never the process title; use `--pool-name` if you rely on auto-wrapping);
2. give the pool a `laneSet` with **one lane per role or team** from the evidence, and assign **every** flow node (including events and gateways) to a lane;
3. for call activities and sub-processes use the accountable owner as the lane; give each sub-process its own `<laneSet>` so its drill-down diagram has swimlanes too;
4. other organisations/systems that interact become further pools (black-box if not modelled) with message flows;
5. if the evidence does not say who acts, use a single lane named for the best-evidenced owner and list it as an open question. Never invent roles.
The validator warns on all of this (`S011` no pool, `S012` pool without lanes, `S013` sub-process without lanes, `F023` node not in a lane). Treat these warnings as defects to fix before delivery, not style notes.
Before delivering, look at **every** image (including drill-downs) and confirm each shows a pool and its lanes; a diagram with none is a defect.

Write `*.bpmn` with **semantic elements only**: no layout. The tools create the diagram layout.
Start from a template in `assets/templates/` and read `references/authoring-guide.md`
(skeleton, ordering rules, patterns, data associations). Essentials:

* One pool per participant organisation/system, lanes for roles/departments inside a pool. Other organisations
  you do not model internally are **black-box pools** (a participant with no `processRef`).
* **Sequence flow stays inside one pool and one process level; message flow crosses pools.** Never mix them.
* Events carry state: `Order received`, `Invoice paid`. Activities are verb + object: `Check order`.
  Exclusive gateways are questions with labelled outgoing flows and one `default`.
* Every split needs a matching join of the same kind (XOR/XOR, AND/AND, OR/OR) unless paths end separately.
* Prefer one start event per trigger type; name end events by outcome.
* Keep each level readable: about 7 to 15 flow nodes. Push detail down into sub-processes or call activities.
* Record provenance in `<documentation>` (e.g. `[inferred] from interview 2, 14:05`). Assumptions get `[assumed]`.
* When generating many processes in one file by script: prefix every id with the process name (ids must be unique file-wide) and give each
  process its own distinct **named** `collaboration`; image files are named after it.

### 4. Render, validate, look, fix (loop until clean)
```bash
python3 <skill-dir>/scripts/bpmn.py render model.bpmn -o <outdir>/<name> --soundness [--pool-name "<organisation>"]
```
This normalises, validates (official XSD + spec rules + soundness), computes layout where DI is missing,
and writes `<name>.png`, `<name>.svg`, `<name>.bpmn` (the last carries complete DI and opens in Camunda
Modeler, bpmn.io, Signavio, etc.). Hierarchical models also write one image per drill-down diagram.
* **Errors block output.** Fix the model, never use `--force` to ship. `references/structural-rules.md`
  explains every rule code and how to fix it.
* **Warnings must be read.** `S011-S013`/`F023` (missing pools or lanes), `P001/P002` (deadlock / lack of synchronisation) are real modelling bugs;
  style warnings (`S...`) are judgement calls you may justify.
* **Always look at the PNG** before delivering: check overlaps, unreadable labels, crossing lines. Fixes go
  in the model (split into sub-processes, rename, reorder) or in options: `--subprocess collapsed|expanded`,
  `--hints h.json` (see authoring guide), `--scale 3` for sharper bitmaps.
* Level control: add `--level descriptive|analytic|executable` to fail if the model uses elements outside it.
* No PNG renderer installed: the `.svg` and `.bpmn` are still written; open the SVG instead, or install one (`doctor` tells you which).

Other commands: `validate model.bpmn --soundness --json`, `info model.bpmn` (structure and hierarchy
outline), `extract image.png -o model.bpmn` (recover the model embedded in any image this skill made),
`normalize in.bpmn -o out.bpmn`.

### 5. Deliver
Hand over the PNG (and `.bpmn` / `.svg` if wanted) with the host's file mechanism. In the message give:
1. what the diagram shows (one or two sentences) and the **conformance level**;
2. the validation result in one line ("valid against the OMG XSD, 0 errors, soundness clean");
3. **assumptions and open questions** from the ledger that affect correctness (short list);
4. anything normalised or corrected (for conversions: the change log, see `convert-and-correct.md`);
5. what could come next (decompose a step, add an improvement overlay, ArchiMate view).
Keep the evidence ledger as a file only if it is long; otherwise summarise it.

## Modes in brief

**Correct / convert.** Transcribe the attempt faithfully first (what was drawn, not what was meant), then
map each construct to BPMN using the catalogue in `references/convert-and-correct.md`, fix rule violations,
and deliver a **conversion log** listing every change and why. If intent is ambiguous, keep the author's
reading, flag the question, never silently reinterpret.

**Pidgin (informal) mode.** Only when the user explicitly asks for an informal or non-formal sketch. Draw a
plain flowchart-style picture (Graphviz `dot`, Mermaid, or whatever drawing facility the host has) that does **not** use BPMN
shapes, so it cannot be mistaken for BPMN, with a visible banner "Informal process sketch, not BPMN".
Still build the evidence ledger. Offer to formalise it afterwards. Never produce BPMN-looking
shapes with non-BPMN meaning.

**Hierarchy and levels.** Show a level as collapsed sub-processes/call activities with separate drill-down
diagrams (`--subprocess collapsed`). Use a **call activity** for reusable or separately owned processes and a
**sub-process** for local decomposition and for scoping events (boundary events, event sub-processes).
See `references/hierarchy-and-levels.md`, which also covers mapping to process-classification frameworks.

**Improvement and other frameworks.** Model the as-is correctly first; improvement analysis (Lean waste,
Six Sigma DMAIC, bottlenecks) works on top of a valid model through **overlays and the analysis sidecar**
(`references/extensions/README.md`). Overlays use only colour and badges, which the spec permits (cl. 2.2.3),
so the diagram stays conformant. These extension files are contracts and checklists, not finished tooling.
ArchiMate handoff: use an ArchiMate skill or tool if the host has one; otherwise deliver the mapping table.

## Hard rules
* Never ship a model with validation errors. Never claim certification.
* Never draw a process element you cannot trace to evidence or list as an assumption.
* Never use BPMN notation with non-BPMN meaning, and never produce informal output unless explicitly asked.
* Do not copy text from the OMG documents into deliverables; cite clause numbers. The reference files
  here are paraphrased syntheses of the standard.
* To confirm a rule against the specification, use the spec text if the user or project supplies it (OMG formal/2013-12-09).
  Note: in the originating project that file was plain text despite its `.pdf` extension (strip `\r`, then grep); rule bullets are marked
  with the control character U+008B. Otherwise cite clause numbers from `references/` and say the spec text was not available to re-check.
* Do not assert standard-framework identifiers (APQC numbers and names, etc.) from memory; follow `references/extensions/process-hierarchy-apqc.md`.

# BPMN 2.0.2 Process Modelling, Validation & Layout Skill

> **Author & Owner:** Gary Wallage · **Licence:** Proprietary — All Rights Reserved ([`LICENSE`](LICENSE)). Viewing and evaluation only; licensed use by Gary Wallage only.

Version 1.1 · targets OMG BPMN 2.0.2 (`formal/2013-12-09`) · works offline · portable Agent Skill (`SKILL.md` format)

This skill lets an AI assistant do expert BPMN work: discover a process from raw material, write it as BPMN 2.0.2 XML,
validate it, draw it with true BPMN notation, correct someone else's flawed diagram, and hand the model to other tools in the
standard exchange format. `SKILL.md` is what the assistant reads; this README is for the people who install and use it.

```mermaid
flowchart LR
    SRC["Raw Sources\nPDF · DOCX · PPTX · XLSX\nImages · Transcripts · Video"] --> ING["ingest.py\nEvidence Ledger\n(stated / observed / inferred / assumed)"]
    ING --> MOD["Semantic BPMN 2.0.2 XML\nMandatory Pools & Lanes\nDescriptive / Analytic / Executable / Full"]
    MOD --> NORM["normalize.py & validate_bpmn.py\nOfficial OMG XSD · ~70 Rules\nBounded Soundness (20k states)"]
    NORM --> DRAW["layout.py & draw.py\nPNG / SVG (embedded model)\nBPMN + Complete DI XML"]
```

**What the skill claims, exactly.** A model it ships is *validated against the official OMG BPMN 2.0 XSD and the specification's
structural rules*, optionally *soundness-checked* (deadlock and lack of synchronisation), and drawn with the specification's notation.
It never claims "100% conformant" or "certified": conformance is a property of tools, and a valid diagram can still misdescribe the real process.
Whether it matches reality depends on the evidence you give it, which is why every element is tagged and assumptions are listed as open questions.

---

## 1. At a glance

### What it can do

| Area | Capability |
|---|---|
| **Discover** | Reads documents (PDF, DOCX, PPTX, XLSX/CSV, HTML, plain text, e-mail text), subtitles/transcripts (SRT, VTT), images and screenshots (OCR helper plus tiles for large pictures, the assistant looks at the image itself), and video (frames plus embedded subtitles). Builds an **evidence ledger** first: every actor, step, trigger, decision, outcome, exception, hand-off and system, tagged *stated / observed / inferred / assumed* with a source pointer. |
| **Model** | Writes semantic BPMN 2.0.2 XML covering processes, collaborations (pools, lanes, message flows, black-box pools), sub-processes, call activities, transactions, ad-hoc and event sub-processes, all event types and positions, all gateway types, data objects/stores, loops and multi-instance, conversations and choreographies. |
| **Always pools and lanes** | Every diagram, overviews and drill-downs included, is a pool named after the owning organisation/system with one lane per role. The validator warns when not (`S011`, `S012`, `S013`, `F023`). |
| **Validate** | Official OMG XSD plus about 70 rule codes taken from the specification (reference, flow, event, gateway, message-flow, diagram-interchange, choreography and style rules, each with a clause citation), plus a bounded **soundness** analysis (token game, 20,000 states per level) for deadlock, lack of synchronisation, unreachable nodes and dead ends. |
| **Normalise** | Deterministically repairs schema ordering, missing ids/namespaces, pool-less processes and data-association targets, and logs every repair. |
| **Draw** | Computes the layout itself, then writes PNG, SVG and a `.bpmn` file with complete Diagram Interchange (DI). Hierarchical models also get one image per drill-down diagram. Existing DI from other tools is respected. |
| **Exchange** | The `.bpmn` output opens in Camunda Modeler, bpmn.io, Signavio and other BPMN 2.0 tools. Images made by the skill carry the model inside them: `extract` recovers it later. |
| **Correct and convert** | Takes an informal flowchart, a "BPMN-ish" drawing or a flawed `.bpmn`, transcribes it faithfully, maps each construct to BPMN, fixes rule violations and delivers a **conversion log** (original → BPMN → rule/reason). This is the default for any process drawing unless you explicitly ask for an informal sketch. |
| **Levels** | Reports the minimum conformance sub-class a model needs (Descriptive, Analytic, Common Executable, Full) and can fail the build if it exceeds a target (`--level`). |
| **Hierarchy** | Collapsed sub-processes and call activities with linked drill-downs; guidance for mapping to a five-level process hierarchy such as APQC PCF. |
| **Improve (foundations)** | Colour-and-badge **overlays** on a valid model (permitted by the spec, so the diagram stays conformant), an analysis-sidecar contract keyed by element id, and starter checklists for Lean waste, Six Sigma DMAIC, value-stream thinking and an ArchiMate mapping table. |
| **Run anywhere** | Python 3.9+, one required package (`lxml`), no network access needed. Degrades gracefully without PNG renderer, Pillow or OCR. Environment self-check (`doctor`) and a JSON tool bridge for hosts without a shell. |

### What it cannot do (and what to do instead)

| Limit | Detail and workaround |
|---|---|
| **No certification** | It cannot certify conformance of a tool or a model; it reports what was checked. |
| **Cannot prove a model matches reality** | Validation is about the notation. Facts come from your sources; gaps are listed as open questions. Review the assumptions list. |
| **Soundness is bounded, not a proof** | The token game stops at 20,000 states per level; exception paths and event sub-processes are not interleaved; complex gateways are skipped; data-dependent loops are treated as possible. A clean result means "no structural deadlock found". |
| **No process execution, no simulation** | It can emit an *executable-ready skeleton* at the Common Executable subset, but does not add engine-specific attributes (implementation, I/O specifications, expressions), deploy, run or simulate. BPEL export is out of scope. |
| **No speech-to-text** | Audio, or video without subtitles, is reported as "not read". Supply a transcript or use a transcription tool the host provides. It never invents content it could not hear. |
| **No native import of Visio (.vsdx), draw.io (.drawio), SVG or Lucidchart files** | `ingest.py` reports these as unsupported. Export to PDF or PNG first; the assistant then reads the picture and uses the conversion workflow. (BPMN `.bpmn` files from other tools are read natively.) |
| **Photos and hand-drawn sketches** | Read visually by the assistant. Expect missing arrows and ambiguous handwriting; uncertain labels are listed, not guessed. Needs a host that lets the model see images. |
| **Automatic layout has limits** | Left-to-right layout with a straight main path. Very dense levels (about 30+ nodes) and message flows between non-adjacent pools can be cramped; decompose into sub-processes, shorten labels, or supply your own DI. It is not an interactive editor. |
| **Improvement extensions are stubs** | Lean/Six Sigma, ArchiMate/value-stream and APQC modules provide contracts, checklists and mapping tables. There is no built-in metrics calculator, process-mining, bundled PCF dataset or ArchiMate exporter. APQC numbering must be checked against the current published version, never asserted from memory. |
| **Not a replacement for a modelling tool** | No round-trip GUI editing, collaboration or repository. Use the `.bpmn` output in your modeller for that. |
| **Fonts and rendering** | Label sizing is exact only with an Arial-metric font (Liberation Sans or DejaVu Sans are used if present); otherwise widths are estimated. |
| **Platform testing** | Tested on Linux with Python 3.13, including degraded environments (no PNG renderer, no Pillow). Syntax-checked for Python 3.9 grammar. Not yet run on Windows, macOS or third-party agent harnesses. See section 5. |

---

## 2. Quick start

```bash
cd bpmn                                   # the skill folder
pip install -r requirements.txt           # lxml required; pillow + cairosvg recommended
python3 scripts/bpmn.py doctor            # shows what works, what is missing, and runs a self-test
python3 scripts/bpmn.py render assets/templates/collaboration-lanes-messages.bpmn -o out/demo --soundness
```
Expected: `validation: VALID  (0 error(s), 0 warning(s))` and `out/demo.png`, `out/demo.svg`, `out/demo.bpmn`.

When used through an assistant you do not run these commands yourself; you ask in plain language and the assistant runs them.

### Things you can say

| You say | What happens |
|---|---|
| "Map the returns process described in this SOP." (attach the document) | Ingest → evidence ledger → pooled and laned model → validate → draw → delivery note with assumptions and open questions. |
| "Here is a screenshot of our approval flow. Make it proper BPMN." | Faithful transcription → conversion to BPMN → conversion log of every change and why. |
| "Check this .bpmn file and tell me what is wrong." | `validate --soundness`, then a prioritised explanation by rule code and clause, and a corrected file. |
| "Give me the overview plus drill-downs for each stage, Descriptive level." | Collapsed sub-processes/call activities and one image per drill-down. |
| "Quick informal sketch, doesn't need to be proper BPMN." | The only way to get informal output: a plain flowchart, bannered "Informal process sketch, not BPMN". Offer to formalise afterwards. |
| "Where are the wastes in this process?" | Model first, then overlays and a findings table on top of the validated model (labelled as estimates unless you supply measurements). |
| "Map this to ArchiMate." | Mapping table keyed by BPMN ids; produced through an ArchiMate tool/skill if the host has one. |

Tips: say who the organisation is (it names the pool), say the audience (it sets the level), and attach every source you have.
Interview transcripts need speaker names or timestamps for good provenance.

---

## 3. The instructions the skill follows

Full text is in `SKILL.md`. In summary:

1. **Choose a mode**: discover and model; correct/convert; informal "pidgin" (only on explicit request); improvement/other frameworks (model first).
2. **State the purpose and conformance level.** Default Analytic for business models, Descriptive for a first overview, Executable only if an engine is named, Full for manual/script/business-rule tasks, event sub-processes, compensation, conversations, choreography.
3. **Ingest all sources; look at images yourself.** OCR is a helper only. No transcript, no audio content.
4. **Evidence ledger before modelling.** Every element tagged *stated / observed / inferred / assumed*; assumptions become open questions; no ledger row, no element.
5. **Author semantic XML only**, from a template. Pools and lanes mandatory; sequence flow inside a pool, message flow across pools; events are states, activities are verb + object, gateways are questions with labelled flows and a default; matching split/join types; 7 to 15 flow nodes per diagram; provenance in `<documentation>`.
6. **Render, validate, look, fix** until clean. Errors block output and are never forced. Warnings `S011-S013`, `F023`, `P001`, `P002` are defects. Every image is inspected (when the host lets the model see images).
7. **Deliver** with: what the diagram shows and the level; the validation result in one line; assumptions and open questions; what was normalised or corrected; a sensible next step.
8. **Hard rules**: never ship validation errors; never claim certification; never invent elements; never use BPMN shapes with non-BPMN meaning; never produce informal output unless asked; never copy OMG text (cite clauses); never assert framework identifiers from memory.

---

## 4. Command reference

All commands: `python3 scripts/bpmn.py <command> ...` (run from anywhere; paths inside the skill are resolved from the script's own location).

| Command | Purpose |
|---|---|
| `doctor [--json]` | Check dependencies and run a self-test. Exit 0 when the required parts work. |
| `validate model.bpmn [--level L] [--soundness] [--json] [--no-style]` | XSD + structural rules (+ soundness). Exit 1 if there are errors; warnings do not change the exit code. |
| `render model.bpmn -o <outdir>/<name> [options]` | Normalise → validate → layout (if DI missing) → write PNG/SVG/`.bpmn`. Exit 1 and no output if there are errors (unless `--force`, which you should not use to ship). |
| `normalize in.bpmn -o out.bpmn` | Apply deterministic repairs only. |
| `info model.bpmn` | Structure, hierarchy outline, element counts, minimum conformance sub-class. |
| `extract image.png\|svg -o recovered.bpmn` | Recover the model embedded in an image this skill produced. |
| `scripts/ingest.py SOURCE... -o workdir [--frames-every 20]` | Convert sources to text and image tiles; writes `MANIFEST.md`. |
| `scripts/tool_bridge.py --call '<json>'` | JSON in/out wrapper for function-calling hosts (section 5). |

`render` options: `--formats png,svg,bpmn` · `--subprocess auto|expanded|collapsed` · `--pool-name "<organisation>"` · `--pools always|lanes-only` ·
`--level descriptive|analytic|executable|full` · `--soundness` · `--scale N` (bitmap sharpness) · `--hints h.json` (expand/collapse, groups) ·
`--overlay o.json` (colour and badges) · `--relayout` / `--keep-layout` · `--no-title` · `--footer` · `--show-messages` · `--verbose`.

### Example: what a finding looks like

A model where an exclusive decision is closed by a parallel join:

```
WARNING S011 [P]: process is not drawn in a pool (participant). ... (spec 9.3)
WARNING P001 [P]: possible DEADLOCK in 'Order': a token can get stuck waiting at <parallelGateway> ... (spec 13.4)
RESULT: VALID  (0 error(s), 2 warning(s))
```
and with a dangling reference:
```
ERROR   R002 [f7]: sequenceFlow.targetRef='NOPE' does not resolve to any element (spec 8.3 / XSD)
RESULT: INVALID  (2 error(s), 2 warning(s))      ← render prints BLOCKED and writes nothing
```
Every rule code is explained, with its usual fix, in `references/structural-rules.md`.

### Conformance levels (reported, and enforceable with `--level`)

| Level | Use for |
|---|---|
| Descriptive | first pass, stakeholders, little evidence: pools, lanes, tasks, exclusive/parallel gateways, sub-process, call activity, data, none start/end |
| Analytic | business documentation and improvement baselines: adds typed events, conditional/default flows, inclusive and event-based gateways, loops, multi-instance, boundary events |
| Common Executable | a different subset (not a superset of Analytic) for handing to an engine; the skeleton is not deployed or tested |
| Full | everything: manual/script/business-rule tasks, ad-hoc, transaction, event sub-process, complex gateway, compensation, conversations, choreography |

### Overlay and hints files

Overlay (`--overlay o.json`): colour and badges only, so the diagram stays conformant.
```json
{"elements": {"Task_Check": {"fill": "#fde2e2", "badge": "NVA", "badge_fill": "#b00020", "note": "Waiting 2 d"}},
 "legend": [{"color": "#fde2e2", "label": "Non-value-adding"}]}
```
Hints (`--hints h.json`): override auto expand/collapse, place declared groups.
```json
{"expanded": {"SubProc_1": true}, "groups": {"Group_1": ["Task_a", "Task_b"]}}
```

---

## 5. Portability

### Design

Everything that does work is plain Python (3.9+) reading and writing files, with paths resolved relative to the scripts themselves, so the skill
behaves the same wherever the folder is placed. `SKILL.md` is written harness-neutrally: it speaks of "look at the image" and "hand over files" rather than naming a vendor tool,
and it states honest fallbacks (no image viewing, no PNG renderer, no shell). Nothing needs the network.

| Piece | Portable? | Notes |
|---|---|---|
| `SKILL.md` + `references/` | Yes | Standard Agent Skill format: YAML front matter with `name`, `description`, optional `compatibility`, `metadata`; body in Markdown; references loaded on demand. |
| `scripts/*.py` | Yes | Python 3.9+, `lxml` required. Optional: Pillow, cairosvg / rsvg-convert / Inkscape, openpyxl; poppler, tesseract, ffmpeg for ingestion. |
| Outputs | Yes | `.bpmn` (BPMN 2.0 XML + DI), SVG, PNG. |
| Image viewing, file hand-over, web search | Host-provided | The skill asks for them generically and says what to do without them. |

### Choose your route

| Your host | Route |
|---|---|
| **Claude (web, desktop, mobile) with Skills** | Upload `bpmn.skill` in the Skills settings (menu names change; look for Skills under Settings/Capabilities). Needs code execution enabled. The sandbox usually already has `lxml`, Pillow and a PNG renderer; run `doctor` once if unsure. |
| **Claude Code** | Unzip into `~/.claude/skills/bpmn/` (all projects) or `<repo>/.claude/skills/bpmn/` (one project). |
| **Any other host that implements the Agent Skills format** (a skills folder containing `SKILL.md`) | Unzip `bpmn.skill` (it is a zip) into that host's skills directory so the folder is named `bpmn`. Not tested here on third-party hosts. |
| **Hosts that read `AGENTS.md` / project instructions but have no skill loader** | Copy the folder into the repo (for example `tools/bpmn/`) and point the instructions at `tools/bpmn/AGENTS.md`; the assistant then reads `SKILL.md` and runs the scripts through its shell tool. |
| **Agent frameworks with function calling but no shell** (Anthropic API tool use, OpenAI-style function calling, MCP wrappers, LangChain-style tools) | Register the schemas from `adapters/tool-definitions.anthropic.json`, `.openai.json` or `.neutral.json`, and route each call to `python3 scripts/tool_bridge.py --workdir <dir> --call '<json>'`. Hosts with no file system can pass `model_xml` and set `inline: true` to receive `.bpmn`/`.svg` text and PNG base64 in the result. Put `SKILL.md` (or `adapters/system-prompt.md`) in the system prompt. |
| **No code execution at all (plain chat)** | Paste `adapters/system-prompt.md` as the system prompt. The assistant can still discover, model and correct, and output BPMN XML, but it must say the XML was **not machine-validated** and tell you to check it in a modeller (bpmn.io, Camunda Modeler) or with `bpmn.py validate` somewhere else. This is the weakest route: no drawing, no soundness check. |
| **You, by hand** | Use the commands in section 4 directly. No assistant is needed for validate, normalise and render. |

Tool bridge example:
```bash
python3 scripts/tool_bridge.py --workdir ./work --call '{"tool":"bpmn_validate","arguments":{"file":"model.bpmn","soundness":true}}'
# → {"ok": true, "exit_code": 0, "stdout": "...RESULT: VALID...", "stderr": "", "files": []}
```
Tools: `bpmn_doctor`, `bpmn_validate`, `bpmn_render`, `bpmn_normalize`, `bpmn_info`, `bpmn_extract`, `bpmn_ingest`. The bridge is a convenience wrapper, not a sandbox: it runs the skill's own
scripts with a fixed argument list (no shell) but will read and write whatever paths it is given, so confine it as you would any tool.

### What was tested

| Test | Result |
|---|---|
| All 7 bundled templates: validate + soundness + render to PNG/SVG/`.bpmn`, run from a different working directory | 0 errors (the soundness example deliberately shows 5 warnings) |
| Degraded environment: no Pillow, no cairosvg, no rsvg/Inkscape, no poppler/tesseract/ffmpeg | validation, SVG and `.bpmn` work; PNG skipped with a clear message; `doctor` reports exactly what is missing |
| PNG paths | cairosvg and rsvg-convert verified; Inkscape fallback written but not exercised |
| Round trip | model embedded in PNG recovered by `extract` and re-validated |
| Tool bridge | validate and render with inline XML, error handling, schema output for three styles |
| Older outputs (previous exporter name) | still recognised, so re-rendering recomputes layout as before |
| Python grammar | all scripts parse as Python 3.9 |
| **Not tested** | Windows and macOS runs; Python 3.9 to 3.12 at runtime; third-party agent hosts |

### Dependencies

| Need | Install | Without it |
|---|---|---|
| Python 3.9+ | system | skill unusable |
| `lxml` | `pip install lxml` | skill unusable (XSD validation and XML handling) |
| Pillow | `pip install pillow` | label widths estimated; PNGs carry no embedded model; no image tiling |
| PNG renderer | `pip install cairosvg`, or librsvg (`rsvg-convert`), or Inkscape | no PNG (SVG + `.bpmn` still written) |
| poppler (`pdftotext`) | OS package | PDFs not ingested (give the assistant text or images instead) |
| tesseract | OS package | no OCR helper (images can still be read visually) |
| ffmpeg | OS package | no video frames/subtitles |
| openpyxl | `pip install openpyxl` | XLSX not ingested |

On system Pythons that block `pip` (PEP 668), use a virtual environment or add `--break-system-packages`.

---

## 6. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `render` says BLOCKED | Validation errors. Read the codes in `references/structural-rules.md`, fix the model. Do not use `--force` to ship. |
| Several processes in one file: confusing image names | Each diagram's file name comes from its collaboration (or process) name; duplicates get a numeric suffix. Give every process its own distinct **named** `collaboration`, and prefix ids with the process name (ids must be unique across the whole file). |
| Diagram has no pool or lanes | Warnings `S011`/`S012`/`S013`/`F023`. Add a `participant` named after the organisation and a `laneSet` with every node assigned (`--pool-name` only wraps; it cannot invent lanes). |
| Edits to the model do not show in the image | Layout reuse. Layout written by this skill is recomputed automatically; for DI from another tool use `--relayout`. |
| Overlapping labels or crossing lines | Decompose into sub-processes, use `--subprocess collapsed`, shorten labels, or provide `--hints`. |
| "PNG not written" | No SVG rasteriser. `pip install cairosvg` (or install librsvg/Inkscape). SVG and `.bpmn` were still written. |
| `ModuleNotFoundError: lxml` | `pip install lxml` (see dependencies). |
| Audio or video content "not read" | By design. Provide a transcript. |
| The assistant cannot see images | Host limitation. It will rely on validation and `info` and should say a visual check was not possible. |

---

## 7. Package layout

```
bpmn/
├── SKILL.md                   instructions the assistant loads (front matter + workflow + hard rules)
├── README.md                  this guide
├── AGENTS.md                  pointer for hosts without a skill loader
├── requirements.txt
├── adapters/                  system-prompt.md; tool-definitions.{neutral,anthropic,openai}.json
├── scripts/
│   ├── bpmn.py                CLI: render, validate, normalize, extract, info, doctor
│   ├── doctor.py              environment check and self-test
│   ├── tool_bridge.py         JSON function-calling bridge
│   ├── ingest.py              source ingestion (PDF, DOCX, PPTX, XLSX, images, video, subtitles)
│   ├── validate_bpmn.py       XSD + about 70 spec-derived rules + soundness analysis
│   ├── normalize.py           deterministic repairs
│   ├── layout.py didi.py draw.py textutil.py bpmnlib.py     layout engine, DI read/write, notation renderer, element tables
├── references/                loaded on demand: authoring-guide, source-analysis, convert-and-correct, structural-rules,
│                              conformance-and-levels, hierarchy-and-levels, notation-catalogue, extensions/
└── assets/
    ├── templates/             7 starting models (minimal, collaboration, hierarchy, overview, conversation, choreography, soundness examples)
    └── xsd/                   official OMG BPMN 2.0 schemas (BPMN20, Semantic, BPMNDI, DC, DI)
```

---

## 8. Extending it

The core guarantees a valid, evidence-backed model with stable element ids. Extensions build on that contract (`references/extensions/README.md`):
stable ids; an optional analysis sidecar `<model>.analysis.json` keyed by element id (cycle time, wait time, value class, waste, owner, hierarchy id, ArchiMate id);
overlays instead of edits; to-be models as new files; improvement claims tied to evidence or measurement; re-run `validate --soundness` whenever control flow changes.
Suggested next steps for the stubs: a `hierarchy.json` cache per framework version with a validator for hierarchy ids; a metrics calculator for the sidecar
(process cycle efficiency, rolled throughput yield); an ArchiMate exporter keyed by BPMN id; `.vsdx`/`.drawio`/SVG ingestion.

## 9. Provenance and licensing

* **Copyright © 2026 Gary Wallage. All Rights Reserved.** All skill definitions, scripts, layout engine, validators, templates, adapters, and reference notes in this repository are **proprietary** and **not open-source or freeware**. Publication on GitHub is for viewing and evaluation only; any operational, commercial, organisational, or derivative use requires an express written licence from **Gary Wallage**. See [`LICENSE`](LICENSE) for full terms.
* The BPMN 2.0 schemas in `assets/xsd/` are the OMG machine-consumable files, cross-checked against the schema fragments in the specification and compiled with `lxml`. They remain subject to OMG's applicable terms (see `assets/xsd/README.md`).
* The reference notes are original paraphrases with clause citations, not copies of the specification or of "BPMN 2.0 by Example".
* Layout, rules and checks are the author's own implementation; BPMN™ and OMG® are trademarks of Object Management Group, Inc. Not endorsed by OMG.

## 10. Changes in 1.1

* `SKILL.md` made harness-neutral (no vendor tool names or fixed paths); honest fallbacks added; `compatibility` and `metadata` front matter.
* New: `doctor` (dependency check and self-test), `tool_bridge.py` with schemas for three tool-calling styles, `adapters/system-prompt.md`, `AGENTS.md`, `requirements.txt`, this README.
* Fix: two diagrams with the same name no longer overwrite each other's image (a numeric suffix is added).
* PNG output falls back across cairosvg, rsvg-convert and Inkscape; output files no longer name a specific assistant (older outputs are still recognised).
* Wording in ingestion messages and reference notes made vendor-neutral.

#!/usr/bin/env python3
"""JSON tool bridge: lets any agent framework that supports function/tool calling drive the BPMN skill
without a shell prompt. One JSON request in, one JSON result out. Standard library only.

  python3 scripts/tool_bridge.py --call '{"tool":"bpmn_validate","arguments":{"file":"model.bpmn","soundness":true}}'
  echo '{"tool":"bpmn_render","arguments":{"model_xml":"<definitions ...>","out":"order","inline":true}}' | python3 scripts/tool_bridge.py
  python3 scripts/tool_bridge.py --print-tools anthropic|openai|neutral     # tool schemas to register with your framework
  python3 scripts/tool_bridge.py --workdir ./work ...                      # relative paths resolve here (default ./bpmn-work)

Result: {"ok": bool, "exit_code": int, "stdout": str, "stderr": str, "files": [paths], "inline": {name: content}}.
`model_xml` may replace `file` for chat-style hosts that cannot write files. With "inline": true the text outputs
(.bpmn, .svg) come back in the result and PNGs as base64 under "inline_png_base64" (size-capped).
This is a convenience wrapper, not a security sandbox: it runs the skill's own scripts with a fixed argument vector
(never through a shell), but it will read and write whatever paths it is given.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
MAX_INLINE = 2_000_000  # bytes per returned file

FILE_OR_XML = {
    "file": {"type": "string", "description": "Path to a .bpmn file (relative paths resolve against the working directory)."},
    "model_xml": {"type": "string", "description": "BPMN 2.0 XML text, as an alternative to `file` for hosts without file access."},
}
LEVELS = {"type": "string", "enum": ["descriptive", "analytic", "executable", "full"]}

TOOLS = {
    "bpmn_doctor": {
        "description": "Check the environment (dependencies, XSDs, renderer) and run a self-test. Call once per session.",
        "properties": {},
        "required": [],
    },
    "bpmn_validate": {
        "description": "Validate BPMN against the official OMG XSD and the skill's spec-derived structural rules; optionally run the soundness (deadlock) analysis. Returns issues with rule codes.",
        "properties": {**FILE_OR_XML, "level": LEVELS, "soundness": {"type": "boolean"}},
        "required": [],
    },
    "bpmn_render": {
        "description": "Normalise, validate, lay out and draw a BPMN model. Writes <out>.png/.svg/.bpmn (+ one image per drill-down). Errors block output.",
        "properties": {
            **FILE_OR_XML,
            "out": {"type": "string", "description": "Output base path without extension."},
            "formats": {"type": "string", "description": "Comma list from png,svg,bpmn (default png,svg,bpmn)."},
            "subprocess": {"type": "string", "enum": ["auto", "expanded", "collapsed"]},
            "pool_name": {"type": "string", "description": "Organisation/team/system that owns the process; names auto-created pools."},
            "level": LEVELS,
            "soundness": {"type": "boolean"},
            "scale": {"type": "number"},
            "overlay": {"type": "string", "description": "Path to an overlay JSON (colour and badges only)."},
            "hints": {"type": "string", "description": "Path to a layout hints JSON."},
            "relayout": {"type": "boolean"},
            "inline": {"type": "boolean", "description": "Return .bpmn and .svg text (and PNGs as base64) in the result."},
        },
        "required": ["out"],
    },
    "bpmn_normalize": {
        "description": "Apply deterministic schema-order and id repairs to a BPMN file and write the result.",
        "properties": {**FILE_OR_XML, "out": {"type": "string", "description": "Output .bpmn path."}, "inline": {"type": "boolean"}},
        "required": ["out"],
    },
    "bpmn_info": {
        "description": "Print the structure, hierarchy outline, element counts and minimum conformance level of a BPMN model.",
        "properties": {**FILE_OR_XML},
        "required": [],
    },
    "bpmn_extract": {
        "description": "Recover the BPMN model embedded in a PNG/SVG produced by this skill.",
        "properties": {"file": {"type": "string"}, "out": {"type": "string", "description": "Output .bpmn path."}},
        "required": ["file", "out"],
    },
    "bpmn_ingest": {
        "description": "Convert source material (PDF, DOCX, PPTX, XLSX/CSV, HTML, SRT/VTT, images, video) into text and image tiles for process discovery. Audio without a transcript is reported, never guessed.",
        "properties": {
            "sources": {"type": "array", "items": {"type": "string"}},
            "out": {"type": "string", "description": "Output directory."},
            "frames_every": {"type": "integer", "description": "Seconds between video frames (default 20)."},
        },
        "required": ["sources", "out"],
    },
}


def schema_for(fmt):
    out = []
    for name, t in TOOLS.items():
        params = {"type": "object", "properties": t["properties"], "required": t["required"]}
        if fmt == "anthropic":
            out.append({"name": name, "description": t["description"], "input_schema": params})
        elif fmt == "openai":
            out.append({"type": "function", "function": {"name": name, "description": t["description"], "parameters": params}})
        else:
            out.append({"name": name, "description": t["description"], "parameters": params})
    return out


def resolve(workdir, p):
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(workdir, p))


def run(argv, workdir):
    r = subprocess.run([PY] + argv, capture_output=True, text=True, cwd=workdir, timeout=900)
    return r.returncode, r.stdout, r.stderr


def model_path(args, workdir, tmp):
    if args.get("model_xml"):
        p = os.path.join(tmp, "model.bpmn")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(args["model_xml"])
        return p
    if args.get("file"):
        return resolve(workdir, args["file"])
    raise ValueError("provide `file` or `model_xml`")


def collect(paths, inline):
    files, content, pngs = [], {}, {}
    for p in paths:
        if not os.path.exists(p):
            continue
        files.append(p)
        if inline and os.path.getsize(p) <= MAX_INLINE:
            if p.endswith((".bpmn", ".svg")):
                with open(p, encoding="utf-8", errors="replace") as fh:
                    content[os.path.basename(p)] = fh.read()
            elif p.endswith(".png"):
                with open(p, "rb") as fh:
                    pngs[os.path.basename(p)] = base64.b64encode(fh.read()).decode("ascii")
    res = {"files": files}
    if content:
        res["inline"] = content
    if pngs:
        res["inline_png_base64"] = pngs
    return res


def call(tool, args, workdir):
    os.makedirs(workdir, exist_ok=True)
    S = os.path.join(HERE, "bpmn.py")
    with tempfile.TemporaryDirectory() as tmp:
        if tool == "bpmn_doctor":
            code, so, se = run([os.path.join(HERE, "doctor.py")], workdir)
            return dict(exit_code=code, stdout=so, stderr=se, files=[])
        if tool == "bpmn_validate":
            argv = [S, "validate", model_path(args, workdir, tmp)]
            if args.get("level"):
                argv += ["--level", args["level"]]
            if args.get("soundness"):
                argv.append("--soundness")
            code, so, se = run(argv, workdir)
            return dict(exit_code=code, stdout=so, stderr=se, files=[])
        if tool == "bpmn_info":
            code, so, se = run([S, "info", model_path(args, workdir, tmp)], workdir)
            return dict(exit_code=code, stdout=so, stderr=se, files=[])
        if tool == "bpmn_render":
            out = resolve(workdir, args["out"])
            argv = [S, "render", model_path(args, workdir, tmp), "-o", out]
            for key, flag in (("formats", "--formats"), ("subprocess", "--subprocess"), ("pool_name", "--pool-name"),
                              ("level", "--level"), ("scale", "--scale"), ("overlay", "--overlay"), ("hints", "--hints")):
                if args.get(key) not in (None, ""):
                    v = args[key]
                    argv += [flag, str(resolve(workdir, v) if key in ("overlay", "hints") else v)]
            if args.get("soundness"):
                argv.append("--soundness")
            if args.get("relayout"):
                argv.append("--relayout")
            code, so, se = run(argv, workdir)
            base = os.path.basename(out)
            d = os.path.dirname(out) or workdir
            made = sorted(os.path.join(d, f) for f in os.listdir(d)
                          if f.startswith(base) and f.endswith((".png", ".svg", ".bpmn")))
            res = collect(made, args.get("inline"))
            return dict(exit_code=code, stdout=so, stderr=se, **res)
        if tool == "bpmn_normalize":
            out = resolve(workdir, args["out"])
            code, so, se = run([S, "normalize", model_path(args, workdir, tmp), "-o", out], workdir)
            return dict(exit_code=code, stdout=so, stderr=se, **collect([out], args.get("inline")))
        if tool == "bpmn_extract":
            out = resolve(workdir, args["out"])
            code, so, se = run([S, "extract", resolve(workdir, args["file"]), "-o", out], workdir)
            return dict(exit_code=code, stdout=so, stderr=se, **collect([out], False))
        if tool == "bpmn_ingest":
            out = resolve(workdir, args["out"])
            argv = [os.path.join(HERE, "ingest.py")] + [resolve(workdir, s) for s in args["sources"]] + ["-o", out]
            if args.get("frames_every"):
                argv += ["--frames-every", str(int(args["frames_every"]))]
            code, so, se = run(argv, workdir)
            listing = sorted(os.path.join(out, f) for f in os.listdir(out)) if os.path.isdir(out) else []
            return dict(exit_code=code, stdout=so, stderr=se, files=listing)
    raise ValueError(f"unknown tool {tool!r}; known: {', '.join(TOOLS)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--call", help="JSON request; if omitted, read from stdin")
    ap.add_argument("--workdir", default="bpmn-work")
    ap.add_argument("--print-tools", choices=["neutral", "anthropic", "openai"])
    a = ap.parse_args(argv)
    if a.print_tools:
        print(json.dumps(schema_for(a.print_tools), indent=2))
        return 0
    raw = a.call if a.call else sys.stdin.read()
    try:
        req = json.loads(raw)
        res = call(req["tool"], req.get("arguments") or {}, os.path.abspath(a.workdir))
        res["ok"] = res.get("exit_code", 1) == 0
    except Exception as e:  # report instead of crashing the host
        res = {"ok": False, "exit_code": 2, "stdout": "", "stderr": f"{type(e).__name__}: {e}", "files": []}
    print(json.dumps(res))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

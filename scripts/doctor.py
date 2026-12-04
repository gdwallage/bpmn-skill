#!/usr/bin/env python3
"""Environment check for the BPMN skill. Safe to run anywhere; imports nothing that might be missing.

  python3 scripts/doctor.py [--json] [--no-selftest]

Reports what is installed, what each missing piece costs, and how to install it. Exit code 0 when the
REQUIRED parts work (validation, normalisation, SVG + .bpmn output), 1 otherwise. Missing optional parts only
reduce features (no PNG, no OCR, no video frames) and never block validation or SVG/.bpmn output.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
XSDS = ["BPMN20.xsd", "Semantic.xsd", "BPMNDI.xsd", "DC.xsd", "DI.xsd"]


def have_module(name):
    try:
        importlib.import_module(name)
        return True
    except Exception:
        return False


def check():
    rows = []  # (name, status, level, note)

    def add(name, ok, level, ok_note, miss_note):
        rows.append({"name": name, "ok": bool(ok), "level": level, "note": ok_note if ok else miss_note})

    py_ok = sys.version_info >= (3, 9)
    add("Python >= 3.9", py_ok, "required", f"{sys.version.split()[0]}", f"found {sys.version.split()[0]}; use Python 3.9 or newer")
    add("lxml", have_module("lxml"), "required", "XML parsing and XSD validation", "pip install lxml")
    missing = [x for x in XSDS if not os.path.exists(os.path.join(ROOT, "assets", "xsd", x))]
    add("OMG BPMN 2.0 XSDs", not missing, "required", "assets/xsd/ complete (5 files)", "missing: " + ", ".join(missing))
    add("Pillow", have_module("PIL"), "recommended", "label measurement, PNG metadata, image tiling",
        "pip install pillow  (without it label widths are estimated and PNGs carry no embedded model)")
    png = None
    if have_module("cairosvg"):
        png = "cairosvg"
    elif shutil.which("rsvg-convert"):
        png = "rsvg-convert"
    elif shutil.which("inkscape"):
        png = "inkscape"
    add("PNG renderer", png, "recommended", f"using {png}", "pip install cairosvg  (or install librsvg / Inkscape). SVG and .bpmn still work")
    try:
        sys.path.insert(0, HERE)
        import textutil
        fp = textutil._font_path()
    except Exception:
        fp = None
    add("Arial-metric font", fp, "optional", fp, "install Liberation Sans or DejaVu Sans for exact label sizing (estimates are used otherwise)")
    add("pdftotext (poppler)", shutil.which("pdftotext"), "optional", "PDF text ingestion", "install poppler-utils for PDF sources")
    add("tesseract", shutil.which("tesseract"), "optional", "OCR helper for images / scanned PDFs", "install tesseract-ocr for OCR (images can still be read visually)")
    add("ffmpeg", shutil.which("ffmpeg"), "optional", "video frames + embedded subtitles", "install ffmpeg for video sources")
    add("openpyxl", have_module("openpyxl"), "optional", "XLSX ingestion", "pip install openpyxl for spreadsheet sources")
    return rows


def selftest():
    """Validate and render a bundled template in a temp dir. Returns (ok, message)."""
    tpl = os.path.join(ROOT, "assets", "templates", "collaboration-lanes-messages.bpmn")
    if not os.path.exists(tpl):
        return False, "template missing"
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "selftest")
        r = subprocess.run([sys.executable, os.path.join(HERE, "bpmn.py"), "render", tpl, "-o", out,
                            "--formats", "svg,bpmn", "--soundness"], capture_output=True, text=True, timeout=120)
        ok = r.returncode == 0 and os.path.exists(out + ".svg") and os.path.exists(out + ".bpmn")
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        return ok, " | ".join(tail)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-selftest", action="store_true")
    a = ap.parse_args(argv)
    rows = check()
    required_ok = all(r["ok"] for r in rows if r["level"] == "required")
    st = None
    if required_ok and not a.no_selftest:
        st = selftest()
    result = {"ready": required_ok and (st is None or st[0]), "checks": rows,
              "selftest": None if st is None else {"ok": st[0], "detail": st[1]}}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print("BPMN skill environment check\n")
        for r in rows:
            mark = "ok     " if r["ok"] else ("MISSING" if r["level"] == "required" else "absent ")
            print(f"  [{mark}] {r['name']:<22} ({r['level']:<11}) {r['note']}")
        if st is not None:
            print(f"\n  self-test (validate + render a bundled template): {'passed' if st[0] else 'FAILED'}  {st[1]}")
        print("\nResult:", "READY" if result["ready"] else "NOT READY (fix the REQUIRED items above)")
        feats = []
        if not any(r["ok"] for r in rows if r["name"] == "PNG renderer"):
            feats.append("no PNG output (SVG + .bpmn still produced)")
        if not any(r["ok"] for r in rows if r["name"] == "Pillow"):
            feats.append("estimated label sizes, no embedded model in PNGs")
        if feats:
            print("Reduced features:", "; ".join(feats))
    return 0 if result["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())

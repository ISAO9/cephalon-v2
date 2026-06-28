#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
05_patch_manuscript_figures.py
=============================================================================
CEPHALON v2 | Swap the regenerated Fig. 1 / Fig. 2 / Fig. A1 into the
manuscript .docx and remove the two "superseded by Table 1" caption notes.

WHAT THIS SCRIPT DOES
---------------------
Given the manuscript .docx and the regenerated figure PNGs (produced by scripts
01/02/03 and verified by 04), this script:
  1. Locates the embedded figures by DOCUMENT ORDER (1st = Fig.1, 2nd = Fig.2,
     8th = Fig.A1 in the fixed sequence 1,2,3,4,5,6,7,A1,B1,B2) -- it does NOT
     rely on hard-coded rId numbers.
  2. Overwrites those three image streams in-place with the new PNG bytes, and
     rescales each drawing's height (EMU cy) to the new aspect ratio while
     keeping the same display width, so nothing is stretched.
  3. Deletes the trailing "earlier DAS revision ... superseded by Table 1"
     sentence from the Fig. 2 and Fig. A1 captions (keeping the descriptive
     part of each caption intact).
  4. Writes a NEW .docx (the original is never modified).

SAFETY GATE
-----------
By default this refuses to run unless the verifier (script 04) set
VERIFY_PASSED = True (i.e. 0 FAIL and 0 SKIP -> figures built on real data and
consistent with Table 1). For a dry run with the synthetic-preview PNGs, set
FORCE_EMBED = True (the output is then clearly a preview, NOT for submission).

DEPENDENCIES
------------
Standard library only (zipfile + struct + re). No python-docx, no PIL.

CONVENTIONS (IVXA house style)
------------------------------
* Numbered script with header docstring (this block). Pure stdlib.
* Runs in Colab; reads/writes under the shared paths (MyDrive on Colab).

HOW TO RUN (Colab)
------------------
#   run cells 1-5 first (figures + verifier). With real data the verifier is
#   all-green and VERIFY_PASSED becomes True; then run this cell to write
#   <stem>_FINAL.docx next to the manuscript.
=============================================================================
"""

import os, re, struct, zipfile, shutil

# ----------------------------------------------------------------------------
# PATHS  (honor shared globals from the notebook config cell; sensible defaults)
# ----------------------------------------------------------------------------
_BASE_DEFAULT = "."
PDF_DIR        = globals().get("PDF_DIR", "../PDF" if os.path.isdir("../PDF") else "PDF")
MANUSCRIPT_IN  = globals().get("MANUSCRIPT_IN",
                               os.path.join(globals().get("BASE", _BASE_DEFAULT),
                                            "CEPHALON_manuscript_CG.docx"))
MANUSCRIPT_OUT = globals().get("MANUSCRIPT_OUT",
                               os.path.splitext(MANUSCRIPT_IN)[0] + "_FINAL.docx")

# gate: only embed real, verified figures unless explicitly forced (dry run)
FORCE_EMBED   = globals().get("FORCE_EMBED", False)
VERIFY_PASSED = globals().get("VERIFY_PASSED", None)

# figure document-order index -> regenerated PNG filename
TARGETS = {0: "fig1_overview.png", 1: "fig2_dataset_qc.png", 7: "figA1_das_qc.png"}

# trailing caption sentences to delete (leading space included)
NOTE_SUBSTRINGS = [
    " Counts in this panel reflect an earlier DAS revision and are superseded by Table 1 (DAS: 994 windows).",
    " Window counts in this panel reflect an earlier DAS revision and are superseded by Table 1.",
]

# ----------------------------------------------------------------------------
def png_dims(b):
    """Return (width, height) from a PNG byte string via its IHDR chunk."""
    if b[:8] != b"\x89PNG\r\n\x1a\n" or b[12:16] != b"IHDR":
        raise ValueError("not a PNG (IHDR not found)")
    w, h = struct.unpack(">II", b[16:24])
    return w, h

def resolve_rid_to_media(rels_xml):
    """rId -> media filename (basename) from word/_rels/document.xml.rels."""
    out = {}
    for m in re.finditer(r'Id="(rId\d+)"[^>]*Target="media/([^"]+)"', rels_xml):
        out[m.group(1)] = m.group(2)
    return out

# ----------------------------------------------------------------------------
def main():
    # ---- gate -------------------------------------------------------------
    if not FORCE_EMBED:
        if VERIFY_PASSED is not True:
            print("[05] Skipping figure swap: verifier gate not green "
                  f"(VERIFY_PASSED={VERIFY_PASSED}).")
            print("     -> Option A (real data): run cell 1b + set USE_REAL_DATA=True, "
                  "re-run cells 2-5 until the verifier reports 0 FAIL / 0 SKIP, then run this cell.")
            print("     -> Option B (preview):   set FORCE_EMBED=True in cell 1 for a "
                  "clearly-labelled dry run, then run this cell.")
            return   # clean stop -- no exception, no red traceback
    else:
        print("[05] FORCE_EMBED=True -> DRY RUN: embedding the current PNGs "
              "(preview, NOT for submission).")

    # ---- checks -----------------------------------------------------------
    if not os.path.exists(MANUSCRIPT_IN):
        print(f"[05] Manuscript not found: {MANUSCRIPT_IN}")
        print("     Upload your .docx to that path (MyDrive/CEPHALON_v2/) and re-run.")
        return
    new_png = {}
    for idx, fn in TARGETS.items():
        p = os.path.join(PDF_DIR, fn)
        if not os.path.exists(p):
            print(f"[05] Regenerated figure not found: {p} -- run cells 2-4 first.")
            return
        with open(p, "rb") as f:
            b = f.read()
        new_png[idx] = (b, png_dims(b))

    # ---- read docx parts --------------------------------------------------
    zin = zipfile.ZipFile(MANUSCRIPT_IN, "r")
    names = zin.namelist()
    doc = zin.read("word/document.xml").decode("utf-8")
    rels = zin.read("word/_rels/document.xml.rels").decode("utf-8")
    rid2media = resolve_rid_to_media(rels)

    # ---- locate drawings in document order --------------------------------
    draw_spans = [(m.start(), m.end(), m.group(0))
                  for m in re.finditer(r"<w:drawing>.*?</w:drawing>", doc, re.S)]
    if len(draw_spans) != 10:
        print(f"[05] WARNING: expected 10 embedded figures, found {len(draw_spans)}. "
              "Proceeding with document-order mapping; verify the result.")

    media_replace = {}   # media filename -> new bytes
    # rebuild document.xml with rescaled extents for the target drawings
    new_doc_parts = []
    last = 0
    for i, (s, e, block) in enumerate(draw_spans):
        new_doc_parts.append(doc[last:s])
        if i in TARGETS:
            rid_m = re.search(r'r:embed="(rId\d+)"', block)
            rid = rid_m.group(1) if rid_m else None
            media = rid2media.get(rid)
            if media is None:
                raise SystemExit(f"[05] could not resolve media for drawing {i} ({rid})")
            b, (w, h) = new_png[i]
            media_replace["word/media/" + media] = b
            # rescale cy from existing cx using the new aspect ratio (keep width)
            cx_m = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', block)
            cx = int(cx_m.group(1))
            cy_new = int(round(cx * h / w))
            block2 = re.sub(r'(<wp:extent cx="\d+") cy="\d+"',
                            rf'\1 cy="{cy_new}"', block, count=1)
            block2 = re.sub(r'(<a:ext cx="\d+") cy="\d+"',
                            rf'\1 cy="{cy_new}"', block2, count=1)
            new_doc_parts.append(block2)
            print(f"[05] drawing[{i}] {rid} -> {TARGETS[i]}  ({w}x{h}px), cy {cx_m.group(2)} -> {cy_new}")
        else:
            new_doc_parts.append(block)
        last = e
    new_doc_parts.append(doc[last:])
    doc2 = "".join(new_doc_parts)

    # ---- remove the superseded caption notes ------------------------------
    removed = 0
    for note in NOTE_SUBSTRINGS:
        if note in doc2:
            doc2 = doc2.replace(note, "")
            removed += 1
            print(f"[05] removed caption note: \"...{note.strip()[:48]}...\"")
    if removed != len(NOTE_SUBSTRINGS):
        print(f"[05] WARNING: removed {removed}/{len(NOTE_SUBSTRINGS)} notes "
              "(text may differ from this manuscript build).")

    # ---- write the new docx ----------------------------------------------
    os.makedirs(os.path.dirname(os.path.abspath(MANUSCRIPT_OUT)), exist_ok=True)
    with zipfile.ZipFile(MANUSCRIPT_OUT, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in names:
            if n == "word/document.xml":
                zout.writestr(n, doc2.encode("utf-8"))
            elif n in media_replace:
                zout.writestr(n, media_replace[n])
            else:
                zout.writestr(n, zin.read(n))
    zin.close()
    print(f"[05] WROTE {MANUSCRIPT_OUT}")
    print(f"[05] swapped {len(TARGETS)} figures, removed {removed} caption notes.")
    if FORCE_EMBED and VERIFY_PASSED is not True:
        print("[05] NOTE: this is a PREVIEW (synthetic figures) -- re-run with "
              "real data + green verifier for the submission file.")

if __name__ == "__main__":
    main()

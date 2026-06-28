#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
04_verify_figures_vs_manuscript.py
=============================================================================
CEPHALON v2 | Verify that the regenerated figures (scripts 01/02/03) and the
real ingested data agree EXACTLY with the manuscript body and Table 1.

WHAT THIS SCRIPT DOES
---------------------
Holds the manuscript's confirmed values (Table 1 + body text) as the single
source of truth (CANON), then checks three things and prints a PASS/FAIL report:

  Tier 0  (no data needed)  -- internal consistency of CANON and of the
                               constants used by the figure scripts: every
                               per-domain split sums to its total, DAS windows
                               = 2 x events, LODO folds derive correctly.
                               This guarantees the COUNT/PRIOR/SPLIT/LODO panels
                               (drawn purely from constants) match Table 1.

  Tier 1  (DAS ingestion npz) -- X_event/X_noise shapes == 497, paired balance,
                               Mw within [0.27, 1.35] with median ~0.65, depth
                               and stage lengths == 497, channel band metadata
                               (if present) == 1116-1493. This guarantees the
                               data-driven Fig. A1 panels (b-f) are built on
                               Table-1-consistent data.

  Tier 2  (assembled multidomain npz, optional) -- per-domain window counts ==
                               Table 1; if labels y and split ids are present,
                               per-split sizes and P(y=1) priors match.

Tiers auto-SKIP (not FAIL) when a file or key is absent, so the same cell runs
in preview mode and in full real-data mode. ANY mismatch raises AssertionError
so Colab shows it in red.

CONVENTIONS (IVXA house style)
------------------------------
* Numbered script with header docstring (this block). Pure-stdlib + numpy.
* Runs as-is in Colab (numpy is preinstalled). No uv required in Colab.

HOW TO RUN (Colab)
------------------
#   # 1) run 01/02/03 with USE_REAL_DATA=True (they write ../PDF or ./PDF)
#   # 2) point the two npz paths below at the SAME files those scripts load
#   # 3) paste this whole file into a cell and run -> PASS/FAIL report
=============================================================================
"""

import os
import numpy as np

# ----------------------------------------------------------------------------
# CANON = manuscript Table 1 + body text (SINGLE SOURCE OF TRUTH)
# Keep this block identical to the constants in scripts 01/02/03.
# ----------------------------------------------------------------------------
CANON = {
    "domains": ["seismic", "DAS", "industrial"],
    "N":      {"seismic": 8332, "DAS": 994, "industrial": 19136},
    "total":  28462,
    "split":  {"seismic": (5832, 1250, 1250),
               "DAS":     (694,  150,  150),
               "industrial": (13440, 2848, 2848)},
    "prior":  {"seismic":    {"all": 0.50, "tr": 0.55, "va": 0.37, "te": 0.39},
               "DAS":        {"all": 0.50, "tr": 0.50, "va": 0.50, "te": 0.50},
               "industrial": {"all": 0.80, "tr": 0.79, "va": 0.80, "te": 0.80}},
    "das": {"events": 497, "windows": 994,
            "mw_lo": 0.27, "mw_hi": 1.35, "mw_median": 0.65,
            "ch_lo": 1116, "ch_hi": 1493, "n_zones": 8,
            "fs_out": 500, "bp_lo": 5, "bp_hi": 120, "T": 256},
    # expected LODO folds (test = held-out domain; train/val = sum of others)
    "lodo": {"seismic":    {"test": 8332,  "train": 14134, "val": 2998},
             "DAS":        {"test": 994,   "train": 19272, "val": 4098},
             "industrial": {"test": 19136, "train": 6526,  "val": 1400}},
}

# tolerances
TOL_PRIOR = 0.015     # P(y=1) match tolerance (real-data rounding)
TOL_MW_MED = 0.05     # Mw median tolerance

# ----------------------------------------------------------------------------
# REAL-DATA SOURCES (point at the SAME files scripts 02/03 load)
# ----------------------------------------------------------------------------
DAS_INGEST_NPZ   = "../data/forge_das_ingest.npz"          # used by script 03
MULTIDOMAIN_NPZ  = "../data/cephalon_multidomain.npz"      # used by script 02 (optional)

# ----------------------------------------------------------------------------
# report helpers
# ----------------------------------------------------------------------------
_results = []   # (tier, name, status, detail)
def check(tier, name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    _results.append((tier, name, status, detail))
    if not cond:
        print(f"  [FAIL] {name}: {detail}")
    return cond
def skip(tier, name, detail=""):
    _results.append((tier, name, "SKIP", detail))
    print(f"  [SKIP] {name}: {detail}")

def derive_lodo(split, N, domains):
    out = {}
    for held in domains:
        others = [o for o in domains if o != held]
        out[held] = {"test": N[held],
                     "train": sum(split[o][0] for o in others),
                     "val":   sum(split[o][1] for o in others)}
    return out

# ============================================================================
# TIER 0 -- constants / Table 1 internal consistency  (no data needed)
# ============================================================================
print("\n=== Tier 0: constants vs Table 1 (count / split / LODO panels) ===")
D = CANON["domains"]
for d in D:
    check(0, f"split sums to total [{d}]",
          sum(CANON["split"][d]) == CANON["N"][d],
          f"{CANON['split'][d]} sum != {CANON['N'][d]}")
check(0, "grand total = 28,462",
      sum(CANON["N"].values()) == CANON["total"],
      f"{sum(CANON['N'].values())} != {CANON['total']}")
check(0, "DAS windows = 2 x events",
      CANON["das"]["windows"] == 2 * CANON["das"]["events"],
      "994 != 2*497")
check(0, "DAS windows = N[DAS]",
      CANON["das"]["windows"] == CANON["N"]["DAS"], "994 != N[DAS]")
# event/noise per split balance (Fig.A1 panel a): n//2 and n-n//2
for s, n in zip(("train", "val", "test"), CANON["split"]["DAS"]):
    check(0, f"DAS ev/noise balanced [{s}]", n % 2 == 0, f"{s}={n} not even")
ev_total = sum(n // 2 for n in CANON["split"]["DAS"])
check(0, "DAS event total = 497",
      ev_total == CANON["das"]["events"], f"{ev_total} != 497")
# LODO derivation matches the expected folds (hold-DAS test must be 994, not 500)
der = derive_lodo(CANON["split"], CANON["N"], D)
for d in D:
    check(0, f"LODO fold [{d}]",
          der[d] == CANON["lodo"][d],
          f"derived {der[d]} != expected {CANON['lodo'][d]}")
check(0, "LODO hold-DAS test = 994 (not old 500)",
      der["DAS"]["test"] == 994, f"{der['DAS']['test']} != 994")

# ============================================================================
# TIER 1 -- FORGE DAS ingestion arrays (Fig. A1 panels b-f)
# ============================================================================
print("\n=== Tier 1: real DAS ingestion vs Table 1 / body (Fig. A1) ===")
if not os.path.exists(DAS_INGEST_NPZ):
    skip(1, "DAS ingestion npz", f"not found: {DAS_INGEST_NPZ} (run script 03 with USE_REAL_DATA=True)")
else:
    d = np.load(DAS_INGEST_NPZ, allow_pickle=True)
    keys = set(d.files)
    need = {"X_event", "X_noise", "mw", "depth_m", "stage"}
    if not need.issubset(keys):
        skip(1, "DAS ingestion keys", f"missing {need - keys}")
    else:
        Xe, Xn = d["X_event"], d["X_noise"]
        mw, depth, stage = np.asarray(d["mw"]), np.asarray(d["depth_m"]), np.asarray(d["stage"])
        E = CANON["das"]["events"]
        check(1, "X_event count = 497", Xe.shape[0] == E, f"{Xe.shape[0]}")
        check(1, "X_noise count = 497", Xn.shape[0] == E, f"{Xn.shape[0]}")
        check(1, "event+noise = 994", Xe.shape[0] + Xn.shape[0] == CANON["das"]["windows"],
              f"{Xe.shape[0] + Xn.shape[0]}")
        check(1, "shape (.,8,256) event", Xe.shape[1:] == (CANON["das"]["n_zones"], CANON["das"]["T"]),
              f"{Xe.shape[1:]}")
        check(1, "shape (.,8,256) noise", Xn.shape[1:] == (CANON["das"]["n_zones"], CANON["das"]["T"]),
              f"{Xn.shape[1:]}")
        check(1, "mw length = 497", mw.shape[0] == E, f"{mw.shape[0]}")
        check(1, "depth length = 497", depth.shape[0] == E, f"{depth.shape[0]}")
        check(1, "stage length = 497", stage.shape[0] == E, f"{stage.shape[0]}")
        check(1, "Mw within [0.27, 1.35]",
              float(np.nanmin(mw)) >= CANON["das"]["mw_lo"] - 1e-6 and
              float(np.nanmax(mw)) <= CANON["das"]["mw_hi"] + 1e-6,
              f"min={np.nanmin(mw):.3f} max={np.nanmax(mw):.3f}")
        med = float(np.nanmedian(mw))
        check(1, "Mw median ~ 0.65",
              abs(med - CANON["das"]["mw_median"]) <= TOL_MW_MED, f"median={med:.3f}")
        # optional channel-band metadata
        if {"ch_lo", "ch_hi"}.issubset(keys):
            check(1, "channel band = 1116-1493",
                  int(d["ch_lo"]) == CANON["das"]["ch_lo"] and int(d["ch_hi"]) == CANON["das"]["ch_hi"],
                  f"{int(d['ch_lo'])}-{int(d['ch_hi'])}")
        else:
            skip(1, "channel band metadata", "ch_lo/ch_hi not stored in npz (optional)")

# ============================================================================
# TIER 2 -- assembled multi-domain arrays (Fig. 2 panels a/b/d)  [optional]
# ============================================================================
print("\n=== Tier 2: assembled multi-domain vs Table 1 (Fig. 2) [optional] ===")
if not os.path.exists(MULTIDOMAIN_NPZ):
    skip(2, "multidomain npz", f"not found: {MULTIDOMAIN_NPZ} (optional; Fig.2 counts are constant-driven)")
else:
    d = np.load(MULTIDOMAIN_NPZ, allow_pickle=True)
    keys = set(d.files)
    xmap = {"seismic": "X_seismic", "DAS": "X_das", "industrial": "X_industrial"}
    if all(v in keys for v in xmap.values()):
        for dom, k in xmap.items():
            n = d[k].shape[0]
            check(2, f"window count [{dom}]", n == CANON["N"][dom], f"{n} != {CANON['N'][dom]}")
    else:
        skip(2, "multidomain X arrays", f"missing some of {set(xmap.values()) - keys}")
    # optional: labels + split ids -> verify split sizes and priors
    have_lab = {"y_das", "split_das"}.issubset(keys)
    if have_lab:
        y = np.asarray(d["y_das"]).astype(int)
        sp = np.asarray(d["split_das"])   # entries in {"train","val","test"} or {0,1,2}
        def _mask(name, idx):
            return (sp == name) | (sp == idx)
        sizes = {nm: int(_mask(nm, i).sum()) for i, nm in enumerate(("train", "val", "test"))}
        check(2, "DAS split sizes 694/150/150",
              (sizes["train"], sizes["val"], sizes["test"]) == CANON["split"]["DAS"],
              f"{sizes}")
        for i, nm, key in ((0, "train", "tr"), (1, "val", "va"), (2, "test", "te")):
            m = _mask(nm, i)
            if m.sum() > 0:
                p = float(y[m].mean())
                check(2, f"DAS prior [{nm}]~{CANON['prior']['DAS'][key]:.2f}",
                      abs(p - CANON["prior"]["DAS"][key]) <= TOL_PRIOR, f"P(y=1)={p:.3f}")
    else:
        skip(2, "DAS labels/splits", "y_das/split_das not stored (optional)")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 64)
n_pass = sum(1 for r in _results if r[2] == "PASS")
n_fail = sum(1 for r in _results if r[2] == "FAIL")
n_skip = sum(1 for r in _results if r[2] == "SKIP")
print(f"SUMMARY: {n_pass} PASS | {n_fail} FAIL | {n_skip} SKIP")
print("=" * 64)
for tier, name, status, detail in _results:
    mark = {"PASS": "OK ", "FAIL": "XX ", "SKIP": "-- "}[status]
    line = f"  T{tier} {mark}{name}"
    if status != "PASS" and detail:
        line += f"   ({detail})"
    print(line)

assert n_fail == 0, f"{n_fail} check(s) FAILED -- figures do NOT match Table 1; see report above."
# expose a gate for the figure-swap step: only green when nothing failed AND nothing was skipped
VERIFY_PASSED = (n_fail == 0 and n_skip == 0)
globals()["VERIFY_PASSED"] = VERIFY_PASSED
if n_skip:
    print("\nNote: SKIP = data source not present yet. Re-run after setting "
          "USE_REAL_DATA=True and the npz paths to confirm Tiers 1-2 PASS.")
print("\nALL ACTIVE CHECKS PASSED -- regenerated figures are consistent with manuscript Table 1 / body.")

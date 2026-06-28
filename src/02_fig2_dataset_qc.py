#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_fig2_dataset_qc.py
=============================================================================
CEPHALON v2 | Figure 2 (multi-domain assembly QC) regeneration with CONFIRMED
DAS counts (497 events -> 994 windows; splits 694 / 150 / 150).

WHAT THIS SCRIPT DOES
---------------------
Redraws the six-panel Figure 2 dataset quality-control composite:
  (a) Windows per domain               (bar; COUNT-based -> exact constants)
  (b) Positive-class rate (prior flip) (bar; COUNT-based -> exact constants)
  (c) Domain signal character          (kurtosis density; DATA-driven)
  (d) In-domain split sizes            (grouped bar; COUNT-based -> constants)
  (e) LODO folds text panel            (computed from split constants)
  (f) Per-domain P(y=1) by split text  (exact constants)
The previous embedded Fig.2 carried the OLD DAS counts (500 windows / test 500
in the LODO panel). Panels (a),(b),(d),(e),(f) are fully determined by the
confirmed split constants below, so they are regenerated exactly. Panel (c)
depends on the actual per-window signal statistics; it is computed from the
real assembled tensors when available, otherwise from a clearly-labelled
synthetic preview that reproduces the correct per-domain window COUNTS.

HONEST-REPORTING NOTE
---------------------
Panel (c) is the ONLY data-driven panel here. For the paper, set
USE_REAL_DATA = True and point REAL_DATA_NPZ at the assembled benchmark you
already built (expected arrays documented under load_real_arrays()). The
count/prior/split panels are identical either way.

LODO fold construction (leave-one-domain-out): for a held-out domain the test
fold = all of that domain; the train/val folds = the sum of the OTHER two
domains' own train/val. This reproduces the historical fold sizes (hold-DAS:
test 994, train 19272, val 4098) directly from the constants.

CONVENTIONS (IVXA house style)
------------------------------
* uv environment; numbered script with header docstring (this block).
* Output PDF (+ PNG preview) to ../PDF/. White background, ENGLISH labels,
  legends placed in the margin so they never overlap the data.

HOW TO RUN
----------
#   uv venv && source .venv/bin/activate && uv pip install numpy scipy matplotlib
#   python src/02_fig2_dataset_qc.py
# Colab: paste whole file in one cell; set USE_REAL_DATA/REAL_DATA_NPZ first.
=============================================================================
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import kurtosis

# ----------------------------------------------------------------------------
# CONFIRMED CONSTANTS (single source of truth = manuscript Table 1)
# ----------------------------------------------------------------------------
DOMAINS = ["seismic", "DAS", "industrial"]

# total windows per domain
N = {"seismic": 8332, "DAS": 994, "industrial": 19136}

# leak-free splits per domain: (train, val, test)
SPLIT = {
    "seismic":    (5832, 1250, 1250),
    "DAS":        (694,  150,  150),     # was (350, 75, 75) -> 500 in old figure
    "industrial": (13440, 2848, 2848),
}

# positive-class rate P(y=1) per (domain, split): all / train / val / test
PRIOR = {
    "seismic":    {"all": 0.50, "tr": 0.55, "va": 0.37, "te": 0.39},
    "DAS":        {"all": 0.50, "tr": 0.50, "va": 0.50, "te": 0.50},  # balanced by construction
    "industrial": {"all": 0.80, "tr": 0.79, "va": 0.80, "te": 0.80},
}

# DAS ingestion parameters (for the preview signal model only)
DAS_FS_OUT = 500          # Hz after decimation (4000 -> 500)
T_SAMPLES  = 256

# ----------------------------------------------------------------------------
# REAL-DATA HOOK  (flip for the paper)
# ----------------------------------------------------------------------------
USE_REAL_DATA = False
REAL_DATA_NPZ = "../data/cephalon_multidomain.npz"   # EDIT to your assembled file
SEED = 7

def load_real_arrays():
    """Return {domain: X} where X is (n_windows, C=8, T=256) float32.
    Expected keys in REAL_DATA_NPZ (edit to match your assembly script):
        X_seismic, X_das, X_industrial
    Only the per-window signal character (panel c) uses these; counts come
    from the constants above and are asserted for consistency.
    """
    d = np.load(REAL_DATA_NPZ)
    arrs = {"seismic": d["X_seismic"], "DAS": d["X_das"], "industrial": d["X_industrial"]}
    for k, X in arrs.items():
        assert X.shape[0] == N[k], f"{k}: array has {X.shape[0]} windows, expected {N[k]}"
    return arrs

def synthetic_preview_arrays():
    """Preview arrays with the CORRECT per-domain window counts and plausible,
    clearly-synthetic signal character (seismic: heavier-tailed/spiky; DAS:
    moderately peaked; industrial: near-Gaussian periodic). For LAYOUT/COUNT
    verification only -- replace with real data for the paper."""
    rng = np.random.default_rng(SEED)
    out = {}
    # seismic: occasional high-kurtosis transients
    Xs = rng.standard_normal((N["seismic"], 8, T_SAMPLES)).astype("float32")
    spike = rng.random(N["seismic"]) < 0.5
    Xs[spike, :, 120:136] += rng.standard_normal((spike.sum(), 8, 16)).astype("float32") * 6.0
    out["seismic"] = Xs
    # DAS: depth-zone stacks, moderately impulsive
    Xd = rng.standard_normal((N["DAS"], 8, T_SAMPLES)).astype("float32")
    ev = rng.random(N["DAS"]) < 0.5
    Xd[ev, :, 60:100] += rng.standard_normal((ev.sum(), 8, 40)).astype("float32") * 3.0
    out["DAS"] = Xd
    # industrial: periodic vibration, low kurtosis
    tt = np.linspace(0, 8 * np.pi, T_SAMPLES)
    base = np.sin(tt)[None, None, :]
    Xi = (0.6 * rng.standard_normal((N["industrial"], 8, T_SAMPLES)) + base).astype("float32")
    out["industrial"] = Xi
    return out

# ----------------------------------------------------------------------------
# OUTPUT PATHS / STYLE
# ----------------------------------------------------------------------------
PDF_DIR = next((d for d in ("../figures", "figures", "../PDF", "PDF") if os.path.isdir(d)), "figures")
os.makedirs(PDF_DIR, exist_ok=True)
STEM = os.path.join(PDF_DIR, "fig2_dataset_qc")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
})
COL = {"seismic": "#1f77b4", "DAS": "#ff7f0e", "industrial": "#2ca02c"}

# ----------------------------------------------------------------------------
# DATA FOR PANEL (c)
# ----------------------------------------------------------------------------
arrays = load_real_arrays() if USE_REAL_DATA else synthetic_preview_arrays()
DATA_TAG = "real data" if USE_REAL_DATA else "synthetic preview"

def per_window_mean_kurtosis(X):
    """Mean kurtosis across channels for each window -> (n_windows,)."""
    k = kurtosis(X, axis=2, fisher=False, bias=False)   # (n, C)
    return np.nanmean(k, axis=1)

# ----------------------------------------------------------------------------
# FIGURE  (2 rows x 3 cols)
# ----------------------------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(15.0, 8.6))
fig.suptitle(f"CEPHALON v2 (real) \u2014 multi-domain assembly QC", fontsize=14, fontweight="bold", y=0.98)

# --- (a) Windows per domain ---
ax = axes[0, 0]
counts = [N[d] for d in DOMAINS]
ax.bar(DOMAINS, counts, color=[COL[d] for d in DOMAINS], edgecolor="black", linewidth=0.6)
ax.set_ylabel("Windows"); ax.set_title("(a) Windows per domain")
for i, c in enumerate(counts):
    ax.text(i, c + max(counts) * 0.015, f"{c:,}", ha="center", va="bottom", fontsize=8.5)
ax.set_ylim(0, max(counts) * 1.12)

# --- (b) Positive-class rate (prior flip) ---
ax = axes[0, 1]
priors = [PRIOR[d]["all"] for d in DOMAINS]
ax.bar(DOMAINS, priors, color=[COL[d] for d in DOMAINS], edgecolor="black", linewidth=0.6)
ax.axhline(0.5, ls="--", color="0.4", lw=1.0)
ax.set_ylabel("P(y=1)"); ax.set_title("(b) Positive-class rate (prior flip)")
ax.set_ylim(0, 1.0)

# --- (c) Domain signal character (DATA-driven) ---
ax = axes[0, 2]
bins = np.linspace(0, 30, 60)
for d in DOMAINS:
    mk = per_window_mean_kurtosis(arrays[d])
    ax.hist(np.clip(mk, 0, 30), bins=bins, density=True, histtype="step",
            color=COL[d], lw=1.6, label=d)
ax.set_xlabel("Per-window mean kurtosis"); ax.set_ylabel("Density")
ax.set_title("(c) Domain signal character")
# legend INSIDE upper-right but clear of the curves (data peaks near the left)
ax.legend(frameon=False, loc="upper right", fontsize=9)
ax.text(0.98, -0.22, f"[{DATA_TAG}]", transform=ax.transAxes, ha="right", va="top",
        fontsize=7.5, color="0.5", style="italic")

# --- (d) In-domain split sizes ---
ax = axes[1, 0]
x = np.arange(len(DOMAINS)); w = 0.26
tr = [SPLIT[d][0] for d in DOMAINS]
va = [SPLIT[d][1] for d in DOMAINS]
te = [SPLIT[d][2] for d in DOMAINS]
ax.bar(x - w, tr, w, label="train", color="#1f77b4", edgecolor="black", linewidth=0.5)
ax.bar(x,     va, w, label="val",   color="#ff7f0e", edgecolor="black", linewidth=0.5)
ax.bar(x + w, te, w, label="test",  color="#2ca02c", edgecolor="black", linewidth=0.5)
ax.set_xticks(x); ax.set_xticklabels(DOMAINS)
ax.set_ylabel("Windows"); ax.set_title("(d) In-domain split sizes")
ax.legend(frameon=False, loc="upper left", fontsize=9)

# --- (e) LODO folds text panel (computed from constants) ---
ax = axes[1, 1]; ax.axis("off")
lines = ["LODO folds (hold-out = test)", "-" * 34]
for held in DOMAINS:
    others = [o for o in DOMAINS if o != held]
    test_n  = N[held]
    train_n = sum(SPLIT[o][0] for o in others)
    val_n   = sum(SPLIT[o][1] for o in others)
    lines.append(f"hold {held:<10}: test {test_n:>6,}")
    lines.append(f"   train {train_n:>6,} / val {val_n:>5,}")
ax.text(0.0, 0.98, "\n".join(lines), transform=ax.transAxes, va="top", ha="left",
        family="monospace", fontsize=9.5)

# --- (f) Per-domain P(y=1) by split text panel ---
ax = axes[1, 2]; ax.axis("off")
flines = ["Per-domain P(y=1) by split", "-" * 34,
          f"{'domain':<11}{'all':>5}{'tr':>6}{'va':>6}{'te':>6}"]
for d in DOMAINS:
    p = PRIOR[d]
    flines.append(f"{d:<11}{p['all']:>5.2f}{p['tr']:>6.2f}{p['va']:>6.2f}{p['te']:>6.2f}")
flines += ["", "use AUC + per-domain", "threshold calibration"]
ax.text(0.0, 0.98, "\n".join(flines), transform=ax.transAxes, va="top", ha="left",
        family="monospace", fontsize=9.5)

fig.tight_layout(rect=[0, 0.01, 1, 0.96])
plt.savefig(STEM + ".pdf", bbox_inches="tight", facecolor="white")
plt.savefig(STEM + ".png", dpi=170, bbox_inches="tight", facecolor="white")
plt.close(fig)

# consistency assertions (fail loudly if a constant is edited inconsistently)
for d in DOMAINS:
    assert sum(SPLIT[d]) == N[d], f"{d}: split {SPLIT[d]} != total {N[d]}"
print(f"[02] wrote {STEM}.pdf and {STEM}.png  |  panel(c) = {DATA_TAG}")
print(f"      DAS windows = {N['DAS']} (splits {SPLIT['DAS']}); LODO hold-DAS test = {N['DAS']}")

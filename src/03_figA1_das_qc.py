#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_figA1_das_qc.py
=============================================================================
CEPHALON v2 | Figure A1 (FORGE 2024 DAS ingestion QC) regeneration with
CONFIRMED counts: 497 events -> 994 windows (497 event + 497 paired noise),
leak-free splits 694 / 150 / 150, i.e. event/noise = 347/347, 75/75, 75/75.

WHAT THIS SCRIPT DOES
---------------------
Redraws the six-panel DAS ingestion QC composite:
  (a) Event/noise per split            (bar; COUNT-based -> exact constants)
  (b) Example zone-stack (normalized)  (one event vs one noise trace; DATA)
  (c) Window amplitude (the cue)       (event vs noise mean|amp| hist; DATA)
  (d) Mean PSD (zone 0)                (event vs noise PSD; DATA)
  (e) Magnitude distribution           (catalogue Mw, 497 events; DATA)
  (f) Magnitude vs depth               (scatter colored by stage; DATA)
plus a footer line recording the ingestion recipe and CORRECTED window count
("windows 994 | event/noise 497/497"; old figure read 500 | 250/250).

Panel (a) is fully determined by the split constants. Panels (b)-(f) depend on
the real FORGE 2024 ingestion; set USE_REAL_DATA = True and point the loaders
at the arrays you already built. A clearly-labelled synthetic preview (with the
CORRECT counts: 497 events, 994 windows) lets the cell run end-to-end for
layout/count verification before the real arrays are plugged in.

REAL-DATA EXPECTATIONS (edit load_real_* to match your ingestion outputs)
-------------------------------------------------------------------------
  X_event   : (497, 8, 256) float32  depth-zone-stacked, bp 5-120 Hz, fs 500 Hz
  X_noise   : (497, 8, 256) float32  paired quiet windows
  mw        : (497,)        float32  catalogue Mw P
  depth_m   : (497,)        float32  event depth [m]
  stage     : (497,)        int      stimulation stage (for color)
Channel band ch 1116-1493; one catalogued event per triggered file, located by
maximum band energy (not the unreliable catalogue offset).

CONVENTIONS (IVXA house style)
------------------------------
* uv environment; numbered script with header docstring (this block).
* Output PDF (+ PNG preview) to ../PDF/. White background, ENGLISH labels,
  legends in the margin/empty corners so they never overlap the data.

HOW TO RUN
----------
#   uv venv && source .venv/bin/activate && uv pip install numpy scipy matplotlib
#   python src/03_figA1_das_qc.py
# Colab: paste whole file in one cell; set USE_REAL_DATA / paths first.
=============================================================================
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import welch

# ----------------------------------------------------------------------------
# CONFIRMED CONSTANTS
# ----------------------------------------------------------------------------
N_EVENTS   = 497
N_WINDOWS  = 994                  # events + paired noise
SPLIT      = {"train": 694, "val": 150, "test": 150}     # was 350/75/75 (500) in old fig
MW_LO, MW_HI, MW_MED = 0.27, 1.35, 0.65
CH_LO, CH_HI = 1116, 1493
N_ZONES    = 8
FS_OUT     = 500                  # Hz after 4000 -> 500 decimation
BP_LO, BP_HI = 5, 120             # Hz band-pass
T_SAMPLES  = 256
DEPTH_LO, DEPTH_HI = 300, 1100    # m (illuminated reservoir-depth band, for preview scatter)
N_STAGES   = 7

# event/noise counts within each split (balanced by construction)
def ev_noise_per_split():
    out = {}
    for s, n in SPLIT.items():
        out[s] = (n // 2, n - n // 2)   # (event, noise) -> 347/347, 75/75, 75/75
    return out

# ----------------------------------------------------------------------------
# REAL-DATA HOOK
# ----------------------------------------------------------------------------
USE_REAL_DATA = False
REAL_DATA_NPZ = "../data/forge_das_ingest.npz"   # EDIT to your ingestion output
SEED = 11

def load_real_arrays():
    d = np.load(REAL_DATA_NPZ)
    X_event = d["X_event"].astype("float32")
    X_noise = d["X_noise"].astype("float32")
    mw      = d["mw"].astype("float32")
    depth_m = d["depth_m"].astype("float32")
    stage   = d["stage"].astype(int)
    assert X_event.shape[0] == N_EVENTS, f"X_event has {X_event.shape[0]}, expected {N_EVENTS}"
    assert X_noise.shape[0] == N_EVENTS, f"X_noise has {X_noise.shape[0]}, expected {N_EVENTS}"
    return X_event, X_noise, mw, depth_m, stage

def synthetic_preview_arrays():
    """Preview with CORRECT counts (497 events, 994 windows). Clearly synthetic
    waveforms/statistics; for layout + count verification only."""
    rng = np.random.default_rng(SEED)
    tt = np.arange(T_SAMPLES) / FS_OUT
    # events: damped wavelet inside the window, on all 8 zones with decay
    X_event = rng.standard_normal((N_EVENTS, N_ZONES, T_SAMPLES)).astype("float32") * 0.4
    onset = 40
    env = np.exp(-(np.arange(T_SAMPLES) - onset) ** 2 / (2 * 18 ** 2))
    wav = env * np.sin(2 * np.pi * 35 * tt)
    for z in range(N_ZONES):
        amp = 3.0 * np.exp(-z / 4.0)          # deeper-zone decay
        X_event[:, z, :] += amp * wav[None, :] * (0.6 + 0.8 * rng.random((N_EVENTS, 1)))
    # noise: quiet windows
    X_noise = rng.standard_normal((N_EVENTS, N_ZONES, T_SAMPLES)).astype("float32") * 0.5
    # magnitudes: skewed toward median 0.65 within [0.27, 1.35]
    mw = np.clip(rng.normal(MW_MED, 0.18, N_EVENTS), MW_LO, MW_HI).astype("float32")
    # depth: clustered around reservoir depth
    depth_m = np.clip(rng.normal(850, 130, N_EVENTS), DEPTH_LO, DEPTH_HI).astype("float32")
    stage = rng.integers(4, 4 + N_STAGES, N_EVENTS)
    return X_event, X_noise, mw, depth_m, stage

# ----------------------------------------------------------------------------
# OUTPUT / STYLE
# ----------------------------------------------------------------------------
PDF_DIR = next((d for d in ("../figures", "figures", "../PDF", "PDF") if os.path.isdir(d)), "figures")
os.makedirs(PDF_DIR, exist_ok=True)
STEM = os.path.join(PDF_DIR, "figA1_das_qc")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
})
C_EVENT = "#c0392b"; C_NOISE = "#2c6fb3"

X_event, X_noise, mw, depth_m, stage = (load_real_arrays() if USE_REAL_DATA
                                        else synthetic_preview_arrays())
DATA_TAG = "real data" if USE_REAL_DATA else "synthetic preview"

# ----------------------------------------------------------------------------
# FIGURE  (2 rows x 3 cols)
# ----------------------------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(15.0, 8.6))
fig.suptitle("CEPHALON v2 (real) \u2014 FORGE 2024 DAS ingestion QC",
             fontsize=14, fontweight="bold", y=0.985)

# --- (a) Event/noise per split (COUNT-based) ---
ax = axes[0, 0]
ens = ev_noise_per_split()
splits = list(SPLIT.keys())
ev = [ens[s][0] for s in splits]; no = [ens[s][1] for s in splits]
x = np.arange(len(splits)); w = 0.38
ax.bar(x - w/2, ev, w, label="event", color=C_EVENT, edgecolor="black", linewidth=0.5)
ax.bar(x + w/2, no, w, label="noise", color=C_NOISE, edgecolor="black", linewidth=0.5)
ax.set_xticks(x); ax.set_xticklabels(splits)
ax.set_ylabel("Windows"); ax.set_title("(a) Event/noise per split")
ax.legend(frameon=False, loc="upper right", fontsize=9)
for i in range(len(splits)):
    ax.text(x[i]-w/2, ev[i]+2, str(ev[i]), ha="center", va="bottom", fontsize=7.5)
    ax.text(x[i]+w/2, no[i]+2, str(no[i]), ha="center", va="bottom", fontsize=7.5)
ax.set_ylim(0, max(ev) * 1.18)

# --- (b) Example zone-stack (normalized) ---
ax = axes[0, 1]
def norm(v): return (v - v.mean()) / (v.std() + 1e-9)
ax.plot(norm(X_event[0, 0]), color=C_EVENT, lw=1.0, label="event z0")
ax.plot(norm(X_noise[0, 0]), color=C_NOISE, lw=1.0, label="noise z0")
ax.set_xlabel("Sample"); ax.set_title("(b) Example zone-stack (norm.)")
ax.legend(frameon=False, loc="upper right", fontsize=9)

# --- (c) Window amplitude (the cue) ---
ax = axes[0, 2]
amp_e = np.abs(X_event).mean(axis=(1, 2))
amp_n = np.abs(X_noise).mean(axis=(1, 2))
hi = np.percentile(np.concatenate([amp_e, amp_n]), 99)
bins = np.linspace(0, hi, 40)
ax.hist(amp_n, bins=bins, color=C_NOISE, alpha=0.65, label="noise")
ax.hist(amp_e, bins=bins, color=C_EVENT, alpha=0.65, label="event")
ax.set_xlabel("Window mean |amplitude|"); ax.set_ylabel("Windows")
ax.set_title("(c) Window amplitude (the cue)")
ax.legend(frameon=False, loc="upper right", fontsize=9)

# --- (d) Mean PSD (zone 0) ---
ax = axes[1, 0]
fe, Pe = welch(X_event[:, 0, :], fs=FS_OUT, nperseg=128, axis=1)
fn, Pn = welch(X_noise[:, 0, :], fs=FS_OUT, nperseg=128, axis=1)
ax.semilogy(fe, Pe.mean(axis=0), color=C_EVENT, lw=1.3, label="event")
ax.semilogy(fn, Pn.mean(axis=0), color=C_NOISE, lw=1.3, label="noise")
ax.set_xlabel("Frequency [Hz]"); ax.set_ylabel("PSD")
ax.set_title("(d) Mean PSD (zone 0)")
ax.legend(frameon=False, loc="upper right", fontsize=9)

# --- (e) Magnitude distribution ---
ax = axes[1, 1]
ax.hist(mw, bins=np.linspace(MW_LO, MW_HI, 22), color="#6a3d9a", edgecolor="white", linewidth=0.4)
ax.axvline(MW_MED, ls="--", color="0.3", lw=1.0)
ax.set_xlabel("Catalog Mw P"); ax.set_ylabel("Events")
ax.set_title("(e) Magnitude distribution")
ax.text(0.97, 0.95, f"n = {N_EVENTS}\nmedian {MW_MED:g}", transform=ax.transAxes,
        ha="right", va="top", fontsize=8.5, color="0.25")

# --- (f) Magnitude vs depth (color = stage) ---
ax = axes[1, 2]
sc = ax.scatter(mw, depth_m, c=stage, cmap="viridis", s=16, edgecolor="none", alpha=0.85)
ax.invert_yaxis()                       # depth increases downward
ax.set_xlabel("Catalog Mw P"); ax.set_ylabel("Depth [m]")
ax.set_title("(f) Magnitude vs depth")
cb = fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04)   # colorbar in the margin
cb.set_label("stage")

# --- footer: ingestion recipe + CORRECTED counts ---
footer = (f"FORGE 2024 DAS (Neubrex 16B) -> CEPHALON DAS domain 1 | "
          f"C{N_ZONES} (depth-zone stacks, max) T{T_SAMPLES} fs{FS_OUT}Hz | "
          f"bandpass {BP_LO},{BP_HI} | norm noise-relative | ch {CH_LO}-{CH_HI}\n"
          f"windows {N_WINDOWS} | event/noise {N_EVENTS}/{N_EVENTS}    "
          f"[{DATA_TAG}]")
fig.text(0.5, 0.005, footer, ha="center", va="bottom", fontsize=8.2, color="0.3")

fig.tight_layout(rect=[0, 0.04, 1, 0.96])
plt.savefig(STEM + ".pdf", bbox_inches="tight", facecolor="white")
plt.savefig(STEM + ".png", dpi=170, bbox_inches="tight", facecolor="white")
plt.close(fig)

# consistency assertions
assert sum(SPLIT.values()) == N_WINDOWS, f"splits {SPLIT} != {N_WINDOWS}"
assert N_WINDOWS == 2 * N_EVENTS, "windows must equal events + paired noise"
print(f"[03] wrote {STEM}.pdf and {STEM}.png  |  panels(b-f) = {DATA_TAG}")
print(f"      events={N_EVENTS}  windows={N_WINDOWS}  splits={SPLIT}  ev/noise per split={ev_noise_per_split()}")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_fig1_overview_schematic.py
=============================================================================
CEPHALON v2 | Figure 1 (overview schematic) regeneration with CONFIRMED counts.

WHAT THIS SCRIPT DOES
---------------------
Redraws the Figure 1 overview schematic for the Computers & Geosciences
manuscript. The previous embedded Fig.1 still carried the *old* DAS count
("250 events"); the manuscript body and Table 1 use the CONFIRMED dataset
(497 DAS events -> 994 windows; test n = 150). This script regenerates the
schematic so the DAS box reads "497 events (994 windows)" and is consistent
with Table 1.

This panel is a pure vector schematic (boxes + arrows + text); it contains NO
measured data, so it is fully reproducible from the constants below. The only
change versus the old figure is the corrected DAS count text.

CONVENTIONS (IVXA house style)
------------------------------
* Run inside a uv environment (see "HOW TO RUN").
* Numbered script, header docstring describing purpose (this block).
* Output written to ../PDF/ as a vector PDF (publication) AND a PNG (preview).
* All on-figure text is ENGLISH; background is WHITE; nothing overlaps.
* Self-contained: no model, no external data required for this figure.

HOW TO RUN
----------
# one-time, local:
#   uv venv && source .venv/bin/activate && uv pip install matplotlib
#   python src/01_fig1_overview_schematic.py
# Google Colab: paste this whole file into one cell and run. It writes the
# PDF/PNG next to the notebook (PDF_DIR defaults to "PDF" if "../PDF" is absent).
=============================================================================
"""

import os
import matplotlib
matplotlib.use("Agg")                      # headless / Colab-safe backend
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

# ----------------------------------------------------------------------------
# CONFIRMED CONSTANTS (single source of truth = manuscript Table 1)
# ----------------------------------------------------------------------------
SEISMIC_N      = 8332
DAS_EVENTS     = 497          # was 250 in the superseded figure
DAS_WINDOWS    = 994          # was 500 in the superseded figure (events + paired noise)
DAS_MW_LO, DAS_MW_HI = 0.27, 1.35
INDUSTRIAL_N   = 19136
C, T           = 8, 256       # unified representation
SENSOR_DROPOUT_P = 0.20

# ----------------------------------------------------------------------------
# OUTPUT PATHS  (../PDF when run from src/, else ./PDF for Colab)
# ----------------------------------------------------------------------------
PDF_DIR = next((d for d in ("../figures", "figures", "../PDF", "PDF") if os.path.isdir(d)), "figures")
os.makedirs(PDF_DIR, exist_ok=True)
STEM = os.path.join(PDF_DIR, "fig1_overview")

# ----------------------------------------------------------------------------
# STYLE
# ----------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})
C_DOMAIN = "#f0f2f5"          # light grey domain boxes
C_TRUNK  = "#1f5fa8"          # shared-trunk blue
C_ARMS   = "#5aa0d8"          # OAN-8 arms light blue
C_HEARTS = "#b8342a"          # tri-cardiac heads red
C_RECIPE = "#e08a1e"          # sensor-dropout orange
C_EDGE   = "#2b2b2b"
C_GOOD   = "#1a7d3c"          # robustness green
GREY_TXT = "#444444"

# ----------------------------------------------------------------------------
# FIGURE CANVAS  (units: 0..16 wide, 0..7 tall)
# ----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(15.5, 7.0))
ax.set_xlim(0, 16)
ax.set_ylim(0, 7)
ax.axis("off")

def box(x, y, w, h, fc, ec=C_EDGE, lw=1.4, rad=0.08, alpha=1.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={rad}",
                       linewidth=lw, edgecolor=ec, facecolor=fc, alpha=alpha, mutation_scale=1)
    ax.add_patch(p)
    return p

def arrow(x0, y0, x1, y1, lw=2.0, color=C_EDGE):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=18, linewidth=lw, color=color))

# ---- Title ----
ax.text(8.0, 6.75,
        "CEPHALON v2 \u2014 multi-domain detection: unified representation, architecture, and two-axis robustness",
        ha="center", va="center", fontsize=14, fontweight="bold")

# ---- Section labels ----
ax.text(2.1, 6.15, "(a) Three real domains", ha="center", fontsize=12, fontweight="bold", color="#222222")
ax.text(10.6, 6.15, "(b) CEPHALON v2 detector", ha="center", fontsize=12, fontweight="bold", color=C_TRUNK)
ax.text(14.7, 6.15, "(c) Robustness", ha="center", fontsize=12, fontweight="bold", color=C_GOOD)

# ============================================================================
# (a) THREE REAL DOMAINS
# ============================================================================
box(0.4, 4.85, 3.4, 1.0, C_DOMAIN)
ax.text(2.1, 5.35, f"Seismic\nHi-net  (n={SEISMIC_N:,})", ha="center", va="center", fontsize=10.5)

box(0.4, 3.10, 3.4, 1.15, C_DOMAIN)
ax.text(2.1, 3.675,
        f"DAS\nUtah FORGE 2024, well 16B\n{DAS_EVENTS} events (Mw {DAS_MW_LO}\u2013{DAS_MW_HI})\n"
        f"\u2192 {DAS_WINDOWS} windows",
        ha="center", va="center", fontsize=9.6)

box(0.4, 1.35, 3.4, 1.0, C_DOMAIN)
ax.text(2.1, 1.85, f"Industrial\nMAFAULDA  (n={INDUSTRIAL_N:,})", ha="center", va="center", fontsize=10.5)

# ---- Unified representation node ----
box(4.7, 3.0, 2.4, 1.6, "white", ec=C_EDGE, lw=1.6)
ax.text(5.9, 3.8, f"Unified\nrepresentation\n(C={C}, T={T})", ha="center", va="center",
        fontsize=10.5, fontweight="bold")
ax.text(5.9, 2.55, "DAS: 8 depth-zone\nmax-stacks", ha="center", va="center",
        fontsize=8.6, style="italic", color=GREY_TXT)

# ---- arrows: domains -> unified ----
for (yc) in (5.35, 3.675, 1.85):
    arrow(3.85, yc, 4.65, 3.8)

# ---- arrow: unified -> detector ----
arrow(7.15, 3.8, 8.05, 3.8)

# ============================================================================
# (b) CEPHALON v2 DETECTOR
# ============================================================================
box(8.1, 0.95, 5.6, 5.0, "#fbfdff", ec=C_TRUNK, lw=2.0, rad=0.10)

# training recipe banner (the central design choice)
box(8.5, 5.05, 4.8, 0.72, C_RECIPE, ec=C_EDGE, lw=1.2)
ax.text(10.9, 5.41, f"Training: per-sample SENSOR-DROPOUT (p = {SENSOR_DROPOUT_P:g})",
        ha="center", va="center", fontsize=9.2, fontweight="bold", color="white")

# shared trunk
box(8.5, 3.95, 4.8, 0.85, C_TRUNK, ec=C_EDGE, lw=1.2)
ax.text(10.9, 4.375, "Shared trunk\nC-MoE  +  adaptive-topology GNN",
        ha="center", va="center", fontsize=10, fontweight="bold", color="white")

# OAN-8 arms
box(8.5, 2.75, 4.8, 0.85, C_ARMS, ec=C_EDGE, lw=1.2)
ax.text(10.9, 3.30, "OAN-8 arms  (8 parallel pathways)",
        ha="center", va="center", fontsize=10, fontweight="bold", color="white")
for i in range(8):
    bx = 8.78 + i * 0.57
    box(bx, 2.82, 0.42, 0.22, "white", ec="#3d7fb5", lw=0.8, rad=0.03)

# tri-cardiac heads
box(8.5, 1.55, 4.8, 0.85, C_HEARTS, ec=C_EDGE, lw=1.2)
ax.text(10.9, 2.10, "Tri-cardiac heads  (3 redundant)",
        ha="center", va="center", fontsize=10, fontweight="bold", color="white")
for i in range(3):
    bx = 9.7 + i * 1.0
    box(bx, 1.62, 0.62, 0.22, "white", ec="#8f2820", lw=0.8, rad=0.03)

ax.text(10.9, 1.18, "+ DANN domain-adversarial branch",
        ha="center", va="center", fontsize=8.8, style="italic", color=GREY_TXT)

# arrow detector -> robustness
arrow(13.7, 3.45, 14.05, 3.45)

# ============================================================================
# (c) ROBUSTNESS  (two axes + mechanism)
# ============================================================================
def mini_curve(x0, y0, w, h, kind):
    """Small inset sketch (no measured data: schematic degradation curves)."""
    axx = fig.add_axes([0, 0, 1, 1])  # placeholder; replaced below
    return axx

# Use simple line sketches drawn directly in data coords inside small boxes.
def sketch(xc, yc, w, h, title, robust=True):
    box(xc - w/2, yc - h/2, w, h, "white", ec=C_GOOD, lw=1.4)
    xs = np.linspace(xc - w/2 + 0.12, xc + w/2 - 0.12, 50)
    # CEPHALON-like graceful curve (blue) and baseline collapse (red)
    t = np.linspace(0, 1, 50)
    top = yc + h/2 - 0.14
    bot = yc - h/2 + 0.14
    ceph = top - (top - bot) * (t**2.4 if robust else t**1.1) * (0.55 if robust else 1.0)
    base = top - (top - bot) * (t**0.8)
    ax.plot(xs, ceph, color=C_TRUNK, lw=1.8)
    ax.plot(xs, base, color=C_HEARTS, lw=1.6)

sketch(14.85, 5.0, 1.5, 1.0, "", robust=True)
ax.text(14.85, 4.30, "Tier-1: sensor loss\n(recipe-driven)", ha="center", va="center",
        fontsize=8.8, color=GREY_TXT)

sketch(14.85, 3.05, 1.5, 1.0, "", robust=True)
ax.text(14.85, 2.32, "Low SNR  (MAIN)\nCEPHALON > CNN/TCN", ha="center", va="center",
        fontsize=8.8, fontweight="bold", color="#222222")

box(14.05, 0.95, 1.6, 0.95, "#f0f2f5", ec=C_EDGE, lw=1.0)
ax.text(14.85, 1.425,
        "Mechanism\nablation:\nrecipe-off \u2192 collapses\nredundancy-off \u2192 no change",
        ha="center", va="center", fontsize=7.6, color=GREY_TXT)

# ----------------------------------------------------------------------------
# SAVE  (vector PDF for the paper + PNG preview)
# ----------------------------------------------------------------------------
plt.savefig(STEM + ".pdf", bbox_inches="tight", facecolor="white")
plt.savefig(STEM + ".png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)
print(f"[01] wrote {STEM}.pdf and {STEM}.png  (DAS = {DAS_EVENTS} events / {DAS_WINDOWS} windows)")

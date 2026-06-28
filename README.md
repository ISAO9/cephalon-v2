# CEPHALON v2 — fault-tolerant multi-domain seismic event detection

Code and figure-regeneration pipeline accompanying the manuscript

> **Two kinds of robustness are not the same: disentangling fault tolerance and
> low-SNR robustness in multi-domain event detection on real data**
> Isao Kurosawa (IVXA, Japan). Submitted to *Computers & Geosciences*.

This repository reproduces the dataset quality-control figures (Fig. 1, Fig. 2,
Fig. A1) of the paper from the publicly available source data, and verifies that
every count, split, and prior in those figures is consistent with Table 1 of the
manuscript. The detector, baselines, and robustness experiments share the unified
8-channel / 256-sample representation documented below.

---

## Repository layout

```
cephalon-v2/
├── README.md                  # this file
├── LICENSE                    # MIT
├── CITATION.cff               # machine-readable citation
├── requirements.txt           # Python dependencies (pip)
├── pyproject.toml             # uv / PEP 621 project metadata
├── .gitignore
├── notebooks/
│   └── CEPHALON_v2_figure_regeneration.ipynb   # one-click reproduction (Colab/Jupyter)
├── src/
│   ├── 01_fig1_overview_schematic.py    # Fig. 1 schematic (no data needed)
│   ├── 02_fig2_dataset_qc.py            # Fig. 2 multi-domain assembly QC
│   ├── 03_figA1_das_qc.py              # Fig. A1 FORGE 2024 DAS ingestion QC
│   ├── 04_verify_figures_vs_manuscript.py   # consistency checks vs Table 1
│   └── 05_patch_manuscript_figures.py  # embed regenerated figures into the .docx
├── data/
│   └── README.md              # how to obtain the three source datasets
└── figures/                   # output PDFs/PNGs are written here
```

Scripts are numbered in execution order. Each begins with a header docstring
stating what it does. Figures are written as vector **PDF** (plus a PNG preview)
with white backgrounds, English labels, and legends placed clear of the data.

---

## Installation

Tested with Python 3.12. Two equivalent options:

**uv (recommended)**

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

**pip**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Google Colab already ships NumPy/SciPy/Matplotlib, so the notebook runs without
any installation step.

---

## Quick start — reproduce the figures

### Option A: notebook (one click)

Open `notebooks/CEPHALON_v2_figure_regeneration.ipynb` in Google Colab or
Jupyter and run all cells. The notebook:

1. mounts storage and sets the data/output paths;
2. builds the two analysis-ready `.npz` files from the source data
   (cells **1b/1c**, see [`data/README.md`](data/README.md));
3. regenerates Fig. 1, Fig. 2, Fig. A1 into `figures/`;
4. runs the verifier (`04`) — expected result **`32 PASS | 0 FAIL | 0 SKIP`**;
5. (optional) embeds the regenerated figures into a local copy of the manuscript
   `.docx` and removes the provisional caption notes (`05`).

### Option B: command line

```bash
# put the prepared npz files in data/ (see data/README.md), then:
python src/01_fig1_overview_schematic.py
python src/02_fig2_dataset_qc.py        # set USE_REAL_DATA=True + paths inside
python src/03_figA1_das_qc.py           # set USE_REAL_DATA=True + paths inside
python src/04_verify_figures_vs_manuscript.py   # asserts consistency with Table 1
```

With `USE_REAL_DATA = False`, scripts 02/03 emit a clearly-labelled *synthetic
preview* whose counts/splits/priors are already correct, so the layout can be
checked before the real arrays are attached.

---

## Reproducibility guarantee

`src/04_verify_figures_vs_manuscript.py` encodes the confirmed values of
Table 1 as a single source of truth (`CANON`) and checks them in three tiers:

* **Tier 0** — internal consistency of the count/split/prior/LODO panels
  (no data required);
* **Tier 1** — the real FORGE DAS arrays (497 events → 994 windows; Mw ∈
  [0.27, 1.35], median 0.65; channels 1116–1493);
* **Tier 2** — the assembled multi-domain arrays (8332 / 994 / 19136; DAS split
  694 / 150 / 150; DAS prior 0.50).

A green report (`0 FAIL / 0 SKIP`) certifies that the regenerated figures match
the manuscript exactly. Any mismatch raises an `AssertionError`.

---

## Data

The three source datasets are **not** redistributed here; all are obtainable
from their original providers. See [`data/README.md`](data/README.md) for direct
acquisition links, the ingestion parameters, the expected `.npz` keys, and the
exact conversion recipe used to build the analysis-ready files.

| Domain     | Source                         | Windows | Access |
|------------|--------------------------------|---------|--------|
| Seismic    | NIED Hi-net (Japan)            | 8,332   | Free registration |
| DAS        | Utah FORGE 2024, well 16B      | 994     | Public (GDR) |
| Industrial | MAFAULDA (UFRJ)                | 19,136  | Public |

Unified representation: 8 channels × 256 samples. DAS windows are 8 depth-zone
max-stacks (fs 4000 → 500 Hz, band-pass 5–120 Hz, noise-relative normalization).

---

## Citation

If you use this code, please cite the paper (see `CITATION.cff`). A BibTeX stub:

```bibtex
@article{Kurosawa_CEPHALONv2,
  title   = {Two kinds of robustness are not the same: disentangling fault
             tolerance and low-SNR robustness in multi-domain event detection
             on real data},
  author  = {Kurosawa, Isao},
  journal = {Computers \& Geosciences},
  year    = {2026},
  note    = {Submitted}
}
```

## License

Released under the MIT License — see [`LICENSE`](LICENSE).

## Acknowledgements

DAS waveforms are from the Utah FORGE project (U.S. Department of Energy,
Geothermal Technologies Office). Seismic waveforms are from NIED Hi-net.
Industrial vibration data are from the MAFAULDA database (UFRJ).

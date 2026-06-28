# Data acquisition and preparation

The three source datasets are publicly obtainable but are **not** redistributed
in this repository. This page gives the acquisition links, the ingestion
parameters, the analysis-ready `.npz` layout the scripts expect, and the exact
conversions used to build them. Large `.npz` files are git-ignored.

---

## 1. Source datasets

### Seismic — NIED Hi-net (Japan)
- Continuous waveforms from the High-Sensitivity Seismograph Network (Hi-net),
  National Research Institute for Earth Science and Disaster Resilience (NIED).
- Access: free user registration at the Hi-net data portal
  (`https://www.hinet.bosai.go.jp/`).
- Used to form 8,332 windows (splits 5832 / 1250 / 1250).

### DAS — Utah FORGE 2024, well 16B
- Distributed Acoustic Sensing recorded during the 2024 stimulation at Utah
  FORGE; distributed through the Geothermal Data Repository (GDR,
  `https://gdr.openei.org/`, project "Utah FORGE").
- The triggered SEG-Y files are read with the community reader
  `ForgeSegyReader.py`:
  `https://raw.githubusercontent.com/motionsignaltechnologies/reading-forge-DAS-segy-Apr2024/master/ForgeSegyReader.py`
- Ingestion: channels 1116–1493 over the illuminated band; 8 depth-zone
  max-stacks; decimation 4000 → 500 Hz; band-pass 5–120 Hz; noise-relative
  normalization. One catalogued event per triggered file, located by maximum
  band energy. Yields 497 events → 994 windows (497 event + 497 paired noise).

### Industrial — MAFAULDA (UFRJ)
- Machinery Fault Database, Federal University of Rio de Janeiro
  (`http://www02.smt.ufrj.br/~offshore/mfs/page_01.html`).
- Used to form 19,136 windows (splits 13440 / 2848 / 2848).

---

## 2. Analysis-ready `.npz` files expected by the scripts

Place these in this `data/` directory (or point the notebook paths at them).

### `forge_das_ingest.npz` — Fig. A1 (data panels)
| key       | shape          | dtype  | meaning |
|-----------|----------------|--------|---------|
| `X_event` | (497, 8, 256)  | f4     | depth-zone-stacked event windows |
| `X_noise` | (497, 8, 256)  | f4     | paired noise windows |
| `mw`      | (497,)         | f4     | catalogue Mw P |
| `depth_m` | (497,)         | f4     | event depth [m] |
| `stage`   | (497,)         | int    | stimulation stage |
| `ch_lo`, `ch_hi` | scalar  | int    | illuminated band = 1116, 1493 (optional) |

### `cephalon_multidomain.npz` — Fig. 2 panel (c) + Tier-2 checks
| key            | shape           | dtype | meaning |
|----------------|-----------------|-------|---------|
| `X_seismic`    | (8332, 8, 256)  | f4    | seismic windows |
| `X_das`        | (994, 8, 256)   | f4    | DAS windows |
| `X_industrial` | (19136, 8, 256) | f4    | industrial windows |
| `y_das`        | (994,)          | int   | DAS labels (1 = event) — optional |
| `split_das`    | (994,)          | str   | "train"/"val"/"test" — optional |

---

## 3. Conversion recipe

If your ingestion already produced the combined arrays below (the typical
CEPHALON v2 assembly), convert them to the keys above as follows. These are the
conversions run in notebook cells **1b** and **1c**.

### From `forge2024_das_C8_T256_fs500.npz`
Keys: `X (994,8,256)`, `y_binary (994,)` (1 = event), `mag`, `depth`, `stage`.

```python
import numpy as np
z = np.load("forge2024_das_C8_T256_fs500.npz", allow_pickle=True)
X, y = z["X"], z["y_binary"].astype(int)
ev, no = (y == 1), (y == 0)                     # 497 each
np.savez("forge_das_ingest.npz",
         X_event=X[ev].astype("f4"), X_noise=X[no].astype("f4"),
         mw=np.asarray(z["mag"], "f4")[ev],
         depth_m=np.asarray(z["depth"], "f4")[ev],
         stage=np.asarray(z["stage"])[ev], ch_lo=1116, ch_hi=1493)
```

### From `multidomain_C8_T256.npz`
Keys: `X (28462,8,256)`, `y_binary`, `domain` (0 = seismic, 1 = DAS,
3 = industrial), `split` ("train"/"val"/"test").

```python
import numpy as np
z = np.load("multidomain_C8_T256.npz", allow_pickle=True)
X, y, dom, split = z["X"], z["y_binary"].astype(int), z["domain"], z["split"]
m = {0: "X_seismic", 1: "X_das", 3: "X_industrial"}
arrs = {m[d]: X[dom == d].astype("f4") for d in (0, 1, 3)}
das = (dom == 1)
np.savez("cephalon_multidomain.npz", **arrs,
         y_das=y[das].astype(int), split_das=np.asarray(split)[das])
```

After conversion, run `src/04_verify_figures_vs_manuscript.py`; a green report
(`0 FAIL / 0 SKIP`) confirms the arrays are consistent with manuscript Table 1.

---

## 4. Licensing of the data

Each dataset is governed by the terms of its original provider. Cite the
providers as in the manuscript and this repository's README. Redistribution of
the raw data is the responsibility of the user and is not granted here.

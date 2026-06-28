# Reproduce the figures in one pass

1. Obtain the source data (data/README.md) and build:
     - data/forge_das_ingest.npz
     - data/cephalon_multidomain.npz
2. Open notebooks/CEPHALON_v2_figure_regeneration.ipynb and "Run all".
3. Confirm the verifier prints: SUMMARY: 32 PASS | 0 FAIL | 0 SKIP
4. Regenerated PDFs appear in figures/. The verifier guarantees they match
   manuscript Table 1.

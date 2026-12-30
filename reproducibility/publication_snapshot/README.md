# Scaling publication snapshot

These nine frozen records underlie Table 23 and printed Figure 17 in the
current master. The internal figure label remains `figure15`.

- `scaling.json`: full-precision values from the completed full audit replay.
- `figure17_scaling.png`: plotted values from those same records.
- `environment.json`: execution environment and audit-log provenance.
- `record_manifest.json`: data and plot hashes plus current table/figure keys.

The parent `verify_publication_snapshot.py` checks the printed rows against
these records and verifies the plot hash. `render_publication_scaling.py`
regenerates the plot to a caller-chosen output. Numerical recomputation can
write newer timings in `earlier_studies/revision_data/`; it does not modify
this publication snapshot or the authoritative master.

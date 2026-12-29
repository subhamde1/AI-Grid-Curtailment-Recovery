# Master manuscript studies

Use the [repository guide](../README.md) for installation, input retrieval and access conditions. All commands here assume the repository root. The numbering below refers to the master manuscript. The four additional lettered exhibits are covered in the [article and companion guide](../operating_studies/README.md).

## Where the records are stored

| Master manuscript | Source files |
|---|---|
| ``4–5, Theorems 1–4A | [Multistage studies](multistage_studies/), [four-leaf example](witness_depth2/), and [corridor and witness checks](extended_studies/README.md) |
| ``6–12.19 and Appendices G–K | [Earlier studies](earlier_studies/README.md), [experiment specification](earlier_studies/EXPERIMENT_SPECIFICATION.md) and [additional specification](earlier_studies/FINAL_EXPERIMENT_SPECIFICATION.md) |
| Proposition 5 and equations (116a)–(116b) | [Adaptive certificate](verify_adaptive_certificate.py) and [numerical record](adaptive_certificate_verification.json) |
| Table 23 and Figure 17 | [Measured scaling records](publication_snapshot/scaling.json), [runtime environment](publication_snapshot/environment.json) and [scaling plot](publication_snapshot/figure17_scaling.png) |
| ``12.20–12.22 and Appendix L | [Structural studies](structural_studies/), [original hourly study](hourly_trace_study.py), [inherited-debt calculations](debt_boundary.py) and [hourly results](hourly_trace/) |
| `12.23 and Appendix M.3 | [Exact arithmetic for overlapping conflicts](multistage_studies/exact_overlap_certificate.py) and [certificate](multistage_studies/exact_overlap_certificate.json) |
| `12.24, Theorem 31A and Table 47 | [Window certificates](extended_studies/window_certificate.py), [small-instance checks](extended_studies/verify_window_bounds.py) and [results](extended_studies/window_certificate_results.json) |
| Table 48 and Figure 31 | [Chronological validation](extended_studies/holdout_validation.py), [case records](extended_studies/holdout_results.csv), [aggregates](extended_studies/holdout_summary.json) and [plot](extended_studies/plot_holdout.py) |

The dated specifications describe the experiments as originally designed. Their scope is local to those studies. The later workload exercises use measured inputs. A [historical numbering map](../verification/reorganization_numbering_map.json) is provided for tracing earlier identifiers. Use the [figure manifest](figure_sources/manifest.json) for the current 31 numbered figures. An asset’s filename can differ from its printed figure number.

## Verification and recomputation

The main wrapper runs in a temporary directory. After installing the pinned packages, run `python replicate.py` to check the saved studies without provider downloads. The checks cover mathematical examples, adaptive cost accounting, reserve witnesses, matched policies, service ranges and the connected-overlap certificate. They also check the archived window bounds and holdout results. They do not re-estimate the historical scaling times.

Run `python replicate.py --master-trace` with the local inputs specified in the [retrieval instructions](../README.md#alibaba-data-and-retrieval) to check the hourly and inherited-debt policies, reconstruct the execution-template counterfactuals and redraw the master figures. Use `--output redrawn_figures` to retain those PDFs. The execution sample comes from row groups 0, 172 and 345 in the provider's separate job execution summary. The observed workload inputs are distinct from the assigned curtailments, processing rates and cost parameters.

### Individual study commands

Run these lower-level programs in a **separate working copy**. Some replace local result files. Use an unmodified copy for the release checksum check.

| Command | Scope |
|---|---|
| `python reproducibility/run_replay.py` | Original offline master checks |
| `python reproducibility/run_replay.py --extended-studies` | Exchangeable and weighted corridors, depth checks through depth five, and the original 48-slot Markov certificate |
| `python reproducibility/run_replay.py --new-studies --multistage-studies` | Conflict benchmark, matched designs and controls |
| `python reproducibility/run_replay.py --legacy-quick` | Partial replay of the earlier numerical experiments |
| `python reproducibility/earlier_studies/run_all.py` | Earlier numerical workflow, including the large catalogs, scaling and lookahead profiles |
| `python reproducibility/structural_studies/studies.py` | Dynamic policy comparisons |
| `python reproducibility/structural_studies/group_study.py` | Grouped certificates and comparison policies |

For the low-level master commands only, the local extracts must lie under `reproducibility/`. The following sequence retrieves the hourly files to that location and then runs the trace exercises. Skip any retrieval steps whose verified files are already in place.

```bash
python reproducibility/retrieve_hourly.py download
python reproducibility/extended_studies/retrieve_additional_hours.py
python reproducibility/structural_studies/trace_read.py
python reproducibility/run_replay.py --trace-data --new-studies --extended-studies
python reproducibility/structural_studies/trace_study.py
```

The extended holdout has 132 base cases and 88 sensitivity cases. The full certificate can take considerably longer than the offline checks. Fresh solutions may have different optimal allocations or slightly different outward bounds. Compare the bounds with the precision reported in the paper. Hardware-dependent timings should be compared with the archived environment.

## Two ways to reproduce the figures

**Regenerate the exact print inputs from the archived vector files.** This step is independent of the provider inputs. The original source PDFs, dimensions and reference hashes are stored in [figure_sources](figure_sources/). The script writes to a new directory and checks the PNGs against the [print reference](figure_sources/print_reference.json).

```bash
python reproducibility/render_manuscript_figures.py --output-dir regenerated_figures
```

**Reconstruct plots from study records.** Run the master trace command described above to regenerate the vector plots. Where a figure contains a raster layer, a fresh rendering can move its edge by a small fraction of a point. PDF bytes and PNG compression can also vary across platforms. Use the numbered manifest, panel labels and numerical values to compare plots. The source PDFs preserve the exact drawings used for the manuscript.

To redraw Figure 17 alone from its recorded timings, use `python reproducibility/render_publication_scaling.py --output scaling.png`. The [timing record](publication_snapshot/record_manifest.json) preserves the older internal labels for the printed Figure 17 and Table 23.

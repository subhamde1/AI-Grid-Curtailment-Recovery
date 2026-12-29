# The Cost of Repeatable Flexibility

**Stochastic Scheduling of AI Data Centers under Grid Curtailment**  
Subham De · Replication materials · 29 December 2026

How much demand can a data center agree to curtail if another request may arrive before the deferred jobs are complete? This repository contains the calculations behind the paper’s answers. The article examines the timing of calls, the value of advance information, the size of a feasible offer and the cost of the first scheduling decision.

The repository covers the master manuscript, journal article and electronic companion. The [source record](verification/current_release.json) identifies the corresponding versions of all three documents by the SHA-256 digests of their LaTeX sources.

**Rights and access.** All rights reserved. Read the [license](LICENSE) before using these materials. Local execution and reuse require prior written permission except where applicable law or the hosting terms provide otherwise. The instructions below are for authorized replication. The original data providers set their own terms.

## Find a result

The journal figures and the master exhibits use different orders. The table maps each figure to its counterpart.

| Question | Journal article | Master | Archived results |
|---|---|---|---|
| How far apart must calls be? | [Figure 1](operating_studies/results/dates.pdf), ``4 and 9 | Exhibit B | [Event log](operating_studies/events.csv), [calendar scenarios](operating_studies/results/calendar.csv), [price scenarios](operating_studies/results/prices.csv) |
| What can advance notice replace? | [Figure 2](operating_studies/results/notice.pdf), ``5–6 | Exhibit A | [Analytical checks](operating_studies/theory_checks.py) and [plot formulas](operating_studies/plots.py) |
| How much can the site offer? | [Figure 3](operating_studies/results/offers.pdf) and Table 1, `7 | Exhibit C | [Offers](operating_studies/results/offers.csv), [holdout results](operating_studies/extended_studies/holdout_results.csv) |
| What is the first dispatch worth? | [Figure 4](operating_studies/results/first.pdf) and Table 2, `8 | Exhibit D | [Paired comparisons](operating_studies/results/comparisons.csv) |
| How tightly can expected cost be bounded? | `8 and EC.7 | Table 47 | [Window certificates](operating_studies/extended_studies/window_certificate_results.json) |

For full instructions, see the [article and companion guide](operating_studies/README.md) and [master guide](reproducibility/README.md). The latter covers the 31 numbered master figures, the original experiment specifications and the earlier computational studies. The [print workflow](reproducibility/README.md#two-ways-to-reproduce-the-figures) reproduces the manuscript PNGs from the archived vector drawings without external data.

## Quick start

Use Python 3.12 in an isolated environment. The tested software versions are in [requirements.txt](requirements.txt). The optimization routines use the CPU and the HiGHS solver distributed with SciPy. Use a 64-bit machine with several GB of free memory for the larger jobs. The checks work without a network connection after installation. Retrieving the provider inputs requires a separate step.

Run commands from the directory containing this README. On macOS or Linux, create the environment with `python3.12 -m venv .venv` and activate it with `source .venv/bin/activate`. On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` in PowerShell.

```bash
python replicate.py --check
python -m pip install -r requirements.txt
python replicate.py --article --output replay_output
```

The first command verifies both checksum inventories using the Python standard library. The article check verifies the saved calculations, tests the examples behind both tables and redraws the four figures. The optional output directory must be new. It will contain four CSVs and four PDFs. Omit `--output` to check the results without retaining a copy.

| Command | What it does | Additional data |
|---|---|---|
| `python replicate.py --check` | Checks the distributed files and figure records. | None |
| `python replicate.py --article` | Checks the saved article results and redraws the plots. | None |
| `python replicate.py` | Also runs the default mathematical and numerical checks for the master. | None |
| `python replicate.py --rebuild` | Reconstructs the workload panel, solves the article studies and checks the stored EC.7 bounds. | 72 hourly extracts |
| `python replicate.py --full` | Repeats the article rebuild and solves the large five-slot EC.7 certificate again. | 72 hourly extracts |
| `python replicate.py --master-trace` | Checks the master trace results, reruns the execution-template experiment and redraws 31 figures. | 72 hourly extracts and one execution-summary sample |

The wrapper works in a temporary directory. It does not alter the frozen records or initiate downloads. The article rebuild checks the CSV entries to absolute and relative tolerances of `1e-8`. PDF bytes can differ with fonts, rendering libraries or operating systems. If a difference is reported, inspect the exported plots. The default master checks do not rerun every historical optimization. The [master guide](reproducibility/README.md) lists the separate commands for those studies.

## Alibaba data and retrieval

The [Alibaba GPU cluster trace v2026](https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2026) records computing workloads. The accompanying study is [Li et al., *Heterogeneity at Hyperscale* (OSDI 2026)](https://www.usenix.org/conference/osdi26/presentation/li-suyi). The provider’s [download guide](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2026/docs/data_download.md) identifies the original archives. Consult the [provider’s terms](https://github.com/alibaba/clusterdata#our-motivation) before retrieving data. The repository contains the source manifests, selection code, checksums and derived study results. Raw Parquet extracts and local pod panels are excluded.

For the article, retrieve the two sets of hourly extracts once. The first command selects days 109 and 110. The second selects day 111.

```bash
python operating_studies/retrieve_hourly.py download
python operating_studies/extended_studies/retrieve_additional_hours.py
python replicate.py --full --output replication_output
```

The full article run exports the eight article outputs and the recomputed window certificate. To reproduce the master trace checks and redraw the master figures, reuse the same hourly extracts and retrieve the separate execution-summary sample.

```bash
python reproducibility/structural_studies/trace_read.py
python replicate.py --master-trace --output redrawn_figures
```

These scripts request byte ranges from the original archives. Transfers can total several GB. They depend on the provider preserving the archive layout and supporting partial requests. If access fails or a hash differs, check the source version and pinned PyArrow version. Do not replace the expected hashes with values from a failed download.

If the required inputs are already available, skip retrieval. The wrapper accepts `--inputs PATH` for an existing directory containing `hourly_trace/source_partitions/` and `extended_studies/additional_trace_partitions/` or a checkout with the same structure beneath `operating_studies/` or `reproducibility/`. The additional master sample belongs in `structural_studies/trace_sample.parquet` under the input directory or the local `reproducibility/` directory.

## Interpreting the evidence

The six planned calls come from [Con Edison’s demand response event log](https://www.coned.com/-/media/files/coned/documents/save-energy-money/rebates-incentives-tax-credits/smart-usage-rewards/demand-response-events.pdf). The program’s event calendar and the Alibaba workload measurements are independent sources. The study does not match a specific facility’s electricity use to those events.

The agreement, job deadlines, compatibility restrictions, recovery rules and transition probabilities are model inputs. The price illustration applies [posted program terms](https://www.coned.com/en/save-money/rebates-incentives-tax-credits/rebates-incentives-tax-credits-for-commercial-industrial-buildings-customers/smart-usage-rewards) to a hypothetical qualifying offer. Dispatch costs in Table 2 have model units. Neither exercise estimates a particular firm’s realized savings.

## Citation and version

De, Subham. *The Cost of Repeatable Flexibility: Stochastic Scheduling of AI Data Centers under Grid Curtailment*. Replication materials, 29 December 2026.

When reporting a replication, identify the version or Git commit, operating system, Python and package versions, and the command used. The [master reference record](reproducibility/extended_studies/published_reference.json) preserves benchmarks for an earlier manuscript. Use [current_release.json](verification/current_release.json) to identify the source texts associated with this release.

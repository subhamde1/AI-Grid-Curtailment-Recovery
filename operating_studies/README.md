# Journal article and electronic companion

The article moves from the timing of a utility request to three decisions at the facility. The operator sets the offer, reserves compatible processing capacity and chooses which jobs to process first. This directory links the figures and tables to those decisions.

Use the [repository guide](../README.md) for installation and the [license](../LICENSE) for access conditions. All commands below assume the **repository root**. For a quick check using the archived numerical results, run the following command.

```bash
python replicate.py --article
```

This verifies worked examples and table entries and redraws the figures from the archived records and analytical formulas. Recomputing the workload study requires the 72 local extracts described in [Alibaba data and retrieval](../README.md#alibaba-data-and-retrieval). Once they are available, run either of the following commands in a fresh copy.

```bash
python replicate.py --rebuild
python replicate.py --full
```

The second command includes everything in the first and also recomputes the large certificate in EC.7. Run just one of them. Append `--output new_directory` to keep a copy of the new results. The wrapper protects the archived outputs. The lower-level [driver](run.py) writes directly into its working directory and expects the extracts in this study tree.

## Figure 1 and the price illustration

[events.csv](events.csv) lists six planned system-wide Commercial System Relief Program events from [Con Edison’s event log](https://www.coned.com/-/media/files/coned/documents/save-energy-money/rebates-incentives-tax-credits/smart-usage-rewards/demand-response-events.pdf). The events occurred on June 23, 24 and 25 and July 17, 29 and 30 in 2025. Each lasted four hours. Only the dates and durations enter the study. A common start hour and release of the deferred jobs at the end of each event are modeling assumptions. The separated and daily calendars are hypothetical.

The function `timing` in [decisions.py](decisions.py) enumerates intervals, checks the reserve requirement against a linear program and replays the queue. [calendar.csv](results/calendar.csv) has 180 combinations of three calendars, ten deadlines, three spare rates and two restart assumptions. For the main illustration, choose `D = 36`, `h = 0.10` and `restart = 0`. The recorded and separated calendars require rates of 4.4/84 and 0.4/36 respectively. Multiplying each rate by 1,000 gives the kW equivalent per MW offered.

| Field | Interpretation |
|---|---|
| `D`, `h`, `restart` | Recovery deadline in hours, spare capacity in ordinary hours and proportional restart work |
| `z`, `lp` | Required protected rate from the interval test and the independent linear program |
| `a`, `b`, `normal_hours` | Endpoints of a maximizing interval and the number of ordinary hours it contains |
| `overlap` | Later calls that begin with work outstanding under the specified replay rule |

The 12 rows of [prices.csv](results/prices.csv) apply the paper’s assumed qualifying offer to the [posted program terms](https://www.coned.com/en/save-money/rebates-incentives-tax-credits/rebates-incentives-tax-credits-for-commercial-industrial-buildings-customers/smart-usage-rewards). The illustration uses five monthly payments of $6 or $18 per kW and $1 per kWh over 24 event hours. The inputs are fixed at the values studied in the paper. See `9 and EC.8. The separate cost benchmark in the introduction comes from [IEA, Energy and AI](https://www.iea.org/reports/energy-and-ai), Box 2.9.

## Figure 2 and the information comparison

The feasible intervals in ``5–6 first overlap at a protected rate of 0.025 in the illustrated case. [plots.py](plots.py) draws them directly from their formulas. There is no missing input CSV for this figure.

[theory_checks.py](theory_checks.py) checks selected finite examples for the packed release bound, the three-class obstruction, advance notice and weighted coverage. The depth and symmetry checks in [extended_studies](extended_studies/) test additional constructions. These computations supplement the proofs.

## Figure 3, Table 1 and EC.9

The hourly panel uses the [Alibaba GPU cluster trace v2026](https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2026). The selection keeps positive GPU requests with anonymized source pod identifiers beginning with `00`. The 72 hourly partitions span relative days 109–111 and contain 34,690 rows for 5,109 distinct pods. Day 109 sets the mean eligible occupation of 102.52225 GPU-hours. Each of days 110 and 111 contributes start hours 00 through 21.

[calibrate_hourly.py](calibrate_hourly.py) constructs the initial panel. [holdout_validation.py](extended_studies/holdout_validation.py) adds the last day and evaluates 132 base cases and 88 sensitivity cases. [decisions.py](decisions.py) calculates the offer limit and unfinished work under each fixed rule.

* [offers.csv](results/offers.csv) has 132 base rows. Select `K = 3` to recover the 44 starts used in Table 1.
* `limit` is the feasible offer. Fields ending in `_exceeds` flag an offer above this limit. Fields ending in `_overdue` count work incomplete at its deadline once.
* Summing the four exceedance indicators in the order `urgent`, `calibration`, `rounded` and `single` gives 0, 4, 25 and 44.
* [holdout_results.csv](extended_studies/holdout_results.csv) contains the full set of 220 rows. The [summary](extended_studies/holdout_summary.json) records the sample counts and checks.

The source records measure GPU occupation. The restriction process, deadline rules, job eligibility and power conversion are imposed in the model. These rows contain no observation of performance under the six utility events.

## Figure 4, Table 2 and EC.5–EC.7

[run_studies.py](run_studies.py) and [run_controls.py](run_controls.py) solve common inputs. The policy calculation in [decisions.py](decisions.py) changes the first action and optimizes subsequent actions on equal terms.

In [comparisons.csv](results/comparisons.csv), `design = grid` selects 32 cases. Of these, 29 are feasible. Three further rows are controls. Empty cost cells indicate infeasibility. The columns `opt`, `least` and `edf` give the optimized cost and the two comparison costs. Savings are percentages of the respective comparison costs. Across the 29 feasible grid cases, the median savings are 38.76% and 1.67%, respectively. The costs have no assumed exchange rate into dollars.

For the large example, [the job catalog](earlier_studies/extension_results.json) supplies the 100 base jobs. [window_certificate.py](extended_studies/window_certificate.py) computes lower and upper bounds. [verify_window_bounds.py](extended_studies/verify_window_bounds.py) tests the construction on smaller exact instances. The published five-slot interval is [18.77934618, 18.81152705]. Compare the outward bounds with this interval. Different optimal bases may change the final digits. The bounds leave a small gap around the optimal cost under the original Markov law.

## Files used in the manuscript

[dates.pdf](results/dates.pdf), [notice.pdf](results/notice.pdf), [offers.pdf](results/offers.pdf) and [first.pdf](results/first.pdf) are the vector figures used in the article. The tables in the article are typeset from rounded values. The [independent checks](../verification/revision_checks.py) compare the underlying quantities with the displayed values.

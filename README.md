# mv-savings-interval-audit

Code, preregistration and derived tables for the paper *"How much savings can one year of baseline verify? A pre-specified, held-out placebo audit of M&V uncertainty intervals on real building electricity meters"* (Dat Lam Quoc, submitted).

## What this is
The study tests whether savings uncertainty intervals used in measurement and verification (M&V) cover zero when nothing was done to a building. It compares three interval methods: ASHRAE Guideline 14, Newey–West and a Bayesian AR(1) model.
- **Placebo design.** A daily energy-signature baseline is fitted on one year of electricity data and projected onto the other year, where no intervention is recorded. This is done in both time directions.
- **Development data.** Methods and a fixed inflation factor were developed on 9 exploration sites of the Building Data Genome Project 2 (BDG2) and on half of the UCI ElectricityLoadDiagrams customers.
- **Pre-specified analysis plan.** The plan and the fixed factors were hashed before any held-out series was opened. The hash is self-recorded and the plan was not lodged with a registry, so the paper calls it a pre-specified analysis plan; file names here keep the earlier term `PREREG`.
- **Confirmatory test.** The preregistered tests were then run on held-out BDG2 sites. In practice these are one campus (Bull, 106 buildings) plus Gator (8 buildings), together with the other half of the UCI customers.

## Evidence labels used in the paper and in this repository
| Label | Meaning | Folder |
|---|---|---|
| Confirmatory | Preregistered decision rules H1, H3, H3b on held-out data | `results/heldout/h_tests.csv`, `coverage_holdout.csv` |
| Held-out descriptive | Other numbers from held-out data (miss direction, sensitivity, H4, implant, portfolios) | `results/heldout/` |
| Exploratory | Exploration sites or UCI exploration half | `results/exploration/`, `results/step0_exploratory/` |
| Exploratory, post-review | Nine analyses added after internal review. Run on exploration data only; the list was fixed and hashed before running | `results/post_review_exploratory/` (see `EXPLORE_R2_NOTE.md`; the version hashed before running is `EXPLORE_R2_NOTE_prerun.md`, whose SHA-256 is in `EXPLORE_R2_NOTE_prerun.sha256`) |
| Exploratory, post-review (second round) | Baseline-model sensitivity: a daily model with holiday and month terms (M-CAL) and an hourly time-of-week-and-temperature model (M-TOWT). Exploration data only; specification hashed before fitting | `results/post_review_exploratory_r3/` (see `EXPLORE_R3_NOTE.md`; hashed version `EXPLORE_R3_NOTE_prerun.md`, SHA-256 in `EXPLORE_R3_NOTE_prerun.sha256`); building-level intervals in `derived/exploration_intervals_model_sensitivity.csv.gz` |
| Post hoc descriptive | Per-site coverage table | `paper_numbers/table_sites_posthoc.csv` |

## Preregistration
- File: `prereg/PREREG_N01.md` (written in Vietnamese).
- Fixed factors: `prereg/QHAT_FIXED_N01.csv`.
- SHA-256: `fc357d345b7257851abc4be5e53a395eee5d0e499e3db49e172d25ab3548ed8e`.
- Hashed: 2026-11-30 21:16:11 (UTC+7), self-recorded, with no third-party timestamp.
- There were no amendments.
- The preregistration lists SHA-256 values for `SITE_SPLIT_N01.csv`, `UCI_SPLIT_N01.csv`, `QHAT_FIXED_N01.csv`, `s0_core.py`, `p1_common.py` and `DESIGN_P1_N01.md` (exploration design, Vietnamese). All files are stored byte-for-byte (`.gitattributes`: `* -text`), so these hashes can be checked on a fresh clone or on the raw files at the tag.
- Tag `v1.0-submission` stored some CSV files with converted line endings; tag `v1.0.1-submission` fixes this without changing any content.
- Tag `v1.1-submission` adds the second-round baseline-model sensitivity analysis; no file listed in the plan was changed.
- Tag `v1.3-submission` (cited in the current manuscript) adds the paper numbers, table and figure for the GoiEner replication (tags `prereg2`, `v1.2-replication`).
- The exploration/held-out site split is in `splits/SITE_SPLIT_N01.csv`; the UCI split (hash of customer id) is in `splits/UCI_SPLIT_N01.csv`.
- The early exploratory step that preceded the split is preregistered separately in `prereg/step0/`.

## Data (not redistributed; download yourself)
| Source | File used | Licence |
|---|---|---|
| BDG2, `https://github.com/buds-lab/building-data-genome-project-2` | `data/meters/raw/electricity.csv` (SHA-256 `039d909d…a66418`), `data/meters/cleaned/electricity_cleaned.csv`, `data/metadata/metadata.csv`, `data/weather/weather.csv` | Licence file headed CC BY-SA 4.0 but containing the CC BY-SA 3.0 Unported text; derived tables here are released under CC BY-SA 4.0 |
| UCI ElectricityLoadDiagrams20112014, `https://archive.ics.uci.edu/dataset/321` (DOI 10.24432/C58C86) | `electricityloaddiagrams20112014.zip` | CC BY 4.0 |
| NOAA GHCN-Daily, station PO000008535 (Lisboa), 2011–2014 | daily TMAX/TMIN via the NCEI data service | NOAA public data |

`code/s0_fetch.py` and `code/p1_fetch.py` download these files. `derived/bdg2_missing_fraction.csv` holds the share of missing hours per BDG2 meter that was used to define candidates (≤ 5 %); it comes from an earlier screening step and is provided as used.

**Paths.** Scripts use absolute paths set at the top of `code/p1_common.py` (`D`, `BDG`, `ROOT`) and in a few step-0 scripts. Edit these to your local folders before running.

## Environment
Python 3.11. Package versions are pinned in `requirements-freeze.txt`. The analysis needs numpy, pandas, scipy, statsmodels, matplotlib, pyarrow and (for the model-sensitivity analysis) holidays. pymupdf is used only by literature-handling scripts.

## Run order
| Step | Scripts | Output |
|---|---|---|
| 0 Early exploratory step (3 sites) | `s0_fetch.py`, `s0_prep.py`, `s0_run.py main`, `s0_summarize.py`, `s0_selfcheck.py` | `results/step0_exploratory/` |
| Site split | `p0_site_split.py` | `splits/SITE_SPLIT_N01.csv` |
| 1 Exploration (9 sites, UCI half) | `p1_fetch.py`, `p1_g1.py prep/fit/summ`, `p1_m1.py single/portfolio`, `p1_e2.py`, `p1_e2_zscale.py`, `p1_uci.py split/prep/fit/summ` | `results/exploration/`, `derived/exploration_intervals_raw_L2.csv` |
| 2 Exploration finalisation, then preregistration (hash) | `p2_explore.py screen/l2prime`, `p2_uci2011.py` | `prereg/QHAT_FIXED_N01.csv` |
| 2 Held-out (after the hash) | `p2_holdout.py prep/fit/analyze`, `p2_uci_holdout.py`, `p2_numbers.py` | `results/heldout/` (incl. `numbers.json`) |
| 3 Paper numbers, tables, figures | `p3_numbers.py`, `p3c_numbers.py`, `p3_tables.py`, `p3c_tables.py`, `p3_figs.py` | `paper_numbers/`, `figure_data/` |
| 3 Post-review exploratory | `p3c_explore.py all` (or `t1` … `t9`) | `results/post_review_exploratory/` |
| 3 Post-review exploratory, second round | `p3d_explore.py check`, `fit`, `summ`, `width` | `results/post_review_exploratory_r3/` |
| 3 Paper numbers and tables (current) | `p7_numbers.py`, `p7_tables.py`, `p7_fig7.py` (extend the p3/p3c/p3d scripts) | `paper_numbers/`, `figure_data/` |
| Checks | `p3_check_numbers.py`, `verify_refs.py` | — |

The `p0_novelty*`, `p0_extract`, `p0_venue_near`, `p3_refs_build`, `p3_unread` and `s0_lit` scripts support the literature review only (OpenAlex/Crossref metadata). They are not needed to reproduce the results.

## Numbers in the paper ↔ files ↔ scripts
Every number in the manuscript is printed through a LaTeX macro. `paper_numbers/numbers_lookup.csv` lists, for each macro, the value, the printed string, the source file and the evidence label. Main results:

| Paper result | Value | File | Script |
|---|---|---|---|
| H1: 12-month nominal coverage, held-out (ASHRAE-14 / NW / Bayes; fwd/rev) | 49.1/40.4, 34.2/31.6, 49.1/38.6 % | `results/heldout/coverage_holdout.csv`, `h_tests.csv` | `p2_holdout.py` |
| H3: coverage with fixed factor | 97.4 / 93.0 % | same | same |
| H3b: median minimum claimable savings | 26.5 / 19.8 % | same | same |
| H2: fit–coverage link | 0.34 [−0.13, 0.81] (inconclusive) | `h_tests.csv` | same |
| H4: factor across UCI year pairs | 6.11–24.11 | `results/heldout/uci_holdout_yearpairs.csv` | `p2_uci_holdout.py` |
| Baseline-model sensitivity (calendar model, TOWT) | Table 5 of the paper | `results/post_review_exploratory_r3/model_sens.csv`, `model_sens_by_site.csv`, `model_sens_width.csv` | `p3d_explore.py` |
| Leave-one-site-out, NW lags, within-year placebo, variance decomposition, screens, fit strata, UCI pairs, raw vs cleaned | see Table 6 of the paper | `results/post_review_exploratory/*.csv` | `p3c_explore.py` |
| Per-site coverage (Table 4) | 0–50 % | `paper_numbers/table_sites_posthoc.csv` | `p3_numbers.py` |
| Replication on GoiEner (R-H1, R-H3, R-H3b, R-X, R-T, R-C) and EWELD (Table 7, Fig. 7) | NR 50.4–56.2 %, HH 45.5–50.7 %; R-H3 NR 95.6/86.9 % (not met) | `results/replication_goiener/h_tests_repl.csv`, `numbers_repl.json`, `heldout/`, `eweld/`; `figure_data/fig7_replication.csv` | `p6_heldout.py`, `p6_eweld.py`; macros `p7_numbers.py`, table `p7_tables.py`, figure `p7_fig7.py` |

## Replication on GoiEner (Spain, 2018–2019; tag `v1.2-replication`)
A pre-specified replication of H1, H3 and H3b on a second, newer public dataset. It is not part of the manuscript tagged `v1.1-submission`.
- **Plan:** `prereg/PREREG2_N01.md` (Vietnamese) with `PREREG2_N01.sha256`, `prereg/QHAT_FIXED_GOIENER.csv` and `splits/GOIENER_SPLIT.csv`. These were pushed under tag `prereg2` (commit `9ee716c`) before any held-out province was fitted. The thresholds are copied unchanged from `PREREG_N01.md`.
- **Data (not redistributed):** GoiEner smart meters data, Zenodo DOI 10.5281/zenodo.7362094, version 1, files `raw.tzst` and `metadata.csv`. MD5 and SHA-256 values are in `results/replication_goiener/goiener_fetch_log.csv`.
  - The record's licence field states CC BY 4.0, while its description states CC-BY-SA. Derived tables here are therefore released under CC BY-SA 4.0, with attribution to GoiEner and the University of Deusto.
  - Version 7.1 of the dataset was not used because it omits province information.
- **Weather:** NOAA GHCN-Daily, one station per province (`goiener_weather_stations.csv`).
- **Units:** "NR" are non-residential supply points (CNAE ≠ 98), not verified as whole-building meters; "HH" are households. Each population is reported separately.
- **Run order:** `p6_split.py`, `p6_fetch.py`, `p6_weather.py`, `p6_prep.py`, `p6_counts.py`, `p6_explore.py`, then (after the `prereg2` tag) `p6_heldout.py fit` and `p6_heldout.py analyze`. `p6_eweld.py` (uses `d0_scan.py`) gives a descriptive single-city check on EWELD (Figshare 10.6084/m9.figshare.21893808.v3, CC BY 4.0).
- **Outputs:** `results/replication_goiener/`: `h_tests_repl.csv`, `numbers_repl.json`, `heldout/` (R-X, R-T, R-C), `explore/`, `eweld/`. These contain only derived, point-level intervals; no raw consumption series.

## Licence
- Code: MIT (`LICENSE`).
- Derived tables from BDG2 (`derived/`, `results/`, `paper_numbers/`, `figure_data/`): CC BY-SA 4.0, with attribution to the BDG2 authors (Miller et al., 2020, *Scientific Data* 7:368).
- Tables derived from UCI follow CC BY 4.0, with attribution to the dataset.
- Tables derived from GoiEner (`results/replication_goiener/`, `splits/GOIENER_SPLIT.csv`, `prereg/QHAT_FIXED_GOIENER.csv`): CC BY-SA 4.0. Tables derived from EWELD: CC BY 4.0.

## Citation
See `CITATION.cff`.

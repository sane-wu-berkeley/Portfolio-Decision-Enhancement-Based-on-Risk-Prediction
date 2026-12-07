# Team 5: 10-industry portfolio cap sensitivity

This isolated experiment compares **20%**, **30%**, and **no single-industry cap** using the existing 10-industry clean-rerun forecasts. It does not modify `experiments/clean_re_run/`. Every portfolio stays long-only and fully invested. The K-means group constraint is excluded from all three settings so that only the industry cap changes.

## Outputs

- [CAP_COMPARISON.md](CAP_COMPARISON.md): combined and separate-period results, paired uncertainty intervals, cost sensitivity, and concentration.
- [FINAL_INTERPRETATION.md](FINAL_INTERPRETATION.md): short findings and limits.
- [RESULTS.json](RESULTS.json): exact metrics and 5,000 paired 12-decision block-bootstrap intervals.
- [concentration_metrics.csv](concentration_metrics.csv): per-date concentration metrics for all eight policies and three cap settings.
- `cap20/`, `cap30/`, `no_cap/`: per-policy decision weights, returns, period summaries, and cost grids.
- [BASELINE_REPRODUCTION.json](BASELINE_REPRODUCTION.json): direct check against the original 15%-cap clean rerun.
- [INPUT_MANIFEST.json](INPUT_MANIFEST.json): hashes of the frozen input files.

## Reproduce

Run `run_cap_sensitivity.py`, then `analyze_caps.py`, using `Team5_Portfolio_Project/.venv/bin/python`. The first script reads the saved clean-rerun forecasts and daily industry returns, verifies the original 15%-cap result, then reoptimizes portfolios at the three caps and four assumed costs. The second script calculates matched differences and concentration from the saved decision rows. No prediction model is refitted or reselected.

The DRO radius remains the value selected under the original 15% cap. These settings were evaluated after the original later-period results were inspected, so the comparison is exploratory.

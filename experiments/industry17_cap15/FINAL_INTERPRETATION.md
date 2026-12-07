# Final interpretation of the 17-industry 15%-cap sensitivity

## Prediction

Combined 2015-2026 MAE is **0.413% for LASSO**, **0.402% for Ridge**, and **0.524% for trailing-5d risk**. LASSO minus Ridge MAE is +0.010 percentage points [+0.004 percentage points, +0.016 percentage points]. Its paired 95% interval excludes zero and favors Ridge in this 17-industry universe. This separate universe was chosen after the 10-industry study; keep its forecast rankings exploratory.

## Portfolio decision

At 10 bp, nominal Ridge turnover is 0.118 versus 0.764 for nominal trailing risk; their observed CVaRs are 5.714% and 5.900%. Nominal Ridge minus nominal trailing wealth is +1.139 [+0.301, +2.709], while their CVaR difference is -0.187 percentage points [-0.498 percentage points, +0.129 percentage points]; see `final_tables.md` for all paired intervals. Among the four core policies, **equal** has the highest wealth point estimate (3.844); equal weights reach 3.844, nominal Ridge 3.528, and DRO Ridge 3.542. Nominal Ridge minus DRO Ridge wealth is -0.014 [-0.096, +0.070], and their CVaR difference is +0.007 percentage points [-0.004 percentage points, +0.021 percentage points]. The 0/5/10/25 bp sensitivity intervals are reported separately; cost-specific gains are exploratory.

## Group cap

The per-industry cap is **15%**. The requested 40% cluster cap was relaxed and the policy is variable-cap. Relaxations: **45/590**; maximum effective cluster cap: **43%**. Relative to nominal Ridge, its CVaR difference is +0.474 percentage points [+0.136 percentage points, +0.931 percentage points], and its wealth difference is -0.269 [-1.099, +1.211]. The group-policy performance comparison remains exploratory.

## Limits

The restricted-input boundary and monthly date audit support code-level time isolation. The 15% cap was chosen after viewing the 20%-cap results, and some nonlinear model settings came from earlier work. Thus 2015-2026 remains exploratory in the broader study. Available 2026 data end September 30 and form a short check. Kenneth French industries are research portfolios, not executable securities; proportional costs are assumptions. Bootstrap intervals describe sampling uncertainty conditional on the already fitted policy paths; they do not repeat model selection or undo earlier test inspection. The 2026-only intervals are especially fragile because the short check spans about three 12-decision blocks.

See `final_tables.md` for every paired interval and `bootstrap_intervals.json` for exact values.

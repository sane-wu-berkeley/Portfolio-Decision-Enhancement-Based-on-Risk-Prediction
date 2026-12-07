# Final interpretation of the 17-industry experiment

## Prediction

Combined 2015-2026 MAE is **0.413% for LASSO**, **0.402% for Ridge**, and **0.524% for trailing-5d risk**. LASSO minus Ridge MAE is +0.010 percentage points [+0.004 percentage points, +0.016 percentage points]. Its paired 95% interval excludes zero and favors Ridge in this 17-industry universe. This separate universe was chosen after the 10-industry study; keep its forecast rankings exploratory.

## Portfolio decision

At 10 bp, nominal Ridge turnover is 0.140 versus 0.892 for nominal trailing risk; their observed CVaRs are 5.527% and 5.797%. Nominal Ridge minus nominal trailing wealth is +1.324 [+0.394, +2.934], while their CVaR difference is -0.271 percentage points [-0.586 percentage points, +0.044 percentage points]; see `final_tables.md` for all paired intervals. Among the four core policies, **equal** has the highest wealth point estimate (3.844); equal weights reach 3.844, nominal Ridge 3.428, and DRO Ridge 3.346. Nominal Ridge minus DRO Ridge wealth is +0.081 [-0.023, +0.240], and their CVaR difference is -0.022 percentage points [-0.052 percentage points, +0.007 percentage points]. The 0/5/10/25 bp sensitivity intervals are reported separately; cost-specific gains are exploratory.

## Group cap

The per-industry cap is **20%**. The 40% cluster cap was feasible without relaxation in every combined decision. Relaxations: **0/590**; maximum effective cluster cap: **40%**. Relative to nominal Ridge, its CVaR difference is +0.547 percentage points [+0.098 percentage points, +1.160 percentage points], and its wealth difference is -0.023 [-1.017, +2.170]. The group-policy performance comparison remains exploratory.

## Limits

The restricted-input boundary and monthly date audit support code-level time isolation. The 17-industry universe was chosen after inspecting the 10-industry study, and some nonlinear model settings came from that earlier work. Thus 2015-2026 remains exploratory in the broader study. Available 2026 data end September 30 and form a short check. Kenneth French industries are research portfolios, not executable securities; proportional costs are assumptions. Bootstrap intervals describe sampling uncertainty conditional on the already fitted policy paths; they do not repeat model selection or undo earlier test inspection. The 2026-only intervals are especially fragile because the short check spans about three 12-decision blocks.

See `final_tables.md` for every paired interval and `bootstrap_intervals.json` for exact values.

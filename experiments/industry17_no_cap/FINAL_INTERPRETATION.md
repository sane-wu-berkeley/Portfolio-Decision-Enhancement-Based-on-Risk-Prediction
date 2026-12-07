# Interpretation of the 17-industry no-cap sensitivity

## Prediction

Forecasts are unchanged from the capped runs: Ridge MAE 0.402%, LASSO 0.413%, and trailing risk 0.524%. LASSO minus Ridge MAE is +0.010 percentage points [+0.004 percentage points, +0.016 percentage points].

## Portfolio decision

At 10 bp, equal-weight wealth is 3.844, nominal Ridge 2.952, and DRO Ridge 3.081. Nominal Ridge minus DRO Ridge wealth is -0.129 [-0.447, +0.080]; CVaR difference is -0.038 percentage points [-0.132 percentage points, +0.039 percentage points]. Compare the no-cap policies directly against 20% and 30% in `CAP_COMPARISON.md`.

## Limits

There is no per-industry or cluster upper-weight cap. We retain nonnegative weights summing to one. The DRO radius was selected under the 20% cap and not recalibrated here. This no-cap sensitivity was requested after viewing capped results and remains exploratory. The 2026 segment ends September 30. French industry portfolios are research constructs and transaction costs are assumed.

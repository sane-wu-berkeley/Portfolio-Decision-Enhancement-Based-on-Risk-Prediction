# Cynthia — Optimization & Robustness Comments

IEOR 242A Team 5 | December 6, 2026

**Scope:** 10-industry main evaluation, uncertainty analysis, and 20%/30%/no-cap sensitivity were rerun. These comments supplement the detailed memo.

## Review comments

### 1. Emphasize the decision trade-off, not just forecast accuracy.
At the 15% cap, nominal Ridge wealth is 3.685 versus 2.869 for nominal trailing-risk allocation; mean L1 turnover is 0.083 versus 0.414. Equal weighting still reaches 3.761, so avoid claiming that Ridge maximizes wealth. Ridge has lower observed 95% CVaR than equal weight (5.714% versus 6.182%).

**Suggested action:** Keep this trade-off together in the main results paragraph or slide.

### 2. Make the diversification-cap finding prominent.
Nominal Ridge wealth is 3.531 at 20%, 2.810 at 30%, and 2.797 without a cap. Average maximum industry weight increases from about 20.00% to 29.79% to 47.29%; without a cap, the largest weight exceeds 50% on 36.95% of rebalance dates. Its maximum drawdown worsens from −35.06% to −37.29% and −39.00%.

**Suggested action:** Interpret these as concentration/wealth/drawdown trade-offs; do not claim every risk metric worsens. Observed 95% CVaR actually falls from 5.648% at 20% to 5.425% without a cap.

### 3. Present DRO as mixed evidence rather than an unconditional improvement.
At 15%, nominal Ridge minus DRO Ridge terminal-wealth difference is +0.0273 (paired 95% interval [−0.0104, +0.0993]). The interval contains zero. DRO has slightly higher wealth at 30% cap (2.845 versus 2.810), but lower wealth at 20% (3.493 versus 3.531) and no cap (2.723 versus 2.797).

**Suggested action:** State that incremental DRO benefits are not consistent across tested constraints; avoid universal performance claims.

### 4. Qualify the uncertainty evidence.
The cap comparison used 5,000 paired circular moving-block bootstrap draws of 12 decisions, conditional on already fitted policy paths. For nominal Ridge, 30%-minus-20% wealth difference is −0.721 [−1.893, −0.139], while no-cap-minus-20% is −0.734 [−2.364, +0.837].

**Suggested action:** Avoid calling this a fresh independent out-of-sample test. Cap variants were explored after earlier results were inspected.

### 5. Explain transaction-cost reoptimization.
Portfolio policies were reoptimized separately at 0, 5, 10, and 25 bp. Wealth does not need to decrease monotonically as the cost parameter increases because portfolio weights and gross returns change as well.

**Suggested action:** Do not interpret a higher wealth value at a higher assumed cost as evidence that transaction fees improve returns.

### 6. Separate completed verification from outstanding checks.
The four 10-industry scripts were rerun, and the saved JSON summary shows 590 decisions for each 20%, 30%, and no-cap policy. Individual decision-date sequences and all weight constraints have not been independently checked row-by-row; 17-industry and mixed-asset experiments were not personally rerun.

**Suggested action:** Please label these outstanding checks accurately. The same decision count and reported boundary dates alone are not proof of exact date-by-date matching.

## Suggested report paragraph

Files teammates can use

## Supporting files
- `Cynthia_Decision_Results.csv`
- `Cynthia_Rerun_Verification.csv`
- `Cynthia_Decision_Memo.docx`
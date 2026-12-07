Optimization and Robustness Analysis

Author: Cynthia

Overview

This folder contains my contribution to the IEOR 242A Team 5 final project, focusing on portfolio optimization, robustness analysis, and reproducibility verification.

Files

Cynthia_Decision_Results.csv — Portfolio performance comparisons, including terminal wealth, CVaR, turnover, and maximum drawdown across different asset-weight caps.

Cynthia_Rerun_Verification.csv — Summary of completed reruns, frozen-setting checks, and outstanding verification items.

Cynthia_Decision_Memo.docx — Interpretation of optimization results, robustness findings, limitations, and recommendations for the final report.

Experiments Reproduced

Main 10-industry evaluation using frozen parameters

Bootstrap uncertainty analysis

10-industry cap sensitivity (20%, 30%, and no cap)

Transaction-cost sensitivity at the tested cap settings

Key Findings

Ridge-based optimization achieves substantially lower turnover than the trailing-risk baseline.

Tighter asset-weight caps improve diversification and generally lead to stronger terminal wealth in the tested configurations.

DRO does not consistently outperform nominal CVaR optimization.

Bootstrap intervals suggest that some observed performance differences are uncertain.

Scope and Limitations

The reproduced analysis covers the 10-industry universe. The 17-industry and mixed-asset extensions have not been independently rerun as part of this contribution. The results reflect historical backtests and assumed transaction costs; detailed per-date verification remains a separate check.

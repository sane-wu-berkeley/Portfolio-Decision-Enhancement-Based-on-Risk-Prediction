# Complexity and feature-screening robustness study

The original 2015–2025 test was already inspected. All new test comparisons are exploratory. The original frozen files and baseline were not changed.

**Validation-frozen choices:** Ridge alpha 1; forest d3_l50; training-only feature screen dropped momentum_5, cross_momentum_5_mean.

Scores are percentage points of five-day return. The gap is test minus validation MAE; it can reflect a change in market regime, so it is not by itself proof of overfitting. The excess gap subtracts the rolling-mean gap. Paired test-MAE intervals use 1,000 moving-block resamples of 20 consecutive decision dates; they are descriptive and unadjusted for multiple settings.

| Setting | Train MAE | Val MAE | Val RMSE | Test MAE | Test RMSE | MAE gap | Excess gap | Test MAE gain vs mean [95% block interval] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original_rolling_mean | — | 1.8140 | 2.4708 | 2.0814 | 3.0972 | 0.2674 | 0.0000 | 0.0000 [0.0000, 0.0000] |
| original_ridge | — | 1.8096 | 2.4683 | 2.0844 | 3.1061 | 0.2748 | 0.0074 | -0.0030 [-0.0161, 0.0121] |
| original_random_forest | — | 1.8244 | 2.4940 | 2.1470 | 3.2079 | 0.3226 | 0.0552 | -0.0656 [-0.0852, -0.0464] |
| original_mlp | — | 1.8099 | 2.4676 | 2.0858 | 3.1075 | 0.2759 | 0.0086 | -0.0044 [-0.0160, 0.0103] |
| forest_d3_l50 | 2.2047 | 1.8160 | 2.4833 | 2.1156 | 3.1503 | 0.2997 | 0.0323 | -0.0342 [-0.0496, -0.0180] |
| forest_d4_l30 | 2.1521 | 1.8186 | 2.4887 | 2.1367 | 3.1885 | 0.3181 | 0.0507 | -0.0553 [-0.0736, -0.0363] |
| forest_original_d5_l20 | 2.0917 | 1.8244 | 2.4940 | 2.1470 | 3.2079 | 0.3226 | 0.0552 | -0.0656 [-0.0852, -0.0464] |
| mlp_adam_early_stop | 2.3029 | 1.8102 | 2.4817 | 2.0863 | 3.1088 | 0.2760 | 0.0087 | -0.0049 [-0.0135, 0.0036] |
| mlp_adam_fixed_100 | 2.2997 | 1.8064 | 2.4687 | 2.0811 | 3.0990 | 0.2747 | 0.0073 | 0.0003 [-0.0032, 0.0036] |
| reduced_forest_d5_l20 | 2.0910 | 1.8233 | 2.4993 | 2.1547 | 3.2188 | 0.3314 | 0.0641 | -0.0733 [-0.0944, -0.0528] |
| reduced_mlp_lbfgs_alpha_100 | 2.2933 | 1.8093 | 2.4683 | 2.0833 | 3.1048 | 0.2740 | 0.0067 | -0.0019 [-0.0133, 0.0122] |
| reduced_ridge_alpha_1 | 2.2904 | 1.8083 | 2.4693 | 2.0820 | 3.1027 | 0.2737 | 0.0064 | -0.0006 [-0.0131, 0.0140] |
| reduced_rolling_mean_unchanged | — | 1.8140 | 2.4708 | 2.0814 | 3.0972 | 0.2674 | -0.0000 | 0.0000 [0.0000, 0.0000] |
| ridge_alpha_1 | 2.2895 | 1.8096 | 2.4683 | 2.0844 | 3.1061 | 0.2748 | 0.0074 | -0.0030 [-0.0161, 0.0121] |
| ridge_alpha_10 | 2.3005 | 1.8120 | 2.4694 | 2.0783 | 3.0942 | 0.2664 | -0.0010 | 0.0031 [-0.0007, 0.0073] |
| ridge_alpha_100 | 2.3040 | 1.8138 | 2.4707 | 2.0809 | 3.0966 | 0.2671 | -0.0002 | 0.0005 [0.0000, 0.0010] |
| ridge_alpha_1000 | 2.3045 | 1.8140 | 2.4708 | 2.0813 | 3.0971 | 0.2673 | -0.0000 | 0.0001 [0.0000, 0.0001] |
| ridge_alpha_3 | 2.2956 | 1.8101 | 2.4682 | 2.0782 | 3.0959 | 0.2681 | 0.0008 | 0.0032 [-0.0051, 0.0125] |
| ridge_alpha_30 | 2.3029 | 1.8132 | 2.4702 | 2.0799 | 3.0956 | 0.2667 | -0.0006 | 0.0015 [-0.0000, 0.0031] |
| ridge_alpha_300 | 2.3043 | 1.8139 | 2.4708 | 2.0812 | 3.0970 | 0.2673 | -0.0001 | 0.0002 [0.0000, 0.0004] |

## Early stopping

The original MLP used L-BFGS with an 800-iteration/function-call cap and no early stopping; it was not a fixed-epoch Adam model. This study adds both a fixed 100-epoch Adam control and an Adam model with a chronological inner holdout and patience 10. Each monthly refit chooses its own epoch count using only completed historical labels, then retrains on the full eligible window for that count.

Chosen epochs (validation refits): min 20, median 69.0, max 100; test refits: min 15, median 80.0, max 100. The cap of 100 epochs was selected for 145 of 600 validation refits and 602 of 1,320 test refits.

## Interpretation

**Ridge.** Validation retained alpha 1. The in-window training MAE rises from 2.2895 to 2.3045 percentage points as alpha goes from 1 to 1000, while validation MAE rises from 1.8096 to 1.8140: extra shrinkage erases the weak validation gain. Some larger penalties have a smaller raw test-minus-validation gap, but this mostly makes Ridge nearly identical to the rolling mean. Alpha 10 has test MAE 2.0783 versus 2.0814 for the baseline; its unadjusted paired interval includes zero, and alpha 10 was not validation-selected. Very high penalties show tiny positive unadjusted intervals, but were not selected on validation, were part of a multiple-setting exploratory test, and make predictions almost identical to the baseline. They are not a defensible new main model.

**Forest.** The deeper original forest has lower in-window training MAE (2.0917) than the depth-3/50-leaf forest (2.2047), but worse validation MAE (1.8244 versus 1.8160). This is consistent with fitting idiosyncratic training variation. The validation-selected simpler forest improves test MAE from 2.1470 to 2.1156 and reduces the raw MAE gap from 0.3226 to 0.2997 percentage points. It remains worse than the rolling mean's 2.0814; its paired interval for improvement over that baseline is entirely negative.

**MLP.** Chronological patience-10 early stopping gives validation/test MAE 1.8102/2.0863, versus 1.8064/2.0811 for a fixed 100-epoch Adam control, and 1.8099/2.0858 for the original L-BFGS MLP. Early stopping does not close the gap here. The fixed-Adam point estimate barely beats the rolling mean on test MAE, but its paired interval spans zero. Solver changes also prevent attributing differences from the original L-BFGS model solely to early stopping.

**Feature screen.** A forest fitted only on 2000–2009 training rows ranked `momentum_5` and `cross_momentum_5_mean` lowest; dropping exactly these two leaves six of eight features. Reduced-feature Ridge and MLP move close to the baseline but do not achieve a paired gain, and reduced-feature forest deteriorates. The rolling mean is unchanged because it uses no features.

**Conclusion.** The original forest and low-penalty Ridge show patterns consistent with some sensitivity to noisy training variation. This is not proof that every learned relationship is noise. No validation-selected complexity or screening change shows a robust test MAE gain over the rolling mean. Keep the four-model and original DRO comparison as the main analysis; place this study in an exploratory robustness section, emphasizing that simpler forests reduce damage but do not overturn the baseline result.

Feature importances are impurity-based and correlated momentum windows can split importance among themselves. The ranking is a training-only screening heuristic, not a causal feature explanation. The rolling mean has no input features, so its reduced-feature version is identical.

Reproduce from the project root: `.venv/bin/python src/complexity_robustness_study.py validation`, then `.venv/bin/python src/complexity_robustness_study.py test`, then `.venv/bin/python src/summarize_complexity_robustness.py`.

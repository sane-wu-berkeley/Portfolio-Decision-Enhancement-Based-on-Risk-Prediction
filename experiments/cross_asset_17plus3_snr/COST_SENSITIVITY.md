# SNR decision cost sensitivity

All entries use the fixed 15% cap and same saved forecasts. Nominal/DRO optimizers were re-solved at each assumed cost; `RESULTS.json` contains exact metrics and paired intervals.

| Cost | Forecast input | Nominal wealth | DRO wealth | Nominal CVaR | DRO CVaR | Nominal-minus-DRO wealth [95%] |
|---:|---|---:|---:|---:|---:|---:|
| 0 bp | trailing_5d | 2.538 | 2.597 | 3.376% | 3.364% | -0.059 [-0.148, -0.007] |
| 0 bp | ridge | 2.524 | 2.524 | 3.168% | 3.171% | -0.001 [-0.067, +0.067] |
| 0 bp | smooth_ridge | 2.712 | 2.715 | 3.202% | 3.194% | -0.003 [-0.073, +0.063] |
| 0 bp | pca_ridge | 2.579 | 2.582 | 3.144% | 3.147% | -0.003 [-0.061, +0.057] |
| 0 bp | sparse_ridge | 2.488 | 2.552 | 3.220% | 3.229% | -0.064 [-0.144, -0.008] |
| 0 bp | combination | 2.589 | 2.606 | 3.205% | 3.211% | -0.017 [-0.066, +0.024] |
| 0 bp | scaled_ridge | 2.504 | 2.524 | 3.118% | 3.128% | -0.020 [-0.079, +0.038] |
| 5 bp | trailing_5d | 2.116 | 2.150 | 3.395% | 3.378% | -0.034 [-0.091, +0.006] |
| 5 bp | ridge | 2.427 | 2.413 | 3.162% | 3.168% | +0.015 [-0.037, +0.075] |
| 5 bp | smooth_ridge | 2.482 | 2.485 | 3.218% | 3.212% | -0.002 [-0.054, +0.064] |
| 5 bp | pca_ridge | 2.440 | 2.437 | 3.137% | 3.141% | +0.002 [-0.050, +0.064] |
| 5 bp | sparse_ridge | 2.463 | 2.465 | 3.219% | 3.225% | -0.002 [-0.056, +0.049] |
| 5 bp | combination | 2.451 | 2.480 | 3.204% | 3.207% | -0.029 [-0.107, +0.023] |
| 5 bp | scaled_ridge | 2.436 | 2.417 | 3.123% | 3.126% | +0.019 [-0.020, +0.070] |
| 10 bp | trailing_5d | 1.809 | 1.823 | 3.415% | 3.405% | -0.014 [-0.051, +0.020] |
| 10 bp | ridge | 2.337 | 2.384 | 3.165% | 3.167% | -0.048 [-0.103, -0.005] |
| 10 bp | smooth_ridge | 2.313 | 2.326 | 3.217% | 3.226% | -0.012 [-0.073, +0.046] |
| 10 bp | pca_ridge | 2.341 | 2.359 | 3.136% | 3.149% | -0.018 [-0.076, +0.043] |
| 10 bp | sparse_ridge | 2.411 | 2.391 | 3.213% | 3.229% | +0.021 [-0.050, +0.089] |
| 10 bp | combination | 2.370 | 2.363 | 3.192% | 3.208% | +0.006 [-0.044, +0.060] |
| 10 bp | scaled_ridge | 2.352 | 2.358 | 3.125% | 3.117% | -0.006 [-0.058, +0.048] |
| 25 bp | trailing_5d | 1.179 | 1.183 | 3.439% | 3.445% | -0.004 [-0.027, +0.018] |
| 25 bp | ridge | 2.258 | 2.259 | 3.197% | 3.211% | -0.001 [-0.050, +0.039] |
| 25 bp | smooth_ridge | 2.139 | 2.154 | 3.210% | 3.215% | -0.015 [-0.059, +0.027] |
| 25 bp | pca_ridge | 2.220 | 2.240 | 3.169% | 3.173% | -0.020 [-0.071, +0.023] |
| 25 bp | sparse_ridge | 2.243 | 2.270 | 3.216% | 3.212% | -0.027 [-0.073, +0.016] |
| 25 bp | combination | 2.245 | 2.242 | 3.231% | 3.238% | +0.004 [-0.038, +0.052] |
| 25 bp | scaled_ridge | 2.251 | 2.243 | 3.150% | 3.126% | +0.008 [-0.041, +0.061] |

All test comparisons are exploratory. Different assumed costs can change optimized weights as well as deducted trading expenses.

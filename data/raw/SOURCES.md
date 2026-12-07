# Frozen raw data

Both archives state that they were constructed using the **202609 CRSP database**. They are kept here unchanged so the project can be reproduced even if the public library revises historical data later. Source returns and RF are percentages; `src/prepare_data.py` converts them to decimals.

| File | Official source | SHA-256 |
| --- | --- | --- |
| `10_Industry_Portfolios_daily_CSV.zip` | [Kenneth French Data Library, 10 Industry Portfolios (Daily)](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_daily_CSV.zip) | `4c79bad80b6f4eee9d08e649ce223d1c51aadd65043b65baca50b54981d38d25` |
| `F-F_Research_Data_Factors_daily_CSV.zip` | [Kenneth French Data Library, Fama/French 3 Factors (Daily)](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip) | `96c23b88e651cbfff3740a53f8225e59ee39893371e96385a1d8125ec2cd9c89` |

Both archives were downloaded directly from the official library into this folder on December 3, 2026. The factors archive supplies the `RF` column used for excess-return measures.

The original CSV inside each ZIP is also available in `extracted/` for inspection. The reproducible preparation script reads the frozen ZIPs directly so an extracted file cannot silently replace a source archive.

No other external dataset is required by the submitted proposal. Momentum, volatility, cross-industry features, five-day outcomes, and forecast residuals are derived from these two files. Transaction costs and next-close execution are assumptions in the proposal; there is no executable price or cost file to download from this library. Acquiring such data would change the project scope and requires choosing actual tradable instruments.

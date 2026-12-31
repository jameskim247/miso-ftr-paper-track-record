# MISO FTR · Methodology

The historical simulation covers 47 delivery months from January 2023 through November 2026.

## Auctions and settlement

November 2026 includes a provisional funding deduction of $55,595. Some input reports were republished. The daily constraint report for June 10, 2026 and the cumulative file differ. Using the daily report can change simulated bids. The exact report available at each auction has not been established.

For auctions before 2026, the simulation uses archived starting orders whose original generation could not be fully reproduced.

The model estimates partial awards and changes in clearing prices. Published prices alone do not determine available volume. For each delivery, the calculation multiplies modeled awards by the congestion settlement less auction costs, payout reductions and applicable per-unit fees. It deducts bid charges even on unfilled orders where applicable. The figures exclude corporate overhead and income on idle cash.

## Performance measures

Annualized trading P&L equals 12 times average monthly P&L. Sharpe divides that average by the sample standard deviation of monthly P&L and multiplies by the square root of 12. Months with no exposure count as zero. Drawdown measures the decline from the highest cumulative balance, starting at zero. Each annual row resets drawdown in January and reports the return earned over the months shown.

Daily amounts allocate settlement by delivery day and accrue auction costs and charges by hours or days. The timing of cash payments can differ. The largest daily drawdown was -$438,941.

## Capital and stress

Annual return on capital (ROC) divides annualized trading P&L by the unrounded modeled funding in [capital.csv](data/strategies/core/capital.csv). Actual credit requirements depend on the account.

The modeled budget of $3,300,000 covers collateral and stress reserves. A thinner-market scenario assumes tougher execution and lower positive payouts. In that scenario, annualized P&L was about $590,000 and Sharpe was 1.57.

[CSV guide](data/README.md) · [All markets](https://github.com/jameskim247/currentiq-ftr-trading)

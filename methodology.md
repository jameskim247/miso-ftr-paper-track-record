# MISO FTR | Historical methodology

Version 2026.12-r1 covers 47 calendar months through 2026-11-30. This is a separate retrospective study. The release contains no prospective order receipts. File hashes check content only.

## Trading results

A model estimates awards and the resulting auction costs. It allows partial awards and changes to prices. These are estimates of execution. The model cannot prove simultaneous network feasibility. For each delivery we multiply awards by congestion settlement less modeled auction price, the recorded payout reduction and applicable per-unit fees. We subtract recorded bid charges including those on unfilled orders. No second impact charge is added. The charges follow the frozen ledger. Any later fee, funding or settlement revision needs a new reconciliation and release. No corporate overhead or return on idle cash is included.

Calendar months with no exposure remain in the sample. Annualized trading P&L is 12 times average monthly P&L. Sharpe uses monthly sample deviation, a zero trading hurdle and the square root of 12. Monthly drawdown measures the fall from the highest cumulative month-end close, starting at zero. Annual drawdowns reset in January. Partial-year returns are unannualized. Download amounts retain extra decimals to support aggregation.

## Capital and stress

Trading ROC divides annualized trading P&L by the study's fixed modeled funding requirement, including collateral and stress reserves. It is not an actual posted balance or a credit determination. The thinner-market stress in the study models tougher execution and reduced positive payouts. Its historical annualized P&L was approximately $590,000 at Sharpe 1.57. Stress is a sensitivity, not a bound on losses.

November 2026 includes a provisional funding deduction of $55,595. Historical settlement locations may differ from those known at bid time. A revision would affect the reported results.

Daily delivery accruals use time-specific congestion components. Auction prices and charges accrue by hours or days. Funding corrections reconcile to the monthly ledger. These dates do not represent cash receipts. Daily drawdown was -$438,941.

## Record policy

The historical ledger uses a fixed modeled funding requirement of **$3,300,000**. Return on capital uses the unrounded amount in [capital.csv](data/strategies/core/capital.csv). Strategy selection incorporated this history. Replaying settlements checks arithmetic and does not demonstrate profitability in live auctions.

Only this version is eligible for future observations. A prospective result requires a timely commitment for the same decision rule, independently verified inputs, a matching order digest and a reconciled delivery ledger. A missed decision stays missing. Any revised settlement needs a dated correction. [Commitments](commitments.csv) has only its header until publishable evidence exists.

[Data guide](data/README.md) · [All markets](https://github.com/jameskim247/currentiq-ftr-trading)

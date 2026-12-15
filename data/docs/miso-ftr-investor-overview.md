# CurrentIQ | MISO FTR Trading

**Systematic electricity-market trading research for capital and execution partners.**

[Investor brief (PDF)](../../data/docs/currentiq-miso-ftr-investor-brief.pdf) · [Record](../../README.md)

## Provisional estimates · October–November 2026

| Delivery | Status | Original estimate | Reconciled P&L | Revision |
|---|---|---:|---:|---:|
| October 2026 | **PROVISIONAL** | $141,981.57 | — | — |
| November 2026 | **PROVISIONAL** | −$396,154.18 | — | — |

These hypothetical estimates can change. The ledger, total P&L, Sharpe and drawdown include provisional months. Reconciled P&L is a simulation using published inputs. No live trades occurred.

The December 15 estimates used published auction prices and assumed full fills on qualifying bids. Reconciliation uses delayed bid and offer data, including carryover from October. [Monthly reconciliation CSV](../../data/core/provisional.csv)

## Performance

January 2023 – November 2026 · 47 delivery months · Simulated results in USD

| Net P&L | Annualized Sharpe | Maximum daily drawdown |
|---:|---:|---:|
| **$2,945,528** | **1.969** | **-$398,005** |

## Cumulative P&L and drawdown

![Daily cumulative P&L and drawdown](../../data/docs/assets/performance.svg)

## Annual results

| Period | Net P&L | Sharpe | Maximum daily drawdown |
|---|---:|---:|---:|
| 2023 | $989,008 | 3.030 | -$72,878 |
| 2024 | $516,830 | 1.825 | -$195,265 |
| 2025 | $606,902 | 2.664 | -$144,307 |
| 2026 to Nov | $832,788 | 1.449 | -$398,005 |
| Total | $2,945,528 | 1.969 | -$398,005 |

## Risk

The worst day was November 11, 2026 (-$78,718). The weakest month was November 2026 (-$396,154). [Annual risk breakdown](../../data/risk/stress.csv)

P&L includes modeled fees and settlement adjustments. Financing, price impact and overhead are excluded.

## Coverage and assumptions

Through November 2026 these are retrospective simulations. Historical eligibility and fills are estimates. The simulation uses published purchase prices and limits quantities using a reconstruction of other bids. A real account could have received different awards and prices. The strategy was developed using this history.

Daily net includes hourly congestion payments, funding adjustments, modeled fees and a daily share of each purchase or credit. The opening month includes earlier purchases. January 2024 includes only positions bought in the prompt auction. The earlier simulation ended at December 2023 and omitted purchases for the following month. March 2026 includes only positions bought in the previous auction. Bids without a published price receive no award. Some settlement factors are estimates. The reconciliation table identifies pending auction inputs. Row hashes check integrity. They cannot establish when a historical choice was made.

## How to read the figures

Sharpe uses mean monthly net P&L divided by its sample standard deviation, annualized with √12. Drawdown measures the decline from the previous cumulative P&L peak. Annual rows reset each January. The daily ledger groups Financial Transmission Rights by delivery date. Weekly and monthly results sum those same daily amounts. Reported periods include scheduled idle days.

## Data

[Daily](../../data/core/daily.csv) · [Weekly](../../data/core/weekly.csv) · [Monthly](../../data/core/monthly.csv) · [Summary](../../data/core/summary.csv)

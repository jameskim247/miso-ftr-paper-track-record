# CurrentIQ · MISO FTR Trading

The simulation compares auction prices with congestion payouts after funding adjustments.

**Simulated results · January 1, 2023 – November 30, 2026 · 47 months**

Results include modeled auction execution and settlement charges.

**November 2026 funding is provisional.** The model deducts an estimated $55,595.

[One-page brief](investor-brief.pdf) · [Records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-ftr-trading)

## Results

| Record | P&L / year | Sharpe | ROC | Max drawdown | Worst month | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Monthly](data/strategies/core/monthly.csv)** | $883,665 | 2.05 | 26.78% | -12.99% | -$428,618 | 35 / 47 |

P&L, Sharpe and return on capital (ROC) are annualized. The largest month-end drawdown was -$428,618 on $3,300,000 of modeled funding.

![Cumulative simulated P&L and month-end drawdown](assets/performance.png)

## Trading P&L by year

| Record | 2023 | 2024 | 2025 | 2026 to Nov | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Simulation | $1,156,753 | $781,942 | $488,516 | $1,033,811 | $3,461,022 |

Each year shows the actual period covered. The 2026 column is a partial year.

[Monthly](data/strategies/core/monthly.csv) · [Annual](data/strategies/core/annual.csv) · [Capital](data/strategies/core/capital.csv) · [Daily](data/strategies/core/daily.csv) · [Weekly](data/strategies/core/weekly.csv)

[Contact CurrentIQ](mailto:info@currentiq.app) · [CurrentIQ](https://currentiq.app/)

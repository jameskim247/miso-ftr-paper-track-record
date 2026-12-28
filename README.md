# CurrentIQ · MISO FTR Trading

The strategy targets differences between auction valuations and congestion payouts after funding adjustments.

**Simulated results · January 1, 2023 – November 30, 2026 · 47 months**  
After modeled auction execution and settlement charges. We selected this strategy after reviewing the historical period.

**November 2026 funding is provisional.** The model deducts an estimated $55,595.

[One-page brief](investor-brief.pdf) · [Records and CSV guide](data/README.md) · [Methodology](methodology.md) · [All markets](https://github.com/jameskim247/currentiq-ftr-trading)

**Record change · December 27, 2026.** This simulation replaces the [previous report](https://github.com/jameskim247/miso-ftr-paper-track-record/tree/f9d601f536ba17150e5a5d1293de2f2108ba5a69). Its results stand alone. Earlier figures and paper decisions are excluded.

Results are sensitive to the execution assumption. Historical settlement mappings do not establish the eligibility of future auction locations.

## Results

| Strategy | P&L / year | Sharpe | ROC | Max drawdown | Worst month | Positive months |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **[Core](data/strategies/core/monthly.csv)** | $883,665 | 2.05 | 26.78% | -12.99% | -$428,618 | 35 / 47 |

P&L, Sharpe and return on capital (ROC) are annualized. The largest month-end drawdown was -$428,618 on $3,300,000 of modeled funding. Intramonth losses can be larger.

![Cumulative simulated P&L and month-end drawdown](assets/performance.png)

## Trading P&L by year

| Strategy | 2023 | 2024 | 2025 | 2026 to Nov | Total |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Core | $1,156,753 | $781,942 | $488,516 | $1,033,811 | $3,461,022 |

Each year shows the actual period covered. The 2026 column is a partial year.

[Monthly](data/strategies/core/monthly.csv) · [Annual](data/strategies/core/annual.csv) · [Capital](data/strategies/core/capital.csv) · [Daily](data/strategies/core/daily.csv) · [Weekly](data/strategies/core/weekly.csv)

## Risks and coverage

November 2026 includes a provisional funding deduction of $55,595. Historical settlement locations may differ from those known at bid time. A revision would affect the reported results.

Historical simulations cannot establish executable volume or future returns. Only independently verified observations from this same strategy may extend the record. No prospective results are included.

[Contact CurrentIQ](mailto:info@currentiq.app) · [CurrentIQ](https://currentiq.app/)

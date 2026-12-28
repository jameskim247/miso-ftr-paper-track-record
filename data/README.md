# MISO FTR · CSV guide

[Results](../README.md) · [Methodology](../methodology.md) · [Investor brief](../investor-brief.pdf)

## Files

- [Monthly](strategies/core/monthly.csv) contains one row per delivery month. Amounts are in US dollars.
- [Annual](strategies/core/annual.csv) groups the same observations by calendar year, including partial years.
- [Performance](strategies/core/performance.csv) reports total and annualized results over the period.
- [Capital](strategies/core/capital.csv) gives modeled funding and returns as decimal fractions.
- [Daily](strategies/core/daily.csv) and [weekly](strategies/core/weekly.csv) show delivery accruals. Use the delivery month of each date to find its decision reference. A week can span two months.

## Monthly fields

| Field | Meaning |
| :--- | :--- |
| `delivery_month` | Calendar month of delivery. |
| `net_pnl_usd` | Net trading profit or loss for the month. |
| `cumulative_usd` | Total net trading profit or loss through month-end. |
| `month_end_drawdown_usd` | Change from the highest cumulative month-end balance, starting at zero. |
| `status` | Basis of the result. A provisional funding label identifies an estimated deduction. |
| `start`, `end` | First and last calendar dates included. |
| `decision_id` | Stable SHA-256 reference to the archived orders for this delivery month. |

One reference covers all contributing auctions and rounds, including unfilled orders. A month with no orders has a reference to an empty list. The reference excludes prices determined at clearing, awards and settlement amounts. It identifies the orders without establishing when they were recorded.

Run `python3 -IB scripts/verify.py` from the repository root to check the file contents, reference format and reported metrics. Matching a reference to its orders requires access to the private archive.

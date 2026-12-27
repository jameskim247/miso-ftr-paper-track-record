# MISO FTR · Data guide

All amounts use US dollars. Returns are decimal fractions. Negative drawdowns measure declines from the running high.

- [Monthly](strategies/core/monthly.csv) is the authoritative simulation by delivery month. An empty proof field indicates historical reconstruction.
- [Annual](strategies/core/annual.csv) includes partial years and resets the drawdown calculation each January.
- [Performance](strategies/core/performance.csv) reports full-period and annualized metrics.
- [Capital](strategies/core/capital.csv) records modeled funding and the denominator used for returns.
- [Daily](strategies/core/daily.csv) shows reconstructed delivery accruals. [Weekly](strategies/core/weekly.csv) groups them by ISO week and clips boundary weeks to the observed dates.

November 2026 includes a provisional funding deduction of $55,595. Historical settlement locations may differ from those known at bid time. A revision would affect the reported results.

[Methodology](../methodology.md) · [Commitments](../commitments.csv) · [File checksums](../release.json)

Run `python3 -IB scripts/verify.py` from the repository root to check the downloaded files and recalculate the results.

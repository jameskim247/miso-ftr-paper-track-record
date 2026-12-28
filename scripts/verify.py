"""Check the public delivery ledger and the files it summarizes. Python 3.10 or later."""
import csv
import datetime as dt
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

PRODUCT = "MISO FTR"
CONTENT = "b46cf16a81221088a4a68fcea5c5e3eb07c6c94809fe70807ebf81486354ba09"
PROVISIONAL = ('2026-11',)
PAPER_MONTHS = ()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def money(s):
    v = Decimal(s)
    require(v.is_finite(), "nonfinite value")
    return v


def close(a, b):
    require(math.isclose(float(a), float(b), abs_tol=0.0001, rel_tol=1e-10), "amount mismatch")


def read(p):
    with p.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def drawdown(values):
    high = total = low = Decimal(0)
    for value in values:
        total += value
        high = max(high, total)
        low = min(low, total - high)
    return low


def sharpe(values):
    a = list(map(float, values))
    sd = statistics.stdev(a) if len(a) > 1 else 0
    return math.sqrt(12) * statistics.mean(a) / sd if sd else 0.0


def check_tree(root):
    files = {}
    for path in root.rglob("*"):
        key = path.relative_to(root)
        if {".git", "__pycache__"}.intersection(key.parts):
            continue
        require(not path.is_symlink(), "unexpected link")
        if path.is_file() and key.as_posix() != "scripts/verify.py":
            files[key.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    content = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf8")
    require(hashlib.sha256(content).hexdigest() == CONTENT, "file integrity check failed")


def check_table(root):
    folder = root / "data/strategies/core"
    rows = read(folder / "monthly.csv")
    years = read(folder / "annual.csv")
    cap, = read(folder / "capital.csv")
    perf, = read(folder / "performance.csv")
    capital = money(cap["modeled_funding_usd"])
    require(capital > 0 and perf["observations_per_year"] == "12", "basis")
    require(len(rows) == int(perf["months"]), "month count")
    require(list(rows[0]) == "delivery_month net_pnl_usd cumulative_usd month_end_drawdown_usd status start end decision_id".split(), "monthly fields")
    start = position = dt.date.fromisoformat(perf["start"])
    ids, amounts, groups, statuses = set(), {}, {}, {}
    total = peak = Decimal(0)
    for row in rows:
        key = row["delivery_month"]
        require(row["start"] == str(position) and position.day == 1 and key == str(position)[:7], "month sequence")
        position = (position + dt.timedelta(days=32)).replace(day=1)
        require(row["end"] == str(position - dt.timedelta(days=1)), "month end")
        code = row["decision_id"]
        require(re.fullmatch("[0-9a-f]{64}", code) and code not in ids, "decision reference")
        ids.add(code)
        expected = "paper" if key in PAPER_MONTHS else "historical_simulation"
        if key in PROVISIONAL:
            expected += "_provisional_funding"
        require(row["status"] == expected, "classification")
        statuses[key] = expected
        amounts[key] = money(row["net_pnl_usd"])
        total += amounts[key]
        peak = max(peak, total)
        close(total, row["cumulative_usd"])
        close(total - peak, row["month_end_drawdown_usd"])
        groups.setdefault(key[:4], []).append(row)
    require(set(PROVISIONAL).union(PAPER_MONTHS) <= amounts.keys(), "coverage")
    require(perf["start"] == cap["start"] and rows[-1]["end"] == perf["end"] == cap["end"], "dates")
    annual = total * 12 / len(rows)
    values = list(amounts.values())
    close(total, perf["total_usd"])
    close(annual, perf["annualized_usd"])
    close(sharpe(values), perf["annualized_sharpe"])
    close(drawdown(values), perf["month_end_drawdown_usd"])
    close(drawdown(values) / capital, cap["month_end_drawdown_fraction"])
    for record in (perf, cap):
        close(annual / capital, record["annual_roc"])
    require([r["year"] for r in years] == list(groups), "year sequence")
    for row in years:
        parts = groups[row["year"]]
        vals = [amounts[r["delivery_month"]] for r in parts]
        require(row["start"] == parts[0]["start"] and row["end"] == parts[-1]["end"], "year dates")
        require(len(vals) == int(row["months"]), "year count")
        close(sum(vals), row["net_pnl_usd"])
        close(sharpe(vals), row["annualized_sharpe"])
        close(drawdown(vals), row["month_end_drawdown_usd"])
        close(sum(vals) / capital, row["period_roc"])
    if perf["daily_drawdown_usd"]:
        days = read(folder / "daily.csv")
        require(len(days) == (position - start).days, "daily coverage")
        by_month, by_week, history = {}, {}, []
        total = peak = Decimal(0)
        for i, row in enumerate(days):
            d = start + dt.timedelta(days=i)
            key = str(d)[:7]
            require(row["date"] == str(d) and row["status"] == statuses[key], "daily coverage")
            amount = money(row["net_pnl_usd"])
            history.append(amount)
            total += amount
            peak = max(peak, total)
            close(total, row["cumulative_usd"])
            close(total - peak, row["drawdown_usd"])
            by_month[key] = by_month.get(key, Decimal(0)) + amount
            by_week.setdefault(d.isocalendar()[:2], []).append(row)
        close(drawdown(history), perf["daily_drawdown_usd"])
        for k, value in by_month.items():
            close(amounts[k], value)
        weeks = read(folder / "weekly.csv")
        require(len(weeks) == len(by_week), "week count")
        for week, parts in zip(weeks, by_week.values()):
            require(week["start"] == parts[0]["date"] and week["end"] == parts[-1]["date"], "week dates")
            require(int(week["days"]) == len(parts), "week length")
            close(sum(money(t["net_pnl_usd"]) for t in parts), week["net_pnl_usd"])
    else:
        require(not any((folder / f).exists() for f in ("daily.csv", "weekly.csv")), "unexpected frequency")
    text = (root / "README.md").read_text(encoding="utf8")
    for value in (f"\u0024{annual:,.0f}", f"{sharpe(values):.2f}", f"{annual / capital:.2%}"):
        require(value in text, "display mismatch")
    return len(ids)


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1]
    check_tree(folder)
    print(PRODUCT, check_table(folder), "delivery months verified")

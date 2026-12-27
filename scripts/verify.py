"""Recalculate the current simulation from the delivery ledger. Python 3.10+."""
import csv,datetime as dt,hashlib,json,math,statistics
from pathlib import Path

def check(ok,msg):
    if not ok:raise ValueError(msg)

def close(x,y):
    check(math.isclose(float(x),float(y),rel_tol=1e-9,abs_tol=0.0001),'amount mismatch')

def records(p):
    with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def dd(values):
    z=h=d=0
    for x in values:
        z+=x
        h=max(h,z)
        d=min(d,z-h)
    return d

def sr(values):
    return statistics.mean(values)*math.sqrt(12)/statistics.stdev(values)

def verify(root):
    spec=json.loads((root/'release.json').read_bytes())
    files=spec['files']
    check(spec['basis']=='historical_simulation' and spec['release']=='2026.12-r1','unexpected release')
    for p,h in files.items():
        path=root/p
        check(path.resolve().is_relative_to(root) and not path.is_symlink(),'unexpected path')
        check(hashlib.sha256(path.read_bytes()).hexdigest()==h,'checksum '+p)
    paths={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts}
    check(paths==set(files)|{'release.json'},'unexpected release files')
    folder=root/'data/strategies/core'
    m=records(folder/'monthly.csv')
    a=records(folder/'annual.csv')
    cap=float(records(folder/'capital.csv')[0]['modeled_funding_usd'])
    p,=records(folder/'performance.csv')
    check(len(m)==spec['months']==int(p['months']),'coverage')
    values=[]
    start=dt.date.fromisoformat(p['start'])
    pos=start
    for r in m:
        check(r['start']==pos.isoformat() and r['delivery_month']==str(pos)[:7],'month sequence')
        pos=(pos+dt.timedelta(days=32)).replace(day=1)
        check(r['end']==str(pos-dt.timedelta(days=1)),'end')
        check(r['status']==('historical_simulation_provisional_funding' if r['delivery_month'] in spec['provisional_funding_months'] else 'historical_simulation'),'classification')
        check(not r['proof_id'] and r['release']==spec['release'],'simulation proof')
        values.append(float(r['net_pnl_usd']))
        close(sum(values),r['cumulative_usd'])
        close(sum(values)-max([0]+list(__import__('itertools').accumulate(values))),r['month_end_drawdown_usd'])
    check(m[-1]['end']==p['end']==spec['end'],'period')
    yr=statistics.mean(values)*12
    close(yr,p['annualized_usd']);close(sum(values),p['total_usd'])
    close(sr(values),p['annualized_sharpe']);close(dd(values),p['month_end_drawdown_usd'])
    close(yr/cap,p['annual_roc'])
    check(len(a)==4 and [r['year'] for r in a]==['2023','2024','2025','2026'],'years')
    for r in a:
        v=[x for x,q in zip(values,m) if q['start'][:4]==r['year']]
        close(len(v),r['months']);close(sum(v),r['net_pnl_usd']);close(sr(v),r['annualized_sharpe'])
        close(dd(v),r['month_end_drawdown_usd']);close(sum(v)/cap,r['period_roc'])
    if spec['daily']:
        days=records(folder/'daily.csv')
        check(len(days)==(pos-start).days,'daily coverage')
        months={};weeks={};z=h=0;v=[]
        for i,r in enumerate(days):
            day=start+dt.timedelta(days=i)
            check(str(day)==r['date'] and not r['proof_id'],'daily sequence')
            x=float(r['net_pnl_usd']);v.append(x)
            z+=x;h=max(h,z)
            close(z,r['cumulative_usd']);close(z-h,r['drawdown_usd'])
            for d,key in ((months,str(day)[:7]),(weeks,day.isocalendar()[:2])):d[key]=d.get(key,0)+x
        for x,y in zip(months.values(),values):close(x,y)
        w=records(folder/'weekly.csv')
        close(len(w),len(weeks))
        for x,y in zip(weeks.values(),w):close(x,y['net_pnl_usd'])
        close(dd(v),p['daily_drawdown_usd'])
    else:check(not p['daily_drawdown_usd'] and not (folder/'daily.csv').exists(),'daily coverage')
    check(records(root/'commitments.csv')==[],'unexpected forward evidence')
    md=(root/'README.md').read_text(encoding='utf8')
    for value in [f'${yr:,.0f}',f'{sr(values):.2f}',f'{yr/cap:.2%}']:check(value in md,'summary mismatch '+value)
    print(spec['product'],len(values),'months verified',round(yr),round(sr(values),3),round(100*yr/cap,3))

if __name__=='__main__':verify(Path(__file__).resolve().parents[1])

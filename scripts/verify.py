"""Public reporting from daily net amounts. Python 3.11+ and OpenSSL."""
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
from statistics import stdev
from hashlib import sha256
import csv,io,json,math,re,shutil,subprocess,sys,zlib
from xml.sax.saxutils import escape

MARKET='MISO'
PRODUCT='FTR'
NAME='Financial Transmission Rights'
BASIS='P&L includes modeled fees and settlement adjustments. Financing, price impact and overhead are excluded.'
TAG=MARKET.lower()+'-'+PRODUCT.lower()
ROOT=Path(__file__).resolve().parents[1]
D='data/docs/'
BRIEF=D+'currentiq-'+TAG+'-investor-brief.pdf'
OVERVIEW=D+TAG+'-investor-overview.md'
GRAPH=D+'assets/performance.svg'
DAY=timedelta(days=1)
def digest(b):return sha256(b).hexdigest()
def usd(n):return ('-$' if n<0 else '$')+format(abs(n)/1e6,',.0f')
def num(n):return format(n//1000000,'.0f')+'.000000' if n%1000000==0 else ('-' if n<0 else '')+str(abs(n)//1000000)+'.'+str(abs(n)%1000000).zfill(6)
def table(rows):
    output=io.StringIO()
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow([*rows[0],'proof_id'])
    for row in rows:
        checksum=digest(json.dumps(row,sort_keys=True,separators=(',',':')).encode())
        writer.writerow([*row.values(),checksum])
    return output.getvalue().encode()
def group(series,fn):
    out=defaultdict(dict)
    for k,v in series.items():out[fn(k)][k]=v
    return list(out.values())
def trail(series):
    c=h=0
    for k,v in series.items():
        c+=v;h=max(h,c)
        yield k,v,c,c-h
def stats(a):
    p=[sum(g.values()) for g in group(a,lambda k:(k.year,k.month))]
    sr=math.sqrt(12)*sum(p)/len(p)/stdev(p) if len(p)>1 and stdev(p)>0 else 0
    return sum(p),sr,min(t[-1] for t in trail(a))
def roll(a):
    return dict(period_start=str(min(a)),period_end=str(max(a)),pnl=num(sum(a.values())),max_pnl_drawdown=num(stats(a)[2]))
def annual(a,key):
    r=roll(a)
    return dict(year=key,**r,sharpe=format(stats(a)[1],'.3f'))
def sources(root=ROOT):
    from decimal import Decimal
    with (root/'data/core/daily.csv').open(encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f))
    a={date.fromisoformat(r['date']):int(Decimal(r['pnl'])*1000000) for r in rows if r['pnl']}
    if len(a)!=sum(bool(r['pnl']) for r in rows):raise ValueError('Repeated day')
    return a
navy='142F45';teal='007C74';red='BA4933';slate='456378';line='D6E2E6'
class Canvas:
    def __init__(self):self.ops=[]
    def rule(self,x,y,x2,y2,col=line,width=.7):self.path([(x,y),(x2,y2)],col,width)
    def path(self,points,col,width=1):self.ops.append(('path',points,col,width))
    def text(self,x,y,label,size=10,bold=False,col=navy):
        self.ops.append(('text',x,y,label,size,bold,col))
    def svg(self):
        h=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 237" width="1120" height="474" role="img" aria-label="Cumulative modeled profit and drawdown in dollars">','<rect width="560" height="237" fill="white"/>']
        for op in self.ops:
            if op[0]=='path':
                _,pts,c,w=op
                data=' '.join('%.2f,%.2f'%p for p in pts)
                h.append(f'<polyline fill="none" stroke="#{c}" stroke-width="{w}" stroke-linejoin="round" points="{data}"/>')
            else:
                _,x,y,t,size,b,c=op
                h.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{700 if b else 400}" fill="#{c}">{escape(t)}</text>')
        return ('\n'.join(h)+'\n</svg>\n').encode()
    def page(self):
        def rgb(h):return ' '.join('%.4f'%(n/255) for n in bytes.fromhex(h))
        data=['1 J 1 j']
        for op in self.ops:
            if op[0]=='path':
                _,pts,c,w=op
                data.append(rgb(c)+f' RG {w} w')
                data.append(' '.join('%.2f %.2f %s'%(x,792-y,'l' if i else 'm') for i,(x,y) in enumerate(pts))+' S')
            else:
                _,x,y,t,size,b,c=op
                data.append(f'BT {rgb(c)} rg /F{int(b)+1} {size} Tf {x} {792-y} Td <{t.encode("cp1252").hex()}> Tj ET')
        payload=('\n'.join(data)+'\n').encode()
        objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
              b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>',
              b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
              b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
              b'<< /Length %d >>\nstream\n'%len(payload)+payload+b'\nendstream']
        pdf=b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n';offsets=[]
        for i,obj in enumerate(objs,1):
            offsets.append(len(pdf));pdf+=b'%d 0 obj\n'%i+obj+b'\nendobj\n'
        start=len(pdf)
        return pdf+b'xref\n0 7\n0000000000 65535 f \n'+b''.join(b'%010d 00000 n \n'%k for k in offsets)+b'trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%start
def graph(a,cv,dx=0,dy=0,pending=()):
    seq=list(trail(a))
    def x(i):return dx+63+481*i/(len(seq)-1)
    def text(u,v,*args):cv.text(dx+u,dy+v,*args)
    if pending:
        text(272,20,pending_label(pending),9,True,'995000')
    for k,top,height,color,title in [(2,32,91,teal,'Cumulative P&L'),(3,156,54,red,'Drawdown')]:
        text(13,top-12,title,10,True)
        v=[r[k]/1e6 for r in seq]
        mx=max(max(v),0);mn=min(min(v),0)
        if k==2:
            step=math.ceil(mx/3e6)*1e6 or 1
            mx=3*step
            ticks=[mx,2*step,step,0]
            mn=min(mn,-.01*mx)
        else:
            mn=math.floor(mn/50000)*50000 or -1
            ticks=[0,mn/2,mn]
        def y(n):return dy+top+height*(mx-n)/(mx-mn)
        for num0 in ticks:
            label='$0' if not num0 else ('$%.0fM'%(num0/1e6) if k==2 else '-$%gK'%(-num0/1000))
            cv.text(dx+16,y(num0)+3,label,8,False,slate)
            cv.rule(x(0),y(num0),x(len(v)-1),y(num0))
        if pending:
            split=next(i for i,row in enumerate(seq) if str(row[0])[:7] in pending)
            cv.rule(x(split),dy+top,x(split),dy+top+height,'995000',1)
        mark=0
        for i in range(1,len(seq)+1):
            if i==len(seq) or seq[i][0]-seq[i-1][0]!=DAY:
                cv.path([(x(j),y(v[j])) for j in range(mark,i)],color,1.25 if k==2 else .8)
                mark=i
    for i,(d,*_) in enumerate(seq):
        if d.month==d.day==1 and i<len(seq)-115:text(x(i)-dx-9,226,str(d.year),8,False,slate)
    text(506,226,seq[-1][0].strftime('%b %Y'),8,False,slate)
AUTUMN = ('2026-10','2026-11')
ESTIMATE_HASHES = {'2026-10': '9fdb028a2b705ee1e4ec21d00efa3f1080c5f086a9225275ed49f869765595bf', '2026-11': 'd28fab577b6dc45a45953576046700c5d3c115f298d53d26d54fcfb2631b85e5'}

def pending_months(root):
    with (root/'data/core/provisional.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    if [x['delivery_month'] for x in rows] != list(AUTUMN):
        raise ValueError('Invalid reconciliation periods')
    return tuple(x['delivery_month'] for x in rows if x['status']=='PROVISIONAL')

def confirmed(ledger, pending):
    import hashlib
    if tuple(pending) not in (AUTUMN, AUTUMN[1:], ()):
        raise ValueError('Unexpected provisional sequence')
    for key in AUTUMN:
        daily = {str(d):v for d,v in ledger.items() if str(d)[:7]==key}
        if len(daily)!=(31 if key=='2026-10' else 30):
            raise ValueError('Missing autumn days')
        if key in pending and hashlib.sha256(json.dumps(daily,sort_keys=True).encode()).hexdigest()!=ESTIMATE_HASHES[key]:
            raise ValueError('Provisional daily values changed')
    return {d:v for d,v in ledger.items() if str(d)[:7] not in pending}

def label_csv(raw, pending):
    import io,hashlib
    reader=csv.DictReader(io.StringIO(raw.decode()))
    out=io.StringIO()
    fields=[k for k in reader.fieldnames if k not in ('status','proof_id')]
    w=csv.writer(out,lineterminator='\n')
    w.writerow(fields+['status','proof_id'])
    for row in reader:
        record={k:row[k] for k in fields}
        start=row.get('date',row.get('period_start',row.get('year','')+'-01'))[:7]
        end=row.get('date',row.get('period_end',row.get('year','')+'-12'))[:7]
        status='SIMULATED'
        if any(start<=m<=end for m in pending):
            status='PROVISIONAL' if start==end else 'INCLUDES_PROVISIONAL'
        elif start==end and start in AUTUMN:
            status='RECONCILED'
        record['status']=status
        proof=hashlib.sha256(json.dumps(record,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        w.writerow([*record.values(),proof])
    return out.getvalue().encode()

def pending_label(pending):
    return ('PROVISIONAL  /  '+('Oct and Nov 2026' if len(pending)==2 else 'Nov 2026')+' included in results') if pending else ''

def autumn_report(ledger, prefix=''):
    """Only complete ledger months can replace the dated estimates. Integer microdollars."""
    import calendar
    from decimal import Decimal
    estimates = {10: 141981571972, 11: -396154179033}
    fmt = lambda n: format(Decimal(n) / 1000000, '.6f')
    money = lambda n: ('−' if n < 0 else '') + '$' + format(abs(Decimal(n)) / 1000000, ',.2f')
    lines = ['delivery_month,status,estimate_as_of,original_estimate_usd,reconciled_simulation_usd,revision_usd']
    table = ['| Delivery | Status | Original estimate | Reconciled P&L | Revision |',
             '|---|---|---:|---:|---:|']
    pending = False
    for month, original in estimates.items():
        key = date(2026, month, 1)
        dates = [key.replace(day=i+1) for i in range(calendar.monthrange(2026, month)[1])]
        daily = [ledger[d] for d in dates if d in ledger]
        if daily and (len(daily) != len(dates) or pending):
            raise ValueError('Incomplete or out-of-order autumn ledger')
        pending = not daily
        status = 'PROVISIONAL' if pending else 'RECONCILED'
        amounts = [original, None, None] if pending else [original, sum(daily), sum(daily)-original]
        lines.append(','.join([str(key)[:7], status, '2026-12-15'] + [fmt(x) if x is not None else '' for x in amounts]))
        table.append('| ' + ' | '.join([key.strftime('%B %Y'), '**'+status+'**'] + [money(x) if x is not None else '—' for x in amounts]) + ' |')
    title = 'Provisional estimates' if pending else 'Reconciled estimates'
    note = ('These hypothetical estimates can change. The ledger, total P&L, Sharpe and drawdown include provisional months. ' if pending else 'Both months are included in the ledger and performance figures. ')
    note += 'Reconciled P&L is a simulation using published inputs. No live trades occurred.'
    text = '## ' + title + ' · October–November 2026\n\n' + '\n'.join(table)
    text += '\n\n' + note + '\n\nThe December 15 estimates used published auction prices and assumed full fills on qualifying bids. Reconciliation uses delayed bid and offer data, including carryover from October. [Monthly reconciliation CSV](' + prefix + 'data/core/provisional.csv)'
    return ('\n'.join(lines)+'\n').encode(), text

def build(a, pending):
    settled=confirmed(a,pending)
    if not a or min(a)!=date(2023,1,1) or list(a)!=sorted(a) or (max(a)+DAY).day!=1:raise ValueError('Invalid calendar')
    dates=[min(a)+i*DAY for i in range((max(a)-min(a)).days+1)]
    missing=set(dates)-set(a)
    if any(d<date(2026,10,1) for d in missing):raise ValueError('Historical coverage changed')
    if {(d.year,d.month) for d in missing}&{(d.year,d.month) for d in a}:raise ValueError('Partial month')
    months=group(a,lambda d:(d.year,d.month))
    years=group(a,lambda d:d.year)
    weeks=group(a,lambda d:d.isocalendar()[:2])
    daily=[dict(date=str(d),pnl=num(p),cumulative_pnl=num(c),pnl_drawdown=num(dd)) for d,p,c,dd in trail(a)]
    summaries=[annual(g,str(min(g).year)) for g in years]+[annual(a,'Total')]
    cases=[]
    for g in years:
        day=min(g,key=g.get)
        month=min(group(g,lambda d:d.month),key=lambda v:sum(v.values()))
        cases.append(dict(year=str(day.year),worst_day=str(day),worst_day_pnl=num(g[day]),worst_month=min(month).strftime('%Y-%m'),worst_month_pnl=num(sum(month.values())),max_pnl_drawdown=num(stats(g)[2])))
    files={'data/core/daily.csv':table(daily),'data/core/weekly.csv':table(list(map(roll,weeks))),
        'data/core/monthly.csv':table(list(map(roll,months))),'data/core/summary.csv':table(summaries),'data/risk/stress.csv':table(cases)}
    if missing:
        bydate={row['date']:row for row in daily}
        files['data/core/daily.csv']=table([bydate.get(str(d),dict(date=str(d),pnl='',cumulative_pnl='',pnl_drawdown='')) for d in dates])
        for level,fn in [('monthly',lambda d:(d.year,d.month)),('weekly',lambda d:d.isocalendar()[:2])]:
            rows=[]
            for g in group(dict.fromkeys(dates),fn):
                avail={d:a[d] for d in g if d in a}
                rows.append(roll(avail) if avail else dict(period_start=str(min(g)),period_end=str(max(g)),pnl='',max_pnl_drawdown=''))
            files['data/core/'+level+'.csv']=table(rows)
    for name in list(files):
        files[name]=label_csv(files[name],pending)
    chart=Canvas();graph(a,chart,pending=pending);files[GRAPH]=chart.svg()
    total,sr,dd=stats(a);end=max(a);period='January 2023 – '+end.strftime('%B %Y')
    high=min(a,key=a.get);bad=min(months,key=lambda v:sum(v.values()))
    yearrows=[(str(min(g).year)+((' to '+end.strftime('%b')) if max(g)==end and end.month<12 else ''),*stats(g)) for g in years]
    yearrows.append(('Total',total,sr,dd))
    intro='**Systematic electricity-market trading research for capital and execution partners.**'
    title='CurrentIQ | '+MARKET+' '+PRODUCT+' Trading'
    terms='Sharpe uses mean monthly net P&L divided by its sample standard deviation, annualized with √12.'
    definition='Drawdown measures the decline from the previous cumulative P&L peak. Annual rows reset each January.'
    headline=f'{period} · {len(months)} delivery months · Simulated results in USD'
    metrics=f'| Net P&L | Annualized Sharpe | Maximum daily drawdown |\n|---:|---:|---:|\n| **{usd(total)}** | **{sr:.3f}** | **{usd(dd)}** |'
    annual_table='| Period | Net P&L | Sharpe | Maximum daily drawdown |\n|---|---:|---:|---:|\n'+'\n'.join(f'| {yr} | {usd(p)} | {sh:.3f} | {usd(loss)} |' for yr,p,sh,loss in yearrows)
    risk=f'The worst day was {high.strftime("%B %d, %Y")} ({usd(a[high])}). The weakest month was {min(bad).strftime("%B %Y")} ({usd(sum(bad.values()))}).'
    for page in ['README.md',OVERVIEW]:
        home=page=='README.md'
        rel='' if home else '../../'
        links=f'[Investor brief (PDF)]({rel+BRIEF}) · '+(f'[Investor overview]({OVERVIEW})' if home else '[Record](../../README.md)')
        heading='# '+title+'\n\n'+intro+'\n\n'+links+'\n\n'
        record='## Performance\n\n'+headline+'\n\n'+metrics+'\n\n## Cumulative P&L and drawdown\n\n![Daily cumulative P&L and drawdown]('+rel+GRAPH+')\n\n## Annual results\n\n'+annual_table
        foot='## Risk\n\n'+risk+' [Annual risk breakdown]('+rel+'data/risk/stress.csv)\n\n'+BASIS
        if missing:foot+=' Blank calendar months are excluded from performance calculations.'
        cutoff=next(d.strftime('%B %Y') for d in (date(2026,11,1),date(2026,10,1),date(2026,9,1)) if d in a)
        foot+='\n\n## Coverage and assumptions\n\nThrough '+cutoff+' these are retrospective simulations. Historical eligibility and fills are estimates. The simulation uses published purchase prices and limits quantities using a reconstruction of other bids. A real account could have received different awards and prices. The strategy was developed using this history.'
        foot+='\n\nDaily net includes hourly congestion payments, funding adjustments, modeled fees and a daily share of each purchase or credit. The opening month includes earlier purchases. January 2024 includes only positions bought in the prompt auction. The earlier simulation ended at December 2023 and omitted purchases for the following month. March 2026 includes only positions bought in the previous auction. Bids without a published price receive no award. Some settlement factors are estimates. The reconciliation table identifies pending auction inputs. Row hashes check integrity. They cannot establish when a historical choice was made.'
        if not home:
            foot+='\n\n## How to read the figures\n\n'+terms+' '+definition+' The daily ledger groups '+NAME+' by delivery date. Weekly and monthly results sum those same daily amounts. Reported periods include scheduled idle days.'
        data=' · '.join('['+k.title()+']('+rel+'data/core/'+k+'.csv)' for k in ['daily','weekly','monthly','summary'])
        files['data/core/provisional.csv'], notice = autumn_report(settled, rel)
        files[page]=(heading+notice+'\n\n'+record+'\n\n'+foot+'\n\n## Data\n\n'+data+'\n').encode()
    cv=Canvas();t=cv.text
    t(40,39,'CurrentIQ',14,True,teal);t(442,39,'INVESTOR BRIEF    /    USD',9,True,slate);cv.rule(40,54,572,54)
    t(40,91,MARKET+' '+PRODUCT+' Trading',26,True);t(40,113,headline,10,False,slate)
    if pending:t(40,128,pending_label(pending),9,True,red)
    for u,k,v in [(40,'NET P&L',usd(total)),(237,'ANNUALIZED SHARPE',format(sr,'.3f')),(410,'MAXIMUM DAILY DRAWDOWN',usd(dd))]:
        t(u,146,k,8,True,slate);t(u,173,v,19,True,teal if u<410 else red)
    cv.rule(40,191,572,191);graph(a,cv,26,197,pending)
    t(40,454,'Annual results' if len(yearrows)<=6 else 'Latest five years and full record',14,True)
    def row(y,fields,b=False,col=navy):
        for x,v in zip([40,191,339,444],fields):t(x,y,v,10,b,col)
    row(476,['Period','Net P&L','Sharpe','Max daily drawdown'],True,slate)
    for i,(yr,p,sh,loss) in enumerate(yearrows[-6:]):
        yy=499+20*i
        cv.rule(40,yy-14,572,yy-14)
        row(yy,[yr,usd(p),format(sh,'.3f'),usd(loss)],yr=='Total',teal if yr=='Total' else navy)
    t(40,627,'Risk',14,True);t(40,645,risk,9.5)
    t(40,670,BASIS,9,False,slate)
    t(40,688,'Sharpe is mean monthly net P&L divided by its sample standard deviation, annualized using the square root of 12.',9,False,slate)
    t(40,704,'Drawdown uses daily cumulative P&L. Annual rows reset each January. Actual results can differ from the simulation.',9,False,slate)
    t(40,720,'Estimated fills and eligibility. Jan 2024 is prompt only. Mar 2026 is carry only. Settlement factors are modeled.',9,False,slate)
    cv.rule(40,736,572,736);t(40,755,'CurrentIQ     /     '+MARKET+' '+PRODUCT+'     /     '+NAME,9,True,teal)
    files[BRIEF]=cv.page()
    files['proof/records.sha256']=''.join(f'{digest(b)}  {k}\n' for k,b in sorted(files.items())).encode()
    return files
def write(root,a,pending):
    changed=[]
    for key,value in build(a,pending).items():
        path=root/key
        if not path.exists() or path.read_bytes()!=value:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(value);changed.append(path)
    return changed
def verify(root=ROOT):
    a=sources(root)
    pending=pending_months(root)
    for key,value in build(a,pending).items():
        if (root/key).read_bytes()!=value:raise ValueError('Inconsistent output '+key)
    receipts=list((root/'proof/receipts').glob('*.tsr'))
    if date(2026,11,1) in a and date(2026,10,1) not in a:raise ValueError('Missing historical month')
    if max(a)>date(2026,11,30) and not receipts:raise ValueError('Missing signed receipt')
    for f in receipts:
        if not re.fullmatch('[a-f0-9]{64}',f.stem):raise ValueError('Unexpected receipt')
        git=Path('C:/Program Files/Git')
        ca=git/'mingw64/etc/ssl/certs/ca-bundle.crt'
        trust=['-CAfile',str(ca)] if sys.platform=='win32' else ['-CApath','/etc/ssl/certs']
        subprocess.run([shutil.which('openssl') or str(git/'usr/bin/openssl.exe'),'ts','-verify','-digest',f.stem,'-in',str(f),*trust],check=True,capture_output=True)
    print('Validated',len(a),'days, all reports and',len(receipts),'signed receipts.')
if __name__=='__main__':verify()

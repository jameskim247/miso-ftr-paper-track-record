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

"""Small vector drawing backend for the investor sheet on minimal Linux hosts."""
import zlib
def HexColor(x):return ' '.join('%.4f'%(int(x[i:i+2],16)/255) for i in (1,3,5))
class BriefPathOps:
 def __init__(self):self.v=[]
 def moveTo(self,x,y):self.v.append('%.2f %.2f m'%(x,y))
 def lineTo(self,x,y):self.v.append('%.2f %.2f l'%(x,y))
def esc(s):
 return ''.join(('\\%03o'%v if v<32 or v>=127 or v in [40,41,92] else chr(v)) for v in s.encode('cp1252'))
import json
from pathlib import Path
import base64
WORDMARK=base64.b64decode(b'eNrtnWtUVVW7x09vnV7lrTTTMC4iXrh4QQTTFLQEjMQizdB4FTP1NW+Zw1IEBVMMNEklb4Go3LZAKBEKqHjPvHDEThdTyzqZ5nDYhxw1HKPRF88z2u/YhyPstdd+1lxrzQX//3g+NGyz15xzzT1/85nzmc+8exeCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIEhefXPxcmlFZd6OoplvvPXarDea2sIlaSVlFeV7qq79fAMNBUEQZEX98edvX/5Y0Xil6JOz80tPJDW1sk9fPfH1+/S/fvrlbFtoirr6w3MWLI6IjvPq1c+js++Dj3qpMfokfZ7+iv62sroGPQqCIEhOEcvqGlM210SuLOuaWuyxaOd/qLHkgvvTSh5ZWxlcfDTh1MUtBM3W0Rq//f577vbCEbHxnXx6q+Sdsj3yhP+g4TFZ728Q4hjWHjw0fNTz4ZHRbtnocRMbGs8Lbyviu7slIctYnS32CzXa2IlTyJ0np16PJkpImm5wdZ4cMYoe+sbbKYW7yr+5eLkV1EhIb2cXe/yk12hMkOS389TI5yRvfOX3Un3sg037hq6rCnHL6E++ubZPbPuf/9627UBsuu3RxTvvU4k8JRoWPvBeZVDl6Tk3f71gUfCdaTiXOHVmF78gIdRrbh29e1IHOHj4qJZClpRVPOYb4O6ju/cJO3L8U+Et9tzYCYx2INaI/UKB9rBn9+DwYVNfn0eOv5AmGjD0GXNrRL2OyjB3YbIouJteI15vZxf7ocf9lq3MlOS34xc8UPLGV34vxTXLlpU87C5c6E8arxQJafbbd65VfDZjRamnEOo1tyWFD36wd/CZy7nWAl/8hCRy0wzoAx6dfSNjxrAhCPwZY3/v5O3pHzxhyozjJ0+1DlhQjboFhVLja3QJ2xr+yAJCn6IhAvizNP4IfKXHJzOezjBi6+rdPY99tVb+pc4FyUv18/gUVkQnT5/NWA4F/gw2jdMVCWFBfY8me+zxvA3ir91jPlNmzgX+rIu/T86+mWbrYAD47oHghuqwS9fr5GSfrXx3UNgwmhWb1R8CBw6lMgB/MuPPAcHR4yYykCEtLNgTsDaIP7KuPfqU76kC/iyHvys3jhKDdFrqVGOpRe0rPpshW2wMOX0dvHqY3iWIZemrsoA/yfFnN69e/dZu2NiaYEETsB3Fu4A/NRb7YoLAGBjgzwD8HfrvjHTbo2aB7/+7gQMJxDKAj2a8LyRMbq/6IIPe9tDjfrPmvw38yY8/uxuYOHWm+mFQfljQJJCmgsCfmoZas/4D4M8S+CNvq/T45OTCB0xnn8NWlHo2fJtvLvu+uXg5ImaMiQueLRqxeNrs+cCf/Pizx5CMGZ+okoDyw8LO9Olz3gT+XFpYRNTl764Af5Lj7/ada3kHRpm44KlQkYOfv2Mi+8Ijo+XsGyp9QOBPEgKOHjdRDQEtgT+3JmBtGX/USvMXpQJ/MuPv5q8XttQOl5B9/94KLPaoa1xqCvsGDY+Rze+7JxohLSML+GtNvLAK/lR2vzaOP4E/JeBPD/z98edvcvp95hKQJuo0XZeZfY7urXzgGviTihcrs9a2GvyRefoH7ywpBf6UHf9xr7wK/EmIP2LftgOxkrPPbum2jqcvbTUMfzRRlyfWRdnIRVXYXwD+pLKe/QYpN6y18Oey+wF/ZI93D8ovKAH+ZMPfx6fnJhfcLz/77Laq3OfS9VoD2Lfxw20dvXtZaFVNYX8B+JNtE/Cfr73emvDn0aXboqXLgT9lGxo1WuMhCOBPLP7ImSKXyirss1vu/ii9zwOeaTgXEPqUwBg538ABQ56JnTRtluO2o5FxYwMHDhV4itAnIKRqby3wZwlTPhBtOfy5zPEF/NkD1Za/uwb4kwR/N3+9sGZPgMBjemm2Dtkf98k7MMpx25Ht2CsbqsPIZUspaifqQeSrkseqK/5ocq59y488svDI6OycTcpZMkorKkePm6g9d6jC/gLwJ6EDOHn67NaEP3IAU99ZBfwpW59BEVqypwJ/AvFXcmyi9i0/+obMCj+XtzaQv3bq4pYP60amFrUXchjwqx8rdWJffkHJ492DNA5u5Ou5lfKRZs4EQQ9tW42e/sEEU+BPjT393IvULG5ZWkbW2IlT/PuGC9kRDggd4uw+Bd6omzh1prs1WrgkjXqdT0CIkPgu6vMC35F2X0lNbFtldY29Keg/mq9MCsdfu8d81B+WNOC3oybdR/meqo0fbusWFGrwG6Rfh/29nPw6Tzj+Gr7N15ja5a8M1T3czVB99dZpcg+1n6zP3R+j0y+CBkYjE2I0FbmKhDAtT4+fkAT8qTH6Ky3HYZJmzGE0aVPr6N1rc94OgfjTMsodP3nqhYTJGpcgCKP76g5aCH+mnNdQ2KSQEH920ThAo4FZb5AoJhZ/5IttqonQeFVf4ZHxt+9c49WIPEHy4LQUYGnxPz69kCNbxAu5jfQNWgpQXbOf/At2AXwDBzQ/BAH8icWfw2GPiI5j+030h/+at1AS/Dn6XnD4MD32toA/IX0P+BOCPwIH4UNLPmrtu29XbhzN/riPFgISwYXHwETFjdPCvrwdAi5YpC9hr762e8xn7sJk4M8A/NmXhmJfTGATcERsvFT4szM9LCKK/ROYNG0W8KfG8edNkoE/IfjbUjtcC/vqGlOE9K6rt06/X9VfgwP40KmLmwX29tKKSvbao8r0FypFX8Veieo/ePg9h7CAP53wpzFImFytFo/LmYg/Uvmeqq49+ogFOvAnJBEo8Kcdf2cu57IPOyQX3F92YorADnbpeu2qch82AYnjAgszefps3kxeVFYH7V2drJNP7635BcCfMfgjLVq63KNLN4G5sMzF310Nkc9UcuBPyElJ4E8n/O08FC/VeuORL7NSiz145Vm+q9MX/1MuahrfO2SwTnk8jJyENw+qB/50xR9vcCDr4hfUYqSu6fgr3FXeuVsgowz+fcNPnjoj5B1RN56zYHFrxR/v9wX8acTf1VunMyv8ZDtuwD6Csbjgb5WnZgspw+p1Obz1Rt5ETo3iJyTxflmhw0Y2jeIG/nTFH2nIM7GMMtBLoVcjIf4aGs8HhA4ROKSbNW7LjD+XyX+AP+H4239+2ZLCB2U7bP7djcMZ5d48KGd/3FeIQ/pS4lRTjrIqaGt+QSef3rykIrur9gJ/huFvzPjE1oQ/Ei8ABvgTni0c+BOIv9z9MTzKZO32J89Rv55GThy5coyCpZU88l/f7TRruttipKUokQdHfhwvBD19VRbwZxj+qHitDH+8VgX+GOkX1CcCBf604I/tZAlcY3SmS9drV5Z15ZVNu1tKczCen6Vw1FeIJk2bpT0EHfiTE3/Shr6wW1Vg6EsbwZ+aC7CAPyH4O/rlal6QyYpSzws/Vevd2bbXj+EG5AzT+Oj5i1LJjxMY6S1K2TmbeGmxm2agAv70xh+vDM7ynsmAP14ZnOU9A/6E7J4Af1rw99HJabwIE7HnC5zp5DcbeYfxV5X7/HDzhPF7Nx6dfRcve0fXNiHXkhxMhaza5LQS2uzmGzggPDLablSjL766APwZgD/2GrUzWJiOP3Ys60uJU4E/Rm58Z/l/gD+B+CMviZffbG+DEf3wp1/OZlZ05yVAI3RqGb76Dx6hPcJEp+0/R1ZesvI9Vcr3R7Qo4E9X/LGzJTjLkWI6/nhR0AqzQeBPSCJQ4I+NPzZcBJ6tc70HxzqTqHH7r/7Icd6dIM6ydsgm4E9X/PGyJXTw6pGds0lO/PFS/ynMBtsU/mhYcHcnRWXeDOCPjb/z39vSbB1MPFmgRuRm8i6DIG4aTAeyZ+NfvmsFAX/64Y+doFX4hUeiYMFOuCf2wiPr4m/a7Pl9BkXokQgU+GPjr/7zFbw7Z7WQxV2xGb2hOoz9UHpH9Kas+PME/szFX139Yd71HHpcdyukN7JprnzdLe8dkYPs2NcWbvTiHBvlztLLsF/Eyqy1jCnE0KjRyocggD82/nZ/9joj7kXIsQL1+uHmCV4K0DV7et26fYn3UF7Ypww5CYE/E/GXu71QISpJy16PWfhLX5XFvsRQOXyRncDWGHPWGdgvgndtqMv8UcAfG3+2Y69w7nco9jj65Wojx2reHRAZ5d7f3TjMeyLv0JbCdaXAX+vGX35BSUR0nAf3zneXkX4G44/G6rUbNoYMeZp9c5PLw2ttDX93uTl7A0KfOtNwDvgTjj9evpc0W4fz39uMHKt55VS+2l5ZYjNWAX+WwB9Nzh3xtGosLSNr0rRZ4ZHRnbsFsjFhN/oS5XNevFE3cepMt2q0cElaQtL0/oNHdPTuqTF35ehxE/VYtbM0/khTZs5lxMAoJAIF/thE2FAdZrBXxdNHJ6cbjD+x+Z2AP0vgzyxTcyeyYfH2Qsy/b3hd/WE9XrrV8UeTHEYMDPmM5DkCf2Lxx7taXcueGk+8PcolhQ/uP78M+AP+ZDZ6Cxmrs102kYXw5xMQoiZpc9vEH4kXAxP7YkKL3jTwZzD+6K8MHqt5d1IAf8Bf62CfhfCnkn1tGX+8GJgOXj3WrP8A+AP+gD/grxXgj0iRu71QZRNZAn/B4cOqa/br+tJbAf7YMTChw0Y23yAG/oA/4A/4s9DQ+vdO3tFjXlII57Mc/jw6+yYkTXcr+V5bxh8vBqZ9Z9/5i1KBP+AP+AP+rIg/Al/gwKHrN33obhNJiz+q0aDhMYyA5zaOP14MjF/wwHtiioA/4A/4A/4kH1ofecI/Ijouv6CE10QS4q+TT+/R4yaqScsM/LXYVxkxMM0TgQJ/wJ8k+DPgugfgz7re38Oe3XuHDJ76+jyXhwKs4v118OrRf/DwuQuTnaUqBf4U+iovBqaLX1DTLWOz8EdvPCB0SBvEn1XO/WnJTsO7UR3H3oE/lXP4oLBhbi2BSr73176z7+Cnn3Wr8wN/7BiYpolATcwczmiKVpD1xZh73rXjT8uxd17SM5rer1rzPvAH/AkPgLFE5KdbATDAn13T57zpbgxMU4gAf2wibDsQy7pJ9qGGb/ONHKt5mNZyKWH6qizGjQ/UjZuHZgF/wJ9yXmg1a6FWOfdHTI+IGaOcwI39jujLO3r31O/Gh6bm7K494fjjxcA4EoECf2z88byqJYUP1jUaOsgbn5wtO2dTB68ejH7l7LZu4A/4Yyf8vGuprC9qEn7y3pEMN6rokXucEQNDM21yG4E/LfgjijFCSshsx14xrL+xr6TXEqKzu2ovY03+QcX7PYE/4E9lOJ+l8efshBrw50y8GBh7IlDgj42/hm/zlxY/ZPBNsu6Kfd3th3UjDY5rMuzsQ1hEVIvLQZ7+wdQnHVd2EovJG31t1ht2m7NgsWOnCfiT7RDB1vyCVoM/Mt/AAcqLusCf9hgYakPgj42/y9cPrCx7QvLgz70NbyUXPsAoZNmnr2p5LrGDFwqenbNJ1wY5eeoM7z5xn4CQfXUHgT9n5t27v2PmoN5onOetk99jUXHjhI+6PfsNcrc6NLPy6tXvYc/u2l1ahcvrgT8hMTD2gyfAHzsYkneTbGpR+8NfZMoc95JS1K7+8xVanss7+2DA9t/OklJyFngpGS9/dwX4czfYT43I05kwZQb7YnSX7pLxt72XVlSOHjeRcTeBw2hkdvQ34M/lN/NiYHgG/P17LD0Uz4AL2fb6McolPHFh/YbqsHVVIS7tg72DnYWSXrpeu7Ksq8Fhn3bRa2IEf95DGT00f1Gqu7PE5sM7D386HWwU/jsyHn92nWk4NzJuLO/qW+UaGY8/uw4ePtp/8AjeGNu5W2DhrnLgT/2L4N2FBPyx8cdLqEKWWeF39dZphRL+8edveQdGqbynb82egJu/Xmj+JZWnZi8u+Bsr7qUvFUBLC++rO+gTEMJLb7V6XY5+P8ARsfGMUt1zKKP+yHG/4IHufklH716b83aIrQ5NFWjC0DrwZ5/Dh0dG8wallxKnyoY/u2PLW2xXPgdk4qaVtPjjxcAAf2z8XfipekWpJ+v4w3/WnEtWLiQRjZw7Nd9GlCRW3gMs+nPCIs85FRKbytv+c7mPYwqUO/n0bnoRG28D0aOz7+Jl74itES/IVtkPNRF/pPyCkse7B4kNGzYRf1pWQhSADvwJjIEB/tiJUHin6v6K/xzo0sO6dL12VbmPmm9LLrj/o5PTmv5tdcNCgqzB6c6aau7CZN4yo8tAPuOL1HxJ1hE+KmpAM3JobRrGIxv+2B66wrK5ufjjeehk1A7An7vFZsTAAH9s/H18ei5vgVFlTunTl7am2zqq+UL6GH3Ywc2Mci8elzMruv/0y1ntjVxaUenpH8zrYE8/96LLk7+MhTX25nhzbI0ZnyjDzmb8hCThxTAdf7z9WYXIInPxR6L+wygAFRv4c7fYBsTAAH/aw0sU9uzuUe25JSp3GMlVpPKQU5m7P4pXpMU777MdSxTV29nrn/Sil60UHBxLg2r7zr6itiN5Q7TYnc26+sO+gQMYNXo2/mWFrzUdf5vzdnT07iXQpTUdf4uXvePhft9TmKUAfybGwAB/TbWldjiTNQV/23V8ksvSqg+Doc8Q+HYd/2dywf28IqXbHj3/vU1Ub099Z5VHl268Ptb8bkotqtpby9v1+ytD4JDmV9Lwhuh7Es5rFG+dx2VuVdPxJzyw1nT88daoFfxZ4M/EGBjgr6k+vZCztPgfPNykFrWva0xxWWD1YTAajVAuyXqjynSOKovBjid0dgCZndlGlGO7s6SUt7asHFEvA/54l4EqBNaajj8e0BX8WeDPxBgY4O8e72xD9UA2cZru2QkJg2EbQZxQLsmSo93CIqJUXmqjMBUcPW4i7zQZGSGmtKJS4L4b2ePdg/J2FJkFdOXz1NbFn8LgYFH8KfizwJ+JMTDA3z06/EUm+XFs7qwo9VRzC5L6MBiebaqJ0HjcT4+d6ODwYdU1+3lPv/bzDS3sUx7VV6/LYW8x+AUPtJXv5lWK5gODhsfwKuUym5YM+OOFSiqcKzEdf7wTNwr+LPBnYgwM8NfcAczZ+6QW9KTbHlVz3KCuMUULZ5Wd0DOXc/Xo88tWZvLOPTmsi1/QguSl7m6Z7SjeFRQ2TAv7yE3LLyhRGKV5OQMdc/u3UtLdbUyqFO8YtUtnVh78CR8nTcefcH8W+DMxBgb4a65TF7fw7lb4v7N7hQ8UHhl/+8415cKXnZjCjmxRiJnZeegFnfo8YWto1GjtSYC7BYUuSV+p5jpsGuEjY8Z4aFh0VXmTDvsgoeMRgQOHrt2wUQ3Zq/bWaq+UmpQCMuCPFzPsLGGs6fjj7RQr+LO8d9TBq4feF93S3MyRADwhabq5L0KnGBjgr+UV/mMTVaYpU35K0ZGXr9w46uwpbuVDU2nvfuSr6yUU7DiNFs8OUM+Z+vq8vB1FtQcP2b+f/oMe8cbbKSNi4+lBWjy+poEHRByX65C9QwYLubLnqZHPzVmwmGpRWV1jpyG5DCVlFQuXpD0b/7KQSnX07rXxw22WwJ/YMpiOP+FlsMSlVM3PLRr/IvSIgQH+WtTVW6ezdvsL4RH5d6vKfXbUP1/XmEIPtZ9DJ/B9+WPFia/f314fJ3AJlL7qwOfpd3XWv+YtbK/NczHSPLp0W7R0uQGxPUaaSkLJgD9eVgFnaVJkwB8vTZAzfxb4MzEGBvjTbwnUYFN59lDIEqjGKBQjTX3amcvfXRk0PEb+GqlxZuXBH40wAtOkyIA/sa0K/JkYAwP8Gbw3p5+tqwpRk3lGiNjZ7w02KqRbJ+7zdhTxsjQbZuSfKh91bx34c5Ymxbr4c+bPAn8mxsAAfwrSY29OJ7MnSTMy9MtWvptxVZCRxjuUJ/PSLnnc5Herj5uVAX9i06TIgD+x/izwZ2IMDPCnLPKnNu4bIjkBjWef/L4STRHTMrJa2dKuu8lzrIs/Z2lSrIs/Z/4s8GdiDAzwp4aA6z8ZIC0BM8q9Gq8U3zVJREADruUyjH2OLYaouHGyEdDdhVxJ8MdLqeosTYoM+ONlvXbmzwJ/JsbAAH+W9gHf/ajb11er7poqW/luqfYBaeTMWJ2tsVKyEbB3yGBG2nAZ8MfLEuYsTYoM+BPrzwJ/JsbAAH8qdfvOte31cVJFwrxXGaRwqNBInWk4FxEdJwMsaJDJ3V4opFLXfr7xQsJk0/cBqVVDh408fvKU6TGKPPFusXc2PsiAv+ycTR28eojyZ4E/E2NggD+3VHVmXmqxhyT4U5lh2xj99vvvs+a/revlXC4xERkzRmNW7eZ6KyWd4bwIO7TY2ZcQrCY9jrT442UJc5YmRQb8ifVngT8TY2CAP/efWLx6d09JFkLNCnpRWAjVmJzTyFSiKnXw8NEnR4wyvlLkya7dsFFLyWXA38lTZ3hr4y0OTTLgr7SikvqbqBEP+DMxBgb4Y+j2nWu2Y4k6JayW+bifyllZZvZ69o20jCiX+AlJwp0+0ys1efpsttMnFf7YQ2WLaVJkGHXF+rPAn4kxMMAfW1duHM3dH5Vc+IDJyV523pd3YJTw642082LZysye/Qbp5zR19O75QsJk3qaYlkp1CwrVtVIJSdNF0dzS+GuxGNbFn7NiAH8mxsAAfxp16Xod0cdcTzC54P6yE1PuSqn8gpJn41/u5NNbYNqTgNAhKi+M0K9SI2LjCVUCK9X3yUjhlZIEfwLTpEgy6gr0Z4E/E2NggD8huvnrhX0Nb2dWdBcVGko+XWaF385DL6gEqx7Xu4v1m3K3F76UONW/bzjjzBTRoWvPvjQeLn93tVvnvmWuFLmQXfyCho96XqpKQRAEsTlY17h0U82w5bs6McJjUoraEfVKj092BLRsOxCr8ntkC4NRUO3BQ6vX5STNmBMZMyY8MpqmT57+wfZbxrx69QuLiKJ/pP9FH0jLyHJcGyS5jhz/lCr12qw3RsaNpfJTLagu9kpR7aiO9I9DnoklF2DhkjSrVAqCIIih23euff5D6Sdn59uOvbKhOmxdVch7ewLTbB3I9yRbWdaV/oVsc01k6Ymkw19ktnhPH/GUPmPRMBgIgiAIYot8OvLsrBsGA0EQBEE8nb60Nd3W0ephMBAEQRDkruoaU1SGwdDH6MNoMQiCIKh1SP31u1LlQ4MgCIIgLbp1+9InZ+eXnkhSYwfOp6HFIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAiCIAP0v2E3rfs=')
widths=json.loads(zlib.decompress(base64.b64decode(b'eJzVk1lTU0EQRv9KuCiLgN59ISoalDWgIi5gZEsiBAIhkIQlhN9O94w5FhZV8OCDvNw69fV0T0/f/rrOXLXeqbZq5W1nMtd1cvL1k3Q85wxAJUcwiCLBQaEoioWeQE+F0jQTGhKK40RoWMjLPKERzQ0CoVHomZLJGNMqaSg0znUTnHuO9gJyudeDfCiAQiiCYiiBUiiDJrktD72k01fQa2iK3Df6ctfTYb1lHAVoWijxfaF30HuiM0qejm1Wo+biOc7N08yCXue6QovkFmlhSX+IGeAyuR+o95GMT2grnPtMdJVevhD9SvSbUBbq07+jrUHr5P74s0Ul8Ce0IRTGugmbtL/F/99G24HKPL2CVoV+UXkXbQ+qadQ8ZB86oF4d7ZABHpHbgI6hJnRCz6fUa9FLm3MdomcM9RztArqEuqayDvpK68Wq9dCu2cBS23e90CyfySu1XXcnsS30dI36Np8oNOqVO7xu2zdeD5PwQV63/avX/SB9xF63HeSh+71ul1u9niV9q9tpFKB/aHXT6SLRIrn/m9V/L9Ftq1txgwHeb3VbsIxWQbttdZu7S3QPqtHBPnRAbh3tkIU+IrcBHUNN6ISFPqVei17anOsQPWP452gX0F9WN5WN1VOsbrQHWr13AyBgeU8=')))
def stringWidth(s,font,size):return sum(widths[font][ch] for ch in s)*size/1000
class BriefCanvas:
 def __init__(self,b,**kw):self.b=b;self.v=[]
 def setAuthor(self,*a):pass
 def setTitle(self,s):self.title=s
 def setCreator(self,*a):pass
 def showPage(self):pass
 def saveState(self):self.v.append('q')
 def restoreState(self):self.v.append('Q')
 def translate(self,x,y):self.v.append(f'1 0 0 1 {x} {y} cm')
 def scale(self,x,y):self.v.append(f'{x} 0 0 {y} 0 0 cm')
 def setFont(self,f,s):self.font=f;self.size=s
 def setFillColor(self,c):self.v.append(c+' rg')
 def setStrokeColor(self,c):self.v.append(c+' RG')
 def setLineWidth(self,w):self.v.append(str(w)+' w')
 def setLineJoin(self,j):self.v.append(str(j)+' j')
 def drawString(self,x,y,s):self.v.append(f'BT /F{2 if self.font.endswith("Bold") else 1} {self.size} Tf {x:.3f} {y:.3f} Td ({esc(s)}) Tj ET')
 def drawRightString(self,x,y,s):self.drawString(x-stringWidth(s,self.font,self.size),y,s)
 def rect(self,x,y,w,h,**kw):self.v.append(f'{x} {y} {w} {h} re f')
 def beginPath(self):return BriefPathOps()
 def drawPath(self,p,stroke,fill):self.v.extend(p.v);self.v.append('f' if fill else 'S')
 def save(self):
    stream=zlib.compress(('\n'.join(self.v)+'\n').encode())
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /XObject << /CurrentIQ 8 0 R >> /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
        f'<< /Length {len(stream)} /Filter /FlateDecode >>\nstream\n'.encode()+stream+b'\nendstream',
        f'<< /Title ({esc(self.title)}) /Author (CurrentIQ) >>'.encode()]
    objects.append(f'<< /Type /XObject /Subtype /Image /Width 597 /Height 114 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length {len(WORDMARK)} >>\nstream\n'.encode()+WORDMARK+b'\nendstream')
    b=self.b;b.write(b'%PDF-1.4\n%\xf0\xf1\xf2\xf3\n');links=[]
    for i,obj in enumerate(objects,1):
        links.append(b.tell());b.write(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    x=b.tell();b.write(b'xref\n0 9\n0000000000 65535 f \n')
    for off in links:b.write(f'{off:010d} 00000 n \n'.encode())
    b.write(f'trailer\n<< /Size 9 /Root 1 0 R /Info 7 0 R >>\nstartxref\n{x}\n%%EOF\n'.encode())


def brief(title,subtitle,points,kpis,table,notes,footer,warning=''):
 import io,math,datetime as dt
 b=io.BytesIO();c=BriefCanvas(b);c.setTitle('CurrentIQ | '+title)
 ink='#142F45';mut='#456378';teal='#007C74';red='#BA4933';rule='#D6E2E6'
 def txt(x,y,s,z=10,col=ink,bold=False,right=False,room=535):
    font='Helvetica-Bold' if bold else 'Helvetica'
    w=stringWidth(s,font,z)
    z=min(z,z*room/max(w,.01))
    if z<7:raise ValueError((s,z))
    c.setFont(font,z);c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x,y,s)
 def line(y,x=40):c.setFillColor(HexColor(rule));c.rect(x,y,572-x,.65)
 c.v.extend(['q 92 0 0 17.568 38.9 749 cm /CurrentIQ Do Q','q BT 3 Tr /F2 14 Tf 40 752 Td (CurrentIQ) Tj ET Q'])
 txt(572,753,'INVESTOR BRIEF    /    USD',9,mut,True,True);line(738)
 txt(40,703,title,25,ink,True);txt(40,682,subtitle,10,mut)
 if warning:txt(40,666,warning,8.8,red,True)
 for i,(label,val) in enumerate(kpis):
    x=[40,191,324,477][i]
    txt(x,644,label,8,mut,True);txt(x,620,val,18,red if val.startswith('-') else teal,True,False,[144,126,146,95][i])
 line(602)
 xs=[dt.date.fromisoformat(str(p[0])) for p in points]
 def xpos(d):return 94+478*(d-xs[0]).days/max(1,(xs[-1]-xs[0]).days)
 def plot(idx,bot,top,col,nt):
    vs=[p[idx] for p in points if p[idx]!=None]
    hi=max(0,max(vs));lo=min(0,min(vs))
    want=max(1,(hi-lo)/nt);unit=10**math.floor(math.log10(want))
    step=next(j*unit for j in (1,1.25,1.5,2,2.5,3,4,5,6,7.5,8,10) if j*unit>=want)
    a=math.floor(lo/step);h=max(a+1,math.ceil(hi/step))
    def yp(v):return bot+(top-bot)*(v/step-a)/(h-a)
    for i in range(a,h+1):
        v=i*step;div,sfx=(1e6,'M') if abs(v)>=1e6 else (1e3,'K') if abs(v)>=1000 else (1,'')
        label=('-' if v<0 else '')+'$'+('%g'%(abs(v)/div))+sfx
        line(yp(v),94);txt(40,yp(v)-2.8,label,8,mut)
    path=c.beginPath();prev=None
    for d,p in zip(xs,points):
        if p[idx] is None:prev=None;continue
        (path.lineTo if prev and (d-prev).days==1 else path.moveTo)(xpos(d),yp(p[idx]));prev=d
    c.setStrokeColor(HexColor(col));c.setLineJoin(1);c.setLineWidth(1.12 if idx==1 else .68);c.drawPath(path,1,0)
 txt(40,577,'Cumulative P&L',10,ink,True);plot(1,475,564,teal,4)
 txt(40,450,'Drawdown',10,ink,True);plot(2,384,437,red,2)
 for yr in range(xs[0].year,xs[-1].year+1):
    x=xpos(max(xs[0],dt.date(yr,1,1)))
    if x<515:txt(x,369,str(yr),8,mut)
 txt(572,369,xs[-1].strftime('%b %Y'),8,mut,False,True)
 txt(40,339,'Annual results',14,ink,True)
 pos=[40,175,226,313,397,501,572] if len(table[0])==7 else [40,195,273,382,490,572]
 dy=min(20,119/(len(table)-1))
 for i,row in enumerate(table):
    y=317 if not i else 294-(i-1)*dy
    for j,(x,s) in enumerate(zip(pos,row)):
        col=mut if not i else teal if row[0]=='Total' else ink
        txt(x,y,s,9.1,col,i==0 or row[0]=='Total',j>0,75 if not j else x-pos[j-1]-(56 if j==1 else 6))
    if row[0]!='Total':line(y-7)
 txt(40,155,'Capital and returns',13,ink,True)
 for size in (9,8.7,8.4,8.1,7.8):
    lines=[]
    for n,note in enumerate(notes):
        row=''
        for w in note.split():
            if stringWidth((row+' '+w).strip(),'Helvetica',size)>532:lines.append((row,n));row=''
            row=(row+' '+w).strip()
        if row:lines.append((row,n))
    if len(lines)*size*1.29<=82:break
 if len(lines)*size*1.29>82:raise ValueError(lines)
 for j,(s,n) in enumerate(lines):txt(40,136-j*size*1.29,s,size,mut if n else ink)
 line(56);txt(40,37,footer,9,teal,True,False,450);txt(572,37,'currentiq.app',9,mut,False,True)
 c.save();return b.getvalue()


def rights_brief(daily,summary,title,warn,notes,footer,study):
 import csv,datetime as dt,calendar
 from decimal import Decimal as D
 def read(b):return list(csv.DictReader(b.decode().splitlines()))
 # Empty dates are coverage gaps. Keep the gap in CSVs and charts, exclude it from the sample.
 days=[r for r in read(daily) if r['pnl']!='']
 years=read(summary);total=years.pop()
 assert total['year']=='Total'
 points=[(r['date'],float(r['cumulative_pnl']),float(r['pnl_drawdown'])) for r in days]
 start,end=[dt.date.fromisoformat(r['date']) for r in (days[0],days[-1])]
 n=len({r['date'][:7] for r in days})
 sub=f'{start:%B %Y}  to  {end:%B %Y}   ·   {n} delivery months   ·   Simulated results in USD'
 def cash(x):return ('-' if D(x)<0 else '')+f'$' + format(abs(D(x)),',.0f')
 def cells(r):return [cash(r['pnl']),format(D(r['sharpe']),'.3f'),cash(r['max_pnl_drawdown'])]
 table=[['Period','Net P&L','Sharpe','Max drawdown','Study capital','ROC']]
 roc=('FULL-YEAR ROC','—')
 for r in years:
    y=r['year'][:4];dates={i['date'] for i in days if i['date'][:4]==y}
    e=dt.date.fromisoformat(r['period_end'])
    val=format(D(r['pnl'])/D(study),'.2%')
    if len(dates)==365+calendar.isleap(int(y)):roc=(y+' ROC',val)
    table.append([y if e.month==12 else y+e.strftime(' to %b'),*cells(r),cash(study),val])
 table.append(['Total',*cells(total),'',''])
 kpis=list(zip(['NET P&L','ANNUALIZED SHARPE','MAX DAILY DRAWDOWN'],cells(total)))+[roc]
 info=['ROC divides period net P&L by fixed modeled capital from the Jan 2023 to Nov 2026 study. Cash interest is excluded.']
 return brief(title,sub,points,kpis,table,info+notes,footer,warn)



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
    footnotes=[risk,BASIS,'Sharpe uses monthly net P&L and sample volatility, annualized by the square root of 12.','Annual drawdowns reset in January. Actual results may differ from simulated results.','Estimated fills and eligibility. Jan 2024 is prompt only. Mar 2026 is carry only. Settlement factors are modeled.']
    files[BRIEF]=rights_brief(files['data/core/daily.csv'],files['data/core/summary.csv'],MARKET+' '+PRODUCT+' Trading',pending_label(pending) if pending else '',footnotes,'CurrentIQ     /     '+MARKET+' '+PRODUCT+'     /     '+NAME,'3525091.21')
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

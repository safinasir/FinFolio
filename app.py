"""FinFolio | Assignment 4. Educational portfolios for fictional profiles."""
import os, html, re, math
from datetime import datetime, date, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
import requests
import pandas as pd

PSX = 'https://dps.psx.com.pk/'
SBP = 'https://www.sbp.org.pk/'
BILLS = 'https://investpak.sbp.org.pk/market_treasury_bills/pages'
FUNDS = 'https://www.almeezangroup.com/regular-investor/mutual-funds/'
CASH = 'Meezan Cash Fund'
GOLD = 'Meezan Gold Fund'
ETF = 'Meezan Pakistan ETF (MZNPETF)'
BILL = 'GoP 3-month Treasury bills'
BANK = 'Liquid cash'
MIF = 'Meezan Islamic Fund'
NIT = 'NIT Pakistan Gateway ETF (NITGETF)'
LINK = {MIF:FUNDS+'meezan-islamic-fund/', NIT:PSX+'etf/NITGETF',CASH:FUNDS+'meezan-cash-fund/', GOLD:FUNDS+'meezan-gold-fund/',
        ETF:PSX+'etf/MZNPETF', BILL:BILLS}
def today():
    return datetime.now(timezone(timedelta(hours=5))).date()

def fetch(url):
    response = requests.get(url, timeout=7)
    response.raise_for_status()
    raw = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', response.content.decode('utf8','replace'))
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ', raw)).split())

def parse_bill(text):
    block = re.search(r'\bMTB\b.{0,80}?Cut-off Yield(.{0,260})',text,re.I)[1]
    stamp = re.search(r'(?:as on|as of)\s+([A-Za-z]+ \d{1,2}, \d{4})',block,re.I)[1]
    day = datetime.strptime(stamp,'%B %d, %Y').date()
    rates = [float(re.search(fr'\b{m}-M\s+([\d.]+)%',block)[1]) for m in (3,6,12)]
    if day>today() or not all(0<x<60 for x in rates):
        raise ValueError('Unexpected auction')
    return day,rates

def bills():
    try:
        day,rates = parse_bill(fetch(SBP))
        if day>=date(2026,12,9):
            return day,rates,SBP
    except (requests.RequestException,ValueError,TypeError,IndexError):
        pass
    return date(2026,12,9),[12.3498,12.5200,12.6400],'https://mettisglobal.news/Key-Pakistan-Market-Stats-and-Economic-Indicators-65769'

def parse_stock(symbol, text, board):
    # Match the regular quote and verify the screener price before joining ratios.
    q = re.search(r'Rs\.\s*([\d,.]+).{0,110}?As of \w+, (\w+ \d+, \d{4})',text)
    day = datetime.strptime(q[2],'%b %d, %Y').date()
    if not 0 <= (today()-day).days <= 5:
        raise ValueError('Stale')
    price = float(q[1].replace(',',''))
    low,high = [float(x.replace(',','')) for x in re.search(
        r'52-WEEK RANGE [\^ ]*([\d,.]+) [—–-] ([\d,.]+)',text).groups()]
    row = re.search(r'\b'+symbol+r' \d{4} [A-Z0-9,]+ \S+ ([\d,.]+) \S+% \S+% ([\d.]+) ([\d.]+) ',board)
    if float(row[1].replace(',','')) != price or not 0<low<=price<=high or high==low:
        raise ValueError('Inconsistent quote')
    year = re.search(r'EPS Annual Quarterly (\d{4})',text)[1]
    growth = re.search(r'EPS Growth \(%\) (\(?[\d.]+\)?)',text)[1]
    eps = float(growth.replace('(','-').replace(')',''))
    return (price,low,high,float(row[2]),float(row[3]),eps,str(day),year)

from random import Random

def plain(raw):
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ',raw)).split())

def download(page):
    r=requests.get(PSX+page,timeout=14)
    r.raise_for_status()
    return r.content.decode('utf8','replace')

def number(cell):
    value=re.search(r'data-order="([^"]+)"',cell)
    try:
        n=float(value[1] if value else plain(cell).replace(',','').rstrip('%'))
        return n if math.isfinite(n) else None
    except ValueError:
        return None

def parse_board(raw):
    sectors={code:plain(label).title() for code,label in re.findall(r'<option value="(\d{4})">([^<]+)',raw)}
    table=re.search(r'<table[^>]*id="screenerTable".*?</table>',raw,re.S)
    if not table or 'DIVIDEND YIELD' not in plain(table[0][:3500]).upper():
        raise ValueError('Unrecognized PSX table')
    entries=[]
    for tr in re.findall(r'<tr\b.*?</tr>',table[0],re.S):
        c=re.findall(r'<td\b.*?</td>',tr,re.S)
        if not c: continue
        if len(c)!=11: raise ValueError('Columns changed')
        symbol=re.search('data-order="([^"]+)"',c[0])[1]
        if not re.fullmatch(r'[A-Za-z0-9.\-]+',symbol): raise ValueError('Unknown code')
        title=re.search(r'data-title="([^"]*)"',c[0])
        name=html.unescape(title[1]) if title else symbol
        sec=plain(c[1])
        indices=plain(c[2]).split(',')
        tag=plain(c[0]).split()[1:]
        kind={'0806':'Closed fund','0836':'REIT','0837':'ETF','0819':'Modaraba'}.get(sec,'Share')
        if re.search(r'right\b|\(r\)',name,re.I): kind='Rights'
        elif re.search(r'pref|\(PRS\)|\(C\)|\(GEM\)|SUKUK|TFC|\bGEM\b',name,re.I): kind='Special listing'
        if not sec and kind=='Share': kind='Unclassified'
        exclude=('NC flag' if 'NC' in tag else kind if kind!='Share' else
                 'Outside ALLSHR' if 'ALLSHR' not in indices else '')
        entries.append(dict(Symbol=symbol,Company=name,Sector=sectors.get(sec,'Other'),Type=kind,
                            KMI='KMIALLSHR' in indices,Exclude=exclude,PKR=number(c[4]),
                            Change1Y=number(c[6]),PE=number(c[7]),YieldPct=number(c[8]),Volume30=number(c[10])))
    if len(entries)<100 or len(entries)!=len({r['Symbol'] for r in entries}):
        raise ValueError('Incomplete or repeated symbols')
    return entries

def market():
    try:
        raw=download('screener')
        stamp=re.search('topbar__status__label">([A-Za-z]+ [0-9]+, [0-9]{4})',raw)[1]
        if not 0<=(today()-datetime.strptime(stamp,'%b %d, %Y').date()).days<=4:
            raise ValueError('Page date outside accepted range')
        return parse_board(raw),stamp
    except (ValueError,TypeError,IndexError,requests.RequestException):
        return [],'Unavailable'

def sample():
    # Only reference identifiers and classifications are bundled. All metrics are fictional.
    out=[]
    for line in DIRECTORY.splitlines():
        symbol,name,sec,kind,kmi,reason=line.split('|')
        rng=Random('course-v4-'+symbol)
        out.append(dict(Symbol=symbol,Company=name,Sector=sec,Type=kind,KMI=kmi=='1',Exclude=reason,
                        PKR=round(rng.uniform(10,700),2),Change1Y=round(rng.uniform(-50,90),2),
                        PE=round(rng.uniform(2,35),2),YieldPct=round(rng.uniform(0,11),2),
                        Volume30=int(10**rng.uniform(3,6.5))))
    return out

def screen(records,objective,risk,islamic):
    if not records: return pd.DataFrame()
    df=pd.DataFrame(records).copy()
    df['Status']=df.pop('Exclude')
    def skip(mask,reason):
        df.loc[mask & df.Status.eq(''),'Status']=reason
    if islamic: skip(~df.KMI,'Outside KMI All Share')
    skip(df[['PKR','PE','YieldPct','Change1Y','Volume30']].isna().any(axis=1),'Missing data')
    skip(df.PKR<=0,'No price')
    skip((df.PE<=0)|(df.YieldPct<0)|(df.YieldPct>100)|(df.Change1Y<=-100),'Check ratios')
    volume,pe,loss={'Low':(100000,15,-20),'Medium':(50000,25,-35),'High':(15000,45,-55)}[risk]
    skip(df.Volume30<volume,'Thin trading')
    skip(df.PE>pe,'High P/E')
    skip(df.Change1Y<loss,'Large annual decline')
    if objective=='Dividends': skip(df.YieldPct<3,'Yield under 3%')
    if objective=='Momentum': skip(df.Change1Y<=0,'No positive momentum')
    ok=df.Status.eq('')
    df.loc[ok,'Status']='Pass'
    # Rank only passing peers. A score is not an expected percentage return.
    w={'Dividends':[55,20,10,15],'Momentum':[5,15,55,25],'Value':[15,55,10,20]}[objective].copy()
    if risk=='High': w[2]+=10; w[3]-=10
    if risk=='Low': w[2]-=10; w[3]+=10
    x=df.loc[ok]
    df.loc[ok,'Score']=sum(weight*series.rank(pct=True) for weight,series in
                            zip(w,[x.YieldPct,-x.PE,x.Change1Y,x.Volume30]))
    return df.sort_values(['Score','Symbol'],ascending=[False,True],na_position='last').reset_index(drop=True)

def shortlist(df):
    if df.empty: return []
    return df[df.Status=='Pass'].drop_duplicates('Sector').head(5).to_dict('records')

def debt_rows(raw):
    out=[]
    groups=['GoP Sukuk','Public debt','Private placements','Government debt']
    tables=re.findall(r'<table\b.*?</table>',raw,re.S)
    if len(tables)!=4: raise ValueError('Debt table layout changed')
    for group,table in zip(groups,tables):
        for tr in re.findall(r'<tr\b.*?</tr>',table,re.S):
            cells=[plain(s) for s in re.findall(r'<td\b.*?</td>',tr,re.S)]
            if len(cells) not in (10,12): continue
            out.append({'Code':cells[0],'Instrument':cells[1],'Group':group,
                        'Maturity':cells[-6],'Coupon / rental':cells[-5]})
    return out

def debt_market():
    try: return debt_rows(download('debt-market'))
    except (requests.RequestException,ValueError): return []

def mix(months,risk,islamic,flexible,choice,goal,fund=ETF):
    if islamic and fund==NIT:
        fund=ETF
    safe = CASH if islamic else BILL
    if months<=3:
        return {BANK:100}
    if months<=12:
        return {safe:90,BANK:10}
    equity = {'Low':0,'Medium':20,'High':40}[risk]
    if months<60:
        equity=min(equity,10 if flexible else 0)
    elif not flexible:
        equity=min(equity,15)
    gold = 0 if risk=='Low' else (10 if goal=='Umrah' else 5)
    # Reserve at least half of equity for a diversified fund.
    candidates=([choice] if isinstance(choice,str) and not islamic else
                choice if isinstance(choice,list) else [])
    stocks=list(dict.fromkeys(candidates))[:5] if equity>=15 and months>=60 else []
    per_stock=min(4 if risk=='High' else 2,equity/(2*max(len(stocks),1)))
    weights={safe:90-gold-equity,BANK:10,GOLD:gold,fund:equity-per_stock*len(stocks)}
    for symbol in stocks:
        weights[symbol]=per_stock
    return {k:v for k,v in weights.items() if v}

def plan(goal,cost,months,start,budget,inflation,risk,islamic,flexible,choice,fund=ETF):
    target=math.ceil(round(cost*(1+inflation/100)**(months/12),6))
    required=math.ceil(max(0,target-start)/months)
    monthly=min(budget,required)
    weights=mix(months,risk,islamic,flexible,choice,goal,fund)
    if start>=target:
        weights={BANK:100}
    now={k:start*w/100 for k,w in weights.items()}
    flows={k:monthly*w/100 for k,w in weights.items()}
    return target,required,monthly,weights,now,flows

def project(start,monthly,months,weights,rates):
    # Rebalance each month. Move to the defensive sleeve for the last year.
    value=start
    track=[start]
    for i in range(months):
        left=months-i
        active=weights
        if left<=12:
            safe=next((k for k in [CASH,BILL] if k in weights),BANK)
            active={BANK:100} if left<=3 or safe==BANK else {BANK:10,safe:90}
        factor=sum(w/100*(1+rates.get(k,0)/100)**(1/12) for k,w in active.items())
        value=value*factor+monthly
        track.append(value)
    return track

# Offline reference directories only. No exchange price feed is distributed.
DIRECTORY = r"""786|786 Investments Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
786R|786 Investment (Right)|Inv. Banks / Inv. Cos. / Securities Cos.|Rights|0|Rights
AABS|Al-Abbas Sugar Mills Limited|Sugar & Allied Industries|Share|1|
AAL|Agro Allianz Limited|Textile Spinning|Share|0|NC flag
AASM|Al-Abid Silk Mills Limited|Synthetic & Rayon|Share|0|NC flag
AATM|Ali Asghar Textile Mills Limited|Textile Spinning|Share|0|
ABHI|ABHI Microfinance Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
ABL|Allied Bank Limited|Commercial Banks|Share|0|
ABOT|Abbott Laboratories (Pakistan) Limited|Pharmaceuticals|Share|1|
ABSON|Abson Industries Limited|Paper, Board & Packaging|Share|0|NC flag
ACPL|Attock Cement Pakistan Limited|Cement|Share|1|
ADAMS|Adam Sugar Mills Limited|Sugar & Allied Industries|Share|1|
ADMM|Artistic Denim Mills Limited|Textile Composite|Share|0|
ADOS|Ados Pakistan Limited|Engineering|Share|0|Outside ALLSHR
ADTM|Adil Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
AEL|AEL Textile Limited|Other|Unclassified|0|Unclassified
AGHA|Agha Steel Ind.Ltd|Engineering|Share|0|
AGIC|Askari General Insurance Company Limited|Insurance|Share|0|
AGICR2|Askari General Insurance Co.Ltd.(Right)|Insurance|Rights|0|Rights
AGIL|Agriauto Industries Limited|Automobile Parts & Accessories|Share|1|
AGL|Agritech Limited|Fertilizer|Share|0|
AGP|AGP Limited|Pharmaceuticals|Share|1|
AGSML|Abdullah Shah Ghazi Sugar Mills Limited|Sugar & Allied Industries|Share|0|
AGTL|Al-Ghazi Tractors Limited|Automobile Assembler|Share|1|
AHCL|Arif Habib Corporation Limited|Fertilizer|Share|0|
AHL|Arif Habib Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
AHTM|Ahmad Hassan Textile Mills Limited|Textile Composite|Share|1|
AICL|Adamjee Insurance Company Limited|Insurance|Share|0|
AIRLINK|Air Link Communication Limited|Technology & Communication|Share|1|
AKBL|Askari Bank Limited|Commercial Banks|Share|0|
AKDCL|AKD Capital Limited|Other|Unclassified|0|Unclassified
AKDHL|AKD Hospitality Limited|Miscellaneous|Share|0|
AKDSL|AKD Securities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
AKGL|Al-Khair Gadoon Limited|Miscellaneous|Share|0|
AKZO|Akzo Nobel Pakistan Limited|Other|Unclassified|0|Unclassified
ALAC|Askari Life Assurance Company Limited|Insurance|Share|0|
ALIFE|Adamjee Life Assurance Company Limited|Insurance|Share|0|
ALNRS|Al-Noor Sugar Mills Limited|Sugar & Allied Industries|Share|1|
ALQT|Al-Qadir Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
ALTN|Altern Energy Limited|Power Generation & Distribution|Share|0|
AMBL|Apna Microfinance Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
AMSL|Al-Mal Securities & Services Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|NC flag
AMTEX|Amtex Limited|Textile Spinning|Share|0|NC flag
ANL|Azgard Nine Limited|Textile Composite|Share|1|
ANNT|Annoor Textile Mills Limited|Textile Spinning|Share|0|NC flag
ANSM|Ansari Sugar Mills Limited|Sugar & Allied Industries|Share|0|
ANTM|AN Textile Mills Limited|Textile Composite|Share|1|
APL|Attock Petroleum Limited|Oil & Gas Marketing Companies|Share|1|
APOT|Apollo Textile Mills Limited|Textile Spinning|Share|0|NC flag
AQTM|Al-Qaim Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
ARCTM|Arctic Textile Mills Limited|Textile Spinning|Share|1|
ARM|Allied Rental Modaraba|Other|Unclassified|0|Unclassified
ARMG|ARM Green Industries Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
ARPAK|Arpak International Investments Ltd.|Miscellaneous|Share|0|
ARPL|Archroma Pakistan Limited|Chemical|Share|1|
ARUJ|Aruj Industries Limited|Textile Composite|Share|0|NC flag
ASC|Al Shaheer Corporation Limited|Food & Personal Care Products|Share|1|NC flag
ASCR1|AL-Shaheer (R)|Other|Rights|0|Rights
ASHT|Ashfaq Textile Mills Limited|Textile Weaving|Share|1|
ASIC|Asia Insurance Company Limited|Insurance|Share|0|
ASICR2|Asia Insurance Company Limited Right|Insurance|Rights|0|Rights
ASL|Aisha Steel Mills Limited|Engineering|Share|1|
ASRL|Associated Services Limited|Jute|Share|0|Outside ALLSHR
ASTL|Amreli Steels Limited|Engineering|Share|0|
ASTM|Asim Textile Mills Limited|Textile Spinning|Share|1|
ATBA|Atlas Battery Limited|Automobile Parts & Accessories|Share|1|
ATIL|Atlas Insurance Limited|Insurance|Share|0|
ATLH|Atlas Honda Limited|Automobile Assembler|Share|0|
ATRL|Attock Refinery Limited|Refinery|Share|1|
AVN|Avanceon Limited|Technology & Communication|Share|1|
AWTX|Allawasaya Tex. & Finishing Mills Ltd|Textile Spinning|Share|1|
AWWAL|Awwal Modaraba|Other|Unclassified|0|Unclassified
AYTM|Ayesha Textile Mills Limited|Other|Unclassified|0|Unclassified
AYZT|Ayaz Textile Mills Limited|Textile Weaving|Share|0|Outside ALLSHR
AZMT|Azmat Textile Mills Limited|Textile Spinning|Share|0|NC flag
AZTM|Al-Azhar Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
BAFL|Bank Alfalah Limited|Commercial Banks|Share|0|
BAFS|Baba Farid Sugar Mills Limited|Sugar & Allied Industries|Share|1|
BAHL|Bank AL Habib Limited|Commercial Banks|Share|0|
BAPL|Bawany Air Products Limited|Chemical|Share|0|
BAPLR1|Bawany Air Products LimitedRight|Chemical|Rights|0|Rights
BATA|Bata Pakistan Limited|Leather & Tanneries|Share|0|
BBFL|Big Bird Foods Limited|Food & Personal Care Products|Share|1|
BCL|Bolan Castings Limited|Engineering|Share|1|
BCML|Babri Cotton Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
BECO|Beco Steel Limited|Engineering|Share|1|
BEEM|Beema-Pakistan Company Limited|Insurance|Share|0|Outside ALLSHR
BELA|Bela Automotives Limited|Automobile Parts & Accessories|Share|0|NC flag
BERG|Berger Paints Pakistan Limited|Chemical|Share|1|
BFAGRO|Barkat Frisian Agro Limited|Food & Personal Care Products|Share|1|
BFBIO|BF Biosciences Limited|Pharmaceuticals|Share|1|
BFMOD|B.F. Modaraba|Modarabas|Modaraba|1|Modaraba
BGL|Baluchistan Glass Limited|Glass & Ceramics|Share|0|
BHAT|Bhanero Textile Mills Limited|Textile Composite|Share|1|
BIFO|Biafo Industries Limited|Chemical|Share|1|
BIIC|Business & Industrial Insurance Company|Insurance|Share|0|NC flag
BILF|Bilal Fibres Limited|Textile Spinning|Share|0|Outside ALLSHR
BIPL|BankIslami Pakistan Limited|Commercial Banks|Share|1|
BIPLS|BIPL Securities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
BLUEX|Blue-Ex Limited|Transport|Share|1|
BML|Bank Makramah Limited|Commercial Banks|Share|0|
BNL|Bunnys Limited|Food & Personal Care Products|Share|1|
BNWM|Bannu Woollen Mills Limited|Woollen|Share|1|
BOK|The Bank of Khyber|Commercial Banks|Share|0|
BOP|The Bank of Punjab|Commercial Banks|Share|0|
BPBL|Balochistan Particle Board Limited|Other|Unclassified|0|Unclassified
BPL|Burshane LPG (Pakistan) Limited|Oil & Gas Marketing Companies|Share|1|
BROT|Brothers Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
BRR|B.R.R. Guardian Modaraba|Other|Unclassified|0|Unclassified
BRRG|B.R.R Guardian Limited|Property|Share|0|
BTL|Blessed Textiles Limited|Textile Composite|Share|1|
BUXL|Buxly Paints Limited|Chemical|Share|1|
BWCL|Bestway Cement Limited|Cement|Share|0|
BWHL|Baluchistan Wheels Limited|Automobile Parts & Accessories|Share|1|
BYCO|Byco Petroleum Pakistan Limited|Refinery|Share|0|Outside ALLSHR
CASH|Calcorp Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
CCM|Crescent Cotton Mills Limited|Textile Spinning|Share|1|
CECL|Climax Engineering Company Limited|Cable & Electrical Goods|Share|0|Outside ALLSHR
CENI|Century Insurance Company Limited|Insurance|Share|0|
CENIR|Century Insurance Company Limited Right|Insurance|Rights|0|Rights
CEPB|Century Paper & Board Mills Limited|Paper, Board & Packaging|Share|1|
CFL|Crescent Fibres Limited|Textile Spinning|Share|1|
CHAS|Chashma Sugar Mills Limited|Sugar & Allied Industries|Share|0|
CHBL|Chenab Limited|Textile Composite|Share|0|NC flag
CHCC|Cherat Cement Company Limited|Cement|Share|1|
CJPL|Crescent Jute Products Limited|Jute|Share|0|NC flag
CLOUD|Chakwal Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
CLOV|Clover Pakistan Limited|Food & Personal Care Products|Share|1|
CLVL|Cordoba Logistics & Ventures Limited|Transport|Share|0|
CNERGY|Cnergyico PK  Limited|Refinery|Share|1|
COLG|Colgate-Palmolive (Pakistan) Limited|Food & Personal Care Products|Share|1|
COST|(Colony) Sarhad Textile Mills Limited|Other|Unclassified|0|Unclassified
COTT||Textile Composite|Share|0|Outside ALLSHR
CPAL|Capital Assets Leasing Corporation|Leasing Companies|Share|0|Outside ALLSHR
CPHL|Citi Pharma Ltd.|Pharmaceuticals|Share|1|
CPPL|Cherat Packaging Limited|Paper, Board & Packaging|Share|1|
CRTM|The Crescent Textile Mills Limited|Textile Composite|Share|1|
CSAP|Crescent Steel & Allied Products Limited|Engineering|Share|1|
CSIL|Crescent Star Insurance Limited|Insurance|Share|0|
CSILR3|Crescent Star Insurance Limited (Right)|Insurance|Rights|0|Rights
CSM|Cresent Standard Modaraba|Modarabas|Modaraba|0|Modaraba
CTM|Colony Textile Mills Limited|Textile Spinning|Share|0|NC flag
CWHC|Crestwell Healthcare Limited|Pharmaceuticals|Share|1|
CWSM|Chakwal Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
CYAN|Cyan Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
DAAG|Data Agro Limited|Chemical|Share|1|
DADX|Dadex Eternit Limited|Engineering|Share|1|
DATM|Data Textiles Limited|Other|Unclassified|0|Unclassified
DAWH|Dawood Hercules Corporation Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
DBCI|Dadabhoy Cement Industries Limited|Cement|Share|0|NC flag
DBSL|Dadabhoy Sack Limited|Paper, Board & Packaging|Share|1|NC flag
DCL|Dewan Cement Limited|Cement|Share|1|
DCM|Dawood Capital Management Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
DCR|Dolmen City REIT|Real Estate Investment Trust|REIT|1|REIT
DCTL|Dadabhoy Construction Technology Limited|Miscellaneous|Share|0|NC flag
DEL|Dawood Equities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
DFML|Dewan Farooque Motors Limited|Automobile Assembler|Share|0|NC flag
DFSM|Dewan Farooque Spinning Mills Limited|Textile Spinning|Share|1|NC flag
DGKC|D.G. Khan Cement Company Limited|Cement|Share|1|
DHPL|DH Partners Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
DIIL|Diamond Industries Limited|Miscellaneous|Share|0|
DINT|Din Textile Mills Limited|Textile Spinning|Share|1|
DKL|Drekkar Kingsway Limited|Engineering|Share|0|Outside ALLSHR
DKTM|Dewan Khalid Textile Mills Limited|Textile Spinning|Share|0|NC flag
DLL|Dawood Lawrencepur Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
DMC|D.M. Corporation Limited.|Textile Spinning|Share|1|
DMIL|D.M. Industries Limited|Textile Spinning|Share|0|Outside ALLSHR
DMTM|Dewan Mushtaq Textile Mills Limited|Textile Spinning|Share|0|NC flag
DMTX|D.M. Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
DNCC|Dandot Cement Company Limited|Cement|Share|0|
DOL|Descon Oxychem Limited|Chemical|Share|1|
DOLCPS|Descon Oxychem Limited (12%Non-Voting Pref)|Chemical|Special listing|0|Special listing
DOMF|Dominion Stock Fund Limited|Other|Unclassified|0|Unclassified
DSFL|Dewan Salman Fibre Limited|Synthetic & Rayon|Share|0|NC flag
DSIL|D.S. Industries Limited|Textile Spinning|Share|0|
DSL|Dost Steels Limited|Engineering|Share|0|NC flag
DSML|Dar-es-Salaam Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
DWAE|Dewan Automotive Engineering Limited|Automobile Parts & Accessories|Share|0|NC flag
DWSM|Dewan Sugar Mills Limited|Sugar & Allied Industries|Share|0|NC flag
DWTM|Dewan Textile Mills Limited|Textile Spinning|Share|0|NC flag
DYNO|Dynea Pakistan Limited|Chemical|Share|1|
ECOP|Ecopack Limited|Miscellaneous|Share|1|
EFERT|Engro Fertilizers Limited|Fertilizer|Share|1|
EFGH|EFG Hermes Pakistan Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
EFOODS|Engro Foods Limited|Other|Unclassified|0|Unclassified
EFUG|EFU General Insurance Limited|Insurance|Share|0|
EFUL|EFU Life Assurance Limited|Insurance|Share|0|
EFULR|EFU Life Assurance Limited Right|Insurance|Rights|0|Rights
ELCM|Elahi Cotton Mills Limited|Textile Spinning|Share|1|
ELSM|Ellcot Spinning Mills Limited|Textile Spinning|Share|0|
EMCO|Emco Industries Limited|Cable & Electrical Goods|Share|1|
ENGL|English Leasing Limited|Leasing Companies|Share|0|NC flag
ENGRO|Engro Corporation Limited|Fertilizer|Share|0|Outside ALLSHR
ENGROH|Engro Holdings Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|1|
EPCL|Engro Polymer & Chemicals Limited|Chemical|Share|1|
EPCLR1||Chemical|Share|0|Outside ALLSHR
EPQL|Engro Powergen Qadirpur Limited|Power Generation & Distribution|Share|1|
ESBL|Escorts Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|NC flag
EWIC|East West Insurance Company Limited|Insurance|Share|0|
EWICR1|East West (R)|Other|Rights|0|Rights
EWLA|East West Life Assurance Company Limited|Insurance|Share|0|Outside ALLSHR
EXIDE|Exide Pakistan Limited|Automobile Parts & Accessories|Share|1|
EXTR|Extraction (Pakistan) Limited|Other|Unclassified|0|Unclassified
FABL|Faysal Bank Limited|Commercial Banks|Share|1|
FAEL|Fatima Enterprises Limited|Textile Spinning|Share|0|NC flag
FANM|First Al-Noor Modaraba|Modarabas|Modaraba|1|Modaraba
FASM|Faisal Spinning Mills Limited|Textile Composite|Share|0|
FATIMA|Fatima Fertilizer Company Limited|Fertilizer|Share|1|
FCCL|Fauji Cement Company Limited|Cement|Share|1|
FCEL|First Capital Equities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|NC flag
FCEPL|Frieslandcampina Engro Pakistan Limited|Food & Personal Care Products|Share|1|
FCIBL|First Credit and Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
FCL|Fast Cables Limited|Cable & Electrical Goods|Share|1|
FCONM|First Constellation Modaraba|Modarabas|Modaraba|0|Modaraba
FCSC|First Capital Securities Corporation|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
FDIBL|First Dawood Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
FDMF|First Dawood Mutual Fund|Close - End Mutual Fund|Closed fund|0|Closed fund
FDPL|First Dawood Properties Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
FECM|First Elite Capital Modaraba|Modarabas|Modaraba|1|Modaraba
FECTC|Fecto Cement Limited|Cement|Share|1|
FEM|First Equity Modaraba|Modarabas|Modaraba|1|Modaraba
FEROZ|Ferozsons Laboratories Limited|Pharmaceuticals|Share|1|
FFBL|Fauji Fertilizer Bin Qasim Limited|Fertilizer|Share|0|Outside ALLSHR
FFC|Fauji Fertilizer Company Limited|Fertilizer|Share|1|
FFL|Fauji Foods Limited|Food & Personal Care Products|Share|1|
FFLM|First Fidelity Leasing Modaraba|Modarabas|Modaraba|1|NC flag
FFLNV||Food & Personal Care Products|Share|0|Outside ALLSHR
FFLR1|Fauji Foods Ltd(R)|Other|Rights|0|Rights
FHAM|First Habib Modaraba|Modarabas|Modaraba|1|Modaraba
FIBLM|First IBL Modaraba|Modarabas|Modaraba|1|Modaraba
FIL|Fateh Industries Limited|Leather & Tanneries|Share|1|NC flag
FIM|First Investec Modaraba|Modarabas|Modaraba|0|NC flag
FIMM|First Imrooz Modaraba|Modarabas|Modaraba|1|Modaraba
FLYNG|Flying Cement Company Limited|Cement|Share|1|
FLYNGR1|Flying Cement(R)|Cement|Rights|0|Rights
FML|Feroze1888 Mills Limited|Textile Composite|Share|1|
FNBM|First National Bank Modaraba|Modarabas|Modaraba|1|NC flag
FNEL|First National Equities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
FPJM|First Punjab Modaraba|Modarabas|Modaraba|1|Modaraba
FPRM|First Paramount Modaraba|Modarabas|Modaraba|1|Modaraba
FPRMR2|First Paramount Modaraba(Right)|Modarabas|Rights|0|Rights
FRCL|Frontier Ceramics Limited|Glass & Ceramics|Share|1|
FRSM|Faran Sugar Mills Limited|Sugar & Allied Industries|Share|1|
FSWL|Fateh Sports Wear Limited|Textile Composite|Share|0|NC flag
FTHM|Fateh Textile Mills Limited|Textile Composite|Share|0|NC flag
FTMM|First Treet Manufacturing Modaraba|Modarabas|Modaraba|1|Modaraba
FTSM|First Tri-Star Modaraba|Modarabas|Modaraba|1|Modaraba
FUDLM|First UDL Modaraba|Other|Unclassified|0|Unclassified
FZCM|Fazal Cloth Mills Limited|Textile Composite|Share|1|
GADT|Gadoon Textile Mills Limited|Textile Spinning|Share|1|
GAIL|Ghani Automobile Industries Limited|Automobile Assembler|Share|0|Outside ALLSHR
GAILR1||Other|Unclassified|0|Unclassified
GAL|Ghandhara Automobiles Limited|Automobile Assembler|Share|1|
GAMON|Gammon Pakistan Limited|Miscellaneous|Share|1|NC flag
GASF|Golden Arrow Selected Stocks|Close - End Mutual Fund|Closed fund|0|Closed fund
GATI|Gatron (Industries) Limited|Synthetic & Rayon|Share|1|
GATM|Gul Ahmed Textile Mills Limited|Textile Composite|Share|1|
GCIL|Ghani Chemical Industries Limited|Chemical|Share|1|
GCILB|Ghani Chemical Industries Limited (B)|Other|Unclassified|0|Unclassified
GCWL|Ghani Chemworld Limited|Chemical|Share|1|
GCWLPRS|Ghani Chemworld Limited(PRS)|Chemical|Special listing|0|Special listing
GCWLR|Ghani Chemworld Limited Right|Chemical|Rights|0|Rights
GDL|Ghani Dairies Limited|Food & Personal Care Products|Share|1|
GEMBCEM|Burj Clean Energy Modaraba(GEM)|Modarabas|Special listing|1|Special listing
GEMBLUEX|Blue-Ex Limited (GEM)|Transport|Special listing|0|Special listing
GEMMEL|Mughal Energy Limited(GEM)|Power Generation & Distribution|Special listing|1|Special listing
GEMNETS|Nets International Communication Limited|Technology & Communication|Share|0|
GEMPACRA|The Pakistan Credit Rating Agency Ltd|Miscellaneous|Share|1|
GEMPAPL|Pak Agro Packaging Limited(GEM)|Paper, Board & Packaging|Special listing|1|Special listing
GEMSPNL|Supernet Limited|Technology & Communication|Share|0|Outside ALLSHR
GEMUNSL|Universal Network Systems Limited(GEM)|Other|Special listing|0|Special listing
GENP|Genertech Pakistan Limited|Power Generation & Distribution|Share|0|Outside ALLSHR
GFIL|Ghazi Fabrics International Limited|Textile Composite|Share|1|NC flag
GGGL|Ghani Global Glass Limited|Glass & Ceramics|Share|1|
GGGLR1|Ghani Global(R)|Other|Rights|0|Rights
GGL|Ghani Global Holdings Limited|Chemical|Share|1|
GGLR1|Ghani Global(R)|Other|Rights|0|Rights
GHGL|Ghani Glass Limited|Glass & Ceramics|Share|1|
GHGLR1||Glass & Ceramics|Share|0|Outside ALLSHR
GHNI|Ghandhara Industries Limited|Automobile Assembler|Share|1|
GHNL|Ghandhara Nissan Limited|Automobile Assembler|Share|0|Outside ALLSHR
GIL|Good Luck Industries Ltd.|Food & Personal Care Products|Share|1|
GLAT|Glamour Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
GLAXO|GlaxoSmithKline Pakistan Limited|Pharmaceuticals|Share|1|
GLOT|Globe Textile Mills Limited|Textile Spinning|Share|0|NC flag
GLPL|Gillette Pakistan Limited|Food & Personal Care Products|Share|0|Outside ALLSHR
GOC|GOC (Pak) Limited.|Miscellaneous|Share|1|
GOEM|Globe Textile Mills (OE) Limited|Textile Spinning|Share|0|Outside ALLSHR
GRR|Globe Residency REIT|Real Estate Investment Trust|REIT|0|REIT
GRYL|Grays Leasing Limited|Leasing Companies|Share|0|
GSKCH|GlaxoSmithKline Consumer Healthcare|Pharmaceuticals|Share|0|Outside ALLSHR
GSPM|Gulshan Spinning Mills Limited|Textile Spinning|Share|0|NC flag
GTECH|G3 Technologies Limited|Other|Unclassified|0|Unclassified
GTECHBR|G3 Technologies Ltd.CLASS B|Other|Unclassified|0|Unclassified
GTYR|Ghandhara Tyre & Rubber Company Limited|Automobile Parts & Accessories|Share|1|
GUSM|Gulistan Spinning Mills Limited|Textile Spinning|Share|0|NC flag
GUTM|Gulistan Textile Mills Limited|Textile Spinning|Share|0|NC flag
GVGL|Ghani Value Glass Limited|Glass & Ceramics|Share|1|
GWLC|Gharibwal Cement Limited|Cement|Share|1|
HABSM|Habib Sugar Mills Limited|Sugar & Allied Industries|Share|0|
HACC|Hashimi Can Company Limited|Miscellaneous|Share|0|Outside ALLSHR
HADC|Haydari Construction Company Limited|Miscellaneous|Share|0|NC flag
HAEL|Hala Enterprises Limited|Textile Composite|Share|1|
HAFL|Hafiz Limited|Textile Composite|Share|0|
HAJT|Hajra Textile Mills Limited|Textile Spinning|Share|0|NC flag
HAL|Habib-ADM Limited|Sugar & Allied Industries|Share|0|Outside ALLSHR
HALEON|Haleon Pakistan Limited|Pharmaceuticals|Share|1|
HASCOL|Hascol Petroleum Limited|Oil & Gas Marketing Companies|Share|0|NC flag
HASCOLR1|Hascol Petre(R)|Oil & Gas Marketing Companies|Rights|0|Rights
HATM|Hamid Textile Mills Limited|Textile Composite|Share|1|NC flag
HBL|Habib Bank Limited|Commercial Banks|Share|0|
HCAR|Honda Atlas Cars (Pakistan) Limited|Automobile Assembler|Share|1|
HCL|Hallmark Company Limited|Technology & Communication|Share|0|Outside ALLSHR
HGFA|HBL Growth Fund|Close - End Mutual Fund|Closed fund|0|Closed fund
HICL|Habib Insurance Company Limited|Insurance|Share|0|
HIFA|HBL Investment Fund|Close - End Mutual Fund|Closed fund|0|Closed fund
HINO|Hinopak Motors Limited|Automobile Assembler|Share|1|
HINOON|Highnoon Laboratories Limited|Pharmaceuticals|Share|1|
HIRAT|Hira Textile Mills Limited|Textile Spinning|Share|0|NC flag
HKKT|Hakkim Textile Mills Limited|Textile Weaving|Share|0|NC flag
HMB|Habib Metropolitan Bank Limited|Commercial Banks|Share|0|
HMICL|Hallmark Insurance Company Limited|Insurance|Share|0|Outside ALLSHR
HMIM|Haji Mohammad Ismail Mills Limited|Textile Spinning|Share|0|NC flag
HMM|Habib Metro Mod|Other|Unclassified|0|Unclassified
HPL|Hoechst Pakistan Limited|Pharmaceuticals|Share|1|
HRPL|Habib Rice Product Limited.|Sugar & Allied Industries|Share|1|
HSM|Husein Sugar Mills Limited|Sugar & Allied Industries|Share|0|Outside ALLSHR
HSMCPS|Husein Sugar(Pref)|Sugar & Allied Industries|Special listing|0|Special listing
HSMPSR|Husein Sugar(R)|Other|Rights|0|Rights
HSMR1||Sugar & Allied Industries|Share|0|Outside ALLSHR
HSPI|Huffaz Seamless Pipe Industries Limited|Engineering|Share|0|NC flag
HTL|Hi-Tech Lubricants Limited|Oil & Gas Marketing Companies|Share|1|
HUBC|The Hub Power Company Limited|Power Generation & Distribution|Share|1|
HUMNL|Hum Network Limited|Technology & Communication|Share|0|
HUSI|Husein Industries Limited|Property|Share|0|
HWQS|Haseeb Waqas Sugar Mills Limited|Sugar & Allied Industries|Share|0|NC flag
IBFL|Ibrahim Fibres Limited|Synthetic & Rayon|Share|1|
IBLHL|IBL HealthCare Limited|Pharmaceuticals|Share|1|
ICCI|ICC Industries Limited|Textile Weaving|Share|1|
ICCT|ICC Textiles Limited|Textile Weaving|Share|0|Outside ALLSHR
ICI|ICI Pakistan Limited|Chemical|Share|0|Outside ALLSHR
ICIBL|Invest Capital Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
ICL|Ittehad Chemicals Limted|Chemical|Share|1|
ICLR1||Chemical|Share|0|Outside ALLSHR
IDEAL|Ideal Dynamics Limited|Textile Spinning|Share|1|
IDRT|Idrees Textile Mills Limited|Textile Spinning|Share|1|NC flag
IDSM|Ideal Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
IDYM|Indus Dyeing & Manufacturing Co. Limited|Textile Spinning|Share|0|
IFSL|Invest & Finance Securities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
IGIBL|IGI Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
IGIHL|IGI Holdings Limited|Insurance|Share|0|
IGIIL|IGI Insurance Limited|Insurance|Share|0|Outside ALLSHR
IGIL|IGI Life Insurance Limited|Insurance|Share|0|
ILP|Interloop Limited|Textile Composite|Share|1|
ILTM|Island Textile Mills Limited|Other|Unclassified|0|Unclassified
IMAGE|Image Pakistan Limited|Apparel|Share|1|
IMAGER1|Image Pak Ltd(R)|Other|Rights|0|Rights
IML|Imperial  Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
IMS|Intermarket Securities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
IMSL|Imperial Sugar Limited|Sugar & Allied Industries|Share|0|Outside ALLSHR
INDU|Indus Motor Company Limited|Automobile Assembler|Share|0|
INIL|International Industries Limited|Engineering|Share|1|
INKL|International Knitwear Limited|Apparel|Share|0|
INL||Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
INMF|Investec Mutual Fund Limited|Close - End Mutual Fund|Closed fund|0|NC flag
IPAK|International Packaging Films Limited|Paper, Board & Packaging|Share|1|
IREIT|Image REIT|Real Estate Investment Trust|REIT|1|REIT
ISHT|Ishtiaq Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
ISIL|Ismail Industries Limited|Food & Personal Care Products|Share|1|
ISL|International Steels Limited|Engineering|Share|1|
ISTM|Ishaq Textile Mills Limited|Textile Composite|Share|0|Outside ALLSHR
ITANZ|iTANZ Technologies Limited|Technology & Communication|Share|1|
ITSL|Investec Securities Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
ITTEFAQ|Ittefaq Iron Industries Limited|Engineering|Share|1|
JATM|J.A. Textile Mills Limited|Textile Spinning|Share|1|
JAZZSURE|JazzSure Insurance Limited|Insurance|Share|0|
JDMT|Janana De Malucho Textile Mills Limited|Textile Spinning|Share|1|
JDWS|JDW Sugar Mills Limited|Sugar & Allied Industries|Share|0|
JGICL|Jubilee General Insurance Company Ltd.|Insurance|Share|0|
JKSM|J.K. Spinning Mills Limited|Textile Spinning|Share|0|
JLICL|Jubilee Life Insurance Company Limited|Insurance|Share|0|
JOPP|Johnson & Phillips (Pakistan) Limited|Cable & Electrical Goods|Share|0|Outside ALLSHR
JOVC|Javed Omer Vohra & Company Limited|Other|Unclassified|0|Unclassified
JPGL|Japan Power Generation Limited|Other|Unclassified|0|Unclassified
JSBL|JS Bank Limited|Commercial Banks|Share|0|
JSBLR1|JS Bank Limited Right (R)|Other|Rights|0|Rights
JSCL|Jahangir Siddiqui & Co. Ltd.|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
JSCLR1|Jahangi Sidd(R)|Other|Rights|0|Rights
JSGCL|JS Global Capital Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
JSIL|JS Investments Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
JSML|Jauharabad Sugar Mills Limited|Sugar & Allied Industries|Share|1|
JSRR|JS Rental REIT|Real Estate Investment Trust|REIT|0|REIT
JUBS|Jubilee Spinning & Weaving Mills Ltd.|Textile Composite|Share|1|NC flag
JVDC|Javedan Corporation Limited|Property|Share|1|
JVDCR1||Cement|Share|0|Outside ALLSHR
KACM|Karim Cotton Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
KAKL|Kaiser Arts & Krafts Limited|Textile Composite|Share|0|NC flag
KAPCO|Kot Addu Power Company Limited|Power Generation & Distribution|Share|0|
KASBM|KASB Modaraba|Other|Unclassified|0|Unclassified
KCL|Karam Ceramics Limited|Glass & Ceramics|Share|1|
KEL|K-Electric Limited|Power Generation & Distribution|Share|0|
KHSM|Khurshid Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
KHTC|Khyber Tobacco Company Limited|Tobacco|Share|0|
KHYT|Khyber Textile Mills Limited|Textile Composite|Share|1|
KML|Kohinoor Mills Limited|Textile Composite|Share|0|
KOHC|Kohat Cement Company Limited|Cement|Share|0|
KOHE|Kohinoor Energy Limited|Power Generation & Distribution|Share|1|
KOHP|Kohinoor Power Company Limited|Power Generation & Distribution|Share|0|
KOHTM|Kohat Textile Mills Limited|Textile Spinning|Share|1|
KOIL|Kohinoor Industries Limited|Textile Composite|Share|0|
KOSM|Kohinoor Spinning Mills Limited|Textile Spinning|Share|0|
KPUS|Khairpur Sugar Mills Limited|Sugar & Allied Industries|Share|1|
KSBP|KSB Pumps Company Limited|Engineering|Share|1|
KSTM|Khalid Siraj Textile Mills Limited|Textile Spinning|Share|1|NC flag
KTML|Kohinoor Textile Mills Limited|Textile Composite|Share|1|
LCI|Lucky Core Industries Limited|Chemical|Share|1|
LEUL|Leather Up Limited|Leather & Tanneries|Share|1|
LINDE|Linde Pakistan Limited|Chemical|Share|0|Outside ALLSHR
LIVEN|Liven Pharma Limited|Pharmaceuticals|Share|1|
LIVENR|Liven Pharma Limited(Right)|Pharmaceuticals|Rights|0|Rights
LMSM|Landmark Spinning Industries Limited|Textile Spinning|Share|0|Outside ALLSHR
LOADS|Loads Limited|Automobile Parts & Accessories|Share|1|
LOADSR1|LOADS Limited (Right)|Automobile Parts & Accessories|Rights|0|Rights
LOTCHEM|Lotte Chemical Pakistan Limited|Chemical|Share|0|Outside ALLSHR
LPCL|Lafarge Pakistan Cement Limited|Cement|Share|0|Outside ALLSHR
LPGL|Leiner Pak Gelatine Limited|Chemical|Share|1|
LPL|Lalpir Power Limited|Power Generation & Distribution|Share|0|
LSECL|LSE Capital Limited.|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
LSECLR|LSE Capital Limited.(Right)|Inv. Banks / Inv. Cos. / Securities Cos.|Rights|0|Rights
LSEFSL|LSE Financial Services Limited.|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
LSEFSLR|LSE Financial Services Limited Right|Inv. Banks / Inv. Cos. / Securities Cos.|Rights|0|Rights
LSEPL|LSE Proptech Limited|Other|Unclassified|0|Unclassified
LSEVL|LSE Ventures Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
LSEVLR|LSE Ventures Limited(RIGHT)|Inv. Banks / Inv. Cos. / Securities Cos.|Rights|0|Rights
LUCK|Lucky Cement Limited|Cement|Share|1|
MACFL|MACPAC Films Limited|Paper, Board & Packaging|Share|1|
MACTER|Macter International Limited|Pharmaceuticals|Share|1|
MARI|Mari Energies Limited|Oil & Gas Exploration Companies|Share|1|
MCB|MCB Bank Limited|Commercial Banks|Share|0|
MCBAH|MCB-Arif Habib Savings and Invest|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
MCBIM|MCB Investment Management Limited.|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
MDTL|Media Times Limited|Technology & Communication|Share|0|
MDTM|Mehr Dastgir Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
MEBL|Meezan Bank Limited|Commercial Banks|Share|1|
MEHT|Mehmood Textile Mills Limited|Textile Composite|Share|0|
MERIT|Merit Packaging Limited|Paper, Board & Packaging|Share|1|
MERITR1||Paper, Board & Packaging|Share|0|Outside ALLSHR
META|MetaTech Trading Limited|Other|Unclassified|0|Unclassified
MFFL|Mitchells Fruit Farms Limited|Food & Personal Care Products|Share|1|
MFFLR1|Mitchells Fruit Farms Limited(Right)|Food & Personal Care Products|Rights|0|Rights
MFL|Matco Foods Limited|Food & Personal Care Products|Share|0|
MFTM|Mohammad Farooq Textile Mills Limited|Textile Composite|Share|0|NC flag
MIRKS|Mirpurkhas Sugar Mills Limited|Sugar & Allied Industries|Share|1|
MLCF|Maple Leaf Cement Factory Limited|Cement|Share|1|
MLCFR1|Maple Leaf (R)|Other|Rights|0|Rights
MODAM|Modaraba Al-Mali|Other|Unclassified|0|Unclassified
MODAMR1|MODARABA AL-MALI (R)|Modarabas|Rights|0|Rights
MOHE|Mohib Exports Limited|Textile Weaving|Share|0|NC flag
MOIL|Morafco Industries Limited|Other|Unclassified|0|Unclassified
MOON|Moonlite (Pak) Limited|Woollen|Share|0|Outside ALLSHR
MQTM|Maqbool Textile Mills Limited|Textile Spinning|Share|0|
MRNS|Mehran Sugar Mills Limited|Sugar & Allied Industries|Share|1|
MSCL|Metropolitan Steel Corporation Limited|Engineering|Share|1|
MSOT|Masood Textile Mills Limited|Apparel|Share|1|
MTIL|Mian Textile Industries Limited|Textile Composite|Share|0|Outside ALLSHR
MTL|Millat Tractors Limited|Automobile Assembler|Share|1|
MUBT|Mubarak Textile Mills Limited|Textile Composite|Share|1|NC flag
MUGHAL|Mughal Iron & Steel Industries Limited|Engineering|Share|1|
MUGHALC|Mughal Iron & Steel Industries Ltd(C)|Engineering|Special listing|0|Special listing
MUGHALR1|Mughal Iron (R)|Other|Rights|0|Rights
MUKT|Mukhtar Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
MUREB|Murree Brewery Company Limited|Food & Personal Care Products|Share|0|
MWMP|Mandviwala Mauser Plastic Industries|Miscellaneous|Share|1|
MZSM|Mirza Sugar Mills Limited|Sugar & Allied Industries|Share|0|Outside ALLSHR
NAFL|National Fibres Limited|Synthetic & Rayon|Share|0|NC flag
NAGC|Nagina Cotton Mills Limited|Textile Spinning|Share|0|
NATF|National Foods Limited|Food & Personal Care Products|Share|0|
NATM|Nadeem Textile Mills Limited|Textile Spinning|Share|0|
NBP|National Bank of Pakistan|Commercial Banks|Share|0|
NCL|Nishat Chunian Limited|Textile Composite|Share|0|
NCML|Nazir Cotton Mills Limited|Textile Spinning|Share|1|NC flag
NCPL|Nishat Chunian Power Limited|Power Generation & Distribution|Share|1|
NESTLE|Nestle Pakistan Limited|Food & Personal Care Products|Share|1|
NETSOL|NetSol Technologies Limited|Technology & Communication|Share|1|
NEXT|Next Capital Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
NGLEL|Ningbo Green Light Energy Limited|Power Generation & Distribution|Share|0|
NIB|NIB Bank Limited|Commercial Banks|Share|0|Outside ALLSHR
NICL|Nimir Industrial Chemicals Limited|Chemical|Share|0|
NINA|Nina Industries Limited|Textile Composite|Share|0|NC flag
NMFL|Nirala MSR Foods Limited|Food & Personal Care Products|Share|0|NC flag
NML|Nishat Mills Limited|Textile Composite|Share|1|
NNAR|Naya Nazimabad Apartment REIT|Real Estate Investment Trust|REIT|1|REIT
NONS|Noon Sugar Mills Limited|Sugar & Allied Industries|Share|0|
NORS|Noor Silk Mills Limited|Synthetic & Rayon|Share|0|Outside ALLSHR
NOVENTRA|Noventra Limited|Chemical|Share|1|
NPL|Nishat Power Limited|Power Generation & Distribution|Share|0|
NPSM|N. P. Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
NRL|National Refinery Limited|Refinery|Share|1|
NRSL|Nimir Resins Limited|Chemical|Share|1|
NSRM|The National Silk & Rayon Mills Limited|Synthetic & Rayon|Share|1|
OBOY|Oilboy Energy Limited|Oil & Gas Marketing Companies|Share|0|NC flag
OBOYR1|Oilboy Energy(R)|Oil & Gas Marketing Companies|Rights|0|Rights
OCTOPUS|Octopus Digital Limited|Technology & Communication|Share|1|
OGDC|Oil & Gas Development Company Limited|Oil & Gas Exploration Companies|Share|1|
OLPL|OLP Financial Services Pakistan Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
OLPM|OLP Modaraba|Modarabas|Modaraba|1|Modaraba
OLSM|Olympia Spinning and Weaving Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
OML|Olympia Mills Limited|Miscellaneous|Share|1|
ORIXM|Orix Modaraba|Modarabas|Modaraba|0|Modaraba
ORM|Orient Rental Mod|Modarabas|Modaraba|1|Modaraba
OTSU|Otsuka Pakistan Limited|Pharmaceuticals|Share|1|
PABC|Pakistan Aluminium Beverage Cans Limited|Miscellaneous|Share|0|
PACE|Pace (Pakistan) Limited|Property|Share|0|
PAEL|Pak Elektron Limited|Cable & Electrical Goods|Share|1|
PAKCEM|Pakcem Limited|Cement|Share|0|Outside ALLSHR
PAKD|Pak Datacom Limited|Technology & Communication|Share|1|
PAKL|Pak Leather Crafts Limited|Leather & Tanneries|Share|0|
PAKMI|First Pak Modaraba|Other|Unclassified|0|Unclassified
PAKOXY|Pakistan Oxygen Limited|Chemical|Share|1|
PAKQATAR|Pak Qatar Family Takaful Limited|Insurance|Share|1|
PAKRI|Pakistan Reinsurance Company Limited|Insurance|Share|0|
PAKT|Pakistan Tobacco Company Limited|Tobacco|Share|0|
PASL|Pervez Ahmed Consultancy Services Ltd.|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|NC flag
PASM|Paramount Spinning Mills Limited|Textile Composite|Share|0|NC flag
PCAL|Pakistan Cables Limited|Cable & Electrical Goods|Share|0|
PCML|Punjab Cotton Mill|Textile Weaving|Share|0|Outside ALLSHR
PDGH|Prudential Discourt & Guarantee House Lt|Other|Unclassified|0|Unclassified
PECO|Pakistan Engineering Company Limited|Engineering|Share|1|NC flag
PGCL|Pakistan Gum & Chemicals Limited|Chemical|Share|0|Outside ALLSHR
PGF|PICIC Growth Fund|Close - End Mutual Fund|Closed fund|0|Closed fund
PGIC|Pakistan Guarantee Insurance Company Limited|Insurance|Share|0|Outside ALLSHR
PGLC|Pak-Gulf Leasing Company Limited|Leasing Companies|Share|0|
PHDL|Pakistan Hotels Developers Limited|Miscellaneous|Share|0|NC flag
PIAA|Pakistan International Airlines Corp|Other|Unclassified|0|Unclassified
PIAB|Pakistan International Airlines Corporat|Other|Unclassified|0|Unclassified
PIAHCLA|PIA Holding Company Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
PIAHCLB|PIA Holding Company LimitedB|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
PIBTL|Pakistan International Bulk Terminal|Transport|Share|1|
PICL|Pakistan Industrial & Commercial Leasing|Leasing Companies|Share|0|NC flag
PICT|Pakistan International Container|Transport|Share|1|
PIF|PICIC Investment Fund|Close - End Mutual Fund|Closed fund|0|Closed fund
PIL|PICIC Insurance Limited|Insurance|Share|0|NC flag
PIM|Popular Islamic Modaraba|Modarabas|Modaraba|1|Modaraba
PINL|Premier Insurance Limited|Insurance|Share|0|
PINLR|Premier Insurance Limited (RIGHT)|Insurance|Rights|0|Rights
PIOC|Pioneer Cement Limited|Cement|Share|1|
PKGI|The Pakistan General Insurance Co. Ltd.|Insurance|Share|0|
PKGP|Pakgen Power Limited|Power Generation & Distribution|Share|0|
PKGS|Packages Limited|Paper, Board & Packaging|Share|1|
PMI|First Prudential Modaraba|Modarabas|Modaraba|0|Modaraba
PMPK|Philip Morris (Pakistan) Limited|Tobacco|Share|0|Outside ALLSHR
PMRS|The Premier Sugar Mills|Sugar & Allied Industries|Share|0|
PNGRS|Pangrio Sugar Mills Limited|Sugar & Allied Industries|Share|0|Outside ALLSHR
PNSC|Pakistan National Shipping Corporation|Transport|Share|0|
POL|Pakistan Oilfields Limited|Oil & Gas Exploration Companies|Share|0|
POML|Punjab Oil Mills Limited|Vanaspati & Allied Industries|Share|1|
POWER|Power Cement Limited|Cement|Share|1|
POWERR1|Power Cement (R)|Other|Rights|0|Rights
PPL|Pakistan Petroleum Limited|Oil & Gas Exploration Companies|Share|1|
PPP|Pakistan Paper Products Limited|Paper, Board & Packaging|Share|1|
PPVC|Pakistan PVC Limited|Chemical|Share|0|NC flag
PQGTL|Pak Qatar General Takaful Limited|Insurance|Share|1|
PREMA|At-Tahur Limited|Food & Personal Care Products|Share|1|
PRET|Premium Textile Mills Limited|Textile Spinning|Share|0|
PRIB|Prudential Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|NC flag
PRIC|Progressive Insurance Company Limited|Insurance|Share|0|NC flag
PRL|Pakistan Refinery Limited|Refinery|Share|1|
PRLR1|Pak Refinery (R)|Other|Rights|0|Rights
PRWM|Prosperity Weaving Mills Limited|Textile Weaving|Share|0|
PSEL|Pakistan Services Limited|Miscellaneous|Share|0|
PSMC|Pak Suzuki Motor Company Limited|Automobile Assembler|Share|0|Outside ALLSHR
PSO|Pakistan State Oil Company Limited|Oil & Gas Marketing Companies|Share|1|
PSX|Pakistan Stock Exchange Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
PSYL|Pakistan Synthetics Limited|Synthetic & Rayon|Share|1|
PTC|Pakistan Telecommunication Company Ltd|Technology & Communication|Share|0|
PTL|Panther Tyres Ltd.|Automobile Parts & Accessories|Share|1|
PUDF|Prudential Stocks Fund Limited|Close - End Mutual Fund|Closed fund|0|Closed fund
QTECH|Quantum Data Technologies Limited|Technology & Communication|Share|1|
QUET|Quetta Textile Mills Limited|Textile Composite|Share|1|NC flag
QUICE|Quice Food Industries Limited|Food & Personal Care Products|Share|1|
QUSW|Quality Steel Works Limited|Other|Unclassified|0|Unclassified
RAVT|Ravi Textile Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
RCML|Reliance Cotton Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
REDCO|Redco Textiles Limited|Textile Composite|Share|1|
REGAL|Regal Ceramics Limited|Glass & Ceramics|Share|0|NC flag
REWM|Reliance Weaving Mills Limited|Textile Composite|Share|1|
RICL|Reliance Insurance Company Limited|Insurance|Share|0|
RMPL|Rafhan Maize Products Company Limited|Food & Personal Care Products|Share|1|
RPL|Roshan Packages Limited|Paper, Board & Packaging|Share|1|
RUBY|Ruby Textile Mills Limited|Textile Spinning|Share|1|NC flag
RUPL|Rupali Polyester Limited|Synthetic & Rayon|Share|1|
SAIF|Saif Textile Mills Limited|Textile Spinning|Share|0|
SALT|Salfi Textile Mills Limited|Other|Unclassified|0|Unclassified
SANE|Salman Noman Enterprises Limited|Textile Spinning|Share|0|NC flag
SANSM|Sanghar Sugar Mills Limited|Sugar & Allied Industries|Share|1|
SAPL|Sanofi-Aventis Pakistan Limited|Pharmaceuticals|Share|0|Outside ALLSHR
SAPT|Sapphire Textile Mills Limited|Textile Composite|Share|1|
SARC|Sardar Chemical Industries Limited|Chemical|Share|1|
SASML|Sindh Abadgars Sugar Mills Limited|Sugar & Allied Industries|Share|1|
SAZEW|Sazgar Engineering Works Limited|Automobile Assembler|Share|1|
SBL|Samba Bank Limited|Commercial Banks|Share|0|
SCBPL|Standard Chartered Bank (Pak) Ltd|Commercial Banks|Share|0|
SCHT|Schon Textiles Limited|Textile Composite|Share|0|NC flag
SCL|Shield Corporation Limited|Food & Personal Care Products|Share|0|Outside ALLSHR
SDIL|Saleem Denim Industries Limited|Textile Weaving|Share|0|Outside ALLSHR
SDOT|Sadoon Textile Industries Limited|Textile Weaving|Share|0|NC flag
SEARL|The Searle Company Limited|Pharmaceuticals|Share|1|
SEARLR1|Searl Company(R)|Other|Rights|0|Rights
SEL|Sitara Energy Limited|Power Generation & Distribution|Share|1|
SELECT|Select Technologies Limited|Technology & Communication|Share|0|
SEPCO|Southern Electric Power Company Limited|Power Generation & Distribution|Share|0|Outside ALLSHR
SEPL|Security Papers Limited|Paper, Board & Packaging|Share|0|
SERF|Service Fabrics Limited|Textile Weaving|Share|0|Outside ALLSHR
SERT|Service Industries Textiles Limited|Textile Spinning|Share|1|NC flag
SFAT|Safa Textiles Limited|Textile Composite|Share|0|NC flag
SFL|Sapphire Fibres Limited|Textile Composite|Share|0|
SFLL|SFL Limited|Textile Composite|Share|0|Outside ALLSHR
SGABL|SG.Allied Businesses Limited|Synthetic & Rayon|Share|1|NC flag
SGF|Service GlobalFootwear Limited|Leather & Tanneries|Share|1|
SGFL|S.G.Fiber Limited|Synthetic & Rayon|Share|0|Outside ALLSHR
SGPL|S.G. Power Limited|Power Generation & Distribution|Share|0|Outside ALLSHR
SGPLR|S.G.Power Limited(RIGHT)|Power Generation & Distribution|Rights|0|Rights
SHCI|Shaffi Chemical Industries Limited|Chemical|Share|0|NC flag
SHCM|Shadman Cotton Mills Limited|Textile Spinning|Share|1|
SHDT|Shadab Textile Mills Limited|Textile Spinning|Share|1|
SHDTR1|Shadab Textile Mills Limited(Right)|Textile Spinning|Rights|0|Rights
SHEL|Shell Pakistan Limited|Oil & Gas Marketing Companies|Share|0|Outside ALLSHR
SHEZ|Shezan International Limited|Food & Personal Care Products|Share|1|
SHFA|Shifa International Hospitals Limited|Miscellaneous|Share|1|
SHJS|Shahtaj Sugar Mills Limited|Sugar & Allied Industries|Share|0|
SHNI|Shaheen Insurance Company Limited|Insurance|Share|0|
SHSML|Shahmurad Sugar Mills Limited|Sugar & Allied Industries|Share|1|
SIBL|Security Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
SICL|Standard Insurance Company Limited|Insurance|Share|0|Outside ALLSHR
SIEM|Siemens (Pakistan) Engineering|Cable & Electrical Goods|Share|1|
SILK|Silkbank Limited|Commercial Banks|Share|0|Outside ALLSHR
SINDM|Sindh Modaraba|Modarabas|Modaraba|1|Modaraba
SING|Singer Pakistan |Cable & Electrical Goods|Share|0|Outside ALLSHR
SITC|Sitara Chemical Industries Limited|Chemical|Share|1|
SJTM|Sajjad Textile Mills Limited|Other|Unclassified|0|Unclassified
SKRS|Sakrand Sugar Mills Limited|Sugar & Allied Industries|Share|1|NC flag
SLCL|Security Leasing Corporation Limited|Leasing Companies|Share|0|NC flag
SLGL|Secure Logistics-Trax Group Limited|Transport|Share|1|
SLL|SME Leasing Limited|Leasing Companies|Share|0|NC flag
SLM|Service Long March Tyres Limited|Automobile Parts & Accessories|Share|1|
SLSO|Saleem Sugar Mills Limited|Sugar & Allied Industries|Share|0|Outside ALLSHR
SLSOPP||Sugar & Allied Industries|Share|0|Outside ALLSHR
SLSOPVI||Sugar & Allied Industries|Share|0|Outside ALLSHR
SLYT|Sally Textile Mills Limited|Textile Spinning|Share|0|NC flag
SMBL|Summit Bank Limited|Commercial Banks|Share|0|Outside ALLSHR
SMBLCPSA|Summit Bank|Commercial Banks|Share|0|Outside ALLSHR
SMBLCPSB|Summit Bank B|Commercial Banks|Share|0|Outside ALLSHR
SMCPL|Safe Mix Concrete Limited|Cement|Share|1|
SML|Shakarganj Limited|Sugar & Allied Industries|Share|1|NC flag
SMLR1||Sugar & Allied Industries|Share|0|Outside ALLSHR
SMTM|Samin Textiles Limited|Textile Weaving|Share|0|Outside ALLSHR
SNAI|Sana Industries Limited|Textile Spinning|Share|1|
SNBL|Soneri Bank Limited|Commercial Banks|Share|0|
SNGP|Sui Northern Gas Pipelines Limited|Oil & Gas Marketing Companies|Share|1|
SOYASUP|Agro Processors & Atmospheric Gases Ltd|Food & Personal Care Products|Share|1|
SPAC1|LSE SPAC-I Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|Outside ALLSHR
SPAC2|LSE SPAC-II Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
SPCL|Saudi Pak Consultancy Company Limited|Leasing Companies|Share|0|NC flag
SPEL|SPEL Limited|Paper, Board & Packaging|Share|1|
SPL|Sitara Peroxide Limited|Chemical|Share|1|NC flag
SPLC|Saudi Pak Leasing Company Limited|Leasing Companies|Share|0|Outside ALLSHR
SPLCTFC3||Leasing Companies|Share|0|Outside ALLSHR
SPSL|Sitara Petroleum Service Limited|Oil & Gas Marketing Companies|Share|1|
SPWL|Saif Power Limited|Power Generation & Distribution|Share|0|
SRR|Signature Residency REIT|Real Estate Investment Trust|REIT|1|REIT
SRSM|Sargodha Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
SRVI|Service Industries Limited|Leather & Tanneries|Share|1|
SSGC|Sui Southern Gas Company Limited|Oil & Gas Marketing Companies|Share|1|
SSIC|Silver Star Insurance Company Limited|Insurance|Share|0|NC flag
SSML|Saritow Spinning Mills Limited|Textile Spinning|Share|1|
SSOM|S.S.Oil Mills Limited|Vanaspati & Allied Industries|Share|1|
STCL|Shabbir Tiles & Ceramics Limited|Glass & Ceramics|Share|1|
STJT|Shahtaj Textile Limited|Textile Weaving|Share|1|
STL|Supernet Technologies Limited|Technology & Communication|Share|1|
STLR|Supernet Technologies Limited.(Right)|Technology & Communication|Rights|0|Rights
STML|Shams Textile Mills Limited|Textile Composite|Share|0|
STPL|Siddiqsons Tin Plate Limited|Miscellaneous|Share|0|
STYLERS|Stylers International Limited|Apparel|Share|1|
SUCM|Sunshine Cotton Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
SUHJ|Suhail Jute Mills Limited|Jute|Share|1|NC flag
SURAJ|Suraj Ghee Industries Limited|Vanaspati & Allied Industries|Share|0|NC flag
SURC|Suraj Cotton Mills Limited|Textile Composite|Share|1|
SUTM|Sunrays Textile Mills Limited|Textile Spinning|Share|0|
SWL|Standard Worldwide Limited|Insurance|Share|1|NC flag
SYM|Symmetry Group Limited|Technology & Communication|Share|1|
SYS|Systems Limited|Technology & Communication|Share|1|
SZTM|Shahzad Textile Mills Limited|Textile Spinning|Share|1|
TAJT|Taj Textile Mills Limited|Textile Composite|Share|0|NC flag
TATM|Tata Textile Mills Limited|Textile Spinning|Share|1|
TBL|Treet Battery Limited.|Automobile Parts & Accessories|Share|0|
TCLTC|Treet Corporation (Ptc)|Food & Personal Care Products|Share|0|Outside ALLSHR
TCORP|Tariq Corporation Limited|Sugar & Allied Industries|Share|1|
TCORPR1|Tariq Corporation (Pvt) Ltd (R)|Other|Rights|0|Rights
TCORPR2|Tariq Corporation Limited(Right)|Sugar & Allied Industries|Rights|0|Rights
TDIL|TPL Direct Insurance Limited|Insurance|Share|0|Outside ALLSHR
TELE|Telecard Limited|Technology & Communication|Share|1|
TGL|Tariq Glass Industries Limited|Glass & Ceramics|Share|1|
THALL|Thal Limited|Automobile Parts & Accessories|Share|0|
THAS|Taha Spinning Mills Limited|Textile Spinning|Share|0|Outside ALLSHR
THCCL|Thatta Cement Company Limited|Cement|Share|1|
TICL|The Thal Industries Corporation Limited|Sugar & Allied Industries|Share|1|
TISL|Tasdeeq Information Services Limited|Miscellaneous|Share|1|
TOMCL|The Organic Meat Company Limited|Food & Personal Care Products|Share|1|
TOWL|Towellers Limited|Textile Composite|Share|1|
TPL|TPL Corp Limited|Technology & Communication|Share|0|
TPLI|TPL Insurance Limited|Insurance|Share|0|Outside ALLSHR
TPLL|TPL Life Insurance Limited|Insurance|Share|0|
TPLP|TPL Properties Limited|Property|Share|1|
TPLRF1|TPL REIT Fund I|Real Estate Investment Trust|REIT|1|REIT
TPLT|TPL Trakker Limited|Technology & Communication|Share|0|
TREET|Treet Corporation Limited|Food & Personal Care Products|Share|1|
TREI|Transmission Engineering Industries Limited|Automobile Parts & Accessories|Share|0|Outside ALLSHR
TRG|TRG Pakistan Limited|Technology & Communication|Share|0|
TRIBL|Trust Investment Bank Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|NC flag
TRIPF|Tri-Pack Films Limited|Miscellaneous|Share|0|
TRPOL|Tri-Star Polyester Limited|Synthetic & Rayon|Share|0|Outside ALLSHR
TRSM|Trust Modaraba|Modarabas|Modaraba|1|Modaraba
TSBL|Trust Securities & Brokerage Limited|Inv. Banks / Inv. Cos. / Securities Cos.|Share|0|
TSMF|Tri-Star Mutual Fund Limited|Close - End Mutual Fund|Closed fund|0|Closed fund
TSML|Tandlianwala Sugar Mills Limited|Sugar & Allied Industries|Share|0|
TSPL|Tri-Star Power Limited|Power Generation & Distribution|Share|0|
UBDL|United Brands Limited|Miscellaneous|Share|1|
UBL|United Bank Limited|Commercial Banks|Share|0|
UBLGSFO||Other|Unclassified|0|Unclassified
UCAPM|Unicap Modaraba|Modarabas|Modaraba|0|Modaraba
UDLI|UDL International Limited|Miscellaneous|Share|1|
UDPL|United Distributors Pakistan Limited|Miscellaneous|Share|1|
UNIC|The United Insurance Company|Insurance|Share|0|
UNITY|Unity Foods Limited|Food & Personal Care Products|Share|0|
UNITYR1|Unity Foods(R)|Other|Rights|0|Rights
UPFL|Unilever Pakistan Foods Limited|Food & Personal Care Products|Share|1|
USMT|Usman Textile Mills Limited|Textile Composite|Share|0|NC flag
UVIC|The Universal Insurance Company Limited|Insurance|Share|0|
UVICR1|The Universal Insurance Co. Ltd Right|Insurance|Rights|0|Rights
WAFI|Wafi Energy Pakistan Limited|Oil & Gas Marketing Companies|Share|1|
WAHDAT|Wahdat Poultry Farm Limited|Food & Personal Care Products|Share|1|
WAHN|Wah Noble Chemicals Limited|Chemical|Share|1|
WASL|Wasl Mobility Modaraba|Modarabas|Modaraba|1|Modaraba
WASLR|Wasl Mobility Modaraba(Right)|Modarabas|Rights|0|Rights
WAVES|Waves Corporation Limited|Cable & Electrical Goods|Share|1|
WAVESAPP|Waves Home Appliances Limited|Cable & Electrical Goods|Share|1|
WAVESAPPR|Waves Home Appliances Limited(Right)|Cable & Electrical Goods|Rights|0|Rights
WAVESR1|Waves Singer Pakistan Limited (R)|Other|Rights|0|Rights
WHALE|Waves Home Appliances Limited|Cable & Electrical Goods|Share|0|Outside ALLSHR
WTL|Worldcall Telecom Limited|Technology & Communication|Share|0|
WYETH|Wyeth Pakistan Limited|Pharmaceuticals|Share|0|Outside ALLSHR
YOUW|Yousaf Weaving Mills Limited|Textile Weaving|Share|0|
ZAHID|Zahidjee Textile Mills Limited|Textile Composite|Share|1|
ZAL|Zarea Limited|Technology & Communication|Share|1|
ZALR|Zarea Limited Right|Technology & Communication|Rights|0|Rights
ZELP|Zeal Pak Cement Factory Limited|Cement|Share|0|NC flag
ZHCM|Zahur Cotton Mills Limited|Textile Composite|Share|0|Outside ALLSHR
ZIL|ZIL Limited|Food & Personal Care Products|Share|1|
ZTL|Zephyr Textiles Limited|Textile Weaving|Share|1|
ZUMA|Zuma Resources Limited|Technology & Communication|Share|0|"""
DEBT_LIST = r"""P01GHS020927|1 Yr Dis GoP Hybrid Sukuk Mat-02-Sep-27|GoP Sukuk|September 02, 2027
P01GHS050827|1 Yr Dis GoP Hybrid Sukuk Mat-05-Aug-27|GoP Sukuk|August 05, 2027
P01GHS080727|1 Yr Dis GoP Hybrid Sukuk Mat-08-Jul-27|GoP Sukuk|July 08, 2027
P01GHS091227|1-Year GoP Hybrid Sukuk Mat-09-Dec-27|GoP Sukuk|December 09, 2027
P01GHS100627|1 Yr Dis GoP Hybrid Sukuk Mat-10-Jun-27|GoP Sukuk|June 10, 2027
P01GHS111127|1 Yr Dis GoP Hybrid Sukuk Mat-11-Nov-27|GoP Sukuk|November 11, 2027
P01GHS130527|1 Yr DIS GoP Hybrid Sukuk Mat-13-May-27|GoP Sukuk|May 13, 2027
P01GHS141027|1 Yr Dis GoP Hybrid Sukuk Mat-14-Oct-27|GoP Sukuk|October 14, 2027
P01GHS150427|1 Yr DIS GoP Hybrid Sukuk Mat-15-Apr-27|GoP Sukuk|April 15, 2027
P01GHS160927|1-Yr Dis GoP Hybrid Sukuk Mat-16-Sep-27|GoP Sukuk|September 16, 2027
P01GHS190827|1 Yr Dis GoP Hybrid Sukuk Mat-19-Aug-27|GoP Sukuk|August 19, 2027
P01GHS200527|1 Yr Dis GoP Hybrid Sukuk Mat -20-May-27|GoP Sukuk|May 20, 2027
P01GHS220727|1 Yr Dis GoP Hybrid Sukuk Mat-22-Jul-27|GoP Sukuk|July 22, 2027
P01GHS230627|1 Yr Dis GoP Hybrid Sukuk Mat-23-Jun-27|GoP Sukuk|June 23, 2027
P01GHS251127|1 Yr Dis GoP Hybrid Sukuk Mat-25-Nov-27|GoP Sukuk|November 25, 2027
P01GHS281027|1-Yr DIS GoP Hybrid Sukuk Mat-28-Oct-27|GoP Sukuk|October 28, 2027
P01GHS290427|1 Yr DIS GoP Hybrid Sukuk Mat-29-Apr-27|GoP Sukuk|April 29, 2027
P01GHS300927|1 Yr GoP Hybrid Sukuk Mat-30-Sep-27|GoP Sukuk|September 30, 2027
P01GIS080227|1 Year GIS Discounted Mat - 08-Feb-27|GoP Sukuk|February 08, 2027
P01GIS210127|1 Year GIS Discounted Mat - 21-Jan-27|GoP Sukuk|January 21, 2027
P01GIS250327|1 Year GIS Discounted Mat - 25-Mar-27|GoP Sukuk|March 25, 2027
P03FRR020528|3 Year Fixed Rental Rate Mat.02-05-2028|GoP Sukuk|May 02, 2028
P03FRR050829|3 Yr FRR GoP Hybrid Sukuk Mat- 05-Aug-29|GoP Sukuk|August 05, 2029
P03FRR070328|3 Year Fixed Rental Rate Mat.07-03-28|GoP Sukuk|March 07, 2028
P03FRR081029|3 Yr FRR GoP Hybrid Sukuk Mat- 08-Oct-29|GoP Sukuk|October 08, 2029
P03FRR090128|3 Year Fixed Rental Rate Mat.09-01-28|GoP Sukuk|January 09, 2028
P03FRR100527|3 Year Fixed Rental Rate - Mat.10-May-27|GoP Sukuk|May 10, 2027
P03FRR141128|3 Year Fixed Rental Rate Mat 14-11-28|GoP Sukuk|November 14, 2028
P03FRR171229|3 Yr FRR GoP Hybrid Sukuk Mat-17-Dec-29|GoP Sukuk|December 17, 2029
P03FRR180629|3 Yr FRR GoP Hybrid Sukuk Mat- 18-Jun-29|GoP Sukuk|June 18, 2029
P03FRR180927|3 Year Fixed Rental Rate Mat. 18-09-27|GoP Sukuk|September 18, 2027
P03FRR211027|3 Year Fixed Rental Rate Mat.21-10-27|GoP Sukuk|October 21, 2027
P03FRR220129|3 Year Fixed Rental Rate Mat - 22-Jan-29|GoP Sukuk|January 22, 2029
P03FRR240127|3 Year Fixed Rental Rate-Mat. 24-Jan-27|GoP Sukuk|January 24, 2027
P03FRR280627|3 Year Fixed Rental Rate - Mat.28-Jun-27|GoP Sukuk|June 28, 2027
P03FRR300528|3 Year Fixed Rental Rate Mat. 30-05-2028|GoP Sukuk|May 30, 2028
P03FRR300928|3 Year Fixed Rental Rate Mat.30-09-2028|GoP Sukuk|September 30, 2028
P03GHS040227|3-Month Dis Hybrid Sukuk Mat-04-Feb-27|GoP Sukuk|February 04, 2027
P03GHS040327|3-Month Dis Hybrid Sukuk Mat-04-Mar-27|GoP Sukuk|March 04, 2027
P03GHS070127|3-Month Dis Hybrid Sukuk Mat-07-Jan-27|GoP Sukuk|January 07, 2027
P03GHS180227|3-Month Dis Hybrid Sukuk Mat-18-Feb-27|GoP Sukuk|February 18, 2027
P03GHS210127|3-Month Dis Hybrid Sukuk Mat-21-Jan-27|GoP Sukuk|January 21, 2027
P03GHS241226|3-Month Dis Hybrid Sukuk Mat-24-Dec-26|GoP Sukuk|December 24, 2026
P03GVR190528|3 Yr Green Variable Rate - Mat.19-05-28|GoP Sukuk|May 19, 2028
P03VRR090128|3 Yr Variable Rental Rate -Mat.09-01-28|GoP Sukuk|January 09, 2028
P03VRR100527|3 Yr Variable Rental Rate -Mat.10-May-27|GoP Sukuk|May 10, 2027
P03VRR180927|3 Yr Variable Rental Rate Mat 18-09-27|GoP Sukuk|September 18, 2027
P03VRR211027|3 Yr Variable Rental Rate -Mat.21-Oct-27|GoP Sukuk|October 21, 2027
P03VRR240127|3 Yr Variable Rental Rate -Mat.24-Jan-27|GoP Sukuk|January 24, 2027
P03VRR280627|3 Yr Variable Rental Rate -Mat.28-Jun-27|GoP Sukuk|June 28, 2027
P05FRR050831|5 Yr FRR GoP Hybrid Sukuk Mat- 05-Aug-31|GoP Sukuk|August 05, 2031
P05FRR070330|5 Yr Fixed Rental Rate - Mat. 07-Mar-30|GoP Sukuk|March 07, 2030
P05FRR081031|5 Yr FRR GoP Hybrid Sukuk Mat- 08-Oct-31|GoP Sukuk|October 08, 2031
P05FRR090130|5 Yr Fixed Rental Rate - Mat. 09-Jan-30|GoP Sukuk|January 09, 2030
P05FRR100529|5 Yr Fixed Rental Rate -Mat. 10-May-29|GoP Sukuk|May 10, 2029
P05FRR141130|5 Year Fixed Rental Rate Mat 14-11-30|GoP Sukuk|November 14, 2030
P05FRR171231|5 Yr FRR GoP Hybrid Sukuk Mat-17-Dec-31|GoP Sukuk|December 17, 2031
P05FRR180631|5 Yr FRR GoP Hybrid Sukuk Mat- 18-Jun-31|GoP Sukuk|June 18, 2031
P05FRR180929|5 Yr Fixed Rental Rate Mat. 18-09-29|GoP Sukuk|September 18, 2029
P05FRR211029|5 Yr Fixed Rental Rate - Mat. 21-Oct-29|GoP Sukuk|October 21, 2029
P05FRR220131|5 Year Fixed Rental Rate Mat - 22-Jan-31|GoP Sukuk|January 22, 2031
P05FRR240129|5 Yr Fixed Rental Rate -Mat. 24-Jan-29|GoP Sukuk|January 24, 2029
P05FRR280629|5 Yr Fixed Rental Rate - Mat.28-Jun-29|GoP Sukuk|June 28, 2029
P05FRR300530|5 Yr Fixed Rental Rate - Mat. 30-May-30|GoP Sukuk|May 30, 2030
P05FRR300930|5 Year Fixed Rental Rate Mat.30-09-2030|GoP Sukuk|September 30, 2030
P05VRR020530|5 Yr Variable Rental Rate -Mat.02-05-30|GoP Sukuk|May 02, 2030
P05VRR090130|5 Yr Variable Rental Rate -Mat.09-01-30|GoP Sukuk|January 09, 2030
P05VRR100529|5 Yr Variable Rental Rate -Mat.10-May-29|GoP Sukuk|May 10, 2029
P05VRR180929|5 Yr Variable Rental Rate - Mat.18-09-29|GoP Sukuk|September 18, 2029
P05VRR211029|5 Yr Variable Rental Rate -Mat.21-Oct-29|GoP Sukuk|October 21, 2029
P05VRR240129|5 Yr Variable Rental Rate -Mat.24-Jan-29|GoP Sukuk|January 24, 2029
P05VRR280629|5 Yr Variable Rental Rate -Mat.28-06-29|GoP Sukuk|June 28, 2029
P05VRR300530|5 Yr Variable Rental Rate - Mat.30-05-30|GoP Sukuk|May 30, 2030
P06GHS010427|6-Month Dis Hybrid Sukuk Mat-01-Apr-27|GoP Sukuk|April 01, 2027
P06GHS040227|6 Month Dis Hybrid Sukuk Mat-04-Feb-27|GoP Sukuk|February 04, 2027
P06GHS040327|6-Month Dis Hybrid Sukuk Mat-04-Mar-27|GoP Sukuk|March 04, 2027
P06GHS100627|6-Month Dis Hybrid Sukuk Mat-10-Jun-27|GoP Sukuk|June 10, 2027
P06GHS130527|6-Month Dis Hybrid Sukuk Mat-13-May-27|GoP Sukuk|May 13, 2027
P06GHS150427|6-Month Dis Hybrid Sukuk Mat-15-Apr-27|GoP Sukuk|April 15, 2027
P06GHS180227|6 Month Dis Hybrid Sukuk Mat-18-Feb-27|GoP Sukuk|February 18, 2027
P06GHS210127|6 Month Dis Hybrid Sukuk Mat-21-Jan-27|GoP Sukuk|January 21, 2027
P06GHS270527|6-Month Dis Hybrid Sukuk Mat-27-May-27|GoP Sukuk|May 27, 2027
P06GHS290427|6-Month Dis Hybrid Sukuk Mat-29-Apr-27|GoP Sukuk|April 29, 2027
P07FRR171233|7 Yr FRR GoP Hybrid Sukuk Mat-17-Dec-33|GoP Sukuk|December 17, 2033
P10FRR090135|10 Year Fixed Rental Rate Mat. 09-01-35|GoP Sukuk|January 09, 2035
P10FRR171236|10 Yr FRR GoP Hybrid Sukuk Mat-17-Dec-36|GoP Sukuk|December 17, 2036
P10FRR180934|10 Year Fixed Rental Rate Mat. 18-09-34|GoP Sukuk|September 18, 2034
P10FRR211034|10 Year Fixed Rental Rate Mat. 21-10-34|GoP Sukuk|October 21, 2034
P10FRZ050836|10 Year FRR Zero Coupon Mat 05-Aug-36|GoP Sukuk|August 05, 2036
P10FRZ141135|10 Year FRR Zero Coupon Mat 14-11-35|GoP Sukuk|November 14, 2035
P10FRZ151035|10 YEAR FRR ZERO COUPON MAT. 15-OCT-35|GoP Sukuk|October 15, 2035
P10FRZ220136|10 Year FRR Zero Coupon Mat - 22-Jan-36|GoP Sukuk|January 22, 2036
P10FRZ240735|10 Year FRR Zero Coupon Mat.24-Jul-35|GoP Sukuk|July 24, 2035
P10FRZ300535|10 Year FRR Zero Coupon Mat.30-May-35|GoP Sukuk|May 30, 2035
P10VRR020535|10 Yr Variable Rental Rate -Mat.02-05-35|GoP Sukuk|May 02, 2035
P10VRR070335|10 Yr Variable Rental Rate -Mat.07-03-35|GoP Sukuk|March 07, 2035
P10VRR090135|10 Yr Variable Rental Rate -Mat.09-01-35|GoP Sukuk|January 09, 2035
P10VRR111235|10 Yr Variable Rental Rate Mat 11-Dec-35|GoP Sukuk|December 11, 2035
P10VRR151036|10 Yr VRR GoP Hybrid Sukuk Mat-15-Oct-36|GoP Sukuk|October 15, 2036
P10VRR160436|10 Yr VRR GoP Hybrid Sukuk Mat-16-Apr-36|GoP Sukuk|April 16, 2036
P10VRR180934|10 Yr Variable Rental Rate -Mat.18-09-34|GoP Sukuk|September 18, 2034
P10VRR211034|10 Yr Variable Rental Rate -Mat.21-10-34|GoP Sukuk|October 21, 2034
P10VRR220136|10 Yr Variable Rental Rate Mat-22-Jan-36|GoP Sukuk|January 22, 2036
P10VRR230736|10 Yr VRR GoP Hybrid Sukuk Mat-23-Jul-36|GoP Sukuk|July 23, 2036
P10VRR300535|10 Yr Variable Rental Rate-Mat.30-05-35|GoP Sukuk|May 30, 2035
P10VRR300935|10Year Variable Rental Rate Mat.30-09-35|GoP Sukuk|September 30, 2035
BAFLTFC6|Bank Al-Falah(TFC6|Public debt|March 26, 2043
BIPLSC|Bank IslamiSC|Public debt|May 01, 2045
BIPLSC2|BankIslami SC II|Public debt|March 01, 2054
KELSC5|K-Electric(Sukuk5)|Public debt|August 03, 2027
KELSTSC|KEL Short Term Sukuk|Public debt|September 03, 2026
SNBLTFC3|Soneri Bank(TFC3)|Public debt|December 06, 2043
UBLTFC5|United Bank(TFC5)|Public debt|January 29, 2044
AKBLTFC6|Askari Bank(TFC6)|Private placements|July 03, 2048
BAFLTFC8|Bank Alfalah(TFC8)|Private placements|December 21, 2047
BAFLTFC9|Bank Alfalah Limited|Private placements|July 08, 2036
BAHLTFC10|BANK AL HABIB LTD. (10TH ISSUE)|Private placements|December 23, 2032
BAHLTFC9|Bank Al-Habib(TFC9|Private placements|April 25, 2047
BOPTFC2|Bank Of Punjab(TFC|Private placements|June 20, 2052
FABLSC|Faysal Bank Sukuk|Private placements|May 25, 2036
HBLTFC2|Habib Bank(TFC2)|Private placements|September 26, 2049
HBLTFC3|Habib Bank (TFC3)|Private placements|December 28, 2050
JSBLTFC2|JS Bank Ltd(TFC2)|Private placements|December 31, 2048
JSBLTFC3|JS Bank(TFC)|Private placements|December 28, 2028
JSBLTFC4|JS BANK (TFC)|Private placements|August 30, 2033
JSBLTFC5|JS Bank TFC 2026|Private placements|July 06, 2036
KELSC6|K-Electric LtdSC6|Private placements|November 23, 2029
KFGB1|Kashf Foundation Gender Bond|Private placements|December 08, 2026
MMBLTFC|Mobilink Microfinance Bank TFC|Private placements|November 23, 2029
MUGHALSC|Mughal Steel Sukuk|Private placements|March 02, 2026
MUGHALSTSC|Mughal Iron Short Term Sukuk|Private placements|August 14, 2026
PFSLTFC|Parwaz Green Bond TFC|Private placements|May 16, 2028
PREMASTSC|At-Tahur Limited|Private placements|March 29, 2027
SBLTFC|Samba Bank Ltd.(TF|Private placements|March 01, 2031
SITCSC4|Sitara Chemical Ind. Ltd Sukuk|Private placements|February 13, 2032
SNBLTFC4|SONERI BANK LIMITED (4TH ISSUE)|Private placements|December 26, 2032
THCCLSC|Thatta Cement Company Limited - Sukuk|Private placements|October 13, 2029
TPLPTFC2|TPL Properties Limited|Private placements|December 29, 2024
TPLSC|TPL Corp Ltd.(SC)|Private placements|June 23, 2027
TPLTFC3|TPLCorp(TFC3)|Private placements|June 28, 2027
P02PFL031026|2 Year PIB Floater - Mat.03-Oct-26|Government debt|October 03, 2026
P02PFL090127|2 Year PIB Floater - Mat.09-Jan-26|Government debt|January 09, 2027
P02PFL121226|2 Year PIB Floater - Mat.12-Dec-26|Government debt|December 12, 2026
P02PIB050828|2-Year PIB Zero Coupon Mat - 05-Aug-28|Government debt|August 05, 2028
P02PIB150128|2-Year PIB Fixed Mat. Date 15-Jan-28|Government debt|January 15, 2028
P02PIB160127|2-Year PIB Fixed Mat. Date 16-Jan-27|Government debt|August 16, 2027
P02PIB170727|2-Year PIB Fixed Mat.Date 17-07-27|Government debt|July 17, 2027
P02PIB200926|2-Year PIB Fixed Mat.Date 20-09-26|Government debt|September 20, 2026
P03PFL070227|3 Year PIB Floater - Mat.07-Feb-27|Government debt|February 07, 2027
P03PFL191026|P03PFL191026|Government debt|October 19, 2026
P03PFL210926|P03PFL210926|Government debt|September 21, 2026
P03PIB150129|3-Year PIB Fixed Mat. Date 15-Jan-29|Government debt|January 15, 2029
P03PIB150227|3 Years Fixed PIB Mat.15-Feb-27|Government debt|February 15, 2027
P03PIB160128|3 Year Fixed PIB - Mat.16-Jan-28|Government debt|January 16, 2028
P03PIB170728|3-Year PIB Fixed Mat.Date 17-07-28|Government debt|July 17, 2028
P03PIB190529|3 Year PIB Fixed -Mat 19-May-29|Government debt|May 19, 2029
P03PIB200927|3 Years Fixed PIB - Mat.20-Sep-27|Government debt|September 20, 2027
P05PFL031029|5 Year PIB Floater - Mat.03-Oct-29|Government debt|July 03, 2029
P05PFL050929|5 Year PIB Floater - Mat.05-Sep-29|Government debt|September 05, 2029
P05PFL060428|P05PFL060428|Government debt|April 06, 2028
P05PFL070229|5 Year PIB Floater - Mat.07-Feb-29|Government debt|February 07, 2029
P05PFL090130|5 Year PIB Floater - Mat.09-Jan-30|Government debt|January 09, 2030
P05PFL100828|5 Year PIB Floater - Mat.10-Aug-28|Government debt|August 10, 2028
P05PFL121229|5 Year PIB Floater - Mat.12-Dec-29|Government debt|December 12, 2029
P05PFL141129|5 Year PIB Floater - Mat.14-Nov-29|Government debt|September 14, 2029
P05PFL141228|5 Year PIB Floater - Mat.14-Dec-28|Government debt|December 14, 2028
P05PFL161127|P05PFL161127|Government debt|November 17, 2027
P05PFL170430|5 Year PIB Floater - Mat.17-Apr-30|Government debt|April 17, 2030
P05PFL171127|5 Year PIB Floater - Mat.17-Nov-27|Government debt|November 17, 2027
P05PFL180429|5 Year PIB Floater - Mat.18-Apr-29|Government debt|April 18, 2029
P05PFL191028|P05PFL191028|Government debt|October 19, 2028
P05PFL210928|P05PFL210928|Government debt|September 21, 2028
P05PFL270629|5 Year PIB Floater - Mat.27-Jun-29|Government debt|June 27, 2029
P05PIB131027|P05PIB131027|Government debt|October 13, 2027
P05PIB150131|5-Year PIB Fixed Mat. Date 15-Jan-31|Government debt|January 15, 2031
P05PIB160130|5 Years Fixed PIB - Mat.16-Jan-30|Government debt|January 16, 2030
P05PIB170129|5 Years Fixed PIB - Mat.17-Jan-29|Government debt|January 17, 2029
P05PIB170730|5-Year PIB Fixed Mat. Date 17-07-30|Government debt|July 17, 2030
P05PIB190531|5 Year PIB Fixed - Mat 19-May-31|Government debt|May 19, 2031
P05PIB200929|5 Years Fixed PIB - Mat. 20-Sep-29|Government debt|September 20, 2029
P05PIB290427|P05PIB290427|Government debt|April 29, 2027
P10PFA221030|10 Year PIB Floater - Mat.22-Oct-30|Government debt|October 22, 2030
P10PFL031034|10 Year PIB Floater - Mat.03-Oct-34|Government debt|October 03, 2034
P10PFL041131|10 Year PIB Floater - Mat.14-Nov-31|Government debt|November 04, 2031
P10PFL050934|10 Year PIB Floater - Mat.05-Sep-34|Government debt|September 05, 2034
P10PFL070234|10 Year PIB Floater - Mat.07-Feb-34|Government debt|February 07, 2034
P10PFL080136|10 Year PIB Floater Mat - 08-Jan-36|Government debt|January 08, 2036
P10PFL090135|10 Year PIB Floater - Mat.09-Jan-35|Government debt|January 09, 2035
P10PFL090828|10 Year PIB Floater - Mat.09-Aug-28|Government debt|August 09, 2028
P10PFL100735|10-Year PIB Floating Rate Mat.Date100735|Government debt|July 10, 2035
P10PFL121234|10 Year PIB Floater - Mat.12-Dec-34|Government debt|December 12, 2034
P10PFL141134|10 Year PIB Floater - Mat.14-Nov-34|Government debt|November 14, 2034
P10PFL141233|10 Year PIB Floater - Mat.14-Dec-33|Government debt|December 14, 2033
P10PFL170435|10 Year PIB Floater - Mat.17-Apr-35|Government debt|April 17, 2035
P10PFL180429|10 Year PIB Floater - Mat.18-Apr-29|Government debt|April 18, 2029
P10PFL180434|10 Year PIB Floater - Mat.18-Apr-34|Government debt|April 18, 2034
P10PFL180630|10 Year PIB Floater - Mat.18-Jun-30|Government debt|June 18, 2030
P10PFL210229|10 Year PIB Floater - Mat.21-Feb-29|Government debt|February 21, 2029
P10PFL210329|10 Year PIB Floater - Mat.21-Mar-29|Government debt|March 21, 2029
P10PFL220829|P10PFL220829|Government debt|August 22, 2029
P10PFL250729|10 Year PIB Floater - Mat.25-Jul-29|Government debt|July 25, 2029
P10PFL270629|10 Year PIB Floater - Mat.27-Jun-29|Government debt|June 27, 2029
P10PFL280628|10 Year PIB Floater - Mat.28-Jun-28|Government debt|June 28, 2028
P10PFL290535|10 Year PIB Floater - Mat.29-May-35|Government debt|May 29, 2035
P10PFL300529|10 Year PIB Floater - Mat.30-May-29|Government debt|May 30, 2029
P10PFL310528|10 Year PIB Floater - Mat.31-May-28|Government debt|May 31, 2028
P10PIB101133|10 Years Fixed PIB - Mat.10-Nov-33|Government debt|November 10, 2033
P10PIB101230|P10PIB101230|Government debt|December 10, 2030
P10PIB120728|P10PIB120728|Government debt|July 12, 2028
P10PIB150136|10-Year PIB Fixed Mat. Date 15-Jan-36|Government debt|January 15, 2036
P10PIB160135|10 Years Fixed PIB - Mat.16-Jan-35|Government debt|January 16, 2035
P10PIB170735|10-Year PIB Fixed Mat. Date 17-07-35|Government debt|July 17, 2035
P10PIB190536|10 Year PIB Fixed Mat - 19-May-36|Government debt|May 19, 2036
P10PIB190929|P10PIB190929|Government debt|September 19, 2029
P10PIB200934|10 Years Fixed PIB - Mat. 20-Sep-34|Government debt|September 20, 2034
P10PIB291226|10 Years Fixed PIB - Mat.29-Dec-26|Government debt|December 29, 2026
P10PIB301132|10 Year Fixed PIB - Mat.30-Nov-32|Government debt|November 30, 2032
P12TB251127|12-Month Treasury Bill Mat - 25-Nov-27|Government debt|November 25, 2027
P15PIB050841|15 Year FRR zero Coupon Mat -05-Aug-41|Government debt|August 05, 2041
P15PIB150141|15 Year FRR Zero Coupon Mat 15-Jan-41|Government debt|January 15, 2041
P15PIB160435|15 Year PIB Fixed - Mat.16-Apr-35|Government debt|April 16, 2035
P15PIB190640|15 Year PIB Fixed - Mat.19-June-40|Government debt|June 19, 2040
P20PIB180831|20 Year PIB Fixed - Mat.18-Aug-31|Government debt|October 18, 2031
P20PIB190939|20 Year PIB Fixed - Mat.19-Sep-39|Government debt|September 19, 2039
P20PIB300828|20 Year PIB Fixed - Mat.30-Aug-28|Government debt|August 30, 2028
P20PIB311026|20 Year PIB Fixed - Mat.31-Oct-26|Government debt|October 31, 2026
PK01TB011026|1-Month Treasury Bill Mat - 01-Oct-26|Government debt|October 01, 2026
PK01TB030926|1-Month Treasury Bills - 03-Sep-26|Government debt|September 03, 2026
PK01TB060826|1 Month Treasury Bill Mat - 06-Aug-26|Government debt|August 06, 2026
PK01TB070127|1-Month Treasury Bill Mat - 07-Jan-27|Government debt|January 07, 2027
PK01TB101226|1-Month Treasury Bill Mat - 10-Dec-26|Government debt|December 10, 2026
PK01TB121126|1-Month Treasury Bills - 12-Nov-26|Government debt|November 12, 2026
PK01TB170926|1-Month Treasury Bills- 17-Sep-26|Government debt|September 17, 2026
PK01TB200826|1 Month Treasury Bill Mat - 20-Aug-26|Government debt|August 20, 2026
PK01TB241226|1-Month Treasury Bill Mat 24-Nov-26|Government debt|December 24, 2026
PK01TB261126|1-Month Treasury Bill Mat - 26-Nov-26|Government debt|November 26, 2026
PK01TB291026|1 Month Treasury Bills - 29-Oct-26|Government debt|October 29, 2026
PK03TB011026|3 Month Treasury Bill Mat 01-Oct-26|Government debt|October 01, 2026
PK03TB030926|3 Month Treasury Bill Mat - 03-Sep-26|Government debt|September 03, 2026
PK03TB040227|3-Month Treasury Bill Mat - 04-Feb-27|Government debt|February 04, 2027
PK03TB040327|3-Month Treasury Bill Mat - 04-Mar-27|Government debt|March 04, 2027
PK03TB060826|3 Month Treasury Bill Mat - 06-Aug-26|Government debt|August 06, 2026
PK03TB070127|3-Month Treasury Bills - 07-Jan-27|Government debt|January 07, 2027
PK03TB101226|3-Month Treasury Bills - 10-Dec-26|Government debt|December 10, 2026
PK03TB121126|3-Month Treasury Bills- 12-Nov-26|Government debt|November 12, 2026
PK03TB151026|3 Month Treasury Bill Mat - 15-Oct-26|Government debt|October 15, 2026
PK03TB170926|3 MOnth Treasury Bill - Mat - 17-Sep-26|Government debt|September 17, 2026
PK03TB180227|3-Month Treasury Bill Mat - 18-Feb-27|Government debt|February 18, 2027
PK03TB200826|3 Month Treasury Bill Mat - 20-Aug-26|Government debt|August 20, 2026
PK03TB210127|-Month Treasury Bill Mat - 21-Jan-27|Government debt|January 21, 2027
PK03TB241226|3 Month Treasury Bills - 24-Dec-26|Government debt|December 24, 2026
PK03TB261126|3-Month Treasury Bill Mat - 04-Sep-26|Government debt|November 26, 2026
PK03TB291026|3-Month Treasury Bills - 29-Oct-26|Government debt|October 29, 2026
PK06TB010427|6 Month Treasury Bills - 1-Apr-26|Government debt|April 01, 2027
PK06TB011026|6-Month Treasury Bills Mat 1-Oct-26|Government debt|October 01, 2026
PK06TB030926|6 Month Treasury Bills mat - 03-Sep-26|Government debt|September 03, 2026
PK06TB040227|6-Month Treasury Bills - 04-Feb-27|Government debt|February 04, 2027
PK06TB040327|6-Month Treasury Bill Mat - 04-Mar-27|Government debt|March 04, 2027
PK06TB060826|6 Months Treasury Bills Mat - 06-Aug-26|Government debt|August 06, 2026
PK06TB070127|6 Month Treasury Bill Mat 07-Jan-27|Government debt|January 07, 2027
PK06TB100627|6-Month Treasury Bill Mat - 10-Jun-27|Government debt|June 10, 2027
PK06TB101226|6 Month Treasury Bill Mat - 10-Dec-26|Government debt|December 10, 2026
PK06TB121126|6 Month Treasury Bill Mat - 12-Nov-26|Government debt|November 12, 2026
PK06TB130527|6-Month Treasury Bill Mat - 13-May-27|Government debt|May 13, 2027
PK06TB150427|6-Month Treasury Bills - 15-Apr-27|Government debt|April 15, 2027
PK06TB151026|6-Month Treasury Bills - 15-Oct-26|Government debt|October 15, 2026
PK06TB180227|6-Month Treasury Bills- 18-Feb-27|Government debt|February 18, 2027
PK06TB180327|6-Month Treasury Bills - 18-Mar-27|Government debt|March 18, 2027
PK06TB200826|6 Month Treasury Bills Mat - 20-Aug-26|Government debt|August 20, 2026
PK06TB241226|6 Month Treasury Bill - Mat - 24-Dec-26|Government debt|December 24, 2026
PK06TB261126|6 Month Treasury Bill Mat - 26-Nov-26|Government debt|November 26, 2026
PK06TB270527|6-Month Treasury Bill Mat - 27-May-27|Government debt|May 27, 2027
PK06TB290427|6-Month Treasury Bill Mat - 29-Apr-27|Government debt|April 29, 2027
PK06TB291026|6 Month Treasury Bills Mat - 29-Oct-26|Government debt|October 29, 2026
PK12TB010427|12-Month Treasury Bills Mat 1-Apr-27|Government debt|April 01, 2027
PK12TB011026|12-Month Treasury Bill Mat - 01-10-26|Government debt|October 01, 2026
PK12TB020927|12-Month Treasury Bill Mat - 02-Sep-27|Government debt|September 02, 2027
PK12TB030926|12 Month Treasury Bills -03-Sep-26|Government debt|September 03, 2026
PK12TB040227|12 Month Treasury Bills Mat - 04-Feb-27|Government debt|February 04, 2027
PK12TB040327|12 Month Treasury Bills Mat - 04-Mar-27|Government debt|March 04, 2027
PK12TB050827|12-Month Treasury Bills - 05-Aug-27|Government debt|August 05, 2027
PK12TB060826|12 Month Treasury Bills -06-Aug-26|Government debt|August 06, 2026
PK12TB070127|12 Month Treasury Bills Mat - 07-Jan-27|Government debt|January 07, 2027
PK12TB080727|12 Month Treasury Bill Mat 08-Jul-27|Government debt|July 08, 2027
PK12TB091227|12-Month Treasury Bill Mat - 09-Dec-27|Government debt|December 09, 2027
PK12TB100627|12 Month Treasury Bill Mat - 10-Jun-27|Government debt|June 10, 2027
PK12TB101226|12 Months Treasury Bills Mat - 11-Dec-26|Government debt|December 10, 2026
PK12TB111127|12-Month Treasury Bill Mat - 11-Nov-27|Government debt|November 11, 2027
PK12TB121126|12 Month Treasury Bills Mat - 12-Nov-26|Government debt|November 12, 2026
PK12TB130527|12 Month Treasury Bill Mat - 13-May-27|Government debt|May 13, 2027
PK12TB141027|12-Month Treasury Bills - 14-Oct-27|Government debt|October 14, 2027
PK12TB150427|12 Month Treasury Bills - 15-Apr-27|Government debt|April 15, 2027
PK12TB151026|12 Month Treasury Bills Mat- 15-10-26|Government debt|October 15, 2026
PK12TB160927|12-Month Treasury Bills - 16-Sep-27|Government debt|September 16, 2027
PK12TB170926|12-Month Treasury Bills Mat - 17-09-26|Government debt|September 17, 2026
PK12TB180227|12-Month Treasury Bills- 18-Feb-27|Government debt|February 18, 2027
PK12TB190827|12-Month Treasury Bills- 19-Aug-27|Government debt|August 19, 2027
PK12TB200826|12 Month Treasury Bills Mat -20-Aug-26|Government debt|August 20, 2026
PK12TB210127|12 Month Treasury Bills - 21-Jan-27|Government debt|January 21, 2027
PK12TB220727|12 Month Treasury Bill Mat - 22-Jul-27|Government debt|July 22, 2027
PK12TB240627|12 Month Treasury Bill - Mat - 24-Jun-27|Government debt|June 24, 2027
PK12TB241226|12 Month Treasuy Bills Mat 24-Dec-26|Government debt|December 24, 2026
PK12TB261126|12 Months Treasury Bills Mat - 26-nov-26|Government debt|November 26, 2026
PK12TB270527|12 Month Treasury Bill Mat - 27-May-27|Government debt|June 27, 2026
PK12TB281027|12-Month Treasury Bill Mat - 28-Oct-27|Government debt|October 28, 2027
PK12TB290427|12 Month Treasury Bills Mat - 29-Apr-27|Government debt|April 29, 2027
PK12TB291026|12 Month Treasury Bills Mat - 29-Oct-26|Government debt|October 29, 2026
PK12TB300927|12 Month Treasury Bills - 30-Sep-27|Government debt|September 30, 2027"""
import streamlit as st
import plotly.express as px
st.set_page_config(page_title='FinFolio • Goal adviser',layout='wide')
st.markdown("""<style>
.block-container{max-width:1420px;padding-top:3.8rem}
[data-testid=stMetric]{background:#fff;border:1px solid #d2e3dd;border-radius:16px;padding:15px}
[data-testid=stMetricValue]{font-size:clamp(18px,2vw,30px);color:#0b6559}
.banner{background:radial-gradient(circle at 95% 130%,#127467,transparent 53%),#092f35;color:white;text-align:center;border-radius:22px;padding:30px 10px;margin-bottom:16px}
.banner strong{display:block;font-size:clamp(30px,4vw,58px);letter-spacing:-1.7px;line-height:1.3}
.banner small{color:#abe3d2;letter-spacing:3px;font-weight:bold}
h2,h3{letter-spacing:-.6px}
</style>""",unsafe_allow_html=True)

def secret(key):
    if os.getenv(key):
        return os.getenv(key)
    try:
        return st.secrets[key]
    except (FileNotFoundError,KeyError):
        return ''

read_market=st.cache_data(ttl=1800,show_spinner=False)(market)
read_debt=st.cache_data(ttl=14400,show_spinner=False)(debt_market)
read_rates=st.cache_data(ttl=14400,show_spinner=False)(bills)
money=lambda n:f'PKR {n:,.0f}'
st.sidebar.title('FinFolio')
page=st.sidebar.radio('Workspace',['Goal adviser','Mutual funds & ETFs','Market research','Business Analytics'])
st.sidebar.caption('Educational simulation • Fictional profiles only. No trades or personal financial advice.')
if page!='Business Analytics':
    with st.sidebar:
        goal=st.selectbox('What are you saving for?',['Umrah','University fees','Home deposit','Dividend income','Long-term wealth'])
        months=st.slider('Months until payment',1,180,48)
        cost=st.number_input('Target in today’s PKR',1000,100000000,600000,10000)
        start=st.number_input('Already set aside (PKR)',0,100000000,100000,5000)
        budget=st.number_input('Monthly budget after bills and reserves',0,5000000,16000,500)
        inflation=st.slider('Annual goal cost increase (%)',0,30,7)
        risk=st.radio('Tolerance for losses',['Low','Medium','High'],index=1,horizontal=True)
        flexible=st.checkbox('I can delay this goal if markets fall')
        islamic=st.checkbox('Islamic products only',value=True)
        fund=st.selectbox('Equity fund preference',[ETF,MIF] if islamic else [ETF,MIF,NIT],
                          help='Applies only if this goal qualifies for stocks. Compare the products on Mutual funds & ETFs.')
        objective=st.selectbox('Stock preference',['Dividends','Momentum','Value'])
        st.caption('High risk allows more equity for long flexible goals and relaxes liquidity and valuation filters. Losses may be larger. Returns are not guaranteed.')
        st.caption('The target is a lump sum. For dividend income, enter the capital you want to build. Budget excludes emergency savings.')
    licensed=str(secret('PSX_AUTHORIZED')).lower()=='true'
    if page=='Market research':
        day,yields,source=read_rates()
    data,stamp=read_market() if licensed else (sample(),'22 Dec 2026')
    NAMES={row['Symbol']:row['Company'] for row in data}
    ranked=screen(data,objective,risk,islamic)
    leaders=shortlist(ranked)
    picks=[r['Symbol'] for r in leaders]
    target,required,monthly,weights,now,flows=plan(goal,cost,months,start,budget,inflation,risk,islamic,flexible,picks,fund)
    selected=[r for r in leaders if r['Symbol'] in weights]
    st.markdown(f"""<div class="banner"><small>FINFOLIO &nbsp; / &nbsp; PAKISTAN</small>
    <strong>{goal} · {months} months</strong>Goal-based robo-advisory &nbsp; / &nbsp; Educational investment plan</div>""",unsafe_allow_html=True)
    st.caption('Fictional case study • No real trades or guarantees. Projections exclude fees, taxes and dealing costs.')
    if licensed:
        st.info(f'PSX screener • {len(data)} records • page date {stamp}. The page date is not a last-trade timestamp. Quotes may be delayed. Refresh interval 30 minutes.')
    else:
        st.warning(f'Classroom mode • {len(data)} real symbol identifiers from {stamp}. All stock prices, ratios, volume, performance and rankings are fictional. Do not trade on these results.')
    if page=='Goal adviser':
        a,b,c=st.columns(3)
        a.metric('Projected cost at deadline',money(target))
        b.metric('Monthly saving needed at 0% return',money(required))
        c.metric('Monthly amount in this plan',money(monthly))
        gap=max(target-start-monthly*months,0)
        if start>=target:
            st.success('The target is already funded. Keep the planned payment liquid and review price changes.')
        elif gap:
            st.warning(f'At zero return the shortfall is {money(gap)}. Add {money(required-budget)} a month or revisit the deadline. Risk stays unchanged.')
        else:
            st.success(f'On track at zero return. The unused monthly budget is {money(budget-monthly)}. Losses or a price increase could still create a gap.')
        if goal=='Umrah':
            st.write('Umrah packages can change with fares and the PKR/SAR exchange rate. Use the cost slider to test a higher package price. Gold does not reliably track this cost.')
        st.subheader('Investment plan for your goal')
        reason={BANK:'Keep a liquid buffer for payments and rounding.',CASH:'Short-term Islamic money market exposure. Fund value and redemption timing can vary.',
            GOLD:'Small gold position for diversification. It pays no dividend and can fall.',
            MIF:'A manager selects Shariah-compliant shares for longer-term growth. The fund can lose value.',
            NIT:'Index exposure through the NIT Pakistan Gateway Index. Equity prices can fall.',
            ETF:'Spread equity exposure across an index. The value can fall before your deadline.',
            BILL:'Short government maturity. Reinvest only if the next maturity fits your deadline.'}
        for stock in selected:
            reason[stock['Symbol']]=f"{stock['Company']} · {stock['Sector']} · {objective} score {stock['Score']:.1f}/100. Strongest passing score in its sector." + (' Simulated.' if not licensed else '')
        left,right=st.columns([1,1.7])
        with left:
            fig=px.pie(names=list(weights),values=list(weights.values()),hole=.72,
                       color_discrete_sequence=['#0a5856','#83bead','#d99d3c','#4867a1','#aa5c56'])
            fig.update_traces(sort=False,textinfo='percent',textposition='inside')
            fig.update_layout(showlegend=False,height=265,margin=dict(t=10,b=10,l=10,r=10))
            fig.add_annotation(text='<b>Target mix</b>',showarrow=False)
            st.plotly_chart(fig,width='stretch')
        with right:
            for k,w in weights.items():
                link=LINK.get(k,PSX+'company/'+k)
                label=k if k==BANK else f'[{k}]({link})'
                st.markdown(f'**{w:g}% · {label}** &nbsp; {money(now[k])} now · {money(flows[k])}/month')
                st.caption(reason[k])
        st.caption('Amounts are target allocations rounded for display. Pool small contributions until minimum purchases are possible. Check fund terms, charges and settlement dates.')
        if fund not in weights:
            st.info('No equity fund for this plan. The model excludes shares when the goal is funded, risk tolerance is low, the deadline is within a year, or the date is fixed and less than five years away.')
        else:
            st.caption('Compare the selected equity fund with alternatives under Mutual funds & ETFs.')
        if BILL in weights:
            st.write('Treasury bills use PKR 5,000 face-value multiples. The subscription price depends on the auction. Hold unplaced cash until a suitable auction.')
        if islamic:
            st.caption('Islamic mode uses KMI All Share membership as an initial filter. Check current Shariah status independently.')
        if selected:
            st.markdown('#### Individual share allocation')
            st.caption('One company per sector, up to five. At least half of equity stays in the chosen fund. Fund holdings may overlap. Whole-share estimates omit trading costs and lot constraints.')
            st.dataframe(pd.DataFrame([{'Symbol':r['Symbol'],'Sector':r['Sector'],'Target %':weights[r['Symbol']],
                'Initial PKR':round(now[r['Symbol']],2),'Monthly PKR':round(flows[r['Symbol']],2),
                'Initial shares':int(now[r['Symbol']]//r['PKR'])} for r in selected]),hide_index=True,width='stretch')
        else:
            st.caption('No individual shares. The case needs five years or more, at least 15% in equities, a remaining target and passing stocks.')
        st.subheader('When to adjust the plan')
        st.write('Review quarterly. Compare actual holdings with the target mix and direct new money to underweight positions first. With 12 months left, move market exposure to the defensive allocation. With three months left, hold the payment in cash.')
        held=st.selectbox('Compare an existing holding',[BANK,CASH,BILL,ETF,MIF,NIT,GOLD]+list(NAMES))
        balance=st.number_input('Current value within your starting amount (PKR)',0,start,0)
        delta=now.get(held,0)-balance
        action='Add' if delta>0 else 'Reduce' if delta<0 else 'Hold'
        st.info(f'{action} · {held} · difference from target {money(abs(delta))}. This is a model rebalance before fees, not a price prediction.')
        st.subheader('Will the money last until the deadline?')
        with st.expander('Change annual return assumptions'):
            st.write('Hypothetical effective annual returns. Auction cutoffs and analyst estimates are not forecasts for this plan.')
            defensive=st.slider('Defensive investment (%)',-10,25,6)
            equity=st.slider('Equity total return including dividends (%)',-35,35,8)
            metal=st.slider('Gold (%)',-35,35,3)
        rates={CASH:defensive,BILL:defensive,ETF:equity,MIF:equity,NIT:equity,GOLD:metal,**dict.fromkeys(NAMES,equity)}
        base=project(start,monthly,months,weights,rates)
        stress=project(start,monthly,months,weights,{CASH:0,BILL:0,ETF:-20,MIF:-20,NIT:-20,GOLD:-15,**dict.fromkeys(NAMES,-30)})
        chart=pd.DataFrame({'Month':range(months+1),'Model':base,'Stress':stress,'Goal':target})
        st.plotly_chart(px.line(chart,x='Month',y=['Model','Stress','Goal'],color_discrete_sequence=['#116c63','#b8593d','#637997'],labels={'value':'PKR','variable':'Path'}),width='stretch')
        st.write(f'Model **{money(base[-1])}** · Stress **{money(stress[-1])}** · Stress shortfall **{money(max(0,target-stress[-1]))}**')
        st.caption('Stress assumptions per year while held • equity funds −20%, individual shares −30%, gold −15%, remaining assets 0%. Both paths use monthly rebalancing and month-end contributions. These are scenarios, not probabilities.')
        summary=f'{goal} | {months} months | {risk} risk | Target PKR {target:,} | Monthly PKR {monthly:,}\n'
        summary+='\n'.join(f'{k}: {w}% | initial {now[k]:,.2f} | monthly {flows[k]:,.2f} PKR' for k,w in weights.items())
        summary+=f'\nStress ending PKR {stress[-1]:,.0f}. Educational simulation. '+('Delayed PSX screen.' if licensed else 'Stock inputs simulated.')
        st.download_button('Download plan',summary,'FinFolio-plan.txt')
        with st.expander('Ask Gemini to explain this allocation'):
            language=st.selectbox('Explain in',['English','Urdu','Roman Urdu'])
            consent=st.checkbox('Send this fictional plan and its allocations to Gemini for an explanation.')
            if st.button('Explain my plan',disabled=not consent):
                key=secret('GEMINI_API_KEY')
                if not key:
                    st.info('Gemini is optional. The rule-based plan is available above.')
                else:
                    try:
                        r=requests.post('https://generativelanguage.googleapis.com/v1beta/interactions',
                            headers={'x-goog-api-key':key},timeout=35,
                            json={'model':'gemini-3.5-flash-lite','store':False,'input':
                            f'Explain the rationale and one limitation in {language} in under 90 words. No numbers, no trades or new products. Educational only. '+summary})
                        r.raise_for_status()
                        answer=' '.join(i.get('text','') for step in r.json()['steps'] if step.get('type')=='model_output' for i in step['content'] if i.get('type')=='text')
                        st.write(answer if answer.strip() and not re.search(r'\d',answer) else 'Use the verified allocation and explanations above.')
                    except (requests.RequestException,KeyError,ValueError,TypeError):
                        st.info('AI unavailable. The model portfolio remains usable.')
    elif page=='Mutual funds & ETFs':
        st.subheader('One investment, many holdings')
        l,r=st.columns(2)
        with l.container(border=True):
            st.markdown('### Mutual fund')
            st.write('The fund pools money from many people. You usually place an order with the fund company or distributor. Its dealing schedule determines the applicable price based on net asset value (NAV).')
            st.caption('Check management fees, entry or exit charges, cut-off times and redemption delays.')
        with r.container(border=True):
            st.markdown('### ETF · Exchange-traded fund')
            st.write('One unit gives you a share in a basket. You trade it through a broker during exchange hours. The price can differ from the net value of the underlying holdings.')
            st.caption('Check the fund fee, brokerage, trading volume and the gap between buying and selling prices.')
        st.markdown('[Read the PSX guide to ETFs](https://www.psx.com.pk/psx/product-and-services/products/exchange-traded-funds-etfs)')
        st.subheader('Which funds fit this goal?')
        st.write('These are examples, not a ranking of providers. Both equity ETFs and equity mutual funds can lose money. The fund’s holdings determine its main risks.')
        catalog={
            CASH:('Money market mutual fund','Short-term Islamic money market instruments. Lower volatility is the aim, but capital is not guaranteed.'),
            GOLD:('Gold mutual fund','Exposure to gold through contracts. Gold prices can fall and the fund does not provide a predictable income.'),
            MIF:('Equity mutual fund','A manager selects Shariah-compliant equities. Both stock prices and management decisions affect the result.'),
            ETF:('Equity ETF','Tracks the Meezan Pakistan Index. This gives exposure to multiple Shariah-compliant shares, with equity and concentration risk.'),
            NIT:('Equity ETF','Tracks the NIT Pakistan Gateway Index. Large listed shares can still fall together. Excluded from our Islamic-only selection.')}
        for name,(kind,description) in catalog.items():
            if islamic and name==NIT:
                continue
            with st.container(border=True):
                x,y=st.columns([3,1])
                x.caption(kind.upper())
                x.markdown(f'**[{name}]({LINK[name]})**')
                x.write(description)
                if name in weights:
                    y.metric('Target weight',f'{weights[name]}%')
                    y.caption(f'{money(flows[name])} per month')
                    x.caption('Included in the current plan.')
                else:
                    if start>=target or months<=3:
                        why='The plan keeps the payment in cash.'
                    elif name==CASH:
                        why='The conventional example uses Treasury bills for the defensive allocation.'
                    elif name==GOLD:
                        why='The low-risk or short-term plan excludes gold.'
                    elif not any(f in weights for f in (MIF,ETF,NIT)):
                        why='Your deadline or tolerance for losses excludes equities.'
                    else:
                        why='Another equity fund is selected. Change the equity fund preference in the sidebar to compare.'
                    y.metric('Target weight','0%')
                    x.caption(why)
        st.subheader('Compare annual fees')
        st.write('For the same starting amount and hypothetical return, see how annual fund expenses affect the balance. These sample fees are adjustable and do not represent quoted product charges.')
        amount=st.number_input('One-time amount for the comparison (PKR)',1000,100000000,100000,1000)
        gross=st.slider('Same return before fees (%)',-30,30,8)
        a,b=st.columns(2)
        for col,title,fee in [(a,'Mutual fund',2.0),(b,'ETF',0.8)]:
            fee=col.number_input(title+' annual fee (%)',0.,10.,fee,0.1)
            net=amount*((1+gross/100)*(1-fee/100))**(months/12)
            col.metric(f'{title} after {months} months',money(net))
            col.caption('Estimated reduction from fees '+money(amount*(1+gross/100)**(months/12)-net))
        st.caption('Annual compounding with proportional fees. Other costs, tax and trading spreads are omitted. Open the linked provider pages for product details.')
    else:
        st.subheader('Pakistan Stock Exchange · market screen')
        if not ranked.empty:
            a,b,c=st.columns(3)
            a.metric('Symbols reviewed',len(ranked))
            b.metric('Passed the filters',int((ranked.Status=='Pass').sum()))
            c.metric('Selected for this goal',len(selected))
            st.caption('Passing companies are research candidates. The plan checks the deadline and loss tolerance again before adding shares.')
            with st.expander('How are companies scored?'):
                st.write('Only ordinary-share candidates in ALLSHR are ranked. We exclude NC flags, special issues, nonpositive P/E, missing figures and invalid prices. Islamic mode also requires KMI All Share membership, a proxy that needs independent review.')
                st.write('Low / Medium / High require average daily volume of 100,000 / 50,000 / 15,000 shares, P/E no higher than 15 / 25 / 45 and one-year price change of at least −20% / −35% / −55%. Dividends requires at least 3% yield. Momentum requires positive one-year change.')
                st.write('Percentile weights in order of dividend yield, cheaper P/E, one-year momentum and trading volume are 55/20/10/15 for Dividends, 5/15/55/25 for Momentum and 15/55/10/20 for Value. High shifts 10 points from volume to momentum. Low does the reverse.')
                st.caption('Annual price change is not volatility, earnings growth or expected return. Ratios differ across sectors. Low P/E can indicate distress. Dividends can be cut. The 0–100 score only compares passing peers.')
            def show_table(frame):
                columns=['Symbol','Company','Sector','Status','Score','PKR','PE','YieldPct','Change1Y','Volume30','Type','KMI']
                st.dataframe(frame[columns].round(2).rename(columns={'YieldPct':'Yield %','Change1Y':'1 year %','Volume30':'Avg volume 30d'}),hide_index=True,width='stretch')
            st.markdown('#### Highest-ranked company in each of up to five sectors')
            if leaders:
                show_table(pd.DataFrame(leaders))
            else:
                st.info('No companies passed. The model leaves any equity allocation in the fund.')
            st.markdown('#### Search the complete screener')
            search=st.text_input('Symbol or company name',placeholder='Try UBL, OGDC or a company name')
            a,b=st.columns(2)
            sector=a.selectbox('Sector',['All sectors']+sorted(ranked.Sector.unique()))
            status=b.selectbox('Filter result',['All results']+sorted(ranked.Status.unique()))
            part=ranked[ranked.Symbol.str.contains(search.strip(),case=False,regex=False)|
                        ranked.Company.str.contains(search.strip(),case=False,regex=False)]
            if sector!='All sectors': part=part[part.Sector==sector]
            if status!='All results': part=part[part.Status==status]
            st.caption(f'{len(part)} matching rows. Table filters do not change your goal. Use the sidebar for that.')
            show_table(part)
            if len(part):
                symbol=st.selectbox('Inspect one symbol',list(part.Symbol),format_func=lambda k:k+' · '+NAMES[k])
                row=part[part.Symbol==symbol].iloc[0]
                st.write(f"{symbol} · {row.Status} · Goal allocation {weights.get(symbol,0)}%")
                st.markdown(f'[PSX quote and filings]({PSX}company/{symbol}) &nbsp; • &nbsp; [Analyst outlook if covered](https://stockanalysis.com/quote/psx/{symbol}/forecast/) &nbsp; • &nbsp; [PSX screener]({PSX}screener)')
                if licensed and st.button('Check dated quote, annual range and earnings'):
                    try:
                        profile=fetch(PSX+'company/'+symbol)
                        price,low,high,pe,div,eps,stamp,fy=parse_stock(symbol,profile,fetch(PSX+'screener'))
                        if round(row.PKR,2)!=price: raise ValueError('Quote changed')
                        st.write(f'Quote {stamp} • PKR {price:,.2f} • annual range {low:,.2f}–{high:,.2f} • FY {fy} EPS growth {eps:.1f}%')
                        st.progress((price-low)/(high-low))
                        st.caption('A price near the annual low does not mean a recovery is likely. This check does not change the market ranking.')
                    except (ValueError,TypeError,IndexError,requests.RequestException):
                        st.warning('No consistent recent quote. Review the PSX filing or refresh.')
                with st.expander('Compare an external analyst target'):
                    st.caption('Enter comparable figures from the dated source. The gap is an opinion, not a forecast used for selection.')
                    quote=st.number_input('Observed price (PKR)',0.,1000000.,0.,key='obs'+symbol)
                    target_price=st.number_input('Analyst target (PKR)',0.,1000000.,0.,key='tar'+symbol)
                    report=st.date_input('Report date',value=None,max_value=today(),key='date'+symbol)
                    if quote and target_price and report:
                        st.metric('Gap to analyst target',f'{(target_price/quote-1)*100:+.1f}%')
        else:
            st.warning('Stock source unavailable. No individual shares selected.')
        st.divider()
        st.subheader('Exchange-traded funds')
        st.caption('Research directory. Equity and debt funds require different benchmarks. Only the fund choices in the adviser enter the model.')
        for label,codes in [('Equity',['UBLPETF','NITGETF','NBPGETF','JSMFETF','ACIETF','JSGBETF']),('Islamic equity',['MZNPETF','MIIETF']),('Debt',['HBLTETF'])]:
            st.markdown('**'+label+'**  ·  '+'  ·  '.join(f'[{k}]({PSX}etf/{k})' for k in codes))
        st.markdown('[PSX fund directory](https://www.psx.com.pk/psx/product-and-services/products/exchange-traded-funds-etfs) · [Mutual fund research](https://www.mufap.com.pk/)')
        st.subheader('Sukuk, government bonds and corporate debt')
        st.caption('Separate directory, including restricted issues. A listing does not establish retail eligibility. Coupon or rental rate is not yield to maturity.')
        debt=read_debt() if licensed else [dict(zip(['Code','Instrument','Group','Maturity'],line.split('|'))) for line in DEBT_LIST.splitlines()]
        if debt:
            bonds=pd.DataFrame(debt)
            dates=pd.to_datetime(bonds.Maturity,format='%B %d, %Y',errors='coerce')
            end=pd.Timestamp(today())+pd.DateOffset(months=months)
            bonds['Timing']='After goal'
            bonds.loc[dates<=end,'Timing']='By deadline'
            bonds.loc[dates<=pd.Timestamp(today()),'Timing']='Past or due today'
            bonds.loc[dates.isna(),'Timing']='Check date'
            group=st.selectbox('Security type',['All groups']+sorted(bonds.Group.unique()))
            if group!='All groups': bonds=bonds[bonds.Group==group]
            if st.checkbox('Only maturities before or on my deadline',value=True):
                bonds=bonds[bonds.Timing=='By deadline']
            st.caption(f'{len(bonds)} of {len(debt)} records • '+('PSX page' if licensed else 'Directory dated 22 Dec 2026')+' • Dates only, no suitability inference.')
            st.dataframe(bonds,hide_index=True,width='stretch')
        st.markdown(f'[PSX debt directory]({PSX}debt-market) · [Trading panel including derivatives]({PSX}trading-panel)')
        st.subheader('Government of Pakistan · Treasury bills')
        st.markdown(f'[Auction cutoffs · {day:%d %b %Y}]({source}) · [SBP]({SBP}) · [InvestPak terms]({BILLS})')
        if source!=SBP or (today()-day).days>21:
            st.warning('Historical reference only. A current auction was not verified. Check SBP before using these figures.')
        for col,m,y in zip(st.columns(3),[3,6,12],yields):
            col.metric(f'{m} months · annualised',f'{y:.4f}%')
        st.caption('Different maturities have different rollover risks. A cutoff is not a locked-in multiyear return. Islamic mode excludes these bills.')
        if st.button('Refresh market sources'):
            read_debt.clear()
            read_market.clear()
            read_rates.clear()
            st.rerun()
# REVENUE AND BUSINESS SIMULATOR
elif page == "Business Analytics":

    import math

    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #103A3D, #168578);
        padding: 35px;
        border-radius: 18px;
        text-align: center;
        color: white;
    ">
        <h1 style="color: white; font-size: 42px;">
            FinFolio Business Intelligence
        </h1>
        <p style="font-size: 20px;">
            Revenue, Profitability & Growth
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.write("""
    Explore FinFolio's proposed freemium business model.
    Adjust customer acquisition, subscription prices,
    institutional partnerships and AI operating costs
    to evaluate financial sustainability.
    """)

    st.subheader("Original Assignment 3 pricing")

    a, b, c = st.columns(3)

    with a:
        st.metric("Free Plan", "PKR 0")
        st.write("Basic financial planning and education.")

    with b:
        st.metric("Premium Plan", "PKR 299")
        st.write("Advanced simulations and expanded AI access.")

    with c:
        st.metric("University Plan", "PKR 120,000")
        st.write("Annual institutional access and workshops.")

    st.divider()
    st.subheader("Revenue Simulation Inputs")

    col1, col2, col3 = st.columns(3)

    users = col1.number_input(
        "Monthly Active Users",
        min_value=0,
        max_value=1000000,
        value=1000,
        step=100
    )

    conversion = col2.slider(
        "Premium Conversion Rate (%)",
        0, 100, 20
    )

    premium_price = col3.number_input(
        "Monthly Subscription Price (PKR)",
        min_value=0,
        value=299,
        step=50
    )

    universities = col1.number_input(
        "University Contracts",
        min_value=0,
        value=2,
        step=1
    )

    university_price = col2.number_input(
        "Annual University Fee (PKR)",
        min_value=0,
        value=120000,
        step=10000
    )

    st.subheader("Operating Cost Assumptions")

    a, b, c = st.columns(3)

    platform_cost = a.number_input(
        "Platform Cost per User (PKR)",
        min_value=0,
        value=20,
        step=5
    )

    ai_cost = b.number_input(
        "AI Cost per User (PKR)",
        min_value=0,
        value=15,
        step=5
    )

    fixed_cost = c.number_input(
        "Monthly Fixed Costs (PKR)",
        min_value=0,
        value=100000,
        step=10000
    )

    # Calculate revenue
    premium_users = users * conversion / 100

    premium_revenue = premium_users * premium_price

    institutional_revenue = (
        universities * university_price / 12
    )

    total_revenue = (
        premium_revenue + institutional_revenue
    )

    # Calculate operating expenses
    variable_cost_per_user = platform_cost + ai_cost

    total_platform_cost = users * platform_cost

    total_ai_cost = users * ai_cost

    variable_costs = users * variable_cost_per_user

    total_costs = variable_costs + fixed_cost

    profit = total_revenue - total_costs

    # Financial performance indicators
    if total_revenue > 0:
        profit_margin = profit / total_revenue * 100
    else:
        profit_margin = 0

    if users > 0:
        revenue_per_user = total_revenue / users
    else:
        revenue_per_user = 0

    contribution_per_user = (
        premium_price * conversion / 100
        - variable_cost_per_user
    )

    # Break-even calculation
    if contribution_per_user > 0:

        break_even = math.ceil(
            max(fixed_cost - institutional_revenue, 0)
            / contribution_per_user
        )

    else:

        break_even = None

    st.divider()
    st.subheader("Monthly Business Performance")

    a, b, c, d = st.columns(4)

    a.metric(
        "Total Revenue",
        f"PKR {total_revenue:,.0f}"
    )

    b.metric(
        "Operating Costs",
        f"PKR {total_costs:,.0f}"
    )

    c.metric(
        "Operating Profit / Loss",
        f"PKR {profit:,.0f}"
    )

    d.metric(
        "Profit Margin",
        f"{profit_margin:.1f}%"
        if total_revenue > 0 else "N/A"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Expected Premium Subscribers",
        f"{premium_users:,.1f}"
    )

    b.metric(
        "Revenue per Active User",
        f"PKR {revenue_per_user:,.2f}"
    )

    c.metric(
        "Annualized Operating Result",
        f"PKR {profit * 12:,.0f}"
    )

    if profit > 0:
        st.success(
            "FinFolio is profitable under these assumptions."
        )

    elif profit == 0:
        st.success("FinFolio is operating at break-even.")

    else:
        st.warning(
            "FinFolio is operating at a loss "
            "under these assumptions."
        )

    # Revenue and expense breakdown
    st.divider()
    st.subheader("Revenue and Cost Breakdown")

    revenue_data = pd.DataFrame({
        "Category": [
            "Premium Subscriptions",
            "University Contracts",
            "Platform Costs",
            "AI Costs",
            "Fixed Costs"
        ],
        "Amount (PKR)": [
            premium_revenue,
            institutional_revenue,
            total_platform_cost,
            total_ai_cost,
            fixed_cost
        ],
        "Type": [
            "Revenue",
            "Revenue",
            "Expense",
            "Expense",
            "Expense"
        ]
    })

    fig = px.bar(
        revenue_data,
        x="Category",
        y="Amount (PKR)",
        color="Type",
        text_auto=".3s",
        color_discrete_map={
            "Revenue": "#168578",
            "Expense": "#D97757"
        }
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        xaxis_title="",
        legend_title=""
    )

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        revenue_data.round(2),
        width="stretch",
        hide_index=True
    )

    # Break-even analysis
    st.divider()
    st.subheader("Break-Even Analysis")

    if break_even is not None:

        st.metric(
            "Estimated Active Users Needed",
            f"{break_even:,}"
        )

        remaining_users = max(break_even - users, 0)

        st.write(
            f"Additional users needed: "
            f"**{remaining_users:,}**"
        )

        st.write(
            f"Contribution from each additional user: "
            f"**PKR {contribution_per_user:,.2f}**"
        )

    elif institutional_revenue >= fixed_cost:

        st.info("""
        University revenue currently covers fixed costs,
        but additional users do not generate positive
        incremental contribution under these assumptions.
        """)

    else:

        st.warning("""
        Increasing the number of users alone cannot
        achieve break-even because expected subscription
        revenue per user does not exceed variable cost.
        Review pricing, conversion rates or AI costs.
        """)

    # Calculate business growth projections
    chart_limit = max(
        5000,
        users * 2,
        int((break_even or 0) * 1.2)
    )

    growth_records = []

    for point in range(51):

        n = chart_limit * point / 50

        projected_revenue = (
            n * conversion / 100 * premium_price
            + institutional_revenue
        )

        projected_cost = (
            n * variable_cost_per_user
            + fixed_cost
        )

        growth_records.append({
            "Active Users": n,
            "Monthly Revenue": projected_revenue,
            "Monthly Costs": projected_cost
        })

    growth_data = pd.DataFrame(growth_records)

    fig = px.line(
        growth_data,
        x="Active Users",
        y=["Monthly Revenue", "Monthly Costs"],
        color_discrete_sequence=[
            "#168578",
            "#D97757"
        ]
    )

    if break_even is not None:
        fig.add_vline(
            x=break_even,
            line_dash="dash",
            line_color="#123D40",
            annotation_text="Estimated break-even"
        )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font_color="#123D40",
        yaxis_title="Monthly Amount (PKR)",
        legend_title=""
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Business Sustainability")

    st.write("""
    FinFolio earns money through subscriptions and
    institutional partnerships rather than encouraging
    unnecessary investment transactions.

    This aligns the business model with its mission
    of improving long-term financial well-being.
    """)

    st.info("""
    These default assumptions are based on Assignment 3.
    All results are illustrative. Subscriber counts are
    expected values based on conversion assumptions.
    Break-even assumes constant pricing, conversion,
    university contracts and operating costs.

    Taxes, initial development costs and changes in
    customer retention are excluded. Actual AI costs
    and commercial demand require further validation.
    """)

# FOOTER AND DISCLAIMER
st.divider()

st.caption(
    "FinFolio | Financial Innovation and Technology | Assignment 4"
)

st.caption(
    "Disclaimer: This is an educational prototype using simulated "
    "financial information. It does not provide professional "
    "financial or investment advice."
)

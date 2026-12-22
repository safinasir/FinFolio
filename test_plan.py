from pathlib import Path
# Load the financial functions without rendering the Streamlit interface.
exec(Path('app.py').read_text(encoding='utf8').split('import streamlit as st')[0])
for months in [1,3,4,12,13,48,59,60,84,180]:
    for risk in ['Low','Medium','High']:
        for islamic in [True, False]:
            for flexible in [True,False]:
                w=mix(months,risk,islamic,flexible,'UBL','Umrah')
                assert sum(w.values())==100 and min(w.values())>0
                assert not islamic or (BILL not in w and 'UBL' not in w)
                assert w.get('UBL',0)<=5
                assert months>=60 or 'UBL' not in w
                assert abs(project(100000,1000,months,w,{})[-1]-(100000+1000*months))<0.01
case=plan('Umrah',600000,48,100000,16000,7,'Medium',True,False,None)
assert case[:3]==(786478,14302,14302)
assert case[3]=={CASH:80,GOLD:10,BANK:10}
assert plan('Umrah',2000,4,3000,0,0,'Low',True,False,None)[3]=={BANK:100}
for obj in ['Momentum','Value','Dividends']:
    for islamic in [False,True]:
        for risk in ['Low','Medium','High']:
            frame=screen(sample(),obj,risk,islamic)
            assert len(frame)==760 and frame.Symbol.is_unique
            best=shortlist(frame)
            assert len(set(r['Sector'] for r in best))==len(best)==5
            if islamic: assert all(r['KMI'] for r in best)
            picks=[r['Symbol'] for r in best]
            w=mix(84,risk,islamic,True,picks,'Long-term wealth')
            assert sum(w.values())==100
            assert sum(w.get(k,0) for k in picks)=={'Low':0,'Medium':10,'High':20}[risk]
            assert not set(picks).intersection(mix(36,risk,islamic,False,picks,'Umrah'))
assert not shortlist(screen([], 'Momentum','High',False))
print('Passed 120 portfolio cases and 18 ranking combinations.')

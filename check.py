from streamlit.testing.v1 import AppTest
a=AppTest.from_file("app.py",default_timeout=55).run()
def ok():
 assert not a.exception, a.exception
 print('PASS',a.sidebar.radio[0].value,[m.value for m in a.metric][:6])
ok()
a.sidebar.radio[0].set_value('Mutual funds & ETFs').run()
ok()
assert len(a.metric)==6
a.sidebar.slider[0].set_value(84).run()
ok()
assert a.metric[3].value=='7.5%'
a.sidebar.selectbox[1].set_value('Meezan Islamic Fund').run()
ok()
assert a.metric[2].value=='7.5%'
a.sidebar.checkbox[1].uncheck().run()
a.sidebar.selectbox[1].set_value('NIT Pakistan Gateway ETF (NITGETF)').run()
ok()
assert a.metric[4].value=='7.5%'
a.sidebar.radio[0].set_value('Goal adviser').run()
ok()
assert any('NITGETF' in x.value for x in a.markdown)
a.sidebar.radio[0].set_value('Market research').run()
ok()
a.sidebar.radio[0].set_value('Business Analytics').run()
ok()
assert any('3,226' in m.value for m in a.metric)

from wrapped import Msg, stats, burst, normalize, quote, ME, streak

def test_metrics():
    ms=[Msg(t,k,'<test>',str(t)) for t,k in [(0,ME),(10,ME),(300,'b'),(21900,ME)]]
    assert burst(ms,5)[0]==2
    starts,ghosted,double,replies=stats(ms)
    assert starts=={ME:1} and not ghosted and double=={ME:1}
    assert replies=={'b':[290]}
    assert normalize('(212) 555-0100')==normalize('+12125550100')
    assert normalize('A@EXAMPLE.COM')=='a@example.com'
    assert '<test>' not in quote(ms[0],{ME:'You'},'')
    assert streak([Msg(t,ME,'','') for t in [0,86400,3*86400]])==2

if __name__=='__main__':
    test_metrics()
    print('Analytics checks passed')

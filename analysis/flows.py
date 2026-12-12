import sys,os; sys.path.insert(0,os.path.dirname(__file__))
import pandas as pd,numpy as np
from build import frame
from common import site,hm
S=hm.S
CODES={'em':16,'de':26,'pe':21}
def load():
    pk=os.path.join(S,'flows.pkl')
    if os.path.exists(pk): A=pd.read_pickle(pk)
    else:
        import glob
        A=pd.concat([pd.read_csv(f,dtype={'지역1':str,'지역2':str},encoding='cp949') for f in sorted(glob.glob(os.path.join(hm.FLOWS,'유출입_*.csv')))])
        A.to_pickle(pk)
    _,D,_=site(); R=D['regions']
    ll=pd.DataFrame({c:(R[c]['lat'],R[c]['lon']) for c in R},index=['lat','lon']).T
    sido={c:c[:2] for c in R}
    out={}
    for k,code in CODES.items():
        d=A[A['중분류 코드']==code][['지역2','지역1','입원건수']].rename(columns={'지역2':'res','지역1':'fac','입원건수':'n'})
        d=d[d.n>0].copy(); d['res']=d.res.replace('47720','27720'); d['fac']=d.fac.replace('47720','27720')
        la1,lo1=np.radians(ll.loc[d.res,'lat'].values),np.radians(ll.loc[d.res,'lon'].values)
        la2,lo2=np.radians(ll.loc[d.fac,'lat'].values),np.radians(ll.loc[d.fac,'lon'].values)
        h=np.sin((la2-la1)/2)**2+np.cos(la1)*np.cos(la2)*np.sin((lo2-lo1)/2)**2
        d['km']=12742*np.arcsin(np.sqrt(h))
        d['same']=d.res==d.fac; d['samesido']=d.res.str[:2]==d.fac.str[:2]
        d['seoul']=d.fac.str[:2]=='11'; d['metro']=d.fac.str[:2].isin(['11','28','41'])
        out[k]=d
    return out,R
def summary(d):
    g=d.groupby('res')
    tot=g.n.sum()
    f=lambda m: (d[m].groupby('res').n.sum().reindex(tot.index).fillna(0)/tot*100)
    s=pd.DataFrame({'total':tot,'관내':f(d.same),'시도내타지역':f(d.samesido&~d.same),'타시도':f(~d.samesido),
        '서울':f(d.seoul&(d.res.str[:2]!='11')),'30km초과':f(d.km>30),'50km초과':f(d.km>50),'100km초과':f(d.km>100)})
    s['평균거리km']=(d.n*d.km).groupby(d.res).sum()/tot
    return s

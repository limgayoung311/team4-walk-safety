import sys,os; sys.path.insert(0,os.path.dirname(__file__))
from common import *
import pandas as pd, numpy as np
IND={
 'vr_em':'지역응급의료센터 (30분) 접근성 취약 인구율','vr_de':'분만가능기관 (60분) 접근성 취약 인구율','vr_pe':'소아청소년과가 개설된 병원 (60분) 접근성 취약 인구율',
 'tri_em':'지역응급의료센터 (30분) TRI','tri_de':'분만 (60분) TRI','tri_pe':'소아청소년과 (60분) TRI',
 'inn_em':'지역응급의료센터 RI','inn_de':'분만 RI','inn_pe':'소아청소년과 RI',
 'vuln_er':'응급의료기관 (30분) 접근성 취약 인구율','vuln_reg60':'권역응급의료센터 (60분) 접근성 취약 인구율',
 'vuln_ob':'산부인과가 개설된 병원 (60분) 접근성 취약 인구율','vuln_hr':'권역모자의료센터 (90분) 접근성 취약 인구율',
 'dens_em':'면적 당 응급의료기관 수','dens_de':'면적 당 분만가능기관 수','dens_pe':'면적 당 종합병원 수',
 'births':'분만 건수','fert':'가임여성인구 비율','kids':'소아청소년인구 비율',
 'spec_de':'인구 당 산부인과 전문의 수(전체 의료기관)','spec_pe':'인구 당 소아청소년과 전문의 수(전체 의료기관)',
 'pop':'인구수','popdens':'인구밀도','old':'노인인구 비율','fin':'재정자립도','area':'면적',
}
def frame(yr):
    H=hm.load(); h,D,_=site(); R=D['regions']
    rows=[]
    for c,r in R.items():
        o={'code':c,'name':r['f'],'m':r['m']}
        for k,ind in IND.items():
            o[k]=getv(H,ind,yr,r) if yr in H[ind] else None
        rows.append(o)
    return pd.DataFrame(rows).set_index('code')
if __name__=='__main__':
    for yr in (2023,2024):
        df=frame(yr); print(yr, df.isna().sum()[df.isna().sum()>0].to_dict())
        print(df[['vr_em','vr_de','vr_pe','tri_em','tri_de','tri_pe']].describe().round(1))
    H=hm.load()
    print([ (k,v) for k,v in H['분만 (60분) TRI'][2024].items() if not isinstance(v,(int,float))][:10])

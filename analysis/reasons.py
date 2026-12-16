# '이용률이 낮은 이유' 지표 — 지도(비교 보기 → 이용률 낮은 이유 탭)와 보고서(H3 보조 분석)가 같은 값을 쓰도록 한 곳에서 계산한다.
#   먼 병원 이용(A) = 점수 70점 이상(취약인구율 30% 이하)인데 기준시간 내 이용률 30% 미만
#   (2023→2024에 10%p 넘게 줄어 새로 접근 양호가 된 지역은 이용률이 아직 반영되지 않았을 수 있어 비교에서 제외: fresh)
#   이유 후보(B)    = 지표가 전국 250곳 중 가장 나쁜 1/3 (지도 JS의 TH 계산과 같은 방식)
import os,csv,math,pickle
A=os.path.dirname(os.path.abspath(__file__)); REPO=os.path.dirname(A)
QI={'sp':'인구 당 전체 전문의 수(급성기 의료기관)','ob':'인구 당 산부인과 전문의 수(급성기 의료기관)',
    'pd':'인구 당 소아청소년과 전문의 수(급성기 의료기관)','gb':'인구 당 종합병원 병상 수',
    'g300':'300병상 이상 종합병원 (60분) 접근성 취약 인구율','nicu':'신생아 중환자실 (90분) 접근성 취약 인구율',
    'bus':'15분 내 정류장 일 4회 이용 가능한 비율'}   # 대중교통: 헬스맵 2024 ABC03 (예전 사이트 ctx.bus는 2023 CSV '일 3회'라 쓰지 않음)
# 지도 JS의 QB와 같은 순서·방향(hi = 클수록 나쁨)·적용 분야(0 응급, 1 분만, 2 소아)
QB={'g300':('60분 안에 큰 종합병원(300병상↑)이 없는 편','hi',[0,1,2]),
    'sp':('전문의가 적은 편','lo',[0,1,2]),
    'gb':('종합병원 병상이 적은 편','lo',[0,1,2]),
    'ob':('산부인과 전문의가 적은 편','lo',[1]),
    'pd':('소아청소년과 전문의가 적은 편','lo',[2]),
    'nicu':('90분 안에 신생아 중환자실이 없는 편','hi',[1,2]),
    'bo':('다른 지역 큰 병원으로 입원하러 가는 주민이 많은 편','hi',[0,1,2]),
    'bus':('대중교통이 불편한 편','lo',[0,1,2])}
SIDO={'강원특별자치도':'강원도','전북특별자치도':'전라북도'}
def _hkey(r): return ('대구광역시','군위군(2024)') if r['n']=='군위군' else (SIDO.get(r['s'],r['s']),r['n'])
def qvalues(regions):
    """시군구 코드 → 지표 값(dict). 헬스맵 2024(대중교통 포함) + 2023 요양종별 유출입."""
    H=pickle.load(open(os.path.join(A,'.cache','hm.pkl'),'rb'))
    def hv(k,r):
        v=H[QI[k]][2024].get(_hkey(r))
        return round(float(v),2) if isinstance(v,(int,float)) else None
    # 다른 시·군·구의 종합병원·상급종합병원에 입원한 비중(2023, 질환 전체). 지역2=거주지, 지역1=의료기관 소재지
    tot,big={},{}
    with open(os.path.join(REPO,'data','flows','유출입_요양종별.csv'),encoding='cp949') as f:
        for x in csv.DictReader(f):
            res,fac=x['지역2'],x['지역1']; res='27720' if res=='47720' else res; fac='27720' if fac=='47720' else fac
            n=float(x['입원건수'] or 0); tot[res]=tot.get(res,0)+n
            if x['중분류'] in ('상급종합병원','종합병원') and fac!=res: big[res]=big.get(res,0)+n
    out={}
    for c,r in regions.items():
        q={k:hv(k,r) for k in QI}
        q['bo']=round(big.get(c,0)*100/tot[c],1) if tot.get(c) else None
        out[c]=q
    return out
def thresholds(Q):
    TH={}
    for k,(_,bad,_) in QB.items():
        v=sorted(q[k] for q in Q.values() if q.get(k) is not None); i=math.ceil(len(v)/3)-1
        TH[k]=v[len(v)-1-i] if bad=='hi' else v[i]
    return TH
def is_bad(v,k,TH):
    if v is None: return None
    return (v>=TH[k] if TH[k]>0 else v>0) if QB[k][1]=='hi' else v<=TH[k]

def fresh(r,j):
    """2023년엔 취약(30% 초과)했는데 2024년에 접근 양호(30% 이하)가 된 지역(10%p 이상 감소, 경계선 근처의 작은 변동은 제외). 새 기관이 생긴 직후라
    기준시간 내 이용률(TRI)에 아직 반영되지 않았을 수 있어 '먼 병원 이용' 비교에서 뺀다 (지도 JS의 fresh와 같은 규칙)."""
    a=(r.get('vr23') or [None]*3)[j]; b=r['vr'][j]
    return a is not None and b is not None and a>30 and b<=30 and a-b>=10
def h3_reasons(regions,df):
    """보고서 H3 보조 분석. regions: 시군구 코드 → {vr,tri,m,...}(2024), df: build.frame(2024) (인구밀도 보정용).
    분야마다 '먼 병원 이용' 지역과 나머지(점수 70점↑·이용률 30%↑)에서 각 이유 후보가 '나쁜 1/3'인 비율,
    Fisher 정확검정(분야 안 Holm 보정), 인구밀도(log)를 보정한 로지스틱 회귀 오즈비를 구한다."""
    import numpy as np, statsmodels.api as sm
    from scipy import stats
    from statsmodels.stats.multitest import multipletests
    Q=qvalues(regions); TH=thresholds(Q); out=[]
    for j,(fk,fn) in enumerate([('em','응급'),('de','분만'),('pe','소아')]):
        ok=[c for c,r in regions.items() if r['vr'][j] is not None and r['tri'][j] is not None and 100-r['vr'][j]>=70]
        fr=[c for c in ok if fresh(regions[c],j)]
        el=[c for c in ok if c not in fr]
        A=[c for c in el if regions[c]['tri'][j]<30]
        rows=[]
        for k,(lab,_,fs) in QB.items():
            if j not in fs: continue
            d=[(c in A, is_bad(Q[c][k],k,TH), np.log(df.loc[c,'popdens'])) for c in el if is_bad(Q[c][k],k,TH) is not None]
            y=np.array([a for a,_,_ in d],float); b=np.array([x for _,x,_ in d],float); lp=np.array([x for _,_,x in d])
            na,nn_=int(y.sum()),int(len(y)-y.sum()); ba,bn=int((b*y).sum()),int((b*(1-y)).sum())
            p=stats.fisher_exact([[ba,na-ba],[bn,nn_-bn]])[1]
            o=dict(k=k,lab=lab,ba=ba,na=na,bn=bn,nn=nn_,pa=ba/na*100 if na else None,pn=bn/nn_*100 if nn_ else None,p=p,orr=None)
            if na>=10:
                try:
                    m=sm.Logit(y,sm.add_constant(np.column_stack([b,lp]))).fit(disp=0); ci=m.conf_int()[1]
                    o.update(orr=float(np.exp(m.params[1])),ol=float(np.exp(ci[0])),oh=float(np.exp(ci[1])),op=float(m.pvalues[1]))
                except Exception: pass
            rows.append(o)
        for o,ph in zip(rows,multipletests([o['p'] for o in rows],method='holm')[1]): o['ph']=ph
        out.append(dict(f=fn,k=fk,fresh=[regions[c]['f'] for c in fr],n=len(el),na=len(A),nm=sum(regions[c]['m'] for c in A),names=[regions[c]['f'] for c in sorted(A,key=lambda c:regions[c]['tri'][j])],rows=rows))
    return out,TH

import sys,os,json; sys.path.insert(0,os.path.dirname(__file__))
from build import frame
import hm
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.outliers_influence import variance_inflation_factor
F=[('em','응급'),('de','분만'),('pe','소아')]
def holm(ps): return multipletests(ps,method='holm')[1]
def pf(p): return '<0.001' if p<0.001 else f'{p:.3f}'
# 취약인구율 0% = 소수 둘째 자리에서 반올림해 0.00%(지도 표시값과 같은 기준). 0.002% 이하인 2곳(인천 연수구·전주 덕진구 응급)도 0%로 본다
ZERO=0.005
def is0(s): return s<ZERO
# 취약 = 접근성취약인구율 30% 초과(= 지도 점수 70점 미만). 정확히 30.00%인 시군구는 없다
def vul(s): return s>30
def run(yr, seed=0):
    df=frame(yr); out={'year':yr}
    M=df[df.m==1]; N=df[df.m==0]
    # H1
    h1=[];ps=[];fps=[]
    for k,nm in F:
        a=M['vr_'+k]; b=N['vr_'+k]
        U,p=stats.mannwhitneyu(a,b,alternative='two-sided')
        r=2*U/(len(a)*len(b))-1
        ct=[[ vul(a).sum(), (~vul(a)).sum()],[vul(b).sum(),(~vul(b)).sum()]]
        fp=stats.fisher_exact(ct)[1]
        sw=(stats.shapiro(a).pvalue,stats.shapiro(b).pvalue)   # 설계서: 정규성 확인 후 비모수 검정
        h1.append(dict(f=nm,sw=sw,s30=(vul(a).mean(),vul(b).mean()),mm=a.mean(),md=a.median(),nm_=b.mean(),nd=b.median(),c30=(int(vul(a).sum()),int(vul(b).sum())),z=(is0(a).mean(),is0(b).mean()),r=r))
        ps.append(p);fps.append(fp)
    for d,p,fp in zip(h1,holm(ps),holm(fps)): d['p']=p; d['fp']=fp
    out['h1']=h1
    # metro >=30 list (em)
    out['h1_metro30']=[ (n,round(v,1)) for n,v in M.sort_values('vr_em',ascending=False)[['name','vr_em']].values if vul(v)]
    # H2
    def fried(d,cols):
        X=d[cols].values; chi,p=stats.friedmanchisquare(*X.T); n=len(X)
        W=chi/(n*(len(cols)-1)); rk=np.apply_along_axis(stats.rankdata,1,X).mean(0)
        return dict(n=n,chi=chi,p=p,W=W,rk=list(rk))
    cols=['vr_em','vr_de','vr_pe']
    out['h2']=[dict(g=g,**fried(d,cols)) for g,d in [('전체',df),('수도권',M),('비수도권',N)]]
    pairs=[('응급 − 분만','vr_em','vr_de'),('응급 − 소아','vr_em','vr_pe'),('분만 − 소아','vr_de','vr_pe')]   # 그림 H2-②와 같은 '앞 − 뒤' 순서(양수 = 앞 분야가 더 취약)
    pr=[];ps=[]
    for lab,x,y in pairs:
        d=df[x]-df[y]; nz=d[d!=0]
        res=stats.wilcoxon(df[x],df[y])
        rp=stats.rankdata(abs(nz)); Wp=rp[nz.values>0].sum(); Wm=rp[nz.values<0].sum()
        pr.append(dict(pair=lab,md=d.mean(),mdd=d.median(),r=(Wp-Wm)/(Wp+Wm)));ps.append(res.pvalue)
    for d,p in zip(pr,holm(ps)): d['p']=p
    out['h2p']=pr
    sens=[]
    for lab,col in [('응급의료기관(30분)','vuln_er'),('권역응급의료센터(60분)','vuln_reg60')]:
        f=fried(df,[col,'vr_de','vr_pe']); f['lab']=lab; f['mean']=df[col].mean()
        # 평균순위만으로 '가장 취약'을 정하지 않도록 응급 vs 분만을 짝지어 확인 (r>0 = 응급이 더 취약)
        d=df[col]-df['vr_de']; nz=d[d!=0]; rp=stats.rankdata(abs(nz))
        f['ed_r']=(rp[nz.values>0].sum()-rp[nz.values<0].sum())/rp.sum(); f['ed_p']=stats.wilcoxon(df[col],df['vr_de']).pvalue
        sens.append(f)
    out['sens']=sens; out['means']={k:df['vr_'+k].mean() for k,_ in F}
    # H3 — 전년도엔 취약(30% 초과)했는데 올해 30% 이하로 10%p 넘게 낮아진 시군구는 새 기관이 생긴 직후라
    #      이용률(TRI)에 아직 반영되지 않았을 수 있어 분야별로 뺀다 (reasons.fresh·지도 JS fresh와 같은 규칙)
    pv=frame(yr-1)
    for k,_ in F:
        a=pv['vr_'+k].reindex(df.index); b=df['vr_'+k]
        df['h3x_'+k]=(a>30)&(b<=30)&(a-b>=10)
    out['h3x']={nm:list(df[df['h3x_'+k]]['name']) for k,nm in F}
    full=df
    h3=[];ps=[];h3r=[]
    for k,nm in F:
        df=full[~full['h3x_'+k]]
        acc=100-df['vr_'+k]; tri=df['tri_'+k]; gap=acc-tri
        w=stats.wilcoxon(acc,tri); rho=stats.spearmanr(acc,tri)[0]
        gm=gap[df.m==1]; gn=gap[df.m==0]; gp=stats.mannwhitneyu(gm,gn).pvalue
        h3.append(dict(f=nm,acc=acc.mean(),tri=tri.mean(),gap=gap.mean(),rho=rho,gm=gm.mean(),gn=gn.mean(),gp=gp)); ps.append(w.pvalue)
        d=pd.DataFrame({'tri':tri,'vr':df['vr_'+k],'m':df.m})
        mod=smf.ols('tri~vr+m',d).fit(cov_type='HC3'); ci=mod.conf_int()
        z=d[is0(d.vr)]
        h3r.append(dict(f=nm,b=mod.params.vr,bl=ci.loc['vr',0],bh=ci.loc['vr',1],bp=mod.pvalues.vr,mb=mod.params.m,ml=ci.loc['m',0],mh=ci.loc['m',1],mp=mod.pvalues.m,r2=mod.rsquared,n0=len(z),t0=z.tri.mean(),t0m=z.tri.median(),a=mod.params.Intercept))
        h3r[-1]['n']=len(d)
    df=full
    for d,p in zip(h3,holm(ps)): d['p']=p
    out['h3']=h3; out['h3r']=h3r
    L=[]
    for k,nm in F:
        L.append(pd.DataFrame({'tri':df['tri_'+k],'vr':df['vr_'+k],'m':df.m,'f':k,'cl':range(len(df)),'x':df['h3x_'+k]}))
    L=pd.concat(L); L=L[~L.x]
    # 수도권 효과도 분야별로 두어야 분야별 회귀와 같은 모형이 된다(수도권 효과를 하나로 묶으면 그 차이가 기울기 차이로 잘못 잡힘)
    mi=smf.ols("tri~(vr+m)*C(f,Treatment('em'))",L).fit(cov_type='cluster',cov_kwds={'groups':L.cl})
    def _wald(tag):
        names=[n for n in mi.params.index if n.startswith(tag+':')]
        R=np.zeros((len(names),len(mi.params)))
        for i,n in enumerate(names): R[i,list(mi.params.index).index(n)]=1
        wt=mi.wald_test(R,scalar=True)
        return names,dict(chi=float(wt.statistic),p=float(wt.pvalue),df=len(names))
    names,out['inter']=_wald('vr')     # 기울기 차이 (분야×취약인구율)
    sl={'em':mi.params.vr}
    for n in names: sl['de' if '[T.de]' in n else 'pe']=mi.params.vr+mi.params[n]
    out['inter']['sl']=sl
    _,out['inter_m']=_wald('m')        # 수도권 효과 차이 (분야×수도권)
    # exploratory regression
    ex=[]
    rng=np.random.default_rng(seed)
    lat=np.array([0]);
    from common import site
    _,D,_=site(); RR=D['regions']
    # 최근접 이웃은 km 단위 평면 좌표로 찾는다(위도 1°≈111km, 경도 1°≈111km×cos 36.4°)
    co=np.array([[RR[c]['lat']*111.0,RR[c]['lon']*111.0*np.cos(np.radians(36.4))] for c in df.index])
    from sklearn.neighbors import NearestNeighbors
    nb=NearestNeighbors(n_neighbors=7).fit(co); idx=nb.kneighbors(co,return_distance=False)[:,1:]
    def moran(e):
        z=e-e.mean(); num=sum(z[i]*z[idx[i]].mean() for i in range(len(z))); I=num/(z@z)
        sims=[]
        for _ in range(999):
            zp=rng.permutation(z); sims.append(sum(zp[i]*zp[idx[i]].mean() for i in range(len(z)))/(zp@zp))
        p=(np.sum(np.abs(sims)>=abs(I))+1)/1000; return I,p
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import cross_val_score
    from sklearn.inspection import permutation_importance
    lab={'m':'수도권(1/0)','lpd':'ln 인구밀도','old':'노인인구비율','fin':'재정자립도','lsup':'ln(1+기관밀도)','spec':'전문의(10만명당)','extra':'대상인구비율'}
    for k,nm in F:
        d=pd.DataFrame({'y':df['vr_'+k],'m':df.m,'lpd':np.log(df.popdens),'old':df.old,'fin':df.fin,'lsup':np.log1p(df['dens_'+k])})
        if k!='em': d['spec']=df['spec_'+k]; d['extra']=df['fert' if k=='de' else 'kids']
        Xc=[c for c in d.columns if c!='y']
        mod=sm.OLS(d.y,sm.add_constant(d[Xc])).fit(cov_type='HC3'); ci=mod.conf_int()
        X=sm.add_constant(d[Xc]).values; vifs={lab[c]:variance_inflation_factor(X,i+1) for i,c in enumerate(Xc)}; vif=max(vifs.values())
        rf=RandomForestRegressor(n_estimators=500,random_state=seed,min_samples_leaf=3)
        from sklearn.model_selection import KFold; cv=cross_val_score(rf,d[Xc],d.y,cv=KFold(5,shuffle=True,random_state=seed),scoring='r2').mean()
        rf.fit(d[Xc],d.y); pi=permutation_importance(rf,d[Xc],d.y,n_repeats=10,random_state=seed).importances_mean
        tot=pi.clip(0).sum(); top=sorted(zip(Xc,pi),key=lambda t:-t[1])[:3]
        I,ip=moran(mod.resid.values)
        ex.append(dict(f=nm,r2=mod.rsquared,ar2=mod.rsquared_adj,cv=cv,vif=vif,vifs=vifs,moran=I,mp=ip,
            coef=[('const',mod.params.const,ci.loc['const',0],ci.loc['const',1],mod.pvalues.const)]+[(lab[c],mod.params[c],ci.loc[c,0],ci.loc[c,1],mod.pvalues[c]) for c in Xc],
            top=[(lab[c],v/tot*100) for c,v in top]))
    out['ex']=ex
    has=df.dens_de>0
    out['deliv']=dict(n0=int((~has).sum()),v0=df.vr_de[~has].mean(),n1=int(has.sum()),v1=df.vr_de[has].mean(),p=stats.mannwhitneyu(df.vr_de[~has],df.vr_de[has]).pvalue)
    return out,df
if __name__=='__main__':
    yr=int(sys.argv[1]); o,_=run(yr)
    import pprint; pprint.pprint({k:v for k,v in o.items() if k!='ex'},width=200)
    for e in o['ex']: print(e['f'],round(e['r2'],2),round(e['cv'],2),round(e['vif'],1),round(e['moran'],3),e['mp'],[(a,round(b,2),round(p,3)) for a,b,_,_,p in e['coef']],[(a,round(v)) for a,v in e['top']])
    json.dump(o,open(os.path.join(hm.S,f'res{yr}.json'),'w'),ensure_ascii=False,default=float)

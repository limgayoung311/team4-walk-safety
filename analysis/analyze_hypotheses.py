r"""연구가설 H1~H3 통계 검정을 다시 계산하고, 사이트용 결과 파일을 만든다.

입력: site\data\data.js  (build_site_data.py 가 만든 파일)
출력: site\data\stats.js (window.SITE_STATS = 검정 결과 + 그래프용 요약)
      화면에 결과 표 출력 (발표자료 숫자와 비교용)

실행: 저장소 폴더에서  py -3 analysis\analyze_hypotheses.py      (필요 패키지: numpy, scipy)
      결과표는  py -3 analysis\analyze_hypotheses.py > data\processed\가설검정_결과.txt  로 저장해 둔다.

사이트에는 2024년 결과를 쓴다. 2023년 결과는 중간발표 자료와 비교할 때만 쓴다.

지표: 접근성취약인구율(%) = 기준 시간 안에 그 병원에 못 가는 주민 비율 (data.js 의 rate)
      기준시간 내 의료이용률(%) = 주민이 실제로 기준 시간 안의 병원을 이용한 비율 (data.js 의 tri)
"""
import json
import os
import re

import numpy as np
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'site', 'data', 'data.js')
OUT = os.path.join(ROOT, 'site', 'data', 'stats.js')

FIELDS = ['em', 'bun', 'so']
LABEL = {'em': '응급', 'bun': '분만', 'so': '소아'}


def holm(ps):
    """Holm 보정 p값 (입력 순서 유지)."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


def ols(y, X, hc3=True, cluster=None):
    """최소제곱 회귀. 표준오차는 HC3(기본) 또는 군집(cluster) 강건."""
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    n, k = X.shape
    if cluster is not None:
        meat = np.zeros((k, k))
        for g in np.unique(cluster):
            s = X[cluster == g].T @ e[cluster == g]
            meat += np.outer(s, s)
        G = len(np.unique(cluster))
        V = XtX_inv @ meat @ XtX_inv * (G / (G - 1)) * ((n - 1) / (n - k))
    else:
        h = np.einsum('ij,jk,ik->i', X, XtX_inv, X)
        w = (e / (1 - h)) ** 2 if hc3 else e ** 2
        V = XtX_inv @ (X.T * w) @ X @ XtX_inv
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e @ e) / np.sum((y - y.mean()) ** 2)
    return b, se, V, r2, n - k


def coef_row(b, se, df, i):
    # 강건 표준오차라 정규분포(z) 기준으로 구간·p 를 낸다 (statsmodels HC3 기본값과 같음, 발표자료 숫자와 일치)
    t = stats.norm.ppf(0.975)
    p = 2 * stats.norm.sf(abs(b[i] / se[i]))
    return {'b': b[i], 'lo': b[i] - t * se[i], 'hi': b[i] + t * se[i], 'p': p}


def five(v):
    """박스플롯용 요약: 최솟값·1사분위·중앙값·3사분위·최댓값·평균."""
    q = np.percentile(v, [0, 25, 50, 75, 100])
    return {'min': q[0], 'q1': q[1], 'med': q[2], 'q3': q[3], 'max': q[4], 'mean': float(np.mean(v))}


def main():
    js = open(DATA, encoding='utf-8').read()
    regions = json.loads(re.search(r'window\.SITE_DATA=(.*?);\n', js).group(1))['regions']
    codes = sorted(regions)
    cap = np.array([regions[c]['cap'] for c in codes])
    out = {}
    for year in ('2024', '2023'):
        src = (lambda r: r['y2023']) if year == '2023' else (lambda r: r)
        rate = {f: np.array([src(regions[c])['rate'][f] for c in codes], float) for f in FIELDS}
        tri = {f: np.array([src(regions[c])['tri'][f] for c in codes], float) for f in FIELDS}
        print(f'\n========== {year}년 자료 ==========')
        out[year] = analyze(codes, cap, rate, tri)

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return float(f'{float(o):.6g}')
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.bool_):
            return bool(o)
        return o
    with open(OUT, 'w', encoding='utf-8') as fp:
        fp.write('// 자동 생성 파일 — analysis/analyze_hypotheses.py 로 다시 만든다. 직접 고치지 말 것.\n')
        fp.write('// 2024 = 사이트에 쓰는 결과(헬스맵 엑셀), 2023 = 중간발표 비교용(헬스맵 2023 CSV)\n')
        fp.write('window.SITE_STATS=' + json.dumps(clean(out), ensure_ascii=False, separators=(',', ':')) + ';\n')


def analyze(codes, cap, rate, tri):
    n_cap, n_non = int(cap.sum()), int((~cap).sum())
    res = {'n': len(codes), 'n_cap': n_cap, 'n_non': n_non}

    # ── H1 수도권 vs 비수도권 (Mann-Whitney U, Holm 보정, rank-biserial r) ─────────────
    h1, ps = [], []
    for f in FIELDS:
        a, b = rate[f][cap], rate[f][~cap]
        u = stats.mannwhitneyu(a, b, alternative='two-sided')
        ps.append(u.pvalue)
        h1.append({
            'field': f,
            'cap_mean': a.mean(), 'cap_med': np.median(a), 'non_mean': b.mean(), 'non_med': np.median(b),
            'cap_30': int((a >= 30).sum()), 'non_30': int((b >= 30).sum()),
            'cap_zero': float((a == 0).mean()), 'non_zero': float((b == 0).mean()),
            'U': u.statistic, 'r': 2 * u.statistic / (len(a) * len(b)) - 1,
            'box': {'cap': five(a), 'non': five(b)},
        })
    for row, p in zip(h1, holm(ps)):
        row['p_holm'] = p
    res['h1'] = h1

    # ── H2 분야 간 차이 (Friedman + Kendall W, 사후 Wilcoxon 부호순위 Holm) ─────────
    def friedman(mask):
        chi, p = stats.friedmanchisquare(*(rate[f][mask] for f in FIELDS))
        n = int(mask.sum())
        ranks = np.apply_along_axis(stats.rankdata, 1, np.column_stack([rate[f][mask] for f in FIELDS]))
        return {'n': n, 'chi2': chi, 'p': p, 'W': chi / (n * (len(FIELDS) - 1)),
                'mean_rank': dict(zip(FIELDS, ranks.mean(axis=0)))}
    allm = np.ones(len(codes), bool)
    h2 = {'friedman': {'all': friedman(allm), 'cap': friedman(cap), 'non': friedman(~cap)}, 'pairs': []}
    pairs, ps = [('bun', 'em'), ('bun', 'so'), ('em', 'so')], []
    for x, y in pairs:
        d = rate[x] - rate[y]
        w = stats.wilcoxon(rate[x], rate[y])            # 차이 0 은 제외(scipy 기본 'wilcox')
        nz = d[d != 0]
        rk = stats.rankdata(np.abs(nz))
        r_rb = (rk[nz > 0].sum() - rk[nz < 0].sum()) / rk.sum()   # 대응 rank-biserial
        ps.append(w.pvalue)
        h2['pairs'].append({'pair': [x, y], 'mean_diff': d.mean(), 'med_diff': np.median(d), 'r': r_rb})
    for row, p in zip(h2['pairs'], holm(ps)):
        row['p_holm'] = p
    h2['box'] = {f: five(rate[f]) for f in FIELDS}
    res['h2'] = h2

    # ── H3 접근성과 실제 이용 ────────────────────────────────────────────
    h3, ps_pair, ps_gap = [], [], []
    for f in FIELDS:
        acc = 100 - rate[f]
        gap = acc - tri[f]
        ps_pair.append(stats.wilcoxon(acc, tri[f]).pvalue)
        ps_gap.append(stats.mannwhitneyu(gap[cap], gap[~cap], alternative='two-sided').pvalue)
        X = np.column_stack([np.ones(len(codes)), rate[f], cap.astype(float)])
        b, se, _, r2, df = ols(tri[f], X)
        zero = rate[f] == 0
        h3.append({
            'field': f, 'acc_mean': acc.mean(), 'tri_mean': tri[f].mean(), 'gap_mean': gap.mean(),
            'spearman': stats.spearmanr(acc, tri[f]).statistic,
            'gap_cap': gap[cap].mean(), 'gap_non': gap[~cap].mean(),
            'rate_coef': coef_row(b, se, df, 1), 'cap_coef': coef_row(b, se, df, 2), 'r2': r2,
            'intercept': b[0], 'n_zero': int(zero.sum()),
            'zero_tri_mean': tri[f][zero].mean(), 'zero_tri_med': np.median(tri[f][zero]),
        })
    for row, p1, p2 in zip(h3, holm(ps_pair), ps_gap):
        row['p_pair_holm'], row['p_gap'] = p1, p2
    # 분야 × 취약률 상호작용: 세 분야를 쌓은 통합모형, 시군구 군집 표준오차
    y = np.concatenate([tri[f] for f in FIELDS])
    r = np.concatenate([rate[f] for f in FIELDS])
    dB = np.repeat([0, 1, 0], len(codes)).astype(float)
    dS = np.repeat([0, 0, 1], len(codes)).astype(float)
    cp = np.tile(cap, 3).astype(float)
    X = np.column_stack([np.ones_like(y), r, dB, dS, r * dB, r * dS, cp])
    b, se, V, _, _ = ols(y, X, cluster=np.tile(np.arange(len(codes)), 3))
    idx = [4, 5]
    wald = float(b[idx] @ np.linalg.inv(V[np.ix_(idx, idx)]) @ b[idx])
    res['h3'] = {'fields': h3, 'interaction': {
        'wald': wald, 'df': 2, 'p': stats.chi2.sf(wald, 2),
        'slope': {'em': b[1], 'bun': b[1] + b[4], 'so': b[1] + b[5]}}}

    # ── 화면 출력 (발표자료와 비교) ──────────────────────────────────────
    P = lambda p: '<0.001' if p < 0.001 else f'{p:.3f}'
    print(f'시군구 {len(codes)} (수도권 {n_cap} / 비수도권 {n_non})\n')
    print('[H1] 분야 | 수도권 평균/중앙 | 비수도권 평균/중앙 | 30%↑(수/비) | 0% 비율(수/비) | p(Holm) | r')
    for x in h1:
        print(f"  {LABEL[x['field']]} | {x['cap_mean']:.1f} / {x['cap_med']:.1f} | {x['non_mean']:.1f} / {x['non_med']:.1f} | "
              f"{x['cap_30']} / {x['non_30']} | {x['cap_zero']:.0%} / {x['non_zero']:.0%} | {P(x['p_holm'])} | {x['r']:.2f}")
    print('\n[H2] 집단 | n | Friedman χ² | p | Kendall W | 평균순위 응급/분만/소아')
    for k, nm in (('all', '전체'), ('cap', '수도권'), ('non', '비수도권')):
        x = h2['friedman'][k]
        mr = x['mean_rank']
        print(f"  {nm} | {x['n']} | {x['chi2']:.1f} | {P(x['p'])} | {x['W']:.2f} | {mr['em']:.2f} / {mr['bun']:.2f} / {mr['so']:.2f}")
    print('     쌍 | 평균차 | 중앙값차 | r | p(Holm)')
    for x in h2['pairs']:
        print(f"  {LABEL[x['pair'][0]]}-{LABEL[x['pair'][1]]} | {x['mean_diff']:.1f} | {x['med_diff']:.2f} | {x['r']:.2f} | {P(x['p_holm'])}")
    print('\n[H3] 분야 | 접근성 평균 | 이용률 평균 | 격차 | p(Holm) | Spearman | 격차 수/비 | 격차 p')
    for x in h3:
        print(f"  {LABEL[x['field']]} | {x['acc_mean']:.1f} | {x['tri_mean']:.1f} | {x['gap_mean']:.1f} | {P(x['p_pair_holm'])} | "
              f"{x['spearman']:.2f} | {x['gap_cap']:.1f} / {x['gap_non']:.1f} | {P(x['p_gap'])}")
    print('     분야 | 취약률 b (95% CI) | p | 수도권 b (95% CI) | p | R² | 취약 0% 수 | 그 지역 이용률 평균/중앙')
    for x in h3:
        a, c = x['rate_coef'], x['cap_coef']
        print(f"  {LABEL[x['field']]} | {a['b']:.2f} ({a['lo']:.2f}~{a['hi']:.2f}) | {P(a['p'])} | "
              f"{c['b']:.1f} ({c['lo']:.2f}~{c['hi']:.2f}) | {P(c['p'])} | {x['r2']:.2f} | {x['n_zero']} | "
              f"{x['zero_tri_mean']:.1f} / {x['zero_tri_med']:.1f}")
    it = res['h3']['interaction']
    print(f"  상호작용 Wald χ²(2)={it['wald']:.1f}, p={P(it['p'])}; 기울기 응급 {it['slope']['em']:.2f}, "
          f"분만 {it['slope']['bun']:.2f}, 소아 {it['slope']['so']:.2f}")
    return res


if __name__ == '__main__':
    main()

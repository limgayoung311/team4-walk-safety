r"""사이트용 데이터 파일을 만든다.

입력
  - data\healthmap\헬스맵 주제도 분석 지표_2019-2024_0825수정.xlsx    (점수·이용률: 2024년 값 — 기본)
  - data\healthmap_2023\지역별 모니터링 지표.csv                        (2023년 응급 값 — 비교용)
  - data\healthmap_2023\의료취약지.csv                                  (2023년 분만·소아 값 — 비교용, 소수점까지 정밀)
  - data\boundary\시군구_2023.geojson                                   (지도 250곳)
  - 아래에 적어 둔 정부 공식 취약지 목록 3종 (출처는 각 목록 위 주석)
출력
  - site\data\data.js   (window.SITE_DATA = 지역별 점수·정부 지정 여부, window.SGG = 지도 경계)

실행: 저장소 폴더에서  py -3 analysis\build_site_data.py      (필요 패키지: openpyxl)
"""
import csv
import io
import json
import os
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(ROOT, 'data', 'healthmap', '헬스맵 주제도 분석 지표_2019-2024_0825수정.xlsx')
MON2023 = os.path.join(ROOT, 'data', 'healthmap_2023', '지역별 모니터링 지표.csv')
# 2023 모니터링 지표 CSV 의 열 이름 — (접근성취약인구율, 기준시간 내 의료이용률)
MON_COLS = {
    'em': ('접근성취약인구율_지역응급의료센터(30분)(백분율)', '기준시간내의료이용률_지역응급의료센터(30분)(백분율)'),
    'bun': ('접근성취약인구율_분만실(60분)(백분율)', '기준시간내의료이용률_분만실(60분)(백분율)'),
    'so': ('접근성취약인구율_소아청소년과(60분)(백분율)', '기준시간내의료이용률_소아청소년과(60분)(백분율)'),
}
VUL2023 = os.path.join(ROOT, 'data', 'healthmap_2023', '의료취약지.csv')   # 헬스맵 공공데이터 zip(20231231) 에서 꺼낸 파일
VUL_COLS = {
    'bun': ('분만_접근성취약인구비율(백분율)', '분만_TRI(백분율)'),
    'so': ('소아청소년과_접근성취약인구비율(백분율)', '소아청소년과_TRI(백분율)'),
}
GEO = os.path.join(ROOT, 'data', 'boundary', '시군구_2023.geojson')
OUT = os.path.join(ROOT, 'site', 'data')

# ── 정부 공식 취약지 목록 ─────────────────────────────────────────────
# 응급: 보건복지부고시 제2024-261호 「응급의료분야 의료취약지 지정」(2024-12-30 시행), 제2조 표, 98곳
EMERGENCY = {
    '대구': '군위군',
    '인천': '강화군 옹진군',
    '경기': '가평군 동두천시 양평군 여주시 연천군',
    '강원': '고성군 동해시 삼척시 속초시 양구군 양양군 영월군 인제군 정선군 철원군 태백시 평창군 홍천군 화천군 횡성군',
    '충북': '괴산군 단양군 보은군 영동군 옥천군 음성군 진천군 충주시',
    '충남': '공주시 금산군 당진시 보령시 부여군 서산시 서천군 예산군 청양군 태안군 홍성군',
    '전북': '고창군 남원시 무주군 부안군 순창군 임실군 장수군 정읍시 진안군',
    '전남': '강진군 고흥군 곡성군 구례군 나주시 담양군 무안군 보성군 신안군 영광군 영암군 완도군 장성군 장흥군 진도군 함평군 해남군',
    '경북': '고령군 문경시 봉화군 상주시 성주군 영덕군 영주시 영양군 영천시 예천군 울릉군 울진군 의성군 청도군 청송군',
    '경남': '거제시 거창군 고성군 남해군 밀양시 사천시 산청군 의령군 창녕군 통영시 하동군 함안군 함양군 합천군',
    '제주': '서귀포시',
}
# 분만: 보건복지부 「2026년 분만취약지 지원사업 안내」·공고 제2026-144호(2026-02-13)의 «2025년 기준» 분만취약지
#       A등급 32곳(60분 내 분만기관 접근 불가 인구 30% 이상 AND 60분 내 분만의료이용률 30% 미만)
#       B등급 21곳(위 두 조건 중 하나), C등급 55곳(분만 산부인과 운영 최소 배경인구 36,588명 미만 도농복합시·군,
#       또는 분만 지원사업 수행 지역). 합계 108곳. 표기 '시군:등급'.
#       (참고: 심평원 «분만취약지 기준 안내» 97곳은 이 108곳 안에 모두 포함)
DELIVERY = {
    '인천': '강화군:A 옹진군:A',
    '대구': '군위군:A',
    '경기': '가평군:A 양평군:A 여주시:C 연천군:A 포천시:C',
    '강원': '강릉시:C 고성군:B 삼척시:C 속초시:C 양구군:C 양양군:B 영월군:C 인제군:A 정선군:A 철원군:C 태백시:C 평창군:A 홍천군:A 화천군:A 횡성군:B',
    '충북': '괴산군:A 단양군:A 보은군:A 영동군:C 옥천군:C 음성군:B 제천시:C 증평군:C 진천군:B 충주시:C',
    '충남': '계룡시:C 공주시:C 금산군:B 논산시:C 당진시:C 보령시:C 부여군:B 서산시:C 서천군:C 예산군:B 청양군:B 태안군:B 홍성군:C',
    '전북': '고창군:C 김제시:C 남원시:C 무주군:A 부안군:B 순창군:B 완주군:C 임실군:B 장수군:A 정읍시:C 진안군:A',
    '전남': '강진군:C 고흥군:C 곡성군:B 광양시:C 구례군:B 나주시:C 담양군:C 무안군:C 보성군:A 신안군:A 영광군:C 영암군:C 완도군:A 장성군:C 장흥군:B 진도군:A 함평군:B 해남군:C 화순군:C',
    '경북': '고령군:C 김천시:C 문경시:B 봉화군:A 상주시:C 성주군:B 안동시:C 영덕군:A 영양군:A 영주시:C 영천시:C 예천군:C 울릉군:A 울진군:C 의성군:A 청도군:A 청송군:A 칠곡군:C',
    '경남': '거창군:C 고성군:B 남해군:A 밀양시:C 사천시:C 산청군:A 의령군:A 창녕군:C 통영시:C 하동군:C 함안군:C 함양군:B 합천군:A',
    '제주': '서귀포시:C',
}
# 소아: 보건복지부 공고 제2026-145호 「2026년 의료취약지 소아청소년과 지원사업 공모 안내」(2026-02-13)
#       지원자격 «2025년 소아청소년과 의료취약지 시·군», 22곳
CHILD = {
    '인천': '강화군 옹진군',
    '경기': '연천군 가평군 양평군',
    '강원': '홍천군 평창군 정선군 화천군 인제군',
    '충북': '영동군 단양군',
    '충남': '금산군 청양군 태안군',
    '전북': '무주군 장수군',
    '전남': '고흥군 완도군 신안군',
    '경북': '영양군 울릉군',
}

CAPITAL = {'서울', '인천', '경기'}   # 수도권

SHORT = {'서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천',
         '광주광역시': '광주', '대전광역시': '대전', '울산광역시': '울산', '세종특별자치시': '세종',
         '경기도': '경기', '강원도': '강원', '강원특별자치도': '강원', '충청북도': '충북', '충청남도': '충남',
         '전라북도': '전북', '전북특별자치도': '전북', '전라남도': '전남', '경상북도': '경북',
         '경상남도': '경남', '제주특별자치도': '제주'}


def key(sido_short, name):
    name = name.replace(' ', '').replace('(2024)', '')
    if name == '군위군':          # 2023-07 경북→대구 편입. 목록마다 표기가 달라 하나로 맞춘다
        return ('대구', '군위군')
    return (sido_short, name)


def official_set(table):
    return {key(s, n.split(':')[0]) for s, v in table.items() for n in v.split()}


def grade_map(table):
    return {key(s, n.split(':')[0]): n.split(':')[1] for s, v in table.items() for n in v.split()}


def load_sheet(wb, sheet):
    rows = list(wb[sheet].iter_rows(values_only=True))
    names, cur = [], None
    for c in rows[1]:
        if c:
            cur = str(c)
        names.append(cur)
    years = rows[4]
    group, out = None, {}
    for r in rows[5:]:
        if r[0]:
            group = str(r[0])
        if '시군구' in (group or '') and r[2] and '2019-2023' not in str(r[2]):
            out[key(SHORT[r[1]], str(r[2]))] = r

    def col(prefix, year):
        return [j for j, (n, y) in enumerate(zip(names, years))
                if n and n.startswith(prefix) and str(y) == str(year)][0]
    return out, col


def num(v):
    # 소수 넷째 자리까지 보관 — 첫째 자리로 반올림하면 0.04 같은 값이 0 이 되어 «0% 지역 수»·순위 검정이 달라진다.
    # 화면에는 app.js 가 첫째 자리로 줄여서 보여 준다.
    return round(float(v), 4) if isinstance(v, (int, float)) else None


def load_mon2023():
    """2023 모니터링 지표 CSV(cp949) → {(시도, 시군구): {'rate': {...}, 'tri': {...}}}.
    이 파일은 '명칭' 열에 시도 이름, '지표명' 열에 시군구 이름이 들어 있다."""
    rows = csv.DictReader(io.StringIO(open(MON2023, 'rb').read().decode('cp949')))
    out = {}
    for r in rows:
        if r['지역코드_구분'] != '시군구':
            continue
        out[key(SHORT[r['명칭']], r['지표명'])] = {
            # 반올림하지 않는다 — 0.04 같은 작은 값이 0 이 되면 «취약률 0% 지역 수»와 순위 검정이 달라진다
            'rate': {f: float(r[c[0]]) for f, c in MON_COLS.items()},
            'tri': {f: float(r[c[1]]) for f, c in MON_COLS.items()},
        }
    assert len(out) == 250, len(out)
    return out


def load_vul2023():
    """헬스맵 2023 공공데이터 zip 의 «의료취약지.csv»(cp949) → {시군구코드: {'rate': {...}, 'tri': {...}}}.
    분만·소아 값이 모니터링 지표 CSV 보다 자릿수가 많다(반올림 전 값). 연구계획 발표의 분만·소아 통계는 이 값으로 계산했다."""
    rows = csv.DictReader(io.StringIO(open(VUL2023, 'rb').read().decode('cp949')))
    out = {}
    for r in rows:
        out[r['시군구코드']] = {
            'rate': {f: float(r[c[0]]) for f, c in VUL_COLS.items()},
            'tri': {f: float(r[c[1]]) for f, c in VUL_COLS.items()},
        }
    assert len(out) == 250, len(out)
    return out


def main():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    acc, col = load_sheet(wb, '2-2-2. 지표산출(접근성)')
    tri, tcol = load_sheet(wb, '2-3-1. 지표산출(기준시간내 이용률)')   # 실제 이용률(TRI)
    # 120. 지역응급의료센터 (30분) TRI · 152. 분만 (60분) TRI · 147. 소아청소년과 (60분) TRI
    tri_fields = {'em': '120.', 'bun': '152.', 'so': '147.'}
    fields = {'em': '83.', 'em2': '82.', 'bun': '93.', 'so': '89.'}
    E, D, C = official_set(EMERGENCY), official_set(DELIVERY), official_set(CHILD)
    DG = grade_map(DELIVERY)
    assert (len(E), len(D), len(C)) == (98, 108, 22), (len(E), len(D), len(C))
    assert sorted(DG.values()).count('A') == 32 and sorted(DG.values()).count('B') == 21

    mon, vul = load_mon2023(), load_vul2023()
    geo = json.load(open(GEO, encoding='utf-8'))
    regions, seen = {}, set()
    for ft in geo['features']:
        p = ft['properties']
        k = key(SHORT[p['sido']], p['name'])
        # 2023년 값: 응급은 모니터링 지표 CSV, 분만·소아는 의료취약지 CSV(더 정밀) — 연구계획 발표와 같은 조합
        y23 = {'rate': dict(mon[k]['rate']), 'tri': dict(mon[k]['tri'])}
        for f in VUL_COLS:
            y23['rate'][f] = vul[p['code']]['rate'][f]
            y23['tri'][f] = vul[p['code']]['tri'][f]
        if k[0] == '세종':
            k = next(x for x in acc if x[0] == '세종')
        row = acc[k]                                  # 250곳 모두 있어야 함(없으면 여기서 오류)
        seen.add(k)
        rate = {f: num(row[col(pre, 2024)]) for f, pre in fields.items()}
        regions[p['code']] = {
            'sido': k[0],
            'name': k[1] if k[0] != '세종' else '세종시',
            'cap': k[0] in CAPITAL,                    # 수도권(서울·인천·경기) 여부 — 연구가설 H1 구분
            'rate': rate,                              # 접근성 취약인구율(%) — 헬스맵 원래 값
            'score': {f: (None if v is None else round(100 - v, 1)) for f, v in rate.items()},
            'official': {'em': k in E, 'bun': k in D, 'so': k in C},
            'bun_grade': DG.get(k),                    # 분만취약지 등급 A/B/C (2025년 기준), 아니면 None
            # 기준시간 내 의료이용률(%) — 주민이 실제로 60분 안 병원을 이용한 비율(건강보험 청구자료). 정부 취약지 판단 기준(30% 미만)
            'tri': {f: num(tri[k][tcol(pre, 2024)]) for f, pre in tri_fields.items()},
            # 2023년 값(연구계획 발표의 H1~H3 통계에 쓴 자료). 분만 기준기관은 «분만실»이라 2024 엑셀과 정의가 조금 다름
            'y2023': y23,
        }
        ft['properties'] = {'code': p['code']}
    for s, label in ((E, '응급'), (D, '분만'), (C, '소아')):
        missing = s - seen
        assert not missing, (label, missing)

    os.makedirs(OUT, exist_ok=True)
    meta = {
        'score_year': 2024,
        'counts': {'em': len(E), 'bun': len(D), 'so': len(C),
                   'all3': sum(all(r['official'].values()) for r in regions.values())},
        'capital': sum(r['cap'] for r in regions.values()),
    }
    assert meta['capital'] == 77, meta['capital']           # 연구계획: 수도권 77 / 비수도권 173
    for f in tri_fields:
        missing = [c for c, r in regions.items() if r['tri'][f] is None]
        assert not missing, (f, '이용률 빈칸', missing)
    # 파일을 더블클릭해서 열어도(file://) 동작하도록 JSON 대신 JS 파일 하나에 담는다
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(OUT, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('// 자동 생성 파일 — analysis/build_site_data.py 로 다시 만든다. 직접 고치지 말 것.\n')
        f.write('window.SITE_DATA=' + dump({'meta': meta, 'regions': regions}) + ';\n')
        f.write('window.SGG=' + dump(geo) + ';\n')
    print('regions', len(regions), meta)


if __name__ == '__main__':
    main()

"""시군구_2023.geojson 의 시도·시군구 이름을 헬스맵 CSV 표기와 똑같이 맞춘다.

경계 파일(vuski/admdongkor)은 '수원시장안구', '강원특별자치도'처럼 표기가 조금 달라서
화면에 헬스맵과 같은 이름이 나오도록 code(헬스맵 시군구코드)로 이름을 덮어쓴다.

※ data\boundary\시군구_2023.geojson 은 이미 이 스크립트로 이름을 맞춘 파일이다. 기록용으로 남겨 둠.
   다시 돌리려면 헬스맵 2023 공공데이터 zip 과 경계 파일을 한 폴더에 두고 그 폴더에서 실행.
실행: (그 폴더에서)  py -3 경계_이름맞추기.py
"""
import csv
import io
import json
import zipfile

ZIP = '국립중앙의료원_헬스맵(HealthMap) 공공보건의료 통계 데이터셋_20231231.zip'
GEO = r'경계\시군구_2023.geojson'

z = zipfile.ZipFile(ZIP, metadata_encoding='cp949')
name = [n for n in z.namelist() if '의료취약지' in n][0]
rows = csv.DictReader(io.StringIO(z.read(name).decode('cp949')))
hm = {r['시군구코드']: (r['시도명'], r['시군구명']) for r in rows}

g = json.load(open(GEO, encoding='utf-8'))
for f in g['features']:
    p = f['properties']
    p['sido'], p['name'] = hm[p['code']]  # 250곳 모두 매칭됨 (없으면 여기서 오류)
assert len(g['features']) == len(hm) == 250

with open(GEO, 'w', encoding='utf-8') as out:
    json.dump(g, out, ensure_ascii=False, separators=(',', ':'))
print('OK', len(g['features']))

# team4-walk-safety — 지역별 필수의료 접근성 지도

공공데이터 기반 필수의료(응급·분만·소아) 접근성의 지역 격차 분석 — P실무 4조 (김하림 · 오정은 · 임가영 · 정유정)

전국 250개 시·군·구의 응급·분만·소아 의료 접근성을 지도로 보여 주고, 연구가설 H1~H3 검정 결과를 함께 확인하는 사이트입니다.
대학 수업 조별 과제이며 정부 공식 사이트가 아닙니다.

## 폴더 구성

| 폴더 | 내용 | 직접 고쳐도 되나 |
|---|---|---|
| `docs/` | 발표 자료(PPT), 헬스맵 주제도 분석 지표정의서(2026.05.27) | — |
| `data/healthmap/` | 국립중앙의료원 헬스맵 주제도 분석 지표 2019–2024 (0825 수정본) — **기본 자료(2024)** | 새 자료로 바꿀 때만 |
| `data/healthmap_2023/` | 헬스맵 2023 지역별 모니터링 지표·의료취약지 CSV — 중간발표 비교용 | 새 자료로 바꿀 때만 |
| `data/boundary/` | 시군구 경계 `시군구_2023.geojson`(사이트 지도) · 행정동 경계 HangJeongDong_ver20231231(EDA용) | 새 자료로 바꿀 때만 |
| `data/flows/` | 시군구 간 입원 유출입 2023 (cp949, 지역2=거주지, 지역1=의료기관 소재지) | 새 자료로 바꿀 때만 |
| `data/processed/` | 사람이 보기 쉬운 결과표 (점수표, 가설검정 결과) | 생성물 |
| `analysis/` | 분석·사이트 데이터 생성 코드 (EDA 재분석 코드는 `analysis/README.md`) | 예 |
| `site/` | 사이트: `eda_map.html`(지도, 첫 화면) · `eda_report.html`(연구 개요·검정 결과) — `analysis/build_map.py`로 생성. `index.html`은 지도로 이동, `v1.html`(+ app.js · style.css)은 이전 1차 버전 | 지도·보고서는 원본(`analysis/`)을 고친 뒤 다시 만들기 |
| `site/data/data.js` | 지역별 점수·이용률·정부 지정 여부 + 지도 경계 | **아니요** — 스크립트로 생성 |
| `site/data/stats.js` | H1~H3 통계 검정 결과 | **아니요** — 스크립트로 생성 |

## 사용 자료 (기준 연도)

- **2024년 (기본)** — `data/healthmap/헬스맵 주제도 분석 지표_2019-2024_0825수정.xlsx`
  - 접근성취약인구율: 83. 지역응급의료센터(30분) · 93. 분만가능기관(60분) · 89. 소아청소년과(60분)
  - 기준시간 내 의료이용률(TRI): 120. 지역응급의료센터(30분) · 152. 분만(60분) · 147. 소아청소년과(60분)
- **2023년 (중간발표 비교용)** — `data/healthmap_2023/지역별 모니터링 지표.csv`(응급), `data/healthmap_2023/의료취약지.csv`(분만·소아)
- 지도 경계 — `data/boundary/시군구_2023.geojson` (통계청 SGIS / vuski/admdongkor, CC BY 4.0)
- 정부 지정 취약지 명단 — `analysis/build_site_data.py` 안에 출처와 함께 적혀 있음

수도권 = 서울·인천·경기 77곳, 비수도권 173곳.
사이트에 넣는 통계는 2024년 자료로 직접 검정한 결과입니다(중간발표 PPT 숫자는 임시값).

## 사이트 데이터 다시 만드는 방법

```powershell
py -3 -m pip install --user openpyxl numpy scipy
py -3 analysis\build_site_data.py                                        # → site\data\data.js
py -3 analysis\analyze_hypotheses.py > data\processed\가설검정_결과.txt   # → site\data\stats.js + 결과표
```

## 사이트 미리 보기

`site/eda_map.html`을 더블클릭해도 열립니다(`site/index.html`도 이 지도로 이동). 로컬 서버로 보려면:

```powershell
py -3 -m http.server 8123 --directory site
```

## 함께 작업하는 규칙

1. 작업 시작 전에 항상 **Pull** 받기.
2. 같은 파일을 동시에 고치지 않기 — 맡은 부분을 단톡방에 먼저 말하기.
3. `site/data/*.js`는 손으로 고치지 말고 스크립트를 고친 뒤 다시 만들기.
4. API 인증키는 `.env`에만 넣기 (`.env`는 GitHub에 올라가지 않음, 양식은 `.env.example`).
5. 한 파일이 50MB를 넘으면 GitHub가 경고하고, 100MB를 넘으면 올라가지 않음 — 큰 자료는 공유 드라이브 링크로.

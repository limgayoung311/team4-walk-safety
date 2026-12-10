/* 지역별 필수의료 접근성 지도
 * 데이터: data/data.js  (analysis/build_site_data.py 로 생성)
 *   SITE_DATA.regions[code] = { sido, name, cap, rate:{em,bun,so}, tri:{em,bun,so}, official:{...}, bun_grade }
 *   rate = 접근성취약인구율(%) — 기준 시간 안에 그 병원에 못 가는 주민 비율
 *   tri  = 기준시간 내 의료이용률(%) — 주민이 받은 진료 중 기준 시간 안 병원에서 받은 비율
 * 통계: data/stats.js (analysis/analyze_hypotheses.py 로 생성) — 2024년 결과를 쓴다
 *
 * 연구가설 H1~H3 은 따로 섹션을 두지 않고 정보 안에 녹여 둔다.
 *   H1 수도권 vs 비수도권 → «수도권 구분» 지도 보기, 전국 카드의 비교 블록, 지역 카드의 «○○권 평균»
 *   H2 분야 간 차이       → 전국 카드의 «세 분야 비교», 지역 카드의 «가장 취약한 분야»
 *   H3 접근성과 실제 이용 → 지역 카드의 «갈 수 있음 / 실제 이용 / 격차», «접근–이용 격차» 지도 보기, 산점도
 */
(function () {
  'use strict';

  var R = window.SITE_DATA.regions;
  var ST = window.SITE_STATS['2024'];
  var CODES = Object.keys(R);
  var ORDER = ['em', 'bun', 'so'];
  var F = {
    em: { label: '응급', time: '30분', hosp: '지역응급의료센터', who: '주민' },
    bun: { label: '분만', time: '60분', hosp: '분만 가능 병원', who: '15~49세 여성' },
    so: { label: '소아', time: '60분', hosp: '소아청소년과', who: '0~19세' }
  };
  // fs = 켜 둔 분야들(여러 개 가능), f = 그래프·표·격차 지도의 기준 분야(마지막으로 누른 분야)
  var state = { fs: ['em', 'bun', 'so'], f: 'em', mode: 'rate', sel: null, peek: {}, sortK: 'score', sortAsc: true };

  // ── 값 ────────────────────────────────────────────────
  function rate(c, f) { return R[c].rate[f]; }
  function score(c, f) { return 100 - R[c].rate[f]; }
  function tri(c, f) { return R[c].tri[f]; }
  function gap(c, f) { return score(c, f) - tri(c, f); }
  function fmt(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function pf(p) { return p < 0.001 ? 'p<0.001' : 'p=' + p.toFixed(3); }
  function mean(a) { return a.reduce(function (s, x) { return s + x; }, 0) / a.length; }
  function fullName(c) { return R[c].sido + ' ' + R[c].name; }
  function stat(list, f) { return list.filter(function (x) { return x.field === f; })[0]; }

  var AGG = {};
  ORDER.forEach(function (f) {
    var cap = CODES.filter(function (c) { return R[c].cap; });
    var non = CODES.filter(function (c) { return !R[c].cap; });
    var m = function (cs, fn) { return mean(cs.map(function (c) { return fn(c, f); })); };
    var n30 = function (cs) { return cs.filter(function (c) { return rate(c, f) >= 30; }).length; };
    AGG[f] = {
      score: m(CODES, score), tri: m(CODES, tri), gap: m(CODES, gap), rate: m(CODES, rate),
      cap: { score: m(cap, score), tri: m(cap, tri), gap: m(cap, gap), rate: m(cap, rate), n30: n30(cap), n: cap.length },
      non: { score: m(non, score), tri: m(non, tri), gap: m(non, gap), rate: m(non, rate), n30: n30(non), n: non.length }
    };
  });

  // ── 색 ────────────────────────────────────────────────
  // 분야를 하나만 고르면 분야 색으로: 응급 빨강, 분만 연분홍, 소아 초록 (여러 개 고르면 파랑)
  var RATE_CUTS = [[1, '1% 미만'], [10, '1~10%'], [30, '10~30%'], [60, '30~60%'], [90, '60~90%'], [1e9, '90% 이상']];
  var RAMPS = {
    em: ['#fdeceb', '#f8bdb8', '#f08a82', '#e04a3f', '#b52a22', '#7a1610'],
    bun: ['#fdf0f5', '#f9d3e2', '#f3abc7', '#e97fa8', '#cf4f86', '#9c2a5f'],
    so: ['#e9f6ee', '#bfe5cc', '#8ccfa5', '#4fae74', '#2b8550', '#155a32']
  };
  function rateBins(f) { return RATE_CUTS.map(function (k, i) { return { max: k[0], label: k[1], color: RAMPS[f][i] }; }); }
  var GAP_BINS = [
    { max: 10, color: '#fdf0e1', label: '10%p 미만' },
    { max: 20, color: '#f9d3a5', label: '10~20%p' },
    { max: 30, color: '#f2ad62', label: '20~30%p' },
    { max: 50, color: '#d9822b', label: '30~50%p' },
    { max: 1e9, color: '#9c4f14', label: '50%p 이상' }
  ];
  // 분야를 2개 이상 고르면: 선택한 분야 중 정부 지정 취약지 수 (처음 사이트와 같은 방식)
  var COUNT_COLORS = ['#dde3ea', '#86b6ef', '#3987e5', '#184f95'];
  var NONE_COLOR = '#dde3ea';
  function offCount(c) { return state.fs.filter(function (f) { return R[c].official[f]; }).length; }
  function binColor(bins, v) {
    for (var i = 0; i < bins.length; i++) if (v < bins[i].max) return bins[i].color;
    return bins[bins.length - 1].color;
  }

  // ── 지도 ──────────────────────────────────────────────
  var map = L.map('map', { zoomSnap: 0.25, minZoom: 6, maxZoom: 11, zoomControl: false });
  L.control.zoom({ position: 'topright' }).addTo(map);
  map.attributionControl.setPrefix('Leaflet');
  map.attributionControl.addAttribution('경계: 통계청 SGIS / vuski/admdongkor (CC BY 4.0)');
  var layerByCode = {};

  function styleFor(feature) {
    var c = feature.properties.code, f = state.f, n = state.fs.length;
    var fill = !n ? NONE_COLOR
      : state.mode === 'gap' ? binColor(GAP_BINS, gap(c, f))
      : n === 1 ? binColor(rateBins(state.fs[0]), rate(c, state.fs[0]))
      : COUNT_COLORS[offCount(c)];
    var st = { fillColor: fill, fillOpacity: 1, color: '#ffffff', weight: 0.6, opacity: 1 };
    if (state.mode === 'cap' && R[c].cap) { st.color = '#0d366b'; st.weight = 1.6; }
    if (c === state.sel) { st.color = '#111'; st.weight = 3; }
    return st;
  }
  function tooltipHtml(c) {
    var fs = state.fs.length ? state.fs : ORDER;
    return '<b>' + fullName(c) + '</b> <span style="color:#7b8794">' + (R[c].cap ? '수도권' : '비수도권') + '</span>' +
      fs.map(function (f) {
        return '<br>' + F[f].label + (R[c].official[f] ? ' ✔' : '') + ' · 갈 수 있음 ' + fmt(score(c, f)) + '% · 실제 이용 ' + fmt(tri(c, f)) +
          '% · <span style="color:#8a4b10">격차 ' + fmt(gap(c, f)) + '%p</span>';
      }).join('') +
      (state.fs.length > 1 ? '<br><span style="color:#7b8794">✔ = 정부 지정 취약지</span>' : '');
  }
  var geo = L.geoJSON(window.SGG, {
    style: styleFor,
    onEachFeature: function (feature, layer) {
      var c = feature.properties.code;
      layerByCode[c] = layer;
      layer.bindTooltip(function () { return tooltipHtml(c); }, { sticky: true, direction: 'top', opacity: 0.97 });
      layer.on('mouseover', function () { if (c !== state.sel) layer.setStyle({ weight: 2, color: '#333' }); });
      layer.on('mouseout', function () { geo.resetStyle(layer); });
      layer.on('click', function () { select(c); });
    }
  }).addTo(map);
  map.fitBounds(geo.getBounds(), { padding: [10, 10] });
  map.setMaxBounds(geo.getBounds().pad(0.3));
  function repaint() { geo.setStyle(styleFor); if (state.sel) layerByCode[state.sel].bringToFront(); }

  // 범례: 처음엔 펼쳐 두고, 지도를 확대·이동하면 색 막대만 남긴 작은 칸으로 접는다. 누르면 다시 펼침
  var legendOpen = true;
  function renderLegend() {
    var f = F[state.f], gapMode = state.mode === 'gap', n = state.fs.length;
    var countMode = !gapMode && n > 1;
    var bins = gapMode ? GAP_BINS : countMode
      ? COUNT_COLORS.slice(0, n + 1).map(function (col, i) { return { color: col, label: i + '개' }; })
      : rateBins(state.fs[0] || 'em');
    var ramp = '<span class="ramp">' + bins.map(function (b) { return '<i style="background:' + b.color + '"></i>'; }).join('') + '</span>';
    var el = document.getElementById('legend'), h;
    el.classList.toggle('mini', !legendOpen);
    if (!n) {
      el.classList.remove('mini');
      el.innerHTML = '<h4 style="margin:0">위에서 분야를 하나 이상 고르세요</h4>';
      return;
    }
    var title = gapMode ? f.label + ': 갈 수 있는 비율 − 실제 이용률' + (n > 1 ? ' (지금 보는 분야)' : '')
      : countMode ? '선택한 분야(' + state.fs.map(function (x) { return F[x].label; }).join('·') + ') 중 정부 지정 취약지 수'
      : F[state.fs[0]].label + ': ' + F[state.fs[0]].time + ' 안에 ' + F[state.fs[0]].hosp + '에 못 가는 ' + F[state.fs[0]].who + ' 비율';
    if (!legendOpen) {
      h = '<button type="button" class="lg-tog" aria-expanded="false" title="범례 펼치기">' + ramp +
        '<span>' + (gapMode ? '격차 낮음→높음' : countMode ? '취약지 0→' + n + '개' : '취약 낮음→높음') + '</span><b>범례 ▾</b></button>';
    } else {
      h = '<button type="button" class="lg-tog lg-close" aria-expanded="true" title="범례 접기">접기 ▴</button>' +
        '<h4>' + title + '</h4>' +
        '<div class="rows">' + bins.map(function (b) {
          return '<div class="row"><span class="sw" style="background:' + b.color + '"></span>' + b.label + '</div>';
        }).join('') + '</div>' +
        (state.mode === 'cap' ? '<div class="row"><span class="sw line"></span>굵은 선 = 수도권</div>' : '') +
        '<div class="note">' + (gapMode ? '진할수록 갈 수는 있는데 실제로는 덜 이용'
          : countMode ? '정부가 발표한 취약지 명단 기준. 분야를 하나만 고르면 못 가는 비율로 보여요'
          : '진할수록 취약') + '</div>';
    }
    el.innerHTML = h;
  }
  document.getElementById('legend').addEventListener('click', function (e) {
    if (!e.target.closest('.lg-tog')) return;
    legendOpen = !legendOpen;
    renderLegend();
  });
  function foldLegend() { if (legendOpen) { legendOpen = false; renderLegend(); } }

  // ── 작은 그래프 (SVG) ──────────────────────────────────
  function jit(c) { var h = 0; for (var i = 0; i < c.length; i++) h = (h * 31 + c.charCodeAt(i)) % 997; return h / 997 - 0.5; }

  // 산점도: 갈 수 있는 비율(x) vs 실제 이용률(y). 대각선 아래로 떨어진 만큼이 격차
  function scatter(f) {
    var W = 400, H = 290, l = 40, r = 10, t = 10, b = 36;
    var X = function (v) { return l + v / 100 * (W - l - r); };
    var Y = function (v) { return H - b - v / 100 * (H - t - b); };
    var s = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + F[f].label + ' 갈 수 있는 비율과 실제 이용률 산점도">';
    [0, 50, 100].forEach(function (v) {
      s += '<line x1="' + X(0) + '" x2="' + X(100) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="#edf0f3"/>' +
        '<text x="' + (l - 6) + '" y="' + (Y(v) + 4) + '" font-size="11" text-anchor="end" fill="#7b8794">' + v + '</text>' +
        '<text x="' + X(v) + '" y="' + (H - b + 15) + '" font-size="11" text-anchor="middle" fill="#7b8794">' + v + '</text>';
    });
    s += '<line x1="' + X(0) + '" y1="' + Y(0) + '" x2="' + X(100) + '" y2="' + Y(100) + '" stroke="#9aa5b1" stroke-dasharray="4 4"/>' +
      '<text x="' + (X(100) - 4) + '" y="' + (Y(100) + 14) + '" font-size="10.5" text-anchor="end" fill="#7b8794">갈 수 있는 만큼 이용하면 이 선</text>';
    CODES.forEach(function (c) {
      if (c === state.sel) return;
      s += '<circle class="dot" data-code="' + c + '" cx="' + X(score(c, f)).toFixed(1) + '" cy="' + Y(tri(c, f)).toFixed(1) + '" r="3.3" fill="' +
        (R[c].cap ? '#1c5cab' : '#e08a2e') + '" fill-opacity=".6"><title>' + fullName(c) + ' — 갈 수 있음 ' + fmt(score(c, f)) + '%, 실제 이용 ' + fmt(tri(c, f)) + '%</title></circle>';
    });
    if (state.sel) {
      var c = state.sel;
      s += '<line x1="' + X(score(c, f)) + '" x2="' + X(score(c, f)) + '" y1="' + Y(score(c, f)) + '" y2="' + Y(tri(c, f)) + '" stroke="#8a4b10" stroke-width="2"/>' +
        '<circle cx="' + X(score(c, f)) + '" cy="' + Y(tri(c, f)) + '" r="6.5" fill="' + (R[c].cap ? '#1c5cab' : '#e08a2e') + '" stroke="#111" stroke-width="2"/>' +
        // 이름표: 오른쪽 끝이면 점의 왼쪽에, 아니면 오른쪽에. 흰 테두리로 점과 겹쳐도 읽히게
        '<text x="' + (X(score(c, f)) > W - 90 ? X(score(c, f)) - 10 : X(score(c, f)) + 10) + '" y="' + (Y(tri(c, f)) - 8) +
        '" text-anchor="' + (X(score(c, f)) > W - 90 ? 'end' : 'start') + '" font-size="12" font-weight="800" fill="#111" stroke="#fff" stroke-width="3" paint-order="stroke">' +
        R[c].name + ' 격차 ' + fmt(gap(c, f)) + '%p</text>';
    }
    s += '<text x="' + ((l + W - r) / 2) + '" y="' + (H - 4) + '" font-size="11.5" text-anchor="middle" fill="#52606d">갈 수 있는 비율(%)</text>' +
      '<text x="12" y="' + ((t + H - b) / 2) + '" font-size="11.5" text-anchor="middle" fill="#52606d" transform="rotate(-90 12 ' + ((t + H - b) / 2) + ')">실제 이용률(%)</text></svg>';
    return s + '<div class="key"><span><i style="background:#1c5cab"></i>수도권</span><span><i style="background:#e08a2e"></i>비수도권</span><span>점을 누르면 그 지역 선택</span></div>';
  }

  // 점 분포: 수도권·비수도권별 못 가는 비율. ◆ = 평균, 점선 = 30%
  function strip(f) {
    var W = 400, H = 120, l = 64, r = 12;
    var X = function (v) { return l + v / 100 * (W - l - r); };
    var rows = [{ cap: true, y: 34, name: '수도권' }, { cap: false, y: 78, name: '비수도권' }];
    var s = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="수도권과 비수도권의 ' + F[f].label + ' 취약 비율 분포">';
    s += '<line x1="' + X(30) + '" x2="' + X(30) + '" y1="12" y2="96" stroke="#9aa5b1" stroke-dasharray="3 3"/>' +
      '<text x="' + X(30) + '" y="10" font-size="10" text-anchor="middle" fill="#7b8794">30%</text>';
    rows.forEach(function (row) {
      s += '<text x="0" y="' + (row.y + 4) + '" font-size="12" font-weight="700" fill="' + (row.cap ? '#0d366b' : '#8a4b10') + '">' + row.name + '</text>';
      CODES.forEach(function (c) {
        if (R[c].cap !== row.cap) return;
        var on = c === state.sel;
        s += '<circle class="dot" data-code="' + c + '" cx="' + X(rate(c, f)).toFixed(1) + '" cy="' + (row.y + jit(c) * 20).toFixed(1) + '" r="' + (on ? 6 : 3) +
          '" fill="' + (row.cap ? '#1c5cab' : '#e08a2e') + '" fill-opacity="' + (on ? 1 : 0.5) + '"' + (on ? ' stroke="#111" stroke-width="2"' : '') +
          '><title>' + fullName(c) + ' — 못 가는 비율 ' + fmt(rate(c, f)) + '%</title></circle>';
      });
      var m = row.cap ? AGG[f].cap.rate : AGG[f].non.rate, x = X(m);
      s += '<path d="M' + x + ' ' + (row.y - 8) + 'L' + (x + 7) + ' ' + row.y + 'L' + x + ' ' + (row.y + 8) + 'L' + (x - 7) + ' ' + row.y + 'Z" fill="#111"/>';
    });
    [0, 50, 100].forEach(function (v) { s += '<text x="' + X(v) + '" y="112" font-size="11" text-anchor="middle" fill="#7b8794">' + v + '%</text>'; });
    return s + '</svg><div class="key"><span>◆ 평균</span><span>가로축: ' + F[f].time + ' 안에 못 가는 ' + F[f].who + ' 비율</span></div>';
  }

  function peek(key, label, inner) {
    return '<details class="peek" data-peek="' + key + '"' + (state.peek[key] ? ' open' : '') + '><summary>' + label + '</summary><div>' + inner + '</div></details>';
  }
  function pairBars(sc, tr) {
    return '<div class="pbar"><span class="lab">갈 수 있음</span><div class="track"><i style="width:' + Math.max(0, Math.min(100, sc)) + '%"></i></div><span class="val">' + fmt(sc) + '%</span></div>' +
      '<div class="pbar use"><span class="lab">실제 이용</span><div class="track"><i style="width:' + Math.max(0, Math.min(100, tr)) + '%"></i></div><span class="val">' + fmt(tr) + '%</span></div>';
  }

  // ── 오른쪽 카드: 전국 ───────────────────────────────────
  function renderNational() {
    var f = state.f, A = AGG[f], s1 = stat(ST.h1, f), s3 = stat(ST.h3.fields, f), fr = ST.h2.friedman;
    var multi = state.fs.length > 1;
    var h = '<div class="ctitle"><h3>전국 · ' + state.fs.map(function (x) { return F[x].label; }).join('·') + '</h3></div>' +
      '<p class="sub muted small" style="margin:2px 0 8px">250개 시·군·구 · 지도에서 지역을 누르면 그 지역 정보가 나와요</p>';

    // 여러 분야를 골랐을 때: 지도 색(정부 지정 취약지 수) 요약
    if (multi) {
      var cnt = [0, 0, 0, 0], capN = [0, 0, 0, 0];
      CODES.forEach(function (c) { var k = offCount(c); cnt[k]++; if (R[c].cap) capN[k]++; });
      h += '<div class="blk"><h4>정부 지정 취약지 수<small>선택한 분야 중</small></h4><div class="cntrow">' +
        cnt.slice(0, state.fs.length + 1).map(function (v, k) {
          return '<div><i style="background:' + COUNT_COLORS[k] + '"></i><b>' + v + '</b><span>' + k + '개' + (k ? ' 지정' : ' (지정 없음)') + '</span></div>';
        }).join('') + '</div>' +
        '<p class="say">' + state.fs.length + '개 분야 모두 취약지인 ' + cnt[state.fs.length] + '곳 중 수도권은 ' + capN[state.fs.length] + '곳이에요.</p></div>';
    }
    h += focusTabs();

    // 갈 수 있음 vs 실제 이용 (H3)
    var capLine = s3.cap_coef.p < 0.05
      ? '접근성이 같아도 수도권의 실제 이용률이 평균 ' + fmt(s3.cap_coef.b) + '%p 더 높아요(' + pf(s3.cap_coef.p) + ').'
      : '접근성을 같게 놓고 보면 수도권·비수도권의 이용률 차이는 뚜렷하지 않아요(' + pf(s3.cap_coef.p) + ').';
    h += '<div class="blk"><h4>갈 수 있는 비율과 실제 이용<small>' + F[f].label + ' · ' + F[f].hosp + ' ' + F[f].time + ' · 전국 평균</small></h4>' + pairBars(A.score, A.tri) +
      '<div class="gapline"><span class="gap-pill">격차 ' + fmt(A.gap) + '%p</span>수도권 ' + fmt(A.cap.gap) + '%p · 비수도권 ' + fmt(A.non.gap) + '%p</div>' +
      '<p class="say">기준 시간 안에 갈 수 있는 곳에 살아도, 실제 진료는 더 먼 병원에서 받는 경우가 적지 않아요.</p>' +
      peek('sc', '지역별로 보기', scatter(f) +
        '<p class="say">갈 수 있는 비율이 높은 지역일수록 실제 이용도 높지만(순위상관 ' + s3.spearman.toFixed(2) + '), 평균 <b>' + fmt(s3.gap_mean) + '%p</b> 낮아요. ' +
        '못 가는 주민이 0%인 ' + s3.n_zero + '곳도 실제 이용은 평균 ' + fmt(s3.zero_tri_mean) + '%예요. ' + capLine + '</p>' +
        '<p class="statline">대응표본 Wilcoxon(Holm) ' + pf(s3.p_pair_holm) + ' · Spearman ρ=' + s3.spearman.toFixed(2) +
        ' · 회귀(이용률 ~ 취약인구율 + 수도권, HC3) 취약률 계수 ' + s3.rate_coef.b.toFixed(2) + ', 수도권 계수 ' + fmt(s3.cap_coef.b) + '(' + pf(s3.cap_coef.p) + '), R²=' + s3.r2.toFixed(2) +
        ' · 격차 수도권 vs 비수도권 Mann-Whitney ' + pf(s3.p_gap) + ' · 분야별 기울기 차이(상호작용) ' + pf(ST.h3.interaction.p) + '</p>' +
        '<p class="caution">두 숫자는 같은 기준 시간·기관 정의로 만들어져 관련이 높게 나올 수 있어요. 시·군·구 단위 결과예요.</p>') +
      '</div>';

    // 수도권 vs 비수도권 (H1)
    h += '<div class="blk"><h4>수도권과 비수도권<small>' + F[f].label + ' · ' + F[f].time + ' 안에 못 가는 비율 평균</small></h4>' +
      '<div class="cmp"><div><span>수도권 ' + A.cap.n + '곳</span><b>' + fmt(A.cap.rate) + '<small>%</small></b></div>' +
      '<div class="non"><span>비수도권 ' + A.non.n + '곳</span><b>' + fmt(A.non.rate) + '<small>%</small></b></div></div>' +
      '<p class="say">못 가는 ' + F[f].who + ' 비율이 30%를 넘는 곳이 비수도권은 <b>' + A.non.n30 + '곳</b>, 수도권은 ' + A.cap.n30 + '곳이에요.</p>' +
      peek('st', '분포 보기', strip(f) +
        '<p class="say">세 분야 모두 비수도권이 더 취약하고, 그 차이는 통계적으로 뚜렷해요.</p>' +
        '<p class="statline">Mann-Whitney U(Holm 보정) ' + pf(s1.p_holm) + ' · 효과크기 r=' + s1.r.toFixed(2) +
        ' · 못 가는 비율 0%인 곳: 수도권 ' + Math.round(s1.cap_zero * 100) + '%, 비수도권 ' + Math.round(s1.non_zero * 100) + '%</p>') +
      '</div>';

    // 세 분야 비교 (H2)
    var rank = ORDER.slice().sort(function (a, b) { return fr.all.mean_rank[b] - fr.all.mean_rank[a]; });
    var maxv = Math.max.apply(null, ORDER.map(function (x) { return AGG[x].rate; }));
    h += '<div class="blk"><h4>세 분야 비교<small>못 가는 비율 평균 · 누르면 그 분야 기준으로</small></h4><div class="bars">';
    ORDER.forEach(function (x) {
      h += '<div class="brow bfield' + (x === f ? ' cur' : '') + '" data-f="' + x + '" style="cursor:pointer"><b>' + F[x].label + '</b>' +
        '<div class="track"><i style="width:' + (AGG[x].rate / maxv * 100) + '%"></i></div><span class="val">' + fmt(AGG[x].rate) + '%</span>' +
        '<span class="sub">30% 넘는 곳 ' + (AGG[x].cap.n30 + AGG[x].non.n30) + '곳 · ' + F[x].hosp + ' ' + F[x].time + '</span></div>';
    });
    h += '</div><p class="say">' + rank.map(function (x) { return F[x].label; }).join(' > ') + ' 순으로 취약해요. 비수도권에서 분야 간 차이가 더 커요.</p>' +
      peek('h2', '자세히', '<p class="statline">Friedman χ²=' + fr.all.chi2.toFixed(1) + ', ' + pf(fr.all.p) + ', Kendall W=' + fr.all.W.toFixed(2) +
        ' (수도권 W=' + fr.cap.W.toFixed(2) + ', 비수도권 W=' + fr.non.W.toFixed(2) + ') · 사후검정 Wilcoxon 부호순위(Holm): ' +
        ST.h2.pairs.map(function (p) { return F[p.pair[0]].label + '–' + F[p.pair[1]].label + ' ' + pf(p.p_holm); }).join(', ') + '</p>' +
        '<p class="caution">분야마다 기준 시간과 대상 인구가 달라 «같은 거리» 비교는 아니에요.</p>') +
      '</div>';

    h += '<div class="blk"><h4>지역 예시</h4><div class="picks">' +
      [['11680', '서울 강남구'], ['51810', '강원 인제군'], ['46770', '전남 고흥군'], ['44180', '충남 보령시'], ['28110', '인천 중구']]
        .filter(function (p) { return R[p[0]]; })
        .map(function (p) { return '<button type="button" class="btn-lite pick" data-code="' + p[0] + '">' + p[1] + '</button>'; }).join('') +
      '</div></div>';
    document.getElementById('card').innerHTML = h;
  }

  // ── 오른쪽 카드: 지역 ───────────────────────────────────
  function fieldSay(c, f) {
    var sc = score(c, f), g = gap(c, f);
    if (sc < 70) return F[f].time + ' 안에 못 가는 ' + F[f].who + ' 비율이 ' + fmt(rate(c, f)) + '%로 높아요.';
    if (g >= 30) return '갈 수는 있지만, 실제 진료는 더 먼 병원에서 받는 경우가 많아요.';
    if (g < 15) return '갈 수 있는 비율과 실제 이용이 비슷한 편이에요.';
    return '갈 수 있는 비율보다 실제 이용이 조금 낮은 편이에요.';
  }
  function renderRegion(c) {
    var r = R[c], grp = r.cap ? 'cap' : 'non', grpName = r.cap ? '수도권' : '비수도권';
    var off = ORDER.filter(function (f) { return r.official[f]; });
    var h = '<div class="ctitle"><h3>' + fullName(c) + '</h3><button type="button" class="btn-lite pick" data-code="">전국 보기</button></div>' +
      '<div class="tags"><span class="tag ' + grp + '">' + grpName + '</span>' +
      (off.length ? '<span class="tag flag">정부 지정 취약지: ' + off.map(function (f) { return F[f].label + (f === 'bun' && r.bun_grade ? '(' + r.bun_grade + '등급)' : ''); }).join('·') + '</span>' : '') +
      (r.name === '군위군' && r.sido === '대구' ? '<span class="tag">2023.7. 경북→대구 편입</span>' : '') + '</div>';

    // 이 지역에서 가장 취약한 분야 (H2를 지역 단위로)
    var fs = state.fs;
    var worst = fs.slice().sort(function (a, b) { return score(c, a) - score(c, b); })[0];
    var allName = fs.length === 3 ? '세 분야 모두' : fs.length === 2 ? '두 분야 모두' : F[fs[0]].label + '은(는)';
    h += score(c, worst) >= 99
      ? '<p class="weak ok">' + allName + ' 기준 시간 안에 거의 모든 주민이 갈 수 있는 곳이에요.</p>'
      : '<p class="weak">' + (fs.length > 1 ? '고른 분야 중 가장 취약한 분야는 <b>' + F[worst].label + '</b> — ' : '') +
        F[worst].time + ' 안에 ' + F[worst].hosp + '에 갈 수 있는 ' + F[worst].who + ' ' + fmt(score(c, worst)) + '%</p>';

    // 분야별: 갈 수 있음 / 실제 이용 / 격차 (H3) + 같은 권역 평균 (H1)
    fs.forEach(function (f) {
      var A = AGG[f][grp];
      h += '<div class="frow' + (f === state.f && fs.length > 1 ? ' on' : '') + '" data-f="' + f + '">' +
        '<div class="fhead"><span class="fname">' + F[f].label + '</span><span class="fsub">' + F[f].hosp + ' ' + F[f].time + '</span>' +
        (r.official[f] ? '<span class="tag flag">정부 지정</span>' : '') + '</div>' +
        pairBars(score(c, f), tri(c, f)) +
        '<div class="gapline"><span class="gap-pill">격차 ' + fmt(gap(c, f)) + '%p</span>' +
        '<span>' + grpName + ' 평균: 갈 수 있음 ' + fmt(A.score) + '% · 이용 ' + fmt(A.tri) + '%</span></div>' +
        '<p class="fsay">' + fieldSay(c, f) + '</p></div>';
    });

    // 전국 안에서의 위치
    var f = state.f;
    var lower = CODES.filter(function (x) { return score(x, f) < score(c, f); }).length;
    h += '<div class="blk">' + focusTabs() + peek('rsc', '전국 250곳 사이에서 보기 (' + F[f].label + ')', scatter(f) +
      '<p class="say">' + F[f].label + '에서 이 지역보다 갈 수 있는 비율이 낮은 곳은 ' + lower + '곳이에요. 대각선에서 아래로 떨어진 만큼이 격차예요.</p>') +
      peek('rst', '수도권·비수도권 분포에서 보기 (' + F[f].label + ')', strip(f)) + '</div>';
    document.getElementById('card').innerHTML = h;
  }

  // 여러 분야를 골랐을 때 카드 위에 «기준 분야» 탭
  function focusTabs() {
    if (state.fs.length < 2) return '';
    return '<div class="ftabs"><span>그래프 기준</span>' + state.fs.map(function (x) {
      return '<button type="button" data-f="' + x + '" class="' + (x === state.f ? 'on' : '') + '">' + F[x].label + '</button>';
    }).join('') + '</div>';
  }
  function renderCard() {
    if (!state.fs.length) {
      document.getElementById('card').innerHTML = '<div class="ctitle"><h3>' + (state.sel ? fullName(state.sel) : '전국') + '</h3></div>' +
        '<p class="say">위에서 응급·분만·소아 중 보고 싶은 분야를 하나 이상 골라 주세요.</p>';
      return;
    }
    if (state.sel) renderRegion(state.sel); else renderNational();
  }

  // ── 상태 변경 ─────────────────────────────────────────
  function setSeg(id, attr, val) {
    document.querySelectorAll('#' + id + ' button').forEach(function (b) { b.setAttribute('aria-checked', String(b.getAttribute(attr) === val)); });
  }
  function syncFieldButtons() {
    document.getElementById('field-seg').classList.toggle('multi', state.fs.length > 1);
    document.querySelectorAll('#field-seg button').forEach(function (b) {
      var f = b.getAttribute('data-f');
      b.setAttribute('aria-pressed', String(state.fs.indexOf(f) >= 0));
      // 여러 개 골랐을 때 그래프·표 기준이 되는 분야에 밑줄
      b.classList.toggle('focus', state.fs.length > 1 && f === state.f);
    });
  }
  function refreshAll() { syncFieldButtons(); repaint(); renderLegend(); renderCard(); renderTable(); }
  // 위쪽 버튼: 켜고 끄기(여러 개 가능)
  function toggleField(f) {
    var i = state.fs.indexOf(f);
    if (i >= 0) {
      state.fs.splice(i, 1);
      if (state.f === f && state.fs.length) state.f = state.fs[0];
    } else {
      state.fs.push(f);
      state.fs.sort(function (a, b) { return ORDER.indexOf(a) - ORDER.indexOf(b); });
      state.f = f;
    }
    refreshAll();
  }
  // 카드 안에서 분야를 누르면: 그 분야를 기준으로 보기(꺼져 있으면 켬)
  function setField(f) {
    if (state.fs.indexOf(f) < 0) {
      state.fs.push(f);
      state.fs.sort(function (a, b) { return ORDER.indexOf(a) - ORDER.indexOf(b); });
    } else if (f === state.f) return;
    state.f = f;
    refreshAll();
  }
  function setMode(m) {
    if (m === state.mode) return;
    state.mode = m; setSeg('mode-seg', 'data-m', m);
    repaint(); renderLegend();
  }
  function select(c, opts) {
    var prev = state.sel;
    state.sel = c || null;
    if (prev && layerByCode[prev]) geo.resetStyle(layerByCode[prev]);
    repaint(); renderCard(); markTableRow();
    document.getElementById('q').value = state.sel ? fullName(state.sel) : '';
    if (state.sel && opts && opts.zoom) map.fitBounds(layerByCode[state.sel].getBounds(), { maxZoom: 8, padding: [120, 120] });
    if (!state.sel && opts && opts.zoom) map.fitBounds(geo.getBounds(), { padding: [10, 10] });
    // 주소 뒤 #r=지역코드 로 그 지역을 바로 열 수 있다(발표용)
    if (history.replaceState) history.replaceState(null, '', state.sel ? '#r=' + state.sel : location.pathname);
  }

  document.getElementById('field-seg').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (b) toggleField(b.getAttribute('data-f'));
  });
  document.getElementById('mode-seg').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (b) setMode(b.getAttribute('data-m'));
  });

  var card = document.getElementById('card');
  card.addEventListener('click', function (e) {
    var t = e.target;
    var pick = t.closest('.pick');
    if (pick) { select(pick.getAttribute('data-code'), { zoom: true }); return; }
    var dot = t.closest('.dot');
    if (dot) { select(dot.getAttribute('data-code'), { zoom: true }); return; }
    if (t.closest('details')) return;
    var row = t.closest('[data-f]');
    if (row) setField(row.getAttribute('data-f'));
  });
  // «자세히» 열림 상태를 기억하고, 그래프를 열면 지도 보기도 맞춰 바꾼다
  card.addEventListener('toggle', function (e) {
    var d = e.target, k = d.getAttribute && d.getAttribute('data-peek');
    if (!k) return;
    state.peek[k] = d.open;
    if (d.open && (k === 'sc' || k === 'rsc')) setMode('gap');
    if (d.open && (k === 'st' || k === 'rst')) setMode('cap');
  }, true);

  // ── 검색 ─────────────────────────────────────────────
  var byName = {};
  var dl = document.getElementById('region-list');
  CODES.forEach(function (c) {
    byName[fullName(c)] = c;
    var o = document.createElement('option'); o.value = fullName(c); dl.appendChild(o);
  });
  document.getElementById('q').addEventListener('change', function (e) {
    var v = e.target.value.trim(), c = byName[v];
    if (!c) {
      var hits = CODES.filter(function (x) { return R[x].name === v.replace(/\s/g, ''); });
      if (hits.length === 1) c = hits[0];
    }
    if (c) select(c, { zoom: true });
  });

  // ── 전체 표 ──────────────────────────────────────────
  var COLS = {
    sido: function (c) { return R[c].sido; }, name: function (c) { return R[c].name; },
    cap: function (c) { return R[c].cap ? 0 : 1; },
    score: function (c) { return score(c, state.f); }, tri: function (c) { return tri(c, state.f); },
    gap: function (c) { return gap(c, state.f); }, off: function (c) { return R[c].official[state.f] ? 0 : 1; }
  };
  function renderTable() {
    var key = COLS[state.sortK], dir = state.sortAsc ? 1 : -1;
    var rows = CODES.slice().sort(function (a, b) {
      var x = key(a), y = key(b);
      return (x < y ? -1 : x > y ? 1 : 0) * dir;
    });
    document.querySelector('#tbl tbody').innerHTML = rows.map(function (c) {
      var f = state.f;
      return '<tr data-code="' + c + '"><td>' + R[c].sido + '</td><td>' + R[c].name + '</td><td>' + (R[c].cap ? '수도권' : '비수도권') + '</td>' +
        '<td class="num">' + fmt(score(c, f)) + '</td><td class="num">' + fmt(tri(c, f)) + '</td><td class="num">' + fmt(gap(c, f)) + '</td>' +
        '<td>' + (R[c].official[f] ? '✔' : '') + '</td></tr>';
    }).join('');
    document.querySelectorAll('#tbl th').forEach(function (th) {
      th.classList.toggle('sorted', th.getAttribute('data-k') === state.sortK);
      th.classList.toggle('asc', th.getAttribute('data-k') === state.sortK && state.sortAsc);
    });
    markTableRow();
  }
  function markTableRow() {
    document.querySelectorAll('#tbl tbody tr').forEach(function (tr) { tr.classList.toggle('sel', tr.getAttribute('data-code') === state.sel); });
  }
  document.querySelector('#tbl thead').addEventListener('click', function (e) {
    var th = e.target.closest('th'); if (!th) return;
    var k = th.getAttribute('data-k');
    state.sortAsc = state.sortK === k ? !state.sortAsc : true;
    state.sortK = k;
    renderTable();
  });
  document.querySelector('#tbl tbody').addEventListener('click', function (e) {
    var tr = e.target.closest('tr'); if (!tr) return;
    select(tr.getAttribute('data-code'), { zoom: true });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // ── 시작 ─────────────────────────────────────────────
  syncFieldButtons();
  renderLegend();
  renderCard();
  renderTable();
  var m = /#r=(\d+)/.exec(location.hash);
  if (m && R[m[1]]) select(m[1], { zoom: true });
  // 처음 화면을 맞추는 이동이 끝난 뒤부터, 확대·이동하면 범례를 접는다
  setTimeout(function () { map.on('zoomstart dragstart', foldLegend); }, 600);
})();

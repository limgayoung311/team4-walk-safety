/* 지역별 필수의료 접근성 지도
 * 데이터: data/data.js (scripts/build_site_data.py 로 생성)
 *   window.SITE_DATA.regions[code] = { sido, name, rate:{em,em2,bun,so}, score:{...}, official:{em,bun,so} }
 *   rate  = 헬스맵 접근성 취약인구율(%) — 기준 시간 안에 못 가는 비율
 *   score = 100 - rate — 기준 시간 안에 갈 수 있는 비율
 */
(function () {
  'use strict';

  var DATA = window.SITE_DATA.regions;
  var META = window.SITE_DATA.meta;

  var FIELDS = {
    em: {
      label: '응급', time: '30분', who: '주민', hosp: '지역응급의료센터',
      official: '정부 지정 응급의료 취약지', src: '보건복지부고시 제2024-261호(2024.12.)',
      policy: '응급의료 취약지 응급실 지원 등 정부 지원 사업의 대상 지역입니다(병원이 신청·선정되어야 지원).',
      pshort: '응급의료 취약지 지원 사업 대상 지역',
      pmini: '응급실 지원 사업'
    },
    bun: {
      label: '분만', time: '60분', who: '15~49세 여성', hosp: '분만 가능 병원',
      official: '정부 지정 분만취약지', src: '보건복지부 분만취약지 지원사업 안내(2025년 기준 A·B·C등급)',
      policy: '분만취약지 지원 사업과 건강보험 분만 수가 가산의 기준이 되는 지역입니다.',
      pshort: '분만취약지 지원·분만 수가 가산 기준 지역',
      pmini: '분만취약지 지원·분만 수가 가산'
    },
    so: {
      label: '소아', time: '60분', who: '0~19세', hosp: '소아청소년과 병원',
      official: '정부 지정 소아청소년과 의료취약지', src: '보건복지부 공고 제2026-145호(2025년 기준)',
      policy: '병원급 소아청소년과 설치·운영비 지원 공모의 대상 지역입니다(해마다 일부 시·군 선정).',
      pshort: '소아청소년과 설치·운영비 지원 공모 대상 지역',
      pmini: '소아과 설치·운영 지원 공모'
    }
  };
  var ORDER = ['em', 'bun', 'so'];
  // 분만취약지 등급 기준 — 보건복지부 «2026년 분만취약지 지원사업 안내»(2025년 기준)
  var BUN_GRADE = {
    A: 'A등급: 60분 안에 못 가는 여성 30% 이상 + 실제 이용률 30% 미만 (두 조건 모두)',
    B: 'B등급: 60분 안에 못 가는 여성 30% 이상 또는 실제 이용률 30% 미만 (둘 중 하나)',
    C: 'C등급: 분만실 운영에 필요한 인구(배경인구 36,588명)가 적은 지역 또는 정부 분만 지원사업 지역'
  };

  // 색: 한 가지 색(파랑)으로 옅음→진함. 취약인구율이 클수록 진하게.
  var RATE_BINS = [
    { max: 1, color: '#e6eef8', label: '1% 미만' },
    { max: 10, color: '#b7d3f6', label: '1~10%' },
    { max: 30, color: '#86b6ef', label: '10~30%' },
    { max: 60, color: '#3987e5', label: '30~60%' },
    { max: 90, color: '#1c5cab', label: '60~90%' },
    { max: 1e9, color: '#0d366b', label: '90% 이상' }
  ];
  var COUNT_COLORS = ['#dde3ea', '#86b6ef', '#3987e5', '#184f95'];
  var NONE_COLOR = '#dde3ea';

  var selected = null;   // 선택한 지역 code
  var layerByCode = {};

  function fieldsOn() {
    return ORDER.filter(function (f) {
      return document.querySelector('.filters input[value="' + f + '"]').checked;
    });
  }
  function fmt(v) { return (Math.round(v * 10) / 10).toLocaleString('ko-KR', { maximumFractionDigits: 1 }); }
  function fullName(r) { return r.sido + ' ' + r.name; }
  function officialList(r, fs) { return fs.filter(function (f) { return r.official[f]; }); }
  function rateColor(rate) {
    for (var i = 0; i < RATE_BINS.length; i++) if (rate < RATE_BINS[i].max) return RATE_BINS[i].color;
    return RATE_BINS[RATE_BINS.length - 1].color;
  }

  // ── 지도 ───────────────────────────────────────────────
  var map = L.map('map', { zoomSnap: 0.25, minZoom: 6, maxZoom: 11, attributionControl: true, zoomControl: false });
  L.control.zoom({ position: 'topright' }).addTo(map);
  map.attributionControl.setPrefix('Leaflet');
  map.attributionControl.addAttribution('경계: 통계청 SGIS / vuski/admdongkor (CC BY 4.0)');

  function fillFor(code) {
    var r = DATA[code], fs = fieldsOn();
    if (!fs.length) return NONE_COLOR;
    if (fs.length === 1) return rateColor(r.rate[fs[0]]);
    return COUNT_COLORS[officialList(r, fs).length];
  }
  function styleFor(feature) {
    var code = feature.properties.code, on = code === selected;
    return {
      fillColor: fillFor(code), fillOpacity: 1,
      color: on ? '#111' : '#ffffff', weight: on ? 3 : 0.7, opacity: 1
    };
  }
  function tooltipHtml(code) {
    var r = DATA[code];
    var parts = ORDER.map(function (f) { return FIELDS[f].label + ' ' + fmt(r.score[f]) + '점' + (r.official[f] ? ' ✔' : ''); });
    var off = officialList(r, ORDER).map(function (f) { return FIELDS[f].label; });
    return '<b>' + fullName(r) + '</b><br>' + parts.join(' · ') +
      '<br><span style="color:#52606d">' + (off.length ? '정부 지정 취약지: ' + off.join('·') : '정부 지정 취약지 없음') + '</span>';
  }

  var geo = L.geoJSON(window.SGG, {
    style: styleFor,
    onEachFeature: function (feature, layer) {
      var code = feature.properties.code;
      layerByCode[code] = layer;
      layer.bindTooltip(function () { return tooltipHtml(code); }, { sticky: true, direction: 'top', opacity: 0.97 });
      layer.on('mouseover', function () { if (code !== selected) layer.setStyle({ weight: 2, color: '#333' }); });
      layer.on('mouseout', function () { geo.resetStyle(layer); });
      layer.on('click', function () { select(code); });
    }
  }).addTo(map);
  map.fitBounds(geo.getBounds(), { padding: [10, 10] });
  map.setMaxBounds(geo.getBounds().pad(0.3));

  function repaint() { geo.setStyle(styleFor); if (selected) layerByCode[selected].bringToFront(); }

  // ── 범례 ───────────────────────────────────────────────
  function renderLegend() {
    var fs = fieldsOn(), el = document.getElementById('legend'), h = '';
    if (!fs.length) {
      h = '<h4>분야를 하나 이상 고르세요</h4>';
    } else if (fs.length === 1) {
      var f = FIELDS[fs[0]];
      h = '<h4>' + f.label + ': ' + f.time + ' 안에 ' + f.hosp + '에<br>못 가는 ' + f.who + ' 비율</h4>';
      RATE_BINS.forEach(function (b) {
        h += '<div class="row"><span class="sw" style="background:' + b.color + '"></span>' + b.label + '</div>';
      });
      h += '<div class="note">진할수록 취약. 30% 이상은 정부 취약지 판단에 쓰는 기준선을 넘는 수준입니다.</div>';
    } else {
      h = '<h4>선택한 분야 중 정부 지정 취약지 수</h4>';
      for (var n = 0; n <= fs.length; n++) {
        h += '<div class="row"><span class="sw" style="background:' + COUNT_COLORS[n] + '"></span>' + n + '개</div>';
      }
      h += '<div class="note">' + fs.map(function (x) { return FIELDS[x].label; }).join('·') + ' 분야의 정부 공식 명단 기준</div>';
    }
    el.innerHTML = h;
  }

  // ── 오른쪽 카드 ─────────────────────────────────────────
  function renderNational() {
    var c = META.counts;
    var picks = [['11680', '서울 강남구'], ['51810', '강원 인제군'], ['28110', '인천 중구'], ['44180', '충남 보령시']]
      .filter(function (p) { return DATA[p[0]]; });
    document.getElementById('card').innerHTML =
      '<h3>전국 한눈에</h3><p class="sub">정부가 공식 지정한 취약지 시·군·구 수</p>' +
      '<div class="stat-row">' +
      '<div class="stat"><b>' + c.em + '</b><span>응급</span></div>' +
      '<div class="stat"><b>' + c.bun + '</b><span>분만</span></div>' +
      '<div class="stat"><b>' + c.so + '</b><span>소아</span></div></div>' +
      '<p class="hint">세 분야 모두 정부 지정 취약지인 곳: <b>' + c.all3 + '곳</b> (전국 250개 시·군·구 중)</p>' +
      '<p class="hint">지도에서 지역을 누르거나, 예시를 눌러 보세요.<br>' +
      picks.map(function (p) { return '<button class="pick" data-code="' + p[0] + '">' + p[1] + '</button>'; }).join('') + '</p>';
  }

  function renderRegion(code) {
    var r = DATA[code], fs = fieldsOn();
    var off = officialList(r, fs);
    var h = '<div class="ctitle"><h3>' + fullName(r) + '</h3>' +
      '<button class="pick back" data-code="">전국 보기</button></div>';
    h += '<p class="sub">2024년 자료 · 점수 = 기준 시간 안에 갈 수 있는 비율(%)' +
      (r.name === '군위군' && r.sido === '대구' ? ' · 2023.7. 경북→대구 편입' : '') + '</p>';
    if (!fs.length) {
      h += '<p class="hint">위에서 분야를 하나 이상 고르세요.</p>';
      document.getElementById('card').innerHTML = h;
      return;
    }
    h += off.length
      ? '<div class="summary bad">' + fs.length + '개 분야 중 <b>' + off.length + '개</b>(' + off.map(function (f) { return FIELDS[f].label; }).join('·') + ')가 정부 지정 취약지</div>'
      : '<div class="summary">선택한 분야 중 정부 지정 취약지 없음</div>';
    h += '<div class="rows">';
    fs.forEach(function (f) {
      var F = FIELDS[f], s = r.score[f];
      var desc = s <= 0
        ? F.time + ' 안에 갈 수 있는 ' + F.who + ' 없음'
        : F.who + ' ' + fmt(s) + '%가 ' + F.time + ' 안에 도착';
      if (f === 'em') desc += ' · 권역센터(60분) ' + fmt(r.score.em2) + '점';
      if (r.tri && r.tri[f] != null) desc += ' · 실제 ' + F.time + ' 안 병원 이용 ' + fmt(r.tri[f]) + '%';
      // 정부 지정 이유 한 줄: 분만은 복지부 공식 등급(A/B/C) 기준, 응급은 점수가 높은데 지정된 경우만
      var note = '';
      if (f === 'bun' && r.official.bun && r.bun_grade) {
        note = '정부 지정 이유 — ' + BUN_GRADE[r.bun_grade];
      } else if (f === 'em' && r.official.em && s >= 70) {
        note = '점수는 높지만 정부 지정 — ' + (r.score.em2 < 70
          ? '지역센터는 가깝지만 권역응급의료센터(60분)가 멀어 취약지로 지정'
          : '정부는 이동시간 외 지역 여건도 함께 보고 지정');
      }
      h += '<div class="frow">' +
        '<div class="fl"><span class="fname">' + F.label + '</span><span class="fsub">' + F.hosp + ' ' + F.time + '</span></div>' +
        '<div class="fscore">' + fmt(s) + '<small>점</small></div>' +
        (r.official[f]
          ? '<span class="badge on" title="' + F.official + ' · ' + F.src + '">✔ 정부 지정' + (f === 'bun' && r.bun_grade ? ' · ' + r.bun_grade + '등급' : '') + '</span>'
          : '<span class="badge off">지정 아님</span>') +
        '<div class="bar" title="세로선 = 70점(취약인구율 30%)"><i style="width:' + Math.max(0, Math.min(100, s)) + '%"></i><b></b></div>' +
        '<div class="fdesc">' + desc + '</div>' +
        (note ? '<div class="fnote">ⓘ ' + note + '</div>' : '') +
        '</div>';
    });
    h += '</div>';
    // 관련 정책: 이 지역이 대상이 될 수 있는 사업 (시·군·구별 금액은 아직 정해지지 않음)
    var anyOfficial = officialList(r, ORDER).length > 0;
    var pol = [];
    if (off.length) {
      pol.push('<b>지정 분야 지원</b> ' + off.map(function (f) { return FIELDS[f].label + ': ' + FIELDS[f].pmini; }).join(' · '));
    }
    pol.push('<b>2027 지역 주도 의료공백 해소</b> 3,605억 — 시·도(' + r.sido + ')가 의료공백을 진단해 필요한 사업 선택' +
      (r.sido === '서울' ? ' (서울은 국비 50%)' : ''));
    if (r.sido !== '서울') {
      pol.push('<b>2027 지역필수의사제</b> — 지역에서 일하는 필수과 전문의에 월 400만 원 (서울 제외)');
    }
    if (anyOfficial) {
      pol.push('<b>2027 AI 기본의료</b> — 의료취약지 의원에 진료 보조 AI 지원 (신규)');
      pol.push('<b>2027.3. 법 시행</b> — «필수의료취약지»(제20조) 지정·지원과 관련될 수 있음 (기준은 정하는 중)');
    }
    h += '<div class="policy"><h4>관련 정책 <span class="muted small">(대상이 될 수 있는 사업)</span></h4><ul>' +
      pol.map(function (x) { return '<li>' + x + '</li>'; }).join('') +
      '</ul><a class="more" href="#law-sec">법·정책 더 보기 →</a></div>';
    h += '<p class="srcline">정부 지정 출처 — 응급: 복지부고시 제2024-261호 · 분만: 복지부 분만취약지 지원사업 안내(2025년 기준 등급) · 소아: 복지부 공고 제2026-145호(2025년 기준)</p>';
    document.getElementById('card').innerHTML = h;
  }

  function renderCard() { if (selected) renderRegion(selected); else renderNational(); }

  function select(code, opts) {
    selected = code || null;
    repaint();
    renderCard();
    var q = document.getElementById('q');
    q.value = selected ? fullName(DATA[selected]) : '';
    if (selected && opts && opts.zoom) {
      map.fitBounds(layerByCode[selected].getBounds(), { maxZoom: 8, padding: [120, 120] });
    }
    // 주소 뒤에 #r=지역코드 를 남겨 두면 그 주소로 바로 그 지역을 열 수 있다(발표용)
    if (history.replaceState) history.replaceState(null, '', selected ? '#r=' + selected : location.pathname);
  }

  document.getElementById('card').addEventListener('click', function (e) {
    var b = e.target.closest('.pick');
    if (b) select(b.getAttribute('data-code'), { zoom: !!b.getAttribute('data-code') });
  });

  // ── 분야 선택 ───────────────────────────────────────────
  document.querySelectorAll('.filters input').forEach(function (cb) {
    cb.addEventListener('change', function () { repaint(); renderLegend(); renderCard(); });
  });

  // ── 검색 ───────────────────────────────────────────────
  var byName = {};
  var dl = document.getElementById('region-list');
  Object.keys(DATA).forEach(function (code) {
    var n = fullName(DATA[code]);
    byName[n] = code;
    var o = document.createElement('option');
    o.value = n;
    dl.appendChild(o);
  });
  document.getElementById('q').addEventListener('change', function (e) {
    var v = e.target.value.trim(), code = byName[v];
    if (!code) {   // «인제군»처럼 시·군·구 이름만 쓴 경우
      var hits = Object.keys(DATA).filter(function (c) { return DATA[c].name === v || DATA[c].name === v.replace(/\s/g, ''); });
      if (hits.length === 1) code = hits[0];
    }
    if (code) select(code, { zoom: true });
  });

  // ── 전체 표 ────────────────────────────────────────────
  function renderTable() {
    var rows = Object.keys(DATA).map(function (c) {
      var r = DATA[c];
      return { c: c, r: r, n: officialList(r, ORDER).length, min: Math.min(r.score.em, r.score.bun, r.score.so) };
    });
    rows.sort(function (a, b) { return b.n - a.n || a.min - b.min; });
    var tb = document.querySelector('#tbl tbody');
    tb.innerHTML = rows.map(function (x) {
      var cell = function (f) { return '<td class="num' + (x.r.official[f] ? ' on' : '') + '">' + fmt(x.r.score[f]) + (x.r.official[f] ? ' ✔' : '') + '</td>'; };
      return '<tr data-code="' + x.c + '"><td>' + x.r.sido + '</td><td>' + x.r.name + '</td>' +
        cell('em') + cell('bun') + cell('so') + '<td class="num">' + x.n + '</td></tr>';
    }).join('');
    tb.addEventListener('click', function (e) {
      var tr = e.target.closest('tr');
      if (!tr) return;
      select(tr.getAttribute('data-code'), { zoom: true });
      document.getElementById('map-sec').scrollIntoView();
    });
  }

  renderLegend();
  renderCard();
  renderTable();
  var m = /#r=(\d+)/.exec(location.hash);
  if (m && DATA[m[1]]) select(m[1], { zoom: true });
})();

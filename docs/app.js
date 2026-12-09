/* 賠率比模型準嗎？分析工具。所有計算都在瀏覽器裡，邏輯對照專題的 src/elo.py、src/market.py、src/draw_model.py、src/evaluate.py。 */
'use strict';

const OUT = ['主勝', '平手', '客勝'];
const RESULTS = {H: 0, D: 1, A: 2};
const ODDS_COLS = {
  PS: ['PSH', 'PSD', 'PSA'], PSC: ['PSCH', 'PSCD', 'PSCA'],
  Avg: ['AvgH', 'AvgD', 'AvgA'], B365: ['B365H', 'B365D', 'B365A'],
};
const ODDS_NAME = {PS: 'Pinnacle 賽前', PSC: 'Pinnacle 收盤', Avg: '市場平均', B365: 'Bet365'};
const DEMO = ['E0_2223.csv', 'E0_2324.csv', 'E0_2425.csv'];
const DEMO_URLS = (f) => ['../data/raw/' + f, 'https://raw.githubusercontent.com/CST1110/odds-vs-elo/main/data/raw/' + f];
const NEW_TEAM = '__new__';

let M = null, F = null; // docs/model.json（英超）、docs/fifa.json（國家隊）

// ---------- 小工具 ----------
const $ = (id) => document.getElementById(id);
function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === 'class') e.className = v;
    else if (k === 'style') e.style.cssText = v;
    else e.setAttribute(k, v);
  }
  for (const k of kids.flat()) if (k !== null && k !== undefined && k !== false) e.append(k instanceof Node ? k : String(k));
  return e;
}
const pct = (x) => (x * 100).toFixed(1) + '%';
const f4 = (x) => x.toFixed(4);
const sgn4 = (x) => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(4);
const pp = (x) => (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + ' 個百分點';
const seasonText = (y) => `${y}/${String((y + 1) % 100).padStart(2, '0')}`;

// ---------- 模型（對照 Python） ----------
const expit = (x) => 1 / (1 + Math.exp(-x));
function eloProbs(d, coef = M.draw_model) { // src/draw_model.py predict
  const [beta, c1, c2] = coef;
  const away = expit(c1 - beta * d);
  const notHome = expit(c2 - beta * d);
  return [1 - notHome, notHome - away, away];
}
function implied(odds) { // src/market.py implied
  const q = odds.map((o) => 1 / o);
  const total = q[0] + q[1] + q[2];
  return {p: q.map((x) => x / total), over: total - 1};
}
const brier = (p, r) => p.reduce((s, x, i) => s + (x - (i === r ? 1 : 0)) ** 2, 0);
const logLoss = (p, r) => -Math.log(p[r]);
const argmax = (p) => p.indexOf(Math.max(...p));
function meanOf(xs) { let s = 0; for (const x of xs) s += x; return s / xs.length; }

function startSeason(ratings, teams, alpha) { // src/elo.py start_season
  const relegated = Object.keys(ratings).sort().filter((t) => !teams.has(t)).map((t) => ratings[t]);
  let entry = M.start;
  if (relegated.length) { let s = 0; for (const r of relegated) s += r; entry = s / relegated.length; }
  const out = {};
  for (const t of teams) out[t] = M.start + (1 - alpha) * ((t in ratings ? ratings[t] : entry) - M.start);
  return {ratings: out, entry, promoted: [...teams].filter((t) => !(t in ratings)).sort()};
}

// ---------- 單場分析 ----------
function latestSeason() { return Math.max(...Object.keys(M.snapshots).map(Number)); }
function promotedRating() {
  const snap = M.snapshots[latestSeason()];
  const rs = M.bottom_last_season.slice().sort().map((t) => snap[t]);
  return meanOf(rs);
}
const isFifa = () => $('league').value === 'fifa';
function ratingOf(team) {
  if (isFifa()) return F.ratings[team];
  return team === NEW_TEAM ? promotedRating() : M.snapshots[latestSeason()][team];
}

function fillTeams() {
  const fifa = isFifa();
  const r = fifa ? F.ratings : M.snapshots[latestSeason()];
  const teams = Object.keys(r).sort((a, b) => r[b] - r[a]);
  for (const id of ['home', 'away']) {
    $(id).replaceChildren(...teams.map((t) => new Option(`${t}（${r[t].toFixed(0)}）`, t)));
    if (!fifa) $(id).append(new Option(`升級球隊（估計，${promotedRating().toFixed(0)}）`, NEW_TEAM));
  }
  const [h, a] = fifa ? ['Argentina', 'France'] : ['Arsenal', 'Chelsea'];
  $('home').value = teams.includes(h) ? h : teams[0];
  $('away').value = teams.includes(a) ? a : teams[1];
  $('neutral-wrap').hidden = !fifa;
  $('rating-note').textContent = fifa
    ? `括號內是 ${F.last_day} 為止的國家隊 Elo 評分（2022 年後有比賽的 ${teams.length} 隊）。國家隊資料沒有賠率，要和市場比較請自己輸入賠率。`
    : `括號內是 ${seasonText(latestSeason())} 季末（${M.last_day[latestSeason()]}）的 Elo 評分。升級球隊用該季最後三名（${M.bottom_last_season.join('、')}）的平均評分估計。`;
}

function setupOne() {
  $('league').addEventListener('change', fillTeams); // 先換隊伍清單，表單的 change 再重算
  fillTeams();
  $('one-form').addEventListener('input', renderOne);
  $('one-form').addEventListener('change', renderOne);
  $('one-form').addEventListener('submit', (e) => e.preventDefault());
  renderOne();
}

function probBar(name, p, color) {
  return el('div', {class: 'prob-row'},
    el('div', {class: 'name'}, name),
    el('div', {class: 'bar3', style: `--c:${color}`, role: 'img', 'aria-label': `${name}：主勝 ${pct(p[0])}，平手 ${pct(p[1])}，客勝 ${pct(p[2])}`},
      ...['h', 'd', 'a'].map((c, i) => el('span', {class: c, style: `width:${(p[i] * 100).toFixed(2)}%`}, p[i] >= 0.09 ? pct(p[i]) : ''))));
}

function renderOne() {
  const out = $('one-result');
  const err = $('one-err');
  err.textContent = '';
  out.replaceChildren();
  const home = $('home').value, away = $('away').value;
  if (home === away && home !== NEW_TEAM) { err.textContent = '主隊和客隊不能是同一隊。'; return; }
  const fifa = isFifa();
  const hfa = !fifa ? M.hfa : $('neutral').checked ? 0 : F.hfa;
  const rh = ratingOf(home), ra = ratingOf(away);
  const d = rh + hfa - ra;
  const pe = eloProbs(d, fifa ? F.draw_model : M.draw_model);

  const raw = ['oh', 'od', 'oa'].map((id) => $(id).value.trim());
  const filled = raw.filter((v) => v !== '').length;
  let mkt = null;
  if (filled === 3) {
    const odds = raw.map(Number);
    if (odds.some((o) => !Number.isFinite(o) || o <= 1)) err.textContent = '賠率要是大於 1 的十進位數字（例如 2.10）。';
    else mkt = implied(odds);
  } else if (filled > 0) err.textContent = '要填齊三個賠率才會算市場機率。';

  const resVal = document.querySelector('input[name=res]:checked').value;
  const res = resVal === '' ? null : Number(resVal);
  const c = getComputedStyle(document.documentElement);

  out.append(el('p', {class: 'hint'}, `評分差 d = ${rh.toFixed(1)} + 主場優勢 ${hfa} − ${ra.toFixed(1)} = ${d.toFixed(1)}`));
  const bars = el('div', {class: 'probs'}, probBar('Elo 模型', pe, c.getPropertyValue('--elo')));
  if (mkt) bars.append(probBar('市場（去抽成）', mkt.p, c.getPropertyValue('--market')));
  bars.append(el('div', {class: 'legend3'}, el('span', {}, '左：主勝'), el('span', {}, '中：平手'), el('span', {}, '右：客勝')));
  out.append(bars);

  const head = el('tr', {}, el('th', {}, '結果'), el('th', {class: 'el'}, 'Elo'));
  if (mkt) head.append(el('th', {class: 'mk'}, '市場'), el('th', {}, '市場 − Elo'));
  const body = OUT.map((o, i) => {
    const tr = el('tr', {}, el('td', {}, o + (res === i ? '（實際）' : '')), el('td', {}, pct(pe[i])));
    if (mkt) tr.append(el('td', {}, pct(mkt.p[i])), el('td', {}, pp(mkt.p[i] - pe[i])));
    return tr;
  });
  out.append(el('h3', {}, '三個結果的機率'), el('div', {class: 'tablewrap'}, el('table', {}, el('thead', {}, head), el('tbody', {}, body))));

  if (mkt) out.append(el('p', {class: 'hint'}, `這組賠率的抽成是 ${pct(mkt.over)}：三個賠率倒數加總為 ${(1 + mkt.over).toFixed(4)}，超過 1 的部分是莊家的利潤。`));
  else out.append(el('p', {class: 'hint'}, '填入三個賠率，就能和市場機率比較。'));

  if (res !== null) {
    const rows = [['Elo 模型', pe, 'el']];
    if (mkt) rows.push(['市場（去抽成）', mkt.p, 'mk']);
    const sc = rows.map(([n, p, cls]) => ({n, cls, b: brier(p, res), l: logLoss(p, res)}));
    const bestB = Math.min(...sc.map((s) => s.b)), bestL = Math.min(...sc.map((s) => s.l));
    out.append(el('h3', {}, `賽果是${OUT[res]}：這場誰比較準`),
      el('div', {class: 'tablewrap'}, el('table', {},
        el('thead', {}, el('tr', {}, el('th', {}, '預測者'), el('th', {}, '實際結果的機率'), el('th', {}, 'Brier'), el('th', {}, 'log loss'))),
        el('tbody', {}, sc.map((s, i) => el('tr', {},
          el('td', {class: s.cls}, s.n), el('td', {}, pct(rows[i][1][res])),
          el('td', {class: sc.length > 1 && s.b === bestB ? 'good' : ''}, f4(s.b)),
          el('td', {class: sc.length > 1 && s.l === bestL ? 'good' : ''}, f4(s.l))))))),
      el('p', {class: 'hint'}, '兩個指標都是越低越準。單場結果運氣成分很大，要看很多場的平均才有意義，請用「整季比較」。'));
  }
}

// ---------- 整季比較 ----------
function parseCSV(text) {
  text = text.replace(/^﻿/, '');
  const rows = [];
  let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ',') { row.push(cell); cell = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else cell += ch;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  const head = rows.shift() || [];
  return rows.filter((r) => r.some((c) => c.trim() !== '')).map((r) => Object.fromEntries(head.map((h, i) => [h.trim(), (r[i] || '').trim()])));
}
function parseDate(t) { // dd/mm/yy 或 dd/mm/yyyy
  const m = /^(\d{1,2})\/(\d{1,2})\/(\d{2}|\d{4})$/.exec(t || '');
  if (!m) return null;
  let y = Number(m[3]);
  if (m[3].length === 2) y += y >= 69 ? 1900 : 2000; // 和 Python 的 %y 規則相同
  return `${y}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}`;
}
function seasonOf(iso) { const [y, mo] = iso.split('-').map(Number); return mo >= 7 ? y : y - 1; }

function readSeason(name, text, cols) {
  const rows = parseCSV(text);
  if (!rows.length) throw new Error(`${name}：檔案裡沒有資料。`);
  const need = ['Date', 'HomeTeam', 'AwayTeam', 'FTR'];
  const miss = need.filter((c) => !(c in rows[0]));
  if (miss.length) throw new Error(`${name}：缺少欄位 ${miss.join('、')}。`);
  const matches = [];
  for (const r of rows) {
    if (!r.HomeTeam) continue;
    const date = parseDate(r.Date);
    if (!date) throw new Error(`${name}：看不懂日期「${r.Date}」，格式應為 日/月/年。`);
    const odds = cols.map((c) => Number(r[c]));
    const result = r.FTR in RESULTS ? RESULTS[r.FTR] : null;
    if (r.FTR && result === null) throw new Error(`${name}：FTR 只能是 H、D、A，看到「${r.FTR}」。`);
    matches.push({date, home: r.HomeTeam, away: r.AwayTeam, result,
      odds: cols.every((c) => r[c] && Number.isFinite(Number(r[c])) && Number(r[c]) > 1) ? odds : null});
  }
  if (!matches.length) throw new Error(`${name}：沒有讀到任何比賽。`);
  const season = seasonOf(matches.map((m) => m.date).sort()[0]);
  return {name, season, matches};
}

function runBatch(seasons, snapYear, setKey) {
  seasons.sort((a, b) => a.season - b.season);
  for (let i = 1; i < seasons.length; i++) {
    if (seasons[i].season === seasons[i - 1].season) throw new Error(`${seasons[i - 1].name} 和 ${seasons[i].name} 是同一季，請只上傳一個。`);
  }
  if (seasons[0].season <= snapYear) throw new Error(`起始評分（${seasonText(snapYear)} 季末）要早於上傳的第一季（${seasonText(seasons[0].season)}）。`);

  let ratings = {...M.snapshots[snapYear]};
  const used = [], upcoming = [], notes = [];
  if (seasons[0].season > snapYear + 1) notes.push(`起始評分是 ${seasonText(snapYear)} 季末，第一個上傳的球季是 ${seasonText(seasons[0].season)}，中間的球季沒有更新評分。`);
  for (const s of seasons) {
    const teams = new Set();
    s.matches.forEach((m) => { teams.add(m.home); teams.add(m.away); });
    const st = startSeason(ratings, teams, M.alpha);
    ratings = st.ratings;
    if (st.promoted.length) notes.push(`${seasonText(s.season)}：${st.promoted.join('、')} 不在上一季的評分裡，起始評分用上季離開球隊的平均 ${st.entry.toFixed(1)}。`);
    const ms = s.matches.map((m, i) => ({...m, i})).sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.i - b.i));
    for (let i = 0; i < ms.length;) {
      let j = i;
      while (j < ms.length && ms[j].date === ms[i].date) j++;
      const day = ms.slice(i, j);
      const ds = day.map((m) => ratings[m.home] + M.hfa - ratings[m.away]); // 先全部預測
      day.forEach((m, k) => {
        const d = ds[k];
        const pe = eloProbs(d);
        const pm = m.odds ? implied(m.odds) : null;
        if (m.result === null) { upcoming.push({...m, season: s.season, pe, pm}); return; }
        const expected = 1 / (1 + 10 ** (-d / 400)); // 再一起更新
        const change = M.k * ([1, 0.5, 0][m.result] - expected);
        ratings[m.home] += change;
        ratings[m.away] -= change;
        if (pm) used.push({season: s.season, r: m.result, pe, pm: pm.p, over: pm.over});
      });
      i = j;
    }
  }
  return {used, upcoming, notes, ratings, setKey, seasons};
}

function mulberry32(a) {
  return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function bootstrapCI(diff, reps, seed) {
  const rnd = mulberry32(seed), n = diff.length, means = new Float64Array(reps);
  for (let b = 0; b < reps; b++) { let s = 0; for (let i = 0; i < n; i++) s += diff[Math.floor(rnd() * n)]; means[b] = s / n; }
  means.sort();
  const q = (p) => { const h = (reps - 1) * p, lo = Math.floor(h); return means[lo] + (means[Math.min(lo + 1, reps - 1)] - means[lo]) * (h - lo); };
  return [q(0.025), q(0.975)];
}
function scores(rows) {
  const s = (key) => ({
    n: rows.length,
    brier: meanOf(rows.map((x) => brier(x[key], x.r))),
    log: meanOf(rows.map((x) => logLoss(x[key], x.r))),
    hit: meanOf(rows.map((x) => (argmax(x[key]) === x.r ? 1 : 0))),
  });
  return {m: s('pm'), e: s('pe')};
}

function renderBatch(res) {
  const out = $('batch-out');
  out.replaceChildren();
  const name = ODDS_NAME[res.setKey];
  const range = res.seasons.length > 1 ? `${seasonText(res.seasons[0].season)}–${seasonText(res.seasons.at(-1).season)}` : seasonText(res.seasons[0].season);
  const card = el('div', {class: 'card'});
  out.append(card);
  card.append(el('h2', {}, `${range} 的比較結果`));
  if (!res.used.length) {
    card.append(el('p', {}, `沒有同時有賽果和「${name}」賠率的比賽，無法比較。`));
  } else {
    const {m, e} = scores(res.used);
    const dl = res.used.map((x) => logLoss(x.pe, x.r) - logLoss(x.pm, x.r));
    const db = res.used.map((x) => brier(x.pe, x.r) - brier(x.pm, x.r));
    const [llo, lhi] = bootstrapCI(dl, 2000, 20261124);
    const [blo, bhi] = bootstrapCI(db, 2000, 20261124);
    const gap = meanOf(dl);
    const verdict = llo > 0 ? `市場（${name}）比 Elo 模型準` : lhi < 0 ? `Elo 模型比市場（${name}）準` : '市場和 Elo 模型分不出高下';
    card.append(el('p', {class: 'verdict'}, `共 ${res.used.length} 場：`, el('b', {}, verdict), `。Elo 減市場的 log loss 為 ${sgn4(gap)}，95% 信賴區間 ${sgn4(llo)} 到 ${sgn4(lhi)}${llo > 0 || lhi < 0 ? '，沒有跨過 0。' : '，跨過 0。'}`));
    card.append(el('div', {class: 'kpis'},
      el('div', {class: 'kpi'}, el('div', {class: 'l'}, `市場 log loss（${name}）`), el('div', {class: 'v mk'}, f4(m.log))),
      el('div', {class: 'kpi'}, el('div', {class: 'l'}, 'Elo 模型 log loss'), el('div', {class: 'v el'}, f4(e.log))),
      el('div', {class: 'kpi'}, el('div', {class: 'l'}, 'Elo 減市場'), el('div', {class: 'v'}, sgn4(gap))),
      el('div', {class: 'kpi'}, el('div', {class: 'l'}, '平均抽成'), el('div', {class: 'v'}, pct(meanOf(res.used.map((x) => x.over)))))));
    const tr = (n, cls, s) => el('tr', {}, el('td', {class: cls}, n), el('td', {}, s.n), el('td', {}, f4(s.brier)), el('td', {}, f4(s.log)), el('td', {}, pct(s.hit)));
    card.append(el('div', {class: 'tablewrap'}, el('table', {},
      el('thead', {}, el('tr', {}, el('th', {}, '預測者'), el('th', {}, '場數'), el('th', {}, 'Brier'), el('th', {}, 'log loss'), el('th', {}, '命中率'))),
      el('tbody', {}, tr(`市場（${name}）`, 'mk', m), tr('Elo 模型', 'el', e)))));
    card.append(el('p', {class: 'hint'}, `Brier 與 log loss 越低越準。Brier 差距 ${sgn4(meanOf(db))}，95% 信賴區間 ${sgn4(blo)} 到 ${sgn4(bhi)}。信賴區間是瀏覽器裡 2000 次 bootstrap 的結果，和專題 Python 版的亂數不同，末位可能略有差異。`));

    if (res.seasons.length > 1) {
      const per = res.seasons.map((s) => {
        const rows = res.used.filter((x) => x.season === s.season);
        if (!rows.length) return null;
        const sc = scores(rows);
        return el('tr', {}, el('td', {}, seasonText(s.season)), el('td', {}, rows.length), el('td', {class: 'mk'}, f4(sc.m.log)), el('td', {class: 'el'}, f4(sc.e.log)), el('td', {}, sgn4(sc.e.log - sc.m.log)));
      }).filter(Boolean);
      card.append(el('h3', {}, '各季 log loss'), el('div', {class: 'tablewrap'}, el('table', {},
        el('thead', {}, el('tr', {}, el('th', {}, '球季'), el('th', {}, '場數'), el('th', {}, '市場'), el('th', {}, 'Elo'), el('th', {}, 'Elo − 市場'))),
        el('tbody', {}, per))));
    }
  }
  if (res.notes.length) card.append(el('details', {}, el('summary', {}, `計算說明（${res.notes.length}）`), el('ul', {}, res.notes.map((n) => el('li', {}, n)))));

  if (res.upcoming.length) {
    const up = el('div', {class: 'card'}, el('h2', {}, `還沒比的場次（${res.upcoming.length}）`),
      el('p', {class: 'hint'}, '用目前的評分預測；市場欄需要檔案裡有所選的賠率。'));
    up.append(el('div', {class: 'tablewrap'}, el('table', {},
      el('thead', {}, el('tr', {}, el('th', {}, '日期'), el('th', {}, '主隊'), el('th', {}, '客隊'), el('th', {}, 'Elo 主／平／客'), el('th', {}, '市場 主／平／客'))),
      el('tbody', {}, res.upcoming.map((u) => el('tr', {}, el('td', {}, u.date), el('td', {}, u.home), el('td', {}, u.away),
        el('td', {class: 'el'}, u.pe.map(pct).join(' ／ ')), el('td', {class: 'mk'}, u.pm ? u.pm.p.map(pct).join(' ／ ') : '—')))))));
    out.append(up);
  }

  const top = Object.entries(res.ratings).sort((a, b) => b[1] - a[1]);
  out.append(el('div', {class: 'card'}, el('h2', {}, '分析後的 Elo 評分'),
    el('div', {class: 'tablewrap'}, el('table', {},
      el('thead', {}, el('tr', {}, el('th', {}, '排名'), el('th', {}, '球隊'), el('th', {}, '評分'))),
      el('tbody', {}, top.map(([t, r], i) => el('tr', {}, el('td', {}, i + 1), el('td', {}, t), el('td', {}, r.toFixed(1)))))))));
}

async function analyze(sources) { // sources: [{name, text}]
  const err = $('batch-err'), status = $('batch-status');
  err.textContent = '';
  try {
    const key = $('oddsset').value;
    const seasons = sources.map((s) => readSeason(s.name, s.text, ODDS_COLS[key]));
    const res = runBatch(seasons, Number($('snap').value), key);
    renderBatch(res);
    status.textContent = `已分析 ${seasons.length} 個檔案。`;
  } catch (e) {
    err.textContent = e.message;
    status.textContent = '';
  }
}

function setupBatch() {
  const years = Object.keys(M.snapshots).map(Number).sort((a, b) => b - a);
  for (const y of years) $('snap').append(new Option(`${seasonText(y)} 季末（${M.last_day[y]}）`, y));
  $('snap').value = String(years[0]);
  $('run-batch').addEventListener('click', async () => {
    const files = [...$('files').files];
    if (!files.length) { $('batch-err').textContent = '請先選擇至少一個 CSV 檔。'; return; }
    $('run-batch').disabled = true;
    try {
      const sources = await Promise.all(files.map(async (f) => ({name: f.name, text: decode(await f.arrayBuffer())})));
      await analyze(sources);
    } finally { $('run-batch').disabled = false; }
  });
  $('demo').addEventListener('click', async () => {
    const btn = $('demo');
    btn.disabled = true;
    $('batch-err').textContent = '';
    $('batch-status').textContent = '下載專題的測試期資料中…';
    try {
      const sources = [];
      for (const f of DEMO) {
        let text = null;
        for (let attempt = 0; attempt < 3 && text === null; attempt++) {
          for (const url of DEMO_URLS(f)) {
            try { const r = await fetch(url, {cache: 'no-store'}); if (r.ok) { text = decode(await r.arrayBuffer()); break; } } catch (e) { /* 換下一個網址或重試 */ }
          }
        }
        if (text === null) throw new Error(`下載不到 ${f}，請確認網路連線，或自己上傳這三個檔。`);
        sources.push({name: f, text});
      }
      $('snap').value = '2021';
      $('oddsset').value = 'PS';
      await analyze(sources);
      $('batch-status').textContent += ' 起始評分 2021/22 季末、Pinnacle 賽前賠率，應重現專題的 log loss：市場 0.9484、Elo 0.9866。';
    } catch (e) {
      $('batch-err').textContent = e.message;
      $('batch-status').textContent = '';
    } finally { btn.disabled = false; }
  });
}
function decode(buf) { // 舊檔可能不是 UTF-8
  try { return new TextDecoder('utf-8', {fatal: true}).decode(buf); } catch (e) { return new TextDecoder('latin1').decode(buf); }
}

// ---------- 分頁 ----------
function setupTabs() {
  const tabs = [...document.querySelectorAll('[role=tab]')];
  const show = (tab, focus) => {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', on);
      t.tabIndex = on ? 0 : -1;
      $(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
    history.replaceState(null, '', '#' + tab.id.replace('tab-', ''));
  };
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => show(t));
    t.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') show(tabs[(i + 1) % tabs.length], true);
      if (e.key === 'ArrowLeft') show(tabs[(i - 1 + tabs.length) % tabs.length], true);
    });
  });
  const start = tabs.find((t) => '#' + t.id.replace('tab-', '') === location.hash);
  show(start || tabs[0]);
}

(async function init() {
  setupTabs();
  try {
    [M, F] = await Promise.all(['model.json', 'fifa.json'].map(async (f) => {
      const r = await fetch(f);
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }));
  } catch (e) {
    document.querySelector('main').prepend(el('p', {class: 'err'}, '模型檔 model.json／fifa.json 載入失敗，請重新整理頁面。'));
    return;
  }
  $('params').textContent = `K = ${M.k}、主場優勢 = ${M.hfa}、季間回歸 = ${M.alpha}`;
  const t = F.test;
  $('fifa-params').textContent = `K = ${F.k}（友誼賽減半）、主場優勢 = ${F.hfa}（中立場地為 0）。${t.from} 之後的 ${t.matches} 場測試期，Elo 的 log loss 為 ${t.elo_log_loss}，歷史比例為 ${t.base_log_loss}，各 1/3 為 ${t.uniform_log_loss}；命中率 ${pct(t.elo_hit_rate)}。`;
  setupOne();
  setupBatch();
})();

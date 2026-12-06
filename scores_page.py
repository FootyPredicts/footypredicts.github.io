# -*- coding: utf-8 -*-
"""Livescores board for the home page: every match in the world for a chosen day, live scores, goals and cards."""
import json

CSS = """
<style>
.ls { margin:0 0 28px; }
.ls-head { display:flex; align-items:baseline; justify-content:space-between; gap:12px; flex-wrap:wrap; margin:0 0 8px; }
.ls-head h2 { margin:0; font:800 30px/1 "Barlow Condensed",sans-serif; }
.ls-head a { font-size:14px; }
.ls-days { display:flex; flex-wrap:wrap; gap:6px; margin:6px 0 10px; }
@media (max-width:480px) { .ls-days { gap:5px; } .ls-days .ls-day { padding:6px 11px; font-size:13.5px; } }
.ls-cal { position:relative; overflow:hidden; display:inline-block; }
.ls-cal input { position:absolute; inset:0; width:100%; height:100%; opacity:0; cursor:pointer; }
.ls-cal[aria-pressed="true"] { background:var(--ink); color:#fff; border-color:var(--ink); }
.ls-day, .ls-f { border:1px solid var(--line); background:#fff; color:var(--ink); border-radius:999px; padding:6px 14px; font:600 14px Barlow,sans-serif; cursor:pointer; white-space:nowrap; }
.ls-day[aria-pressed="true"], .ls-f[aria-pressed="true"] { background:var(--ink); color:#fff; border-color:var(--ink); }
.ls-f b { font-weight:700; opacity:.7; margin-left:4px; }
.ls-tools { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin:0 0 12px; }
.ls-q { flex:1; min-width:180px; border:1px solid var(--line); border-radius:999px; padding:7px 14px; font:16px Barlow,sans-serif; background:#fff; }
.ls-grid { display:grid; grid-template-columns:200px minmax(0,1fr); gap:16px; align-items:start; }
.ls-side { position:sticky; top:12px; max-height:calc(100vh - 24px); overflow-y:auto; background:#fff; border:1px solid var(--line); border-radius:14px; padding:6px; }
.ls-side h4 { margin:8px 8px 4px; font:700 11px Barlow,sans-serif; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
.ls-c { display:flex; align-items:center; gap:6px; width:100%; border:0; background:none; text-align:left; padding:7px 8px; border-radius:8px; font:600 14px Barlow,sans-serif; color:var(--ink); cursor:pointer; }
.ls-c:hover { background:#f1f4f0; }
.ls-c[aria-pressed="true"] { background:var(--ink); color:#fff; }
.ls-c .n { margin-left:auto; font-weight:500; opacity:.7; font-size:13px; }
.ls-c .lsl { color:#c0392b; font-weight:700; margin-left:auto; font-size:13px; }
.ls-c[aria-pressed="true"] .lsl { color:#ffb4a8; }
.ls-sel { display:none; width:100%; border:1px solid var(--line); border-radius:999px; padding:8px 14px; font:16px Barlow,sans-serif; background:#fff; margin:0 0 10px; }
@media (max-width:820px) { .ls-grid { grid-template-columns:minmax(0,1fr); } .ls-side { display:none; } .ls-sel { display:block; } }
.ls-lg { background:#fff; border:1px solid var(--line); border-radius:14px; margin:0 0 10px; overflow:hidden; }
.ls-lgh { display:flex; align-items:center; gap:8px; padding:9px 12px; background:#f1f4f0; cursor:pointer; font:700 14px Barlow,sans-serif; }
.ls-lgh .cn { color:var(--muted); font-weight:500; }
.ls-lgh .n { margin-left:auto; color:var(--muted); font-weight:500; }
.ls-star { border:0; background:none; font-size:18px; line-height:1; cursor:pointer; color:#b8a24a; padding:0 2px; }
.ls-m { display:grid; grid-template-columns:58px 1fr auto 1fr; align-items:center; gap:8px; padding:9px 12px; border-top:1px solid var(--line); cursor:pointer; }
.tl { vertical-align:middle; object-fit:contain; margin:0 6px; }
.ls-flag { border-radius:2px; object-fit:cover; margin:0 -2px 0 2px; }
.ls-lgh .tl { margin:0 2px 0 0; }
.ls-t { font:700 13px Barlow,sans-serif; color:var(--muted); white-space:nowrap; }
.ls-t.live { color:#c0392b; } .ls-t.live:before { content:""; display:inline-block; width:7px; height:7px; border-radius:50%; background:#c0392b; margin-right:4px; vertical-align:middle; animation:lspulse 1.4s infinite; }
@keyframes lspulse { 50% { opacity:.25; } }
.ls-h, .ls-a { font:600 16px/1.15 Barlow,sans-serif; }
.ls-h { text-align:right; } .ls-a { text-align:left; }
.ls-s { font:800 20px/1 "Barlow Condensed",sans-serif; min-width:54px; text-align:center; white-space:nowrap; }
.ls-s.live { color:#c0392b; }
.ls-x { grid-column:2 / 5; font-size:13px; color:var(--muted); display:grid; grid-template-columns:1fr 1fr; column-gap:28px; }
.ls-x div { padding:1px 0; }
.ls-evh { grid-column:1; text-align:right; } .ls-eva { grid-column:2; text-align:left; }
.ls-p { grid-column:2 / 5; font-size:12px; color:var(--muted); }
.ls-tc { display:flex; flex-direction:column; align-items:flex-start; gap:3px; }
.ls-mb { border:1px solid var(--line); background:#fff; color:var(--ink); border-radius:999px; font:700 10.5px Barlow,sans-serif; padding:1px 8px; cursor:pointer; }
.ls-mb:hover { background:#f1f4f0; }
.ls-ts { border:0; background:none; font-size:15px; line-height:1; cursor:pointer; color:#b5b5b5; padding:0 3px; vertical-align:middle; }
.ls-ts.on { color:#b8a24a; }
.ls-ms { font:700 10.5px Barlow,sans-serif; padding:0; white-space:nowrap; }
.ls-fol { border-color:#b8a24a; } .ls-fol .ls-lgh { background:#faf3d9; cursor:default; }
.ls-lgtag { grid-column:2 / 5; font-size:11px; color:var(--muted); text-align:center; margin-top:-5px; }
.md-top { display:flex; align-items:center; justify-content:center; gap:10px; flex-wrap:wrap; margin:2px 0 6px; font:700 17px Barlow,sans-serif; text-align:center; }
.md-top .sc { font:800 26px/1 "Barlow Condensed",sans-serif; }
.md-top .sc.live { color:#c0392b; }
.md-sub { text-align:center; font-size:12.5px; color:var(--muted); margin:0 0 10px; }
.md-tabs { display:flex; gap:6px; justify-content:center; margin:0 0 12px; flex-wrap:wrap; }
.md-act { display:flex; gap:8px; justify-content:center; flex-wrap:wrap; margin:10px 0 0; }
.md-st { margin:0 0 9px; }
.md-st .r { display:flex; justify-content:space-between; font:700 14px Barlow,sans-serif; }
.md-st .r span:nth-child(2) { font-weight:500; color:var(--muted); font-size:13px; }
.md-bar { display:flex; height:6px; gap:3px; margin-top:3px; }
.md-bar i { display:block; border-radius:3px; background:#d5dbd3; } .md-bar i.hi { background:var(--ink); }
.md-ev { display:grid; grid-template-columns:1fr 1fr; column-gap:18px; font-size:14px; padding:2px 0; }
.md-ev .h { grid-column:1; text-align:right; } .md-ev .a { grid-column:2; text-align:left; }
.md-lu { display:grid; grid-template-columns:1fr 1fr; gap:14px; font-size:14px; }
.md-lu h5 { margin:0 0 4px; font:700 14px Barlow,sans-serif; } .md-lu ol { margin:0 0 8px; padding:0; list-style:none; } .md-lu li { padding:1px 0; } .md-lu li b { display:inline-block; min-width:24px; color:var(--muted); font-weight:600; }
.md-pick { text-align:center; font-size:14px; margin:8px 0 0; }
.ls-p b { color:var(--ink); }
.lt-grp { margin:12px 0 4px; font:700 13px Barlow,sans-serif; }
.ls-tbr { grid-column:2 / 5; }
.ls-tbr .lt-btn { margin:0; padding:2px 9px; font-size:11px; }
.ls-empty { background:#fff; border:1px dashed var(--line); border-radius:14px; padding:18px; color:var(--muted); }
.ls-note { font-size:12px; color:var(--muted); margin:8px 0 0; }
@media (max-width:520px) { .ls-m { grid-template-columns:56px 1fr auto 1fr; gap:6px; padding:9px 8px; } .ls-h, .ls-a { font-size:15px; } }
</style>
"""

JS = r"""
<script>
(function () {
  var CFG = __CFG__;
  var root = document.getElementById('ls');
  if (!root || !CFG.url) return;
  var PRIORITY = [39, 2, 3, 140, 78, 135, 61, 848, 45, 48, 40, 41, 42, 179, 88, 94, 144, 203, 1, 4, 5, 9, 15, 960];
  var LIVE = { '1H': 1, '2H': 1, 'ET': 1, 'BT': 1, 'P': 1, 'LIVE': 1, 'HT': 1, 'INT': 1 };
  var DONE = { 'FT': 1, 'AET': 1, 'PEN': 1 };
  var OFF = { 'PST': 'Postponed', 'CANC': 'Cancelled', 'ABD': 'Abandoned', 'AWD': 'Awarded', 'WO': 'Walkover', 'SUSP': 'Suspended' };
  var KEY = 'fp-ls-v1';
  var store = { fav: [], shut: {}, ft: [], fm: [] };
  try { var s = JSON.parse(localStorage.getItem(KEY) || '{}'); if (s.fav) store.fav = s.fav; if (s.shut) store.shut = s.shut; if (s.ft) store.ft = s.ft; if (s.fm) store.fm = s.fm; } catch (e) {}
  function save() { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} }
  var st = { date: null, filter: 'all', q: '', data: null, open: {}, err: '', country: null };
  var tz = 'Europe/London';
  function ukDate(d) { return d.toLocaleDateString('sv-SE', { timeZone: tz }); }
  var today = ukDate(new Date());
  function shift(n) { var d = new Date(); d.setUTCDate(d.getUTCDate() + n); return ukDate(d); }
  st.date = today;
  function h(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function isLive(m) { return !!LIVE[m.st]; }
  function koTime(m) { try { return new Date(m.ko).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: tz }); } catch (e) { return ''; } }
  function label(m) {
    if (isLive(m)) { if (m.st === 'HT') return 'HT'; if (m.st === 'BT') return 'Break'; if (m.st === 'P') return 'Pens'; return (m.el || 0) + (m.ex ? '+' + m.ex : '') + "'"; }
    if (DONE[m.st]) return m.st === 'FT' ? 'FT' : m.st;
    if (OFF[m.st]) return OFF[m.st].slice(0, 5);
    return koTime(m);
  }
  function score(m) { return (m.hg == null || m.ag == null) ? '' : m.hg + ' - ' + m.ag; }
  function isFav(id) { return store.fav.indexOf(id) > -1; }
  function isFT(id) { return !!id && store.ft.indexOf(id) > -1; }
  function isFM(id) { return store.fm.indexOf(id) > -1; }
  function isFol(m) { return isFT(m.hid) || isFT(m.aid) || isFM(m.id); }
  function toggle(arr, id) { var i = arr.indexOf(id); if (i > -1) arr.splice(i, 1); else arr.push(id); save(); }
  function matchText(m) { return (m.home + ' ' + m.away + ' ' + m.ln + ' ' + m.cn).toLowerCase(); }

  function filtered() {
    var q = st.q.trim().toLowerCase();
    return (st.data || []).filter(function (m) {
      if (q && matchText(m).indexOf(q) < 0) return false;
      if (st.country === '__top') { if (PRIORITY.indexOf(m.lg) < 0) return false; }
      else if (st.country && m.cn !== st.country) return false;
      if (st.filter === 'live') return isLive(m);
      if (st.filter === 'fin') return !!DONE[m.st];
      if (st.filter === 'soon') return !isLive(m) && !DONE[m.st] && !OFF[m.st];
      if (st.filter === 'fav') return isFav(m.lg);
      if (st.filter === 'fol') return isFol(m);
      return true;
    });
  }
  function groups(list) {
    var by = {};
    list.forEach(function (m) { (by[m.lg] = by[m.lg] || { lg: m.lg, ln: m.ln, cn: m.cn, cf: m.cf, ms: [] }).ms.push(m); });
    var out = Object.keys(by).map(function (k) { return by[k]; });
    function rank(g) { var i = PRIORITY.indexOf(g.lg); return isFav(g.lg) ? -1 : (i < 0 ? 999 : i); }
    out.sort(function (a, b) { return rank(a) - rank(b) || (a.cn || '').localeCompare(b.cn || '') || a.ln.localeCompare(b.ln); });
    out.forEach(function (g) { g.ms.sort(function (a, b) { return (isLive(b) - isLive(a)) || a.ko.localeCompare(b.ko); }); });
    return out;
  }

  var TB = CFG.tables || {};
  var tbl = null;
  function tbEsc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function tbDrawApi() {
    var G = tbl.api;
    if (!G) { tbl.body.innerHTML = '<div class="fm-title"><b>' + tbEsc(tbl.name) + ' table</b></div><p class="halves lt-note">' + (tbl.err || 'Loading table\u2026') + '</p>'; return; }
    var live = (st.date === today ? (st.data || []) : []).filter(function (m) { return m.lg === tbl.lg && isLive(m) && m.hg != null && m.ag != null; });
    var n = live.length, html = '<div class="fm-title"><b>' + tbEsc(tbl.name) + ' table</b></div><p class="halves lt-note">' +
      (n ? '<span class="lt-live">\u25cf Live</span> ' + n + ' match' + (n > 1 ? 'es' : '') + ' in play. The table updates by itself.' : 'Updates by itself while games are being played.') + '</p>';
    G.forEach(function (g) {
      var T = g.rows.map(function (r) { return { n: r.n, p: r.p, w: r.w, d: r.d, l: r.l, gf: r.gf, ga: r.ga, pts: r.pts, lv: false, r: r.r }; });
      var by = {}; T.forEach(function (r) { by[r.n] = r; });
      var hit = false;
      live.forEach(function (m) {
        if (!by[m.home] || !by[m.away]) return; hit = true;
        [[m.home, m.hg, m.ag], [m.away, m.ag, m.hg]].forEach(function (z) {
          var r = by[z[0]]; r.lv = true; r.p++; r.gf += z[1]; r.ga += z[2];
          if (z[1] > z[2]) { r.w++; r.pts += 3; } else if (z[1] === z[2]) { r.d++; r.pts++; } else r.l++;
        });
      });
      if (hit) T.sort(function (a, b) { return b.pts - a.pts || (b.gf - b.ga) - (a.gf - a.ga) || b.gf - a.gf || a.n.localeCompare(b.n); });
      if (G.length > 1 && g.name) html += '<h4 class="lt-grp">' + tbEsc(g.name) + '</h4>';
      html += '<table class="lt"><thead><tr><th>#</th><th class="tl">Team</th><th>P</th><th>W</th><th>D</th><th>L</th><th>GD</th><th>Pts</th></tr></thead><tbody>';
      T.forEach(function (r, i) {
        var gd = r.gf - r.ga;
        html += '<tr><td>' + (hit ? i + 1 : r.r) + '</td><td class="tl">' + tbEsc(r.n) + (r.lv ? ' <span class="lt-dot">\u25cf</span>' : '') + '</td><td>' + r.p + '</td><td>' + r.w + '</td><td>' + r.d + '</td><td>' + r.l + '</td><td>' + (gd > 0 ? '+' : '') + gd + '</td><td><b>' + r.pts + '</b></td></tr>';
      });
      html += '</tbody></table>';
    });
    var keep = tbl.body.parentNode.scrollTop; tbl.body.innerHTML = html; tbl.body.parentNode.scrollTop = keep;
  }
  function tbFetch() {
    var t = tbl; if (!t || !t.url) return;
    fetch(CFG.url + (CFG.url.indexOf('?') > -1 ? '&' : '?') + 'standings=' + t.lg, { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) {
        if (tbl !== t) return;
        if (j && j.groups && j.groups.length) t.api = j.groups; else t.err = (j && j.error) ? 'The table is not available right now.' : 'No league table is available for this competition.';
        tbDraw();
      }).catch(function () { if (tbl === t) { t.err = 'Could not load the table.'; tbDraw(); } });
  }
  function tbDraw() {
    if (!tbl) return;
    if (!document.body.contains(tbl.o)) { tbl = null; return; }
    var D = TB[tbl.lg]; if (!D) return tbDrawApi();
    var T = {}; D.rows.forEach(function (r) { T[r.n] = { n: r.n, p: r.p, w: r.w, d: r.d, l: r.l, gf: r.gf, ga: r.ga, lv: false }; });
    var n = 0;
    (st.date === today ? (st.data || []) : []).forEach(function (m) {
      if (m.lg !== tbl.lg || D.done.indexOf(m.id) > -1 || !T[m.home] || !T[m.away]) return;
      var live = isLive(m), fin = !!DONE[m.st];
      if (!live && !fin) return;
      if (m.hg == null || m.ag == null) return;
      if (live) n++;
      [[m.home, m.hg, m.ag], [m.away, m.ag, m.hg]].forEach(function (z) {
        var r = T[z[0]]; if (live) r.lv = true; r.p++; r.gf += z[1]; r.ga += z[2];
        if (z[1] > z[2]) r.w++; else if (z[1] === z[2]) r.d++; else r.l++;
      });
    });
    var L = Object.keys(T).map(function (k) { var r = T[k]; r.pts = r.w * 3 + r.d; r.gd = r.gf - r.ga; return r; });
    L.sort(function (a, b) { return b.pts - a.pts || b.gd - a.gd || b.gf - a.gf || a.n.localeCompare(b.n); });
    var html = '<div class="fm-title"><b>' + tbEsc(tbl.name) + ' table</b></div><p class="halves lt-note">' +
      (n ? '<span class="lt-live">● Live</span> ' + n + ' match' + (n > 1 ? 'es' : '') + ' in play. The table updates by itself.' : 'Based on finished matches. It updates by itself when games are being played.') + '</p>' +
      '<table class="lt"><thead><tr><th>#</th><th class="tl">Team</th><th>P</th><th>W</th><th>D</th><th>L</th><th>GD</th><th>Pts</th></tr></thead><tbody>';
    L.forEach(function (r, i) {
      html += '<tr class="' + (r.n === tbl.h || r.n === tbl.a ? 'lt-me' : '') + '"><td>' + (i + 1) + '</td><td class="tl">' + tbEsc(r.n) + (r.lv ? ' <span class="lt-dot">●</span>' : '') +
        '</td><td>' + r.p + '</td><td>' + r.w + '</td><td>' + r.d + '</td><td>' + r.l + '</td><td>' + (r.gd > 0 ? '+' : '') + r.gd + '</td><td><b>' + r.pts + '</b></td></tr>';
    });
    var keep = tbl.body.parentNode.scrollTop;
    tbl.body.innerHTML = html + '</tbody></table><p class="halves">Ties on points are split by goal difference, then goals scored.</p>';
    tbl.body.parentNode.scrollTop = keep;
    if (!tbl.sc) { tbl.sc = 1; var me = tbl.body.querySelector('.lt-me'); if (me && me.scrollIntoView) me.scrollIntoView({ block: 'center' }); }
  }
  function openTb(lg, name, hn, an) {
    var old = document.querySelector('.fm-ov'); if (old) old.remove();
    var o = h('div', 'fm-ov'); o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    var box = h('div', 'fm-box fm-wide'); var x = h('button', 'fm-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close');
    var body = h('div'); box.appendChild(x); box.appendChild(body); o.appendChild(box); document.body.appendChild(o); x.focus();
    tbl = { o: o, body: body, lg: lg, name: name, h: hn, a: an, sc: 0, url: !TB[lg] }; tbDraw(); tbFetch(); load();
  }
  function tbBtn(lg, name, hn, an, cls) {
    var b = h('button', cls, '☰ League table'); b.type = 'button';
    b.onclick = function (e) { e.stopPropagation(); openTb(lg, name, hn, an); }; return b;
  }
  function logo(kind, id, size) {
    if (!id) return null;
    var im = new Image(); im.alt = ''; im.width = size; im.height = size; im.loading = 'lazy'; im.className = 'tl'; im.referrerPolicy = 'no-referrer';
    im.src = 'https://media.api-sports.io/football/' + kind + '/' + id + '.png'; im.onerror = function () { im.remove(); }; return im;
  }
  function teamStar(id, name) {
    if (!id) return null;
    var on = isFT(id); var b = h('button', 'ls-ts' + (on ? ' on' : ''), on ? '\u2605' : '\u2606'); b.type = 'button';
    b.title = (on ? 'Unfollow ' : 'Follow ') + name; b.setAttribute('aria-label', b.title);
    b.onclick = function (e) { e.stopPropagation(); toggle(store.ft, id); render(); if (dm) mdDraw(); };
    return b;
  }
  function sideEl(cls, name, id, logoAfter) {
    var s = h('span', cls); var lg = logo('teams', id, 20); var star = teamStar(id, name);
    if (star && logoAfter) s.appendChild(star);
    if (lg && !logoAfter) s.appendChild(lg);
    s.appendChild(document.createTextNode(name));
    if (lg && logoAfter) s.appendChild(lg);
    if (star && !logoAfter) s.appendChild(star);
    return s;
  }
  function row(m, tag) {
    var wrap = document.createDocumentFragment();
    var r = h('div', 'ls-m');
    var t = h('span', 'ls-tc'); t.appendChild(h('span', 'ls-t' + (isLive(m) ? ' live' : ''), label(m)));
    var started = isLive(m) || !!DONE[m.st];
    if (!DONE[m.st] && !OFF[m.st]) {
      var ms = h('button', 'ls-ts ls-ms' + (isFM(m.id) ? ' on' : ''), isFM(m.id) ? '\u2605 Match' : '\u2606 Match'); ms.type = 'button';
      ms.title = isFM(m.id) ? 'Stop following this match' : 'Follow this match only'; ms.setAttribute('aria-label', ms.title);
      ms.onclick = function (e) { e.stopPropagation(); toggle(store.fm, m.id); render(); if (dm) mdDraw(); }; t.appendChild(ms);
    }
    if (started || (CFG.picks[String(m.id)] && !OFF[m.st])) {
      var mb = h('button', 'ls-mb', started ? 'Stats' : 'Preview'); mb.type = 'button';
      mb.onclick = function (e) { e.stopPropagation(); openMatch(m, started ? 'stats' : 'sum'); }; t.appendChild(mb);
    }
    r.appendChild(t); r.appendChild(sideEl('ls-h', m.home, m.hid, true));
    r.appendChild(h('span', 'ls-s' + (isLive(m) ? ' live' : ''), score(m) || 'v'));
    r.appendChild(sideEl('ls-a', m.away, m.aid, false));
    var pk = CFG.picks[String(m.id)];
    if (pk && !DONE[m.st]) {
      var who = pk.pk === 'Home' ? pk.h : pk.pk === 'Away' ? pk.a : 'Draw';
      var pc = pk.pk === 'Home' ? pk.hp : pk.pk === 'Away' ? pk.ap : pk.dp;
      var p = h('div', 'ls-p'); p.innerHTML = 'FootyPredicts pick: <b></b>';
      p.firstElementChild.textContent = who + ' ' + pc + '%'; r.appendChild(p);
    }
    if (st.open[m.id] && m.ev && m.ev.length) {
      var x = h('div', 'ls-x');
      m.ev.slice().sort(function (a, b) { return a.m - b.m; }).forEach(function (e) {
        var ic = e.t === 'Goal' ? '\u26BD' : e.d === 'Red Card' ? '\uD83D\uDFE5' : '\uD83D\uDFE8';
        var tx = e.m + (e.x ? '+' + e.x : '') + "' " + (e.p || '') + (e.d === 'Own Goal' ? ' (og)' : e.d === 'Penalty' ? ' (pen)' : '');
        var home = e.s === 'h';
        var d = h('div', 'ls-ev ' + (home ? 'ls-evh' : 'ls-eva'), home ? tx + ' ' + ic : ic + ' ' + tx);
        x.appendChild(d);
      });
      r.appendChild(x);
    }
    if (tag) r.appendChild(h('div', 'ls-lgtag', m.ln + (m.cn ? ' \u00b7 ' + m.cn : '')));
    r.onclick = function () { if (m.ev && m.ev.length) { st.open[m.id] = !st.open[m.id]; render(); } };
    wrap.appendChild(r); return wrap;
  }

  /* ---- match window: summary, stats, line-ups ---- */
  var dm = null;
  var STATROWS = [['pos', 'Possession', '%'], ['xg', 'Expected goals', ''], ['sh', 'Shots', ''], ['sot', 'Shots on target', ''], ['co', 'Corners', ''],
    ['fo', 'Fouls', ''], ['of', 'Offsides', ''], ['yc', 'Yellow cards', ''], ['rc', 'Red cards', '']];
  function openMatch(m, tab) {
    var old = document.querySelector('.fm-ov'); if (old) old.remove();
    var o = h('div', 'fm-ov'); o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    var box = h('div', 'fm-box fm-wide'); var x = h('button', 'fm-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close');
    var body = h('div'); box.appendChild(x); box.appendChild(body); o.appendChild(box); document.body.appendChild(o); x.focus();
    dm = { o: o, body: body, id: m.id, m: m, tab: tab, x: null, err: '' };
    mdFetch(); mdDraw();
  }
  function curM() { var f = (st.data || []).filter(function (z) { return z.id === dm.id; })[0]; return f || dm.m; }
  function mdFetch() {
    var d = dm; if (!d || !CFG.url) return;
    fetch(CFG.url + (CFG.url.indexOf('?') > -1 ? '&' : '?') + 'ids=' + d.id, { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { if (dm !== d) return; var f = j && j.matches && j.matches[0]; if (f) { d.x = f; d.err = ''; } else d.err = 'Details are not available right now.'; mdDraw(); })
      .catch(function () { if (dm === d) { d.err = 'Could not load details.'; mdDraw(); } });
  }
  function mdDraw() {
    if (!dm) return;
    if (!document.body.contains(dm.o)) { dm = null; return; }
    var m = curM(), b = dm.body; b.textContent = '';
    var top = h('div', 'md-top');
    top.appendChild(h('span', '', m.home)); top.appendChild(h('span', 'sc' + (isLive(m) ? ' live' : ''), score(m) || 'v')); top.appendChild(h('span', '', m.away));
    b.appendChild(top);
    b.appendChild(h('div', 'md-sub', (isLive(m) ? 'Live · ' : '') + label(m) + ' · ' + m.ln + (m.cn ? ', ' + m.cn : '')));
    var tabs = h('div', 'md-tabs');
    [['sum', 'Summary'], ['stats', 'Stats'], ['lu', 'Line-ups']].forEach(function (t) {
      var tb = h('button', 'ls-f', t[1]); tb.type = 'button'; tb.setAttribute('aria-pressed', dm.tab === t[0] ? 'true' : 'false');
      tb.onclick = function () { dm.tab = t[0]; mdDraw(); }; tabs.appendChild(tb);
    });
    b.appendChild(tabs);
    var x = dm.x;
    if (dm.tab === 'sum') {
      var ev = (x && x.ev) || m.ev || [];
      if (!ev.length) b.appendChild(h('p', 'halves lt-note', isLive(m) || DONE[m.st] ? 'No goals or cards yet.' : 'Kick-off ' + koTime(m) + '.'));
      ev.slice().sort(function (p, q) { return p.m - q.m; }).forEach(function (e) {
        var ic = e.t === 'Goal' ? '⚽' : e.d === 'Red Card' ? '🟥' : '🟨';
        var tx = e.m + (e.x ? '+' + e.x : '') + "' " + (e.p || '') + (e.d === 'Own Goal' ? ' (og)' : e.d === 'Penalty' ? ' (pen)' : '');
        var home = e.s === 'h'; var r = h('div', 'md-ev'); r.appendChild(h('div', home ? 'h' : 'a', home ? tx + ' ' + ic : ic + ' ' + tx)); b.appendChild(r);
      });
      var pk = CFG.picks[String(m.id)];
      if (pk) {
        var who = pk.pk === 'Home' ? pk.h : pk.pk === 'Away' ? pk.a : 'Draw'; var pc = pk.pk === 'Home' ? pk.hp : pk.pk === 'Away' ? pk.ap : pk.dp;
        var pp = h('p', 'md-pick'); pp.innerHTML = 'FootyPredicts pick: <b></b> <span class="sub"></span>'; pp.children[0].textContent = who + ' ' + pc + '%';
        pp.children[1].textContent = '(home ' + pk.hp + '% · draw ' + pk.dp + '% · away ' + pk.ap + '%)'; b.appendChild(pp);
      }
    } else if (dm.tab === 'stats') {
      if (!x && !dm.err) b.appendChild(h('p', 'halves lt-note', 'Loading…'));
      else if (!x || !x.sx) b.appendChild(h('p', 'halves lt-note', dm.err || 'Match statistics are not available for this match yet.'));
      else STATROWS.forEach(function (R) {
        var hv = x.sx.h[R[0]], av = x.sx.a[R[0]]; if (hv == null && av == null) return;
        var a1 = hv || 0, b1 = av || 0, tot = a1 + b1 || 1; var w = h('div', 'md-st'), r = h('div', 'r');
        r.appendChild(h('span', '', (hv == null ? '-' : hv) + R[2])); r.appendChild(h('span', '', R[1])); r.appendChild(h('span', '', (av == null ? '-' : av) + R[2])); w.appendChild(r);
        var bar = h('div', 'md-bar'); var l = h('i', a1 >= b1 ? 'hi' : ''), rr = h('i', b1 >= a1 ? 'hi' : ''); l.style.flex = String(a1 / tot || 0.0001); rr.style.flex = String(b1 / tot || 0.0001);
        bar.appendChild(l); bar.appendChild(rr); w.appendChild(bar); b.appendChild(w);
      });
    } else {
      if (!x && !dm.err) b.appendChild(h('p', 'halves lt-note', 'Loading…'));
      else if (!x || !x.lu) b.appendChild(h('p', 'halves lt-note', dm.err || 'Line-ups are usually published about an hour before kick-off.'));
      else {
        var g = h('div', 'md-lu');
        [['h', m.home], ['a', m.away]].forEach(function (z) {
          var side = x.lu[z[0]]; var c = h('div'); c.appendChild(h('h5', '', z[1] + (side.f ? ' · ' + side.f : '')));
          var ol = h('ol'); side.xi.forEach(function (p) { var li = h('li'); li.appendChild(h('b', '', p.no == null ? '' : p.no)); li.appendChild(document.createTextNode(p.n)); ol.appendChild(li); }); c.appendChild(ol);
          if (side.sub && side.sub.length) { c.appendChild(h('h5', '', 'Substitutes')); var o2 = h('ol'); side.sub.forEach(function (p) { var li = h('li'); li.appendChild(h('b', '', p.no == null ? '' : p.no)); li.appendChild(document.createTextNode(p.n)); o2.appendChild(li); }); c.appendChild(o2); }
          if (side.co) c.appendChild(h('div', 'md-sub', 'Coach: ' + side.co)); g.appendChild(c);
        }); b.appendChild(g);
      }
    }
    var act = h('div', 'md-act');
    var fb = h('button', 'ls-f', isFM(m.id) ? '★ Following this match' : '☆ Follow this match'); fb.type = 'button'; fb.setAttribute('aria-pressed', isFM(m.id) ? 'true' : 'false');
    fb.onclick = function () { toggle(store.fm, m.id); render(); mdDraw(); }; act.appendChild(fb);
    [[m.hid, m.home], [m.aid, m.away]].forEach(function (t) {
      if (!t[0]) return; var tb = h('button', 'ls-f', (isFT(t[0]) ? '★ Following ' : '☆ Follow ') + t[1]); tb.type = 'button'; tb.setAttribute('aria-pressed', isFT(t[0]) ? 'true' : 'false');
      tb.onclick = function () { toggle(store.ft, t[0]); render(); mdDraw(); }; act.appendChild(tb);
    });
    if (!/friendl|cup|copa|coupe|pokal|qualif|play-?off|trophy|\bu-?\d\d|nations|super ?cup/i.test(m.ln)) act.appendChild(tbBtn(m.lg, m.ln, m.home, m.away, 'ls-f'));
    b.appendChild(act);
  }
  var HOME = ['England', 'Spain', 'Germany', 'Italy', 'France', 'Scotland', 'Netherlands', 'Portugal'];
  function renderSide(data) {
    var by = {};
    data.forEach(function (m) { var c = by[m.cn] = by[m.cn] || { n: 0, live: 0 }; c.n++; if (isLive(m)) c.live++; });
    var names = Object.keys(by).filter(function (n) { return n !== 'World'; });
    names.sort(function (a, b) { var ia = HOME.indexOf(a), ib = HOME.indexOf(b); if (ia > -1 || ib > -1) return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib); return a.localeCompare(b); });
    var top = data.filter(function (m) { return PRIORITY.indexOf(m.lg) > -1; });
    var entries = [{ key: null, label: 'All matches', n: data.length, live: data.filter(isLive).length }];
    if (top.length) entries.push({ key: '__top', label: 'Top leagues', n: top.length, live: top.filter(isLive).length });
    if (by['World']) entries.push({ key: 'World', label: 'International', n: by['World'].n, live: by['World'].live });
    names.forEach(function (n) { entries.push({ key: n, label: n, n: by[n].n, live: by[n].live }); });
    var side = root.querySelector('.ls-side'); side.textContent = '';
    side.appendChild(h('h4', '', 'Countries'));
    entries.forEach(function (e) {
      var b = h('button', 'ls-c'); b.type = 'button'; b.setAttribute('aria-pressed', st.country === e.key ? 'true' : 'false');
      b.appendChild(h('span', '', e.label));
      b.appendChild(h('span', e.live ? 'lsl' : 'n', e.live ? e.live + ' live' : e.n));
      b.onclick = function () { st.country = e.key; render(); };
      side.appendChild(b);
    });
    var sel = root.querySelector('.ls-sel'); sel.textContent = '';
    entries.forEach(function (e) {
      var o = h('option', '', e.label + ' (' + e.n + (e.live ? ', ' + e.live + ' live' : '') + ')'); o.value = e.key === null ? '' : e.key;
      if (st.country === e.key) o.selected = true; sel.appendChild(o);
    });
    sel.onchange = function () { st.country = sel.value === '' ? null : sel.value; render(); };
  }
  function render() {
    var data = st.data || [];
    var nLive = data.filter(isLive).length, nFin = data.filter(function (m) { return DONE[m.st]; }).length;
    var nSoon = data.filter(function (m) { return !isLive(m) && !DONE[m.st] && !OFF[m.st]; }).length;
    var nFav = data.filter(function (m) { return isFav(m.lg); }).length;
    var nFol = data.filter(isFol).length;
    var days = root.querySelector('.ls-days'); days.textContent = '';
    [[-1, 'Yesterday'], [0, 'Today'], [1, 'Tomorrow']].forEach(function (d) {
      var v = shift(d[0]); var b = h('button', 'ls-day', d[1]);
      b.type = 'button'; b.setAttribute('aria-pressed', st.date === v ? 'true' : 'false');
      b.onclick = function () { st.date = v; st.data = null; st.open = {}; load(); render(); }; days.appendChild(b);
    });
    var inQuick = [shift(-1), shift(0), shift(1)].indexOf(st.date) > -1;
    var cal = h('label', 'ls-day ls-cal');
    cal.setAttribute('aria-pressed', inQuick ? 'false' : 'true');
    cal.appendChild(h('span', '', '\uD83D\uDCC5 ' + (inQuick ? 'Date' : new Date(st.date + 'T12:00:00').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }))));
    var inp = document.createElement('input'); inp.type = 'date'; inp.value = st.date; inp.min = shift(-3); inp.max = shift(7);
    inp.setAttribute('aria-label', 'Pick a date');
    inp.onchange = function () { if (!inp.value) return; st.date = inp.value; st.data = null; st.open = {}; load(); render(); };
    inp.onclick = function () { try { inp.showPicker(); } catch (e) {} };
    cal.appendChild(inp); days.appendChild(cal);
    var fl = root.querySelector('.ls-fl'); fl.textContent = '';
    [['all', 'All', data.length], ['live', 'Live', nLive], ['soon', 'Upcoming', nSoon], ['fin', 'Finished', nFin], ['fol', '★ Following', nFol], ['fav', '★ My leagues', nFav]].forEach(function (f) {
      var b = h('button', 'ls-f', f[1]); var c = h('b', '', f[2]); b.appendChild(c); b.type = 'button';
      b.setAttribute('aria-pressed', st.filter === f[0] ? 'true' : 'false'); b.onclick = function () { st.filter = f[0]; render(); }; fl.appendChild(b);
    });
    renderSide(data);
    var box = root.querySelector('.ls-list'); box.textContent = '';
    if (st.data === null) { box.appendChild(h('div', 'ls-empty', st.err || 'Loading scores…')); return; }
    var all = filtered();
    var fol = all.filter(isFol).sort(function (a, b) { return (isLive(b) - isLive(a)) || a.ko.localeCompare(b.ko); });
    var gs = groups(all.filter(function (m) { return !isFol(m); }));
    if (fol.length) {
      var fc = h('div', 'ls-lg ls-fol'); var fh = h('div', 'ls-lgh'); fh.appendChild(h('span', '', '\u2605 Following'));
      fh.appendChild(h('span', 'n', fol.length)); fc.appendChild(fh);
      fol.forEach(function (m) { fc.appendChild(row(m, true)); }); box.appendChild(fc);
    }
    if (!gs.length && !fol.length) {
      var hasFol = store.ft.length || store.fm.length;
      box.appendChild(h('div', 'ls-empty', st.filter === 'live' ? 'No matches in play right now.' : st.filter === 'fav' ? 'Tap the star next to a league to keep it here.'
        : st.filter === 'fol' ? (hasFol ? 'None of the teams or matches you follow are on this day.' : 'Tap the \u2606 next to a team to follow it. Its matches are pinned to the top.') : 'No matches found.'));
    }
    gs.forEach(function (g) {
      var card = h('div', 'ls-lg'); var hd = h('div', 'ls-lgh');
      var star = h('button', 'ls-star', isFav(g.lg) ? '★' : '☆'); star.type = 'button'; star.title = 'Keep this league at the top';
      star.onclick = function (e) { e.stopPropagation(); var i = store.fav.indexOf(g.lg); if (i > -1) store.fav.splice(i, 1); else store.fav.push(g.lg); save(); render(); };
      hd.appendChild(star);
      var llg = logo('leagues', g.lg, 22); if (llg) hd.appendChild(llg);
      hd.appendChild(h('span', '', g.ln)); if (g.cf) { var fl = new Image(); fl.alt = ''; fl.width = 16; fl.height = 12; fl.className = 'ls-flag'; fl.referrerPolicy = 'no-referrer'; fl.src = g.cf; fl.onerror = function () { fl.remove(); }; hd.appendChild(fl); }
      hd.appendChild(h('span', 'cn', g.cn));
      var cnt = h('span', 'n', g.ms.length);
      if (!/friendl|cup|copa|coupe|pokal|qualif|play-?off|trophy|\bu-?\d\d|nations|super ?cup/i.test(g.ln)) { var tb = tbBtn(g.lg, g.ln, '', '', 'lt-btn ls-tbh'); tb.style.marginLeft = 'auto'; hd.appendChild(tb); cnt.style.marginLeft = '0'; }
      hd.appendChild(cnt);
      var shut = !!store.shut[g.lg] && !st.q;
      hd.onclick = function () { if (store.shut[g.lg]) delete store.shut[g.lg]; else store.shut[g.lg] = 1; save(); render(); };
      card.appendChild(hd);
      if (!shut) g.ms.forEach(function (m) { card.appendChild(row(m)); });
      box.appendChild(card);
    });
  }
  var busy = false;
  function load() {
    if (busy) return; busy = true;
    var d = st.date;
    fetch(CFG.url + (CFG.url.indexOf('?') > -1 ? '&' : '?') + 'scope=world&date=' + d, { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.json() : Promise.reject(); })
      .then(function (j) { busy = false; if (d !== st.date) return load(); if (j.error) { st.err = 'Scores are catching their breath. Trying again shortly.'; if (!st.data) st.data = null; } else { st.data = j.matches || []; st.err = ''; } render(); tbDraw(); })
      .catch(function () { busy = false; if (!st.data) st.err = 'Could not load scores. Trying again shortly.'; render(); });
  }
  root.querySelector('.ls-q').addEventListener('input', function (e) { st.q = e.target.value; render(); });
  setInterval(function () { if (!document.hidden && st.date === today) load(); if (dm && document.body.contains(dm.o) && isLive(curM())) mdFetch(); }, 30000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) load(); });
  render(); load();
})();
</script>
"""


def scores_body(url, picks, tables=None):
    cfg = {"tables": tables or {}, "url": url, "picks": {k: {"pk": v["pk"], "h": v["h"], "a": v["a"], "hp": v["hp"], "dp": v["dp"], "ap": v["ap"]} for k, v in picks.items()}}
    html = """
<section class="ls" id="ls">
  <div class="ls-head"><h2>Live scores</h2><a href="../live/">Live pressure &rarr;</a></div>
  <div class="ls-days" role="group" aria-label="Day"></div>
  <div class="ls-tools"><div class="ls-fl" style="display:flex;gap:6px;flex-wrap:wrap"></div>
    <input class="ls-q" type="search" placeholder="Search team, league or country" aria-label="Search matches"></div>
  <select class="ls-sel" aria-label="Country"></select>
  <div class="ls-grid"><nav class="ls-side" aria-label="Countries"></nav><div class="ls-list" aria-live="polite"></div></div>
  <p class="ls-note">Scores from every league in the world, updated about every 30 seconds. Tap a match row to see its goals and cards, \u2606 a team to follow it, or Stats for live match statistics. Times are UK time.</p>
</section>"""
    return CSS + html + JS.replace("__CFG__", json.dumps(cfg).replace("</", "<\\/"))

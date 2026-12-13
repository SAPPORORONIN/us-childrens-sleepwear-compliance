(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  // 与玩具手册同在 sappororonin.github.io 域名下，localStorage 共用，所以键名必须不同
  var KEY = 'sleepkb-tasks-v1', UIKEY = 'sleepkb-ui-v1';
  var S = load(KEY);
  var UI = load(UIKEY);
  function load(k) { try { return JSON.parse(localStorage.getItem(k) || '{}') || {}; } catch (e) { return {}; } }
  function store(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } }
  function save() { store(KEY, S); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function txt(e) { return e.textContent.replace(/\s+/g, ' ').trim(); }

  // ---------- 标出 💡 / ❓ 所在的段落、列表项、表格行
  var BLK = 'tr,li,p,blockquote,h1,h2,h3,h4,pre';
  $$('.st-idea').forEach(function (e) { var b = e.closest(BLK); if (b) b.classList.add('has-idea'); });
  $$('.st-q').forEach(function (e) { var b = e.closest(BLK); if (b) b.classList.add('has-q'); });
  [['hl-idea', '#hl-idea'], ['hl-q', '#hl-q']].forEach(function (p) {
    var cb = $(p[1]);
    cb.checked = !!UI[p[0]];
    document.body.classList.toggle(p[0], cb.checked);
    cb.addEventListener('change', function () {
      UI[p[0]] = cb.checked; store(UIKEY, UI);
      document.body.classList.toggle(p[0], cb.checked);
    });
  });

  // ---------- 章节切换
  function route() {
    var h = decodeURIComponent(location.hash.slice(1)) || 'c-home';
    var el = document.getElementById(h) || document.getElementById('c-home');
    var chap = el.classList.contains('chap') ? el : el.closest('.chap');
    if (!chap) { chap = document.getElementById('c-home'); el = chap; }
    hideResults();
    $$('.chap.active').forEach(function (c) { if (c !== chap) c.classList.remove('active'); });
    chap.classList.add('active');
    $$('.nc').forEach(function (n) {
      var on = n.dataset.key === chap.dataset.key;
      n.classList.toggle('active', on);
      if (!on) n.classList.remove('fold');
    });
    var nc = $('.nc.active > .nt'); if (nc) nc.scrollIntoView({ block: 'nearest' });
    if (el === chap) { window.scrollTo(0, 0); }
    else {
      el.scrollIntoView({ block: 'start' });
      el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
    }
    document.title = chap.dataset.title + ' · 美国儿童睡衣合规手册';
    document.body.classList.remove('navopen');
  }
  window.addEventListener('hashchange', route);
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest('a[href^="#"]');
    if (a && a.getAttribute('href') === location.hash) { ev.preventDefault(); route(); }
  });
  $('#navbtn').addEventListener('click', function () { document.body.classList.toggle('navopen'); });

  // ---------- 左侧导航：双击章节大标题，收起 / 展开它下面的小标题
  var navEl = $('#nav');
  navEl.addEventListener('mousedown', function (ev) { if (ev.detail > 1 && ev.target.closest('.nt')) ev.preventDefault(); });
  navEl.addEventListener('dblclick', function (ev) {
    var t = ev.target.closest('.nt'); if (!t) return;
    ev.preventDefault();
    if (window.getSelection) getSelection().removeAllRanges();
    t.parentNode.classList.toggle('fold');
  });
  $('#printbtn').addEventListener('click', function () { window.print(); });

  // ---------- 搜索
  var IDX = null, results = $('#results'), qbox = $('#q'), timer = null;
  function ownText(e) {
    if (e.tagName === 'LI' && e.querySelector('ul,ol')) {
      var c = e.cloneNode(true); $$('ul,ol', c).forEach(function (x) { x.remove(); }); return txt(c);
    }
    return txt(e);
  }
  function buildIdx() {
    IDX = [];
    $$('.chap').forEach(function (c) {
      $$('h1,h2,h3,h4,p,li,tr,pre', c).forEach(function (e) {
        if (e.tagName === 'LI' && $$(':scope > p', e).length) return;
                var t = ownText(e);
        if (t) IDX.push({ e: e, c: c, t: t, low: t.toLowerCase() });
      });
    });
  }
  function hideResults() { results.hidden = true; document.body.classList.remove('searching'); }
  var n = 0;
  function doSearch() {
    var q = qbox.value.trim().toLowerCase();
    if (q.length < 2) { hideResults(); return; }
    if (!IDX) buildIdx();
    var terms = q.split(/\s+/).filter(Boolean);
    var hits = IDX.filter(function (x) { return terms.every(function (t) { return x.low.indexOf(t) >= 0; }); });
    var shown = hits.slice(0, 200);
    var re = new RegExp('(' + terms.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'gi');
    var h = '<p><b>“' + esc(qbox.value.trim()) + '”：找到 ' + hits.length + ' 处</b>' + (hits.length > 200 ? '（只显示前 200 处，可加关键词缩小范围）' : '') + '　<a href="#" id="closeres">关闭</a></p>';
    shown.forEach(function (x) {
      if (!x.e.id) x.e.id = 'sx' + (++n);
      var i = x.low.indexOf(terms[0]);
      var s = Math.max(0, i - 50), snip = (s > 0 ? '…' : '') + x.t.slice(s, s + 180) + (x.t.length > s + 180 ? '…' : '');
      h += '<a class="r" href="#' + x.e.id + '"><div class="rc">' + esc(x.c.dataset.title) + '</div><div>' + esc(snip).replace(re, '<mark>$1</mark>') + '</div></a>';
    });
    results.innerHTML = h;
    results.hidden = false;
    document.body.classList.add('searching');
    window.scrollTo(0, 0);
    $('#closeres').addEventListener('click', function (ev) { ev.preventDefault(); qbox.value = ''; hideResults(); });
  }
  qbox.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(doSearch, 200); });
  qbox.addEventListener('focus', function () { if (qbox.value.trim().length >= 2) doSearch(); });
  qbox.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') { qbox.value = ''; hideResults(); } });

  // ---------- 任务清单（所有章节）：勾选状态只存在本机浏览器
  S.tasks = S.tasks || {};
  $$('input.tk').forEach(function (cb) {
    var li = cb.closest('li'), chap = cb.closest('.chap');
    var k = chap.dataset.key + '|' + ownText(li).slice(0, 80);
    cb.dataset.k = k;
    if (k in S.tasks) cb.checked = S.tasks[k];
    cb.addEventListener('change', function () { S.tasks[k] = cb.checked; save(); });
  });

  // ---------- 引用块按首个标记着色
  $$('blockquote').forEach(function (b) {
    var s = $('.st', b); if (!s) return;
    var first = b.textContent.trim().slice(0, 3);
    if (first.indexOf(s.textContent) < 0) return;
    var m = { 'st-idea': 'bq-idea', 'st-warn': 'bq-warn', 'st-star': 'bq-star', 'st-q': 'bq-q' };
    for (var k in m) if (s.classList.contains(k)) b.classList.add(m[k]);
  });

  // ---------- 阅读进度、当前小节、回到顶部
  var prog = $('#prog'), totop = $('#totop'), ticking = false;
  function onScroll() {
    ticking = false;
    var h = document.documentElement.scrollHeight - innerHeight;
    prog.style.width = (h > 0 ? Math.min(100, scrollY / h * 100) : 0) + '%';
    totop.hidden = scrollY < 900;
    var chap = $('.chap.active'); if (!chap || document.body.classList.contains('searching')) return;
    var nc = $('.nc.active'); if (!nc) return;
    var links = $$('.nh', nc), cur = null;
    for (var i = 0; i < links.length; i++) {
      var t = document.getElementById(links[i].getAttribute('href').slice(1));
      if (t && t.getBoundingClientRect().top < 150) cur = links[i]; else if (t) break;
    }
    links.forEach(function (l) { l.classList.toggle('cur', l === cur); });
  }
  addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  totop.addEventListener('click', function () { scrollTo({ top: 0, behavior: 'smooth' }); });
  addEventListener('keydown', function (ev) {
    if (ev.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { ev.preventDefault(); qbox.focus(); qbox.select(); }
  });
  addEventListener('hashchange', function () { setTimeout(onScroll, 50); });

  route();
  onScroll();
})();

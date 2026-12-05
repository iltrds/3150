/* Shared helpers for the CIS*3150 study site.
   Each page sets <body data-unit="m1"> (or m2); the course home has no unit. */
(function () {
  var LETTERS = ['A', 'B', 'C', 'D', 'E', 'F', 'G'];
  var UNIT_PAGES = [['index.html', 'Overview'], ['guide.html', 'Study guide'], ['cards.html', 'Flashcards'], ['quiz.html', 'Quizzes'], ['exam.html', 'Practice exam']];
  var UNITS = {
    // Midterm 1 keeps the original storage prefix so earlier progress carries over.
    m1: { id: 'm1', name: 'Midterm 1', date: new Date(2026, 9, 8), prefix: 'cis3150:', pages: UNIT_PAGES,
          foot: 'Midterm 1 was written Thu Oct 8, 2026. Based on Sipser, <i>Introduction to the Theory of Computation</i>, the course lecture slides, the Oct 6 practice test and questions from the midterm itself.' },
    m2: { id: 'm2', name: 'Midterm 2', date: new Date(2026, 10, 12, 10), prefix: 'cis3150:m2:', pages: UNIT_PAGES,
          foot: 'Midterm 2 was written Thu Nov 12, 2026 (32 MCQs, 36 marks, 75 minutes). Based on Sipser §2.1–2.2, 3.1, 4.2 and 5.2, Aho §2.4, the course lecture slides and lecture videos, and the Oct 27 and Nov 10 class exercises.' },
    f: { id: 'f', name: 'Final exam', date: new Date(2026, 11, 8), prefix: 'cis3150:f:', pages: UNIT_PAGES,
          foot: 'The final is Tuesday, December 8, 2026. Cumulative: both midterms’ question banks plus the Dec 1 review lecture, L21 (logical theories) and L25 (NP reductions).' }
  };
  var unitId = (document.body && document.body.getAttribute('data-unit')) || '';
  var UNIT = UNITS[unitId] || null;

  function makeStore(prefix) {
    return {
      get: function (k, d) { try { var v = localStorage.getItem(prefix + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
      set: function (k, v) { try { localStorage.setItem(prefix + k, JSON.stringify(v)); } catch (e) {} },
      del: function (k) { try { localStorage.removeItem(prefix + k); } catch (e) {} }
    };
  }
  var gstore = makeStore('cis3150:');              // site-wide settings (theme)
  var store = makeStore(UNIT ? UNIT.prefix : 'cis3150:');
  function storeFor(id) { return makeStore(UNITS[id].prefix); }
  var EXAM_DATE = UNIT && UNIT.date;

  function el(tag, attrs, html) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === 'class') e.className = attrs[k];
      else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== false && attrs[k] != null) e.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    });
    if (html != null) e.innerHTML = html;
    return e;
  }

  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }

  function fmtTime(sec) {
    sec = Math.max(0, Math.round(sec));
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ':' + (s < 10 ? '0' : '') + s;
  }

  function daysUntil(date) {
    if (!date) return null;
    var now = new Date(); var today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    return Math.round((date - today) / 86400000);
  }
  function daysUntilExam() { return daysUntil(EXAM_DATE); }

  function countdownText(date, name) {
    var d = daysUntil(date || EXAM_DATE); name = name || (UNIT ? UNIT.name : 'The exam');
    if (d == null) return 'Date to be announced';
    if (d > 1) return '<strong>' + d + ' days</strong> to go';
    if (d === 1) return '<strong>Tomorrow</strong>';
    if (d === 0) return '<strong>Today</strong>, good luck';
    return name + ' has been written';
  }

  /* ---------- theme ---------- */
  function applyTheme(t) {
    if (t) document.documentElement.setAttribute('data-theme', t);
    else document.documentElement.removeAttribute('data-theme');
  }
  applyTheme(gstore.get('theme', null));
  function currentTheme() {
    var t = document.documentElement.getAttribute('data-theme');
    if (t) return t;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  /* ---------- header / footer ---------- */
  function buildChrome() {
    var here = (location.pathname.split('/').pop() || 'index.html');
    var head = document.getElementById('site-head');
    if (head) {
      head.className = 'site-head';
      var pages = UNIT ? UNIT.pages : [['f/index.html', 'Final'], ['m1/index.html', 'Midterm 1'], ['m2/index.html', 'Midterm 2']];
      var nav = pages.map(function (p) {
        return '<a href="' + p[0] + '"' + (UNIT && p[0] === here ? ' aria-current="page"' : '') + '>' + p[1] + '</a>';
      }).join('');
      if (UNIT) nav = '<a class="nav-home" href="../index.html">All units</a>' + nav;
      head.innerHTML = '<div class="wrap"><a class="brand" href="' + (UNIT ? '../index.html' : 'index.html') + '"><b>CIS*3150</b><span>' + (UNIT ? UNIT.name : 'Theory of Computation') + '</span></a>' +
        '<button class="nav-toggle" aria-expanded="false" aria-controls="main-nav">Menu</button>' +
        '<nav class="nav" id="main-nav" aria-label="Main">' + nav + '</nav>' +
        '<button class="theme-btn" type="button" aria-label="Switch between light and dark theme" title="Light / dark"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 1.5a6.5 6.5 0 0 1 0 13z" fill="currentColor"/></svg></button></div>';
      head.querySelector('.theme-btn').addEventListener('click', function () {
        var next = currentTheme() === 'dark' ? 'light' : 'dark';
        applyTheme(next); gstore.set('theme', next);
      });
      var tog = head.querySelector('.nav-toggle'), navEl = head.querySelector('.nav');
      tog.addEventListener('click', function () {
        var open = navEl.classList.toggle('open'); tog.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    }
    var foot = document.getElementById('site-foot');
    if (foot) {
      foot.className = 'site-foot';
      foot.innerHTML = '<div class="wrap">Unofficial study site for CIS*3150 Theory of Computation. ' + (UNIT ? UNIT.foot + ' ' : '') + 'Progress is saved in this browser only.</div>';
    }
  }

  /* ---------- toast ---------- */
  var toastEl, toastTimer;
  function toast(msg, kind, ms) {
    if (!toastEl) { toastEl = el('div', { class: 'toast', role: 'status', 'aria-live': 'assertive' }); document.body.appendChild(toastEl); }
    toastEl.className = 'toast ' + (kind || '');
    toastEl.textContent = msg;
    requestAnimationFrame(function () { toastEl.classList.add('show'); });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, ms || 3200);
  }

  /* ---------- questions ---------- */
  // The real midterm mostly uses five choices (a)–(e). Give every older four-choice question a fixed fifth
  // option, "None of the above", as the prof often does. Questions with fixed choices (keep) stay as written.
  var BY_ID = {};
  (window.QB || []).forEach(function (q) {
    if (!q.keep && q.c.length === 4 && !q.c.some(function (c) { return /^(none|both \()/i.test(c); })) { q.c = q.c.concat(['None of the above']); q.lastFixed = true; }
    BY_ID[q.id] = q;
  });
  // Prepare a question instance with a (possibly shuffled) choice order.
  function instance(q) {
    var order = q.c.map(function (_, i) { return i; });
    if (q.keep) return { id: q.id, order: order };
    if (q.lastFixed) { var last = order.pop(); order = shuffle(order); order.push(last); }
    else order = shuffle(order);
    return { id: q.id, order: order };
  }
  function byId(id) { return BY_ID[id] || null; }
  // Keep questions that share a setup next to each other (in their original order), at the first one's position.
  function arrange(list) {
    var out = [], placed = {};
    list.forEach(function (q) {
      if (!q.g) { out.push(q); return; }
      if (placed[q.g]) return;
      placed[q.g] = true;
      QB.forEach(function (o) { if (o.g === q.g && list.indexOf(o) >= 0) out.push(o); });
    });
    return out;
  }

  /* Render a question card.
     opts: { inst, number, total, selected (display index or null), reveal (bool), onSelect(displayIndex), showMeta } */
  function renderQuestion(opts) {
    var q = byId(opts.inst.id), order = opts.inst.order;
    var card = el('article', { class: 'qcard', 'aria-labelledby': 'qtext-' + q.id });
    var meta = '<span>Question ' + opts.number + (opts.total ? ' of ' + opts.total : '') + '</span>';
    if (opts.showMeta !== false) {
      meta += '<span class="tag">' + TOPICS[q.t].short + '</span><span class="tag">' + q.s + '</span>';
      if (q.src === 'lecture') meta += '<span class="tag lecture">From lecture</span>';
      if (q.rev) meta += '<span class="tag lecture">Review lecture</span>';
      if (UNIT && UNIT.id === 'f' && (q.unit === 'm1' || q.unit === 'm2')) meta += '<span class="tag">' + (q.unit === 'm1' ? 'Midterm 1' : 'Midterm 2') + ' bank</span>';
      if (q.pt) meta += '<span class="tag practice">Practice test Q' + q.pt + '</span>';
      if (q.mt) meta += '<span class="tag practice">Midterm 1 Q' + q.mt + '</span>';
      if (q.ex) meta += '<span class="tag practice">Class exercise ' + (q.exd || 'Oct 27') + (typeof q.ex === 'number' ? ' Q' + q.ex : '') + '</span>';
      else if (q.exv) meta += '<span class="tag">Class-exercise style</span>';
    }
    card.appendChild(el('div', { class: 'qmeta' }, meta));
    if (q.g && window.GROUPS && GROUPS[q.g]) {
      card.appendChild(el('div', { class: 'stem' }, '<p class="stem-label">' + (opts.groupLabel || 'Shared setup') + '</p>' + GROUPS[q.g]));
    }
    card.appendChild(el('div', { class: 'qtext', id: 'qtext-' + q.id }, q.q));
    var list = el('ul', { class: 'choices', role: 'list' });
    // Struck-out choices (process of elimination) live on the instance, so a saved exam keeps them.
    var struck = opts.inst.struck = (opts.inst.struck || []).filter(function (d) { return d !== opts.selected; });
    order.forEach(function (orig, di) {
      var cls = 'choice', isStruck = !opts.reveal && struck.indexOf(di) >= 0;
      if (opts.selected === di) cls += ' is-filled';
      if (isStruck) cls += ' is-struck';
      if (opts.reveal) {
        if (orig === q.a) cls += ' is-correct';
        else if (opts.selected === di) cls += ' is-wrong';
      }
      var b = el('button', { class: cls, type: 'button', 'aria-pressed': opts.selected === di ? 'true' : 'false', disabled: opts.reveal ? true : false },
        '<span class="bubble" aria-hidden="true">' + LETTERS[di] + '</span><span><span class="sr-only">' + LETTERS[di] + '. </span>' + q.c[orig] + '</span>');
      if (!opts.reveal && opts.onSelect) b.addEventListener('click', function () {
        var k = struck.indexOf(di); if (k >= 0) struck.splice(k, 1); // choosing a struck option un-strikes it
        opts.onSelect(di);
      });
      var li = el('li', { class: 'choice-row' }); li.appendChild(b);
      if (!opts.reveal) {
        var sb = el('button', { class: 'strike', type: 'button', 'data-di': di, 'aria-pressed': isStruck ? 'true' : 'false',
          'aria-label': (isStruck ? 'Restore' : 'Cross out') + ' choice ' + LETTERS[di], title: 'Cross out (Shift+' + LETTERS[di] + ')' },
          '<span class="strike-ico" aria-hidden="true">abc</span>');
        sb.addEventListener('click', function () {
          var k = struck.indexOf(di), on = k < 0;
          if (on) struck.push(di); else struck.splice(k, 1);
          b.classList.toggle('is-struck', on);
          sb.setAttribute('aria-pressed', on ? 'true' : 'false');
          sb.setAttribute('aria-label', (on ? 'Restore' : 'Cross out') + ' choice ' + LETTERS[di]);
          if (opts.onStrike) opts.onStrike();
        });
        li.appendChild(sb);
      }
      list.appendChild(li);
    });
    card.appendChild(list);
    if (opts.reveal) {
      var ok = opts.selected != null && order[opts.selected] === q.a;
      var correctLetter = LETTERS[order.indexOf(q.a)];
      var head = opts.selected == null ? 'Not answered — the answer is ' + correctLetter + '.' : ok ? 'Correct.' : 'Not quite — the answer is ' + correctLetter + '.';
      card.appendChild(el('div', { class: 'feedback ' + (ok ? 'ok' : 'no'), role: 'status' }, '<b>' + head + '</b>' + q.x));
    }
    return card;
  }

  window.addEventListener('keydown', function (e) {
    if (!e.shiftKey || e.metaKey || e.ctrlKey || e.altKey) return;
    var t = e.target; if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT')) return;
    var m = /^(?:Key([A-G])|Digit([1-7]))$/.exec(e.code || ''); if (!m) return;
    var di = m[1] ? m[1].charCodeAt(0) - 65 : Number(m[2]) - 1;
    var btn = document.querySelector('.qcard .strike[data-di="' + di + '"]');
    if (!btn) return;
    e.preventDefault(); e.stopImmediatePropagation(); btn.click();
  }, true);

  function isCorrect(inst, selected) { var q = byId(inst.id); return selected != null && inst.order[selected] === q.a; }

  // Keyboard: A-D / 1-4 to choose.
  function choiceKey(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return -1;
    var t = e.target; if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT')) return -1;
    var k = e.key.toLowerCase();
    var i = 'abcde'.indexOf(k); if (i >= 0 && k.length === 1) return i;
    i = '1234567'.indexOf(k); if (i >= 0 && k.length === 1) return i; // F is the exam's flag key, so choices past E are keyed by number only
    return -1;
  }

  window.App = {
    store: store, storeFor: storeFor, unit: UNIT, units: UNITS, el: el, shuffle: shuffle, fmtTime: fmtTime, toast: toast,
    daysUntil: daysUntil, daysUntilExam: daysUntilExam, countdownText: countdownText, EXAM_DATE: EXAM_DATE,
    instance: instance, byId: byId, arrange: arrange, renderQuestion: renderQuestion, isCorrect: isCorrect,
    choiceKey: choiceKey, LETTERS: LETTERS
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', buildChrome); else buildChrome();
})();

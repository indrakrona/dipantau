document.documentElement.classList.add('js');
// Confirm before destructive actions (forms with data-confirm).
document.addEventListener('submit', function (e) {
  var msg = e.target.getAttribute('data-confirm');
  if (msg && !window.confirm(msg)) e.preventDefault();
});

// Show the right hint for the chosen alert channel.
document.addEventListener('change', function (e) {
  if (e.target.name !== 'channel') return;
  document.querySelectorAll('[data-channel]').forEach(function (el) {
    el.hidden = el.getAttribute('data-channel') !== e.target.value;
  });
});

// Copy buttons (account number, amount) and the print button on invoices.
document.addEventListener('click', function (e) {
  var btn = e.target.closest('[data-copy]');
  if (btn) {
    var done = function () { var old = btn.textContent; btn.textContent = btn.getAttribute('data-copied') || '✓'; setTimeout(function () { btn.textContent = old; }, 1500); };
    if (navigator.clipboard) navigator.clipboard.writeText(btn.getAttribute('data-copy')).then(done);
    return;
  }
  if (e.target.closest('[data-print]')) window.print();
});

// Show the chosen receipt's file name.
document.addEventListener('change', function (e) {
  if (e.target.type !== 'file') return;
  var out = document.getElementById(e.target.id + '-name');
  if (out) out.textContent = e.target.files[0] ? e.target.files[0].name : '';
});

// ---------- Article editor (admin): two languages, Markdown, media library ----------
var csrfToken = function () { var el = document.getElementById('csrf') || document.querySelector('input[name="csrf"]'); return el ? el.value : ''; };
var uploadImages = function (files, done) {
  var fd = new FormData(); fd.append('csrf', csrfToken());
  Array.prototype.forEach.call(files, function (f) { fd.append('files', f); });
  fetch('/app/admin/media/upload', { method: 'POST', credentials: 'same-origin', headers: { 'X-Requested-With': 'fetch' }, body: fd })
    .then(function (r) { return r.json(); }).then(done).catch(function () { done({ error: '!' }); });
};

// Media picker dialog (article editor).
window.mediaPicker = (function () {
  var dlg = document.getElementById('media-picker');
  if (!dlg || !dlg.showModal) return null;
  var grid = dlg.querySelector('[data-mp-grid]'), more = dlg.querySelector('[data-mp-more]');
  var search = dlg.querySelector('[data-mp-search]'), status = dlg.querySelector('[data-mp-status]'), hint = status.textContent;
  var mode = 'body', page = 1, onPick = function () {}, timer;
  var tile = function (m) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'mp-tile'; b.setAttribute('role', 'option');
    var img = document.createElement('img'); img.src = m.thumb; img.alt = m.alt_id || m.alt_en || ''; img.loading = 'lazy';
    var cap = document.createElement('span'); cap.textContent = m.title || m.name;
    var dim = document.createElement('small'); dim.textContent = m.width + '×' + m.height + ' · ' + m.size;
    b.appendChild(img); b.appendChild(cap); b.appendChild(dim);
    b.addEventListener('click', function () { dlg.close(); onPick(mode, m); });
    return b;
  };
  var load = function (reset) {
    if (reset) { page = 1; grid.textContent = ''; }
    fetch('/app/admin/media.json?page=' + page + '&q=' + encodeURIComponent(search.value), { credentials: 'same-origin' })
      .then(function (r) { return r.json(); }).then(function (d) {
        d.items.forEach(function (m) { grid.appendChild(tile(m)); });
        more.hidden = !d.more;
        status.textContent = grid.children.length ? hint : dlg.getAttribute('data-empty');
      });
  };
  more.addEventListener('click', function () { page += 1; load(false); });
  search.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { load(true); }, 250); });
  dlg.querySelector('[data-mp-close]').addEventListener('click', function () { dlg.close(); });
  dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  var up = dlg.querySelector('[data-mp-upload]');
  up.addEventListener('change', function () {
    if (!up.files.length) return;
    status.textContent = '…';
    uploadImages(up.files, function (d) {
      up.value = '';
      if (d.items && d.items.length) {
        d.items.slice().reverse().forEach(function (m) { grid.insertBefore(tile(m), grid.firstChild); });
        status.textContent = hint;
        if (d.items.length === 1) { dlg.close(); onPick(mode, d.items[0]); }
      } else status.textContent = dlg.getAttribute('data-error');
    });
  });
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-media-open]');
    if (!b) return;
    mode = b.getAttribute('data-media-open');
    dlg.showModal(); search.value = ''; load(true); search.focus();
  });
  return { bind: function (fn) { onPick = fn; } };
})();

(function () {
  var form = document.getElementById('article-form');
  if (!form) return;
  var slug = form.querySelector('[data-slug-target]');
  var slugify = function (s) {
    return s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80);
  };
  var titleOf = function (L) { return form.querySelector('[data-title="' + L + '"]'); };
  var panes = form.querySelectorAll('[data-lang-pane]');
  var activeLang = 'id';

  // language tabs
  var tabs = form.querySelectorAll('[data-lang-tab]');
  var showLang = function (L) {
    activeLang = L;
    tabs.forEach(function (t) { t.setAttribute('aria-selected', t.getAttribute('data-lang-tab') === L ? 'true' : 'false'); });
    panes.forEach(function (p) { p.hidden = p.getAttribute('data-lang-pane') !== L; });
  };
  form.classList.add('js-tabs');
  tabs.forEach(function (t) {
    t.addEventListener('click', function () { showLang(t.getAttribute('data-lang-tab')); });
    if (t.getAttribute('aria-selected') === 'true') activeLang = t.getAttribute('data-lang-tab');
  });
  showLang(activeLang);
  var markState = function (L) {
    var st = form.querySelector('[data-lang-state="' + L + '"]'), on = !!titleOf(L).value.trim();
    st.classList.toggle('on', on); st.textContent = st.getAttribute(on ? 'data-on' : 'data-off');
  };

  // slug + search-result previews per language
  var syncSerp = function () {
    panes.forEach(function (p) {
      var L = p.getAttribute('data-lang-pane');
      p.querySelector('[data-serp-title]').textContent = (p.querySelector('[data-seo-title]').value || titleOf(L).value || '…').slice(0, 70);
      p.querySelector('[data-serp-desc]').textContent = (p.querySelector('[data-seo-desc]').value || p.querySelector('[data-excerpt]').value || '').slice(0, 170);
      p.querySelector('[data-serp-slug]').textContent = slug.value || '…';
    });
  };
  ['id', 'en'].forEach(function (L) {
    titleOf(L).addEventListener('input', function () {
      var src = titleOf('id').value || titleOf('en').value;
      if (!slug.getAttribute('data-locked') && !slug.dataset.touched) slug.value = slugify(src);
      markState(L); syncSerp();
    });
  });
  slug.addEventListener('input', function () { slug.dataset.touched = '1'; syncSerp(); });
  form.addEventListener('input', function (e) { if (e.target.matches('[data-seo-title],[data-seo-desc],[data-excerpt]')) syncSerp(); });

  // Markdown editors (one per language)
  var lastBody = null;
  form.querySelectorAll('[data-md-editor]').forEach(function (ed) {
    var body = ed.querySelector('[data-md-input]'), preview = ed.querySelector('[data-md-preview]');
    var used = false;
    body.addEventListener('focus', function () { lastBody = body; used = true; });
    var insert = function (before, after) {
      after = after || '';
      if (!used) { body.setSelectionRange(body.value.length, body.value.length); used = true; }  // never used: add at the end
      var s = body.selectionStart, e = body.selectionEnd, sel = body.value.slice(s, e);
      body.setRangeText(before + sel + after, s, e, 'end');
      body.focus();
      if (!sel) body.setSelectionRange(s + before.length, s + before.length);
    };
    body._insert = insert;
    ed.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-md],[data-md-wrap],[data-md-link],[data-md-tab],[data-copy-from-id]');
      if (!b) return;
      if (b.hasAttribute('data-md')) {
        var s = body.selectionStart, lineStart = body.value.lastIndexOf('\n', s - 1) + 1;
        body.setRangeText(b.getAttribute('data-md'), lineStart, lineStart, 'end'); body.focus();
      } else if (b.hasAttribute('data-md-wrap')) {
        insert(b.getAttribute('data-md-wrap'), b.getAttribute('data-md-wrap'));
      } else if (b.hasAttribute('data-md-link')) {
        insert('[', '](https://)');
      } else if (b.hasAttribute('data-copy-from-id')) {
        var src = form.querySelector('#body');
        if (!src.value.trim()) return;
        if (body.value.trim() && !window.confirm(b.getAttribute('data-confirm-text'))) return;
        body.value = src.value; body.focus();
      } else if (b.hasAttribute('data-md-tab')) {
        var show = b.getAttribute('data-md-tab') === 'preview';
        ed.querySelectorAll('[data-md-tab]').forEach(function (t) { t.setAttribute('aria-selected', t === b ? 'true' : 'false'); });
        body.hidden = show; preview.hidden = !show;
        if (show) {
          preview.textContent = '…';
          fetch('/app/admin/articles/preview', { method: 'POST', credentials: 'same-origin',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: 'csrf=' + encodeURIComponent(csrfToken()) + '&body=' + encodeURIComponent(body.value) })
            .then(function (r) { return r.json(); }).then(function (d) { preview.innerHTML = d.html; });
        }
      }
    });
    var up = ed.querySelector('[data-md-upload]');
    up.addEventListener('change', function () {
      if (!up.files.length) return;
      var label = up.parentNode; label.classList.remove('err'); label.classList.add('busy');
      uploadImages(up.files, function (d) {
        label.classList.remove('busy'); up.value = '';
        if (d.items && d.items.length) d.items.forEach(function (m) { insert('\n![' + (m.title || '').replace(/[\[\]]/g, '') + '](' + m.url + ')\n'); });
        else { label.setAttribute('data-error', d.error || ''); label.classList.add('err'); }
      });
    });
  });

  // cover image
  var coverUrl = form.querySelector('[data-cover-url]'), coverImg = form.querySelector('[data-cover-img]');
  var coverEmpty = form.querySelector('[data-cover-empty]'), coverClear = form.querySelector('[data-cover-clear]');
  var setCover = function (m) {
    coverUrl.value = m ? m.url : '';
    coverImg.hidden = !m; coverEmpty.hidden = !!m; coverClear.hidden = !m;
    if (m) {
      coverImg.src = m.thumb || m.url;
      [['id', 'alt_id'], ['en', 'alt_en']].forEach(function (x) {
        var f = form.querySelector('[data-cover-alt="' + x[0] + '"]');
        if (f && !f.value && m[x[1]]) f.value = m[x[1]];
      });
    }
  };
  coverClear.addEventListener('click', function () { setCover(null); });

  // media picker
  window.mediaPicker && window.mediaPicker.bind(function (mode, m) {
    if (mode === 'cover') { setCover(m); return; }
    var body = form.querySelector('[data-lang-pane="' + activeLang + '"] [data-md-input]');
    var alt = (activeLang === 'en' ? m.alt_en : m.alt_id) || m.title || '';
    body._insert('\n![' + alt.replace(/[\[\]]/g, '') + '](' + m.url + ')\n');
  });
})();

// Media library page: upload as soon as files are chosen or dropped.
(function () {
  var dz = document.querySelector('[data-dropzone]');
  if (!dz) return;
  var input = dz.querySelector('[data-dz-input]');
  input.addEventListener('change', function () { if (input.files.length) { dz.classList.add('busy'); dz.submit(); } });
  ['dragenter', 'dragover'].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.add('over'); }); });
  ['dragleave', 'drop'].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.remove('over'); }); });
  dz.addEventListener('drop', function (e) {
    if (!e.dataTransfer.files.length) return;
    input.files = e.dataTransfer.files; dz.classList.add('busy'); dz.submit();
  });
})();

// Character counters for SEO fields: [data-count] (and data-ideal for the recommended length).
document.querySelectorAll('[data-count]').forEach(function (el) {
  var out = document.createElement('span'); out.className = 'hint count';
  el.parentNode.appendChild(out);
  var ideal = parseInt(el.getAttribute('data-ideal') || '0', 10);
  var upd = function () {
    var n = el.value.length; out.textContent = n + (ideal ? ' / ' + ideal : '');
    out.classList.toggle('over', ideal && n > ideal);
  };
  el.addEventListener('input', upd); upd();
});

// Home hero: sweep the ECG trace like a heart monitor (left to right, fading tail, gap ahead of the pen).
(function () {
  var svg = document.querySelector('[data-ecg]');
  if (!svg || !svg.getBBox) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var path = svg.querySelector('[data-ecg-path]'), a = svg.querySelector('[data-ecg-a]'), b = svg.querySelector('[data-ecg-b]');
  var head = svg.querySelector('[data-ecg-head]');
  var W = svg.viewBox.baseVal.width, SPEED = 250;  // user units per second (~65 beats a minute)
  // y of the trace for every x (sampled once)
  var ys = new Float32Array(W + 1), len = path.getTotalLength(), last = 0;
  for (var l = 0; l <= len; l += 1.5) {
    var p = path.getPointAtLength(l), xi = Math.round(p.x);
    for (var k = last; k <= xi && k <= W; k++) ys[k] = p.y;
    last = Math.max(last, xi);
  }
  for (var r = last; r <= W; r++) ys[r] = ys[last];
  // Sweep only across the part of the trace that is on screen (narrow screens show less of it).
  var span = W;
  var measure = function () {
    var w = svg.clientWidth, h = svg.clientHeight; if (!w || !h) return;
    var scale = Math.max(w / W, h / svg.viewBox.baseVal.height);
    span = Math.max(200, Math.min(W, Math.round(w / scale)));
    a.setAttribute('width', span); b.setAttribute('width', span);
  };
  measure(); window.addEventListener('resize', measure);
  var visible = true, t0 = null, prevY = 120;
  if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { visible = e[0].isIntersecting; }).observe(svg);
  svg.classList.add('live');
  var frame = function (ts) {
    requestAnimationFrame(frame);
    if (!visible) { t0 = null; return; }
    if (t0 === null) t0 = ts - (frame.x || 0) / SPEED * 1000;
    var x = ((ts - t0) / 1000 * SPEED) % span; frame.x = x;
    a.setAttribute('transform', 'translate(' + (x - span).toFixed(1) + ' 0)');
    b.setAttribute('transform', 'translate(' + x.toFixed(1) + ' 0)');
    var y = ys[Math.min(W, Math.round(x))];
    head.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ')');
    if (y < 85 && prevY >= 85) { svg.classList.remove('beat'); void svg.getBBox(); svg.classList.add('beat'); }  // R peak: flash
    prevY = y;
  };
  requestAnimationFrame(frame);
})();

// Cookie banner and settings. Forms post to /consent (works without JS); with JS it happens in place.
// Analytics (GA4) and marketing (Meta Pixel, Google Ads) scripts load only after consent for that category.
(function () {
  var banner = document.querySelector('[data-cookie-banner]'), dlg = document.querySelector('[data-cookie-dialog]');
  if (!dlg) return;
  var readConsent = function () {
    var m = document.cookie.match(/(?:^|;\s*)consent=v(\d+)\.a([01])\.m([01])/);
    return m ? { v: +m[1], analytics: m[2] === '1', marketing: m[3] === '1' } : null;
  };
  var loaded = {};
  var loadScript = function (src) { var s = document.createElement('script'); s.async = true; s.src = src; document.head.appendChild(s); };
  var applyTracking = function () {
    var c = readConsent(); if (!c || c.v !== +dlg.getAttribute('data-version')) return;
    var ga = dlg.getAttribute('data-ga'), px = dlg.getAttribute('data-px');
    if (ga && c.analytics && !loaded.ga) {
      loaded.ga = true;
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      window.gtag('js', new Date()); window.gtag('config', ga, { anonymize_ip: true });
      // conversion events queued by the server (sign-up, trial, first site live, payment)
      try {
        JSON.parse(dlg.getAttribute('data-ga-events') || '[]').forEach(function (e) { window.gtag('event', e.name, e.params || {}); });
      } catch (err) { /* ignore malformed */ }
      loadScript('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(ga));
    }
    if (px && c.marketing && !loaded.px) {
      loaded.px = true;
      var f = window.fbq = function () { f.callMethod ? f.callMethod.apply(f, arguments) : f.queue.push(arguments); };
      if (!window._fbq) window._fbq = f;
      f.push = f; f.loaded = true; f.version = '2.0'; f.queue = [];
      f('init', px); f('track', 'PageView');
      // conversion events queued by the server (sign-up, trial, first site, payment): same event id as the Conversions API
      try {
        JSON.parse(dlg.getAttribute('data-px-events') || '[]').forEach(function (e) {
          f(e.custom ? 'trackCustom' : 'track', e.name, e.params || {}, { eventID: e.id });
        });
      } catch (err) { /* ignore malformed */ }
      loadScript('https://connect.facebook.net/en_US/fbevents.js');
    }
    // Google Ads: keeps the ad click id on the public site; reports sign-ups from the dashboard's queued events
    var aw = dlg.getAttribute('data-aw');
    if (aw && c.marketing && !loaded.aw) {
      loaded.aw = true;
      var awId = aw.split('/')[0];
      if (!window.gtag) {
        window.dataLayer = window.dataLayer || [];
        window.gtag = function () { window.dataLayer.push(arguments); };
        window.gtag('js', new Date());
      }
      window.gtag('config', awId);
      try {
        JSON.parse(dlg.getAttribute('data-px-events') || '[]').forEach(function (e) {
          if (e.name === 'CompleteRegistration') window.gtag('event', 'conversion', { send_to: aw, transaction_id: e.id });
        });
      } catch (err) { /* ignore malformed */ }
      if (!loaded.ga) loadScript('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(awId));
    }
  };
  var open = function () { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', ''); };
  var close = function () { if (dlg.close) dlg.close(); else dlg.removeAttribute('open'); };
  document.addEventListener('click', function (e) {
    if (e.target.closest('[data-cookie-settings]')) { e.preventDefault(); open(); }
    if (e.target.closest('[data-cookie-close]')) close();
  });
  dlg.addEventListener('click', function (e) { if (e.target === dlg) close(); });
  document.querySelectorAll('[data-consent-form]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      var btn = e.submitter; if (!btn) return;
      e.preventDefault();
      var body = { choice: btn.value };
      if (btn.value === 'custom') {
        body.analytics = !!dlg.querySelector('input[name="analytics"]:checked');
        body.marketing = !!dlg.querySelector('input[name="marketing"]:checked');
      }
      fetch('/consent', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var c = readConsent();
          dlg.querySelectorAll('input[type="checkbox"][name]').forEach(function (i) { if (!i.disabled && c) i.checked = !!c[i.name]; });
          if (banner) banner.hidden = true;
          close(); applyTracking();
          if (c && ((!c.analytics && loaded.ga) || (!c.marketing && loaded.px))) location.reload();  // withdrawn: unload scripts
        })
        .catch(function () { form.submit(); });
    });
  });
  applyTracking();
})();

// Top-right pop-overs (notifications, profile): one open at a time; close on outside click or Escape.
(function () {
  var pops = [].slice.call(document.querySelectorAll('details[data-pop]'));
  if (!pops.length) return;
  pops.forEach(function (p) { p.addEventListener('toggle', function () { if (p.open) pops.forEach(function (o) { if (o !== p) o.open = false; }); }); });
  document.addEventListener('click', function (e) { pops.forEach(function (p) { if (p.open && !p.contains(e.target)) p.open = false; }); });
  document.addEventListener('keydown', function (e) { if (e.key !== 'Escape') return; pops.forEach(function (p) { if (p.open) { p.open = false; p.querySelector('summary').focus(); } }); });
})();

// Websites table: instant search and status filter (the URL keeps them, so the 60s refresh and sort links do too).
(function () {
  var f = document.querySelector('[data-site-filter]');
  if (!f) return;
  var q = f.querySelector('input[name=q]'), rows = [].slice.call(document.querySelectorAll('.sites-table tr[data-row]'));
  var none = document.querySelector('[data-no-match]'), divider = document.querySelector('.sites-table .pin-divider');
  var line = document.querySelector('[data-count-line]'), total = rows.length, base = line ? line.getAttribute('data-base') : null;
  var status = function () { var c = f.querySelector('input[name=status]:checked'); return c ? c.value : 'all'; };
  var apply = function () {
    var term = q.value.trim().toLowerCase(), st = status(), shown = 0, pinned = 0, normal = 0;
    rows.forEach(function (r) {
      var ok = (!term || r.getAttribute('data-search').indexOf(term) !== -1) &&
        (st === 'all' || (st === 'critical' && r.getAttribute('data-critical') === '1') ||
         (st === 'paused' && r.getAttribute('data-paused') === '1') || r.getAttribute('data-state') === st);
      r.hidden = !ok;
      if (ok) { shown++; if (r.getAttribute('data-critical') === '1') pinned++; else normal++; }
    });
    if (none) none.hidden = shown > 0;
    if (divider) divider.hidden = !(pinned && normal);
    var p = new URLSearchParams(location.search);
    if (term) p.set('q', q.value.trim()); else p.delete('q');
    if (st !== 'all') p.set('status', st); else p.delete('status');
    var url = location.pathname + (p.toString() ? '?' + p.toString() : '') + location.hash;
    history.replaceState(null, '', url);
    document.querySelectorAll('.sites-table th.sortable a').forEach(function (a) {
      var u = new URL(a.href, location.href);
      if (term) u.searchParams.set('q', q.value.trim()); else u.searchParams.delete('q');
      u.searchParams.set('status', st);
      a.href = u.pathname + u.search + u.hash;
    });
    if (line) {
      var tpl = (term || st !== 'all') ? line.getAttribute('data-shown') : line.getAttribute('data-total');
      if (tpl) line.firstChild.nodeValue = tpl.replace('{n}', shown).replace('{total}', total);
    }
  };
  var timer;
  q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(apply, 120); });
  f.addEventListener('change', apply);
  f.addEventListener('submit', function (e) { e.preventDefault(); apply(); });
  // Don't let the auto-refresh wipe a search that is being typed.
  var meta = document.querySelector('meta[http-equiv=refresh]');
  q.addEventListener('focus', function () { if (meta) { meta.remove(); meta = null; setTimeout(function () { location.reload(); }, 60000); } });
})();

// Use cases megamenu: hover opens on desktop, click/keyboard everywhere, Escape and outside click close.
(function () {
  var menus = document.querySelectorAll('[data-mega]');
  if (!menus.length) return;
  var desktop = window.matchMedia('(min-width: 901px) and (hover: hover)');
  menus.forEach(function (d) {
    var sum = d.querySelector('summary'), timer;
    var sync = function () { sum.setAttribute('aria-expanded', d.open ? 'true' : 'false'); };
    sync();
    d.addEventListener('toggle', function () { sync(); if (d.open) menus.forEach(function (o) { if (o !== d) o.open = false; }); });
    d.addEventListener('mouseenter', function () { if (!desktop.matches) return; clearTimeout(timer); d.open = true; });
    d.addEventListener('mouseleave', function () { if (!desktop.matches) return; timer = setTimeout(function () { d.open = false; }, 180); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && d.open) { d.open = false; sum.focus(); } });
    document.addEventListener('click', function (e) { if (d.open && !d.contains(e.target)) d.open = false; });
    d.addEventListener('focusout', function (e) { if (desktop.matches && d.open && !d.contains(e.relatedTarget)) d.open = false; });
  });
})();

// Mobile sort dropdown for the websites list (the column headers are hidden on phones).
(function () {
  var sel = document.querySelector('[data-msort]');
  if (!sel) return;
  sel.addEventListener('change', function () {
    var parts = sel.value.split(':'), p = new URLSearchParams(location.search);
    p.set('sort', parts[0]); p.set('dir', parts[1]);
    location.href = location.pathname + '?' + p.toString() + '#sites';
  });
})();

// Mobile "More" sheet: close on Escape, on a tap outside, or when a link inside is followed.
(function () {
  var d = document.querySelector('[data-sheet]');
  if (!d) return;
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && d.open) d.open = false; });
  document.addEventListener('click', function (e) { if (d.open && !d.querySelector('.sheet').contains(e.target) && !d.querySelector('summary').contains(e.target)) d.open = false; });
  d.addEventListener('toggle', function () { document.documentElement.classList.toggle('sheet-open', d.open); });
})();

// Phones: data tables without their own card layout become stacked cards (labels taken from the header row).
(function () {
  var tables = document.querySelectorAll('table.data:not(.cards), .prose table, .legal-body table, table.inv-lines');
  [].forEach.call(tables, function (t) {
    if (t.closest('[data-no-cards]')) return;
    var heads = [].map.call(t.querySelectorAll('thead th'), function (th) { return th.textContent.trim(); });
    if (!heads.length) return;
    [].forEach.call(t.querySelectorAll('tbody tr'), function (tr) {
      [].forEach.call(tr.children, function (td, i) { if (!td.hasAttribute('data-label') && heads[i] !== undefined) td.setAttribute('data-label', heads[i]); });
    });
    t.classList.add('auto-cards');
  });
})();

// Reset password: show/hide both fields, and say whether the two entries match.
document.querySelectorAll("form[data-pw-match]").forEach(function (f) {
  var a = f.querySelector("#password"), b = f.querySelector("#password2"), out = f.querySelector(".fp-match"), show = f.querySelector("[data-pw-show]");
  if (show) show.addEventListener("change", function () { a.type = b.type = show.checked ? "text" : "password"; });
  function check() {
    if (!b.value) { out.textContent = ""; out.className = "hint fp-match"; b.setCustomValidity(""); return; }
    var ok = a.value === b.value;
    out.textContent = ok ? out.dataset.ok : out.dataset.bad;
    out.className = "hint fp-match " + (ok ? "ok" : "bad");
    b.setCustomValidity(ok ? "" : out.dataset.bad);
  }
  a.addEventListener("input", check); b.addEventListener("input", check);
});

// Row action menus inside scrolling tables: float the menu above everything, next to its button.
(function () {
  var menus = [].slice.call(document.querySelectorAll('details[data-float]'));
  if (!menus.length) return;
  function place(d) {
    var pop = d.querySelector('.pop'), r = d.querySelector('summary').getBoundingClientRect();
    var vw = window.innerWidth, vh = window.innerHeight, gap = 6, edge = 8;
    pop.style.maxHeight = 'none';
    if (vw < 900) {  // phones: a sheet above the bottom tab bar, easy to reach with a thumb
      var bar = document.querySelector('.mtab'), bh = bar && bar.offsetParent !== null ? bar.offsetHeight : 0;
      pop.classList.add('sheet'); pop.classList.remove('up');
      pop.style.left = edge + 'px'; pop.style.top = 'auto'; pop.style.bottom = (bh + edge) + 'px';
      pop.style.maxHeight = (vh - bh - 2 * edge - 40) + 'px';
      return;
    }
    pop.classList.remove('sheet'); pop.style.bottom = 'auto';
    var w = pop.offsetWidth, h = pop.offsetHeight;
    var below = vh - r.bottom - gap - edge, above = r.top - gap - edge;
    // Open downward unless there is clearly more room above; scroll inside the menu if it is still too tall.
    var up = h > below && above > below;
    var room = up ? above : below;
    if (h > room) pop.style.maxHeight = room + 'px';
    var top = up ? r.top - gap - Math.min(h, room) : r.bottom + gap;
    var left = Math.min(Math.max(edge, r.right - w), vw - w - edge);
    pop.classList.toggle('up', up);
    pop.style.left = left + 'px'; pop.style.top = top + 'px';
  }
  window.dpPlace = place;
  menus.forEach(function (d) {
    d.addEventListener('toggle', function () {
      var cell = d.closest('td, th');
      if (cell) cell.classList.toggle('menu-open', d.open);
      if (d.open) place(d);
    });
    d.addEventListener('click', function (e) { if (e.target === d) d.open = false; });  // tap on the dimmed backdrop (phones)
  });
  function close() { menus.forEach(function (d) { if (d.open) d.open = false; }); }
  window.addEventListener('resize', close);
  document.addEventListener('scroll', function (e) { if (!(e.target.closest && e.target.closest('.pop'))) close(); }, true);
})();

// Filter bars: apply a select as soon as it changes.
document.querySelectorAll('form[data-autosubmit]').forEach(function (f) {
  // Leave empty fields out of the address so filtered links stay short and shareable.
  f.addEventListener('submit', function () { [].forEach.call(f.elements, function (el) { if (el.name && !el.value) el.disabled = true; }); });
  [].forEach.call(f.querySelectorAll('select'), function (s) { s.addEventListener('change', function () { f.requestSubmit ? f.requestSubmit() : f.submit(); }); });
});
document.querySelectorAll('[data-open-add]').forEach(function (a) {
  a.addEventListener('click', function () { var d = document.getElementById('add-user'); if (d) { d.open = true; } });
});

// Overview: tick websites, then act on them together (reports, check now, pause, resume).
(function () {
  var all = document.querySelector('[data-sel-all]'), menu = document.querySelector('[data-bulk]');
  if (!all || !menu) return;
  var boxes = [].slice.call(document.querySelectorAll('.sites-table input[data-sel]'));
  var count = menu.querySelector('[data-bulk-n]'), title = menu.querySelector('[data-bulk-title]');
  var names = menu.querySelector('[data-bulk-names]'), body = menu.querySelector('[data-bulk-body]');
  var noneTitle = title.textContent, noneText = names.textContent;
  var refresh = document.querySelector('meta[http-equiv=refresh]');
  function chosen() { return boxes.filter(function (b) { return b.checked; }); }
  function update() {
    var sel = chosen(), n = sel.length, ids = sel.map(function (b) { return b.value; }).join(',');
    boxes.forEach(function (b) { b.closest('tr').classList.toggle('is-sel', b.checked); });
    var visible = boxes.filter(function (b) { return !b.closest('tr').hidden; });
    var on = visible.filter(function (b) { return b.checked; }).length;
    all.checked = visible.length > 0 && on === visible.length;
    all.indeterminate = on > 0 && on < visible.length;
    count.hidden = !n; count.textContent = n;
    menu.classList.toggle('has-sel', n > 0);
    body.hidden = !n;
    if (!n) { title.textContent = noneTitle; names.textContent = noneText; }
    else {
      title.textContent = n === 1 ? title.getAttribute('data-one') : title.getAttribute('data-many').replace('{n}', n);
      var list = sel.map(function (b) { return b.getAttribute('data-name'); });
      names.textContent = list.slice(0, 3).join(', ') + (list.length > 3 ? ' +' + (list.length - 3) : '');
    }
    if (n && refresh) { refresh.remove(); refresh = null; }  // don't lose the selection to the auto-refresh
    // A period is offered when at least one chosen website was already being watched before it ended.
    var first = sel.map(function (b) { return b.getAttribute('data-first'); }).sort()[0] || '';
    menu.querySelectorAll('[data-rm-kind]').forEach(function (it) {
      var ok = first && first < it.getAttribute('data-end');
      it.querySelector('.rm-on').hidden = !ok; it.querySelector('.rm-off').hidden = !!ok;
      it.querySelectorAll('a[data-href]').forEach(function (a) { a.href = a.getAttribute('data-href') + '?sites=' + ids; });
    });
    menu.querySelectorAll('[data-rm-sites]').forEach(function (i) { i.value = ids; });
    menu.querySelectorAll('[data-bulk-ids]').forEach(function (i) { i.value = ids; });
    menu.querySelectorAll('.rm-form input[type=date]').forEach(function (i) {
      i.min = first;
      if (i.name === 'from' && first && (!i.value || i.value < first)) {
        var d = new Date(i.max); d.setDate(d.getDate() - 6);
        var wk = d.toISOString().slice(0, 10); i.value = wk < first ? first : wk;
      }
      if (i.name === 'until' && !i.value) i.value = i.max;
    });
  }
  boxes.forEach(function (b) { b.addEventListener('change', update); });
  all.addEventListener('change', function () {
    boxes.forEach(function (b) { if (!b.closest('tr').hidden) b.checked = all.checked; });
    update();
  });
  menu.querySelector('[data-bulk-clear]').addEventListener('click', function () {
    boxes.forEach(function (b) { b.checked = false; }); update(); menu.open = false;
  });
  update();
})();

// Report menus: check the date range before asking for it, and close the menu once a download starts.
document.querySelectorAll('[data-rm-form]').forEach(function (f) {
  var err = f.querySelector('[data-rm-err]');
  f.addEventListener('submit', function (e) {
    var a = f.elements.from.value, b = f.elements.until.value;
    var days = (new Date(b) - new Date(a)) / 864e5 + 1;
    var msg = !a || !b || a > b ? err.getAttribute('data-bad') : days > 366 ? err.getAttribute('data-long') : '';
    err.textContent = msg;
    if (msg) { e.preventDefault(); return; }
    var d = f.closest('details[data-float]'); setTimeout(function () { if (d) d.open = false; }, 300);
  });
  f.addEventListener('input', function () { err.textContent = ''; });
});
document.querySelectorAll('.rm-pop a[download]').forEach(function (a) {
  a.addEventListener('click', function () { var d = a.closest('details[data-float]'); setTimeout(function () { if (d) d.open = false; }, 200); });
});

// Opening the date range makes the menu taller: place it again so it stays on screen.
document.querySelectorAll('.rm-custom').forEach(function (c) {
  c.addEventListener('toggle', function () {
    var d = c.closest('details[data-float]');
    if (!d || !d.open || !window.dpPlace) return;
    window.dpPlace(d);
    if (c.open) { var pop = d.querySelector('.pop'); pop.scrollTop = pop.scrollHeight; var f = c.querySelector('input[type=date]'); if (f) f.focus({ preventScroll: true }); }
  });
});

// Sidebar (and phone "More" sheet) affiliate card: can be hidden for 30 days (per browser).
(function () {
  var cards = [].slice.call(document.querySelectorAll('[data-aff-dismissable]'));
  if (!cards.length) return;
  var KEY = 'dp_aff_hidden_until';
  function hideAll() { cards.forEach(function (c) { c.hidden = true; }); }
  try { if (+localStorage.getItem(KEY) > Date.now()) { hideAll(); return; } } catch (e) {}
  cards.forEach(function (b) {
    var x = b.querySelector('[data-aff-close]');
    if (x) x.addEventListener('click', function () {
      hideAll();
      try { localStorage.setItem(KEY, String(Date.now() + 30 * 864e5)); } catch (e) {}
    });
  });
})();

// Article videos: the YouTube player (privacy-enhanced domain) loads only when the reader presses play.
document.addEventListener('click', function (e) {
  var b = e.target.closest('.yt-play');
  if (!b) return;
  var box = b.closest('[data-yt]');
  var id = box && box.getAttribute('data-yt');
  if (!id || !/^[A-Za-z0-9_-]{11}$/.test(id)) return;
  var f = document.createElement('iframe');
  f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0';
  f.title = box.getAttribute('data-yt-title') || 'YouTube';
  f.allow = 'accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture';
  f.allowFullscreen = true;
  f.referrerPolicy = 'strict-origin-when-cross-origin';
  box.innerHTML = '';
  box.appendChild(f);
  box.classList.add('playing');
});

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

// ---------- Article editor (admin) ----------
(function () {
  var form = document.getElementById('article-form');
  if (!form) return;
  var csrf = document.getElementById('csrf').value;
  var title = form.querySelector('[data-slug-source]'), slug = form.querySelector('[data-slug-target]');
  var body = form.querySelector('[data-md-input]'), preview = form.querySelector('[data-md-preview]');
  var slugify = function (s) {
    return s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80);
  };
  var serpTitle = form.querySelector('[data-serp-title]'), serpDesc = form.querySelector('[data-serp-desc]'), serpSlug = form.querySelector('[data-serp-slug]');
  var seoTitle = form.querySelector('#seo_title'), seoDesc = form.querySelector('#seo_desc'), excerpt = form.querySelector('#excerpt');
  var syncSerp = function () {
    serpTitle.textContent = (seoTitle.value || title.value || '…').slice(0, 70);
    serpDesc.textContent = (seoDesc.value || excerpt.value || '').slice(0, 170);
    serpSlug.textContent = slug.value || '…';
  };
  title.addEventListener('input', function () { if (!slug.getAttribute('data-locked') && !slug.dataset.touched) slug.value = slugify(title.value); syncSerp(); });
  slug.addEventListener('input', function () { slug.dataset.touched = '1'; syncSerp(); });
  [seoTitle, seoDesc, excerpt].forEach(function (el) { el.addEventListener('input', syncSerp); });

  var insert = function (before, after) {
    after = after || '';
    var s = body.selectionStart, e = body.selectionEnd, sel = body.value.slice(s, e);
    body.setRangeText(before + sel + after, s, e, 'end');
    body.focus();
    if (!sel) body.setSelectionRange(s + before.length, s + before.length);
  };
  form.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-md],[data-md-wrap],[data-md-link],[data-md-tab]');
    if (!b) return;
    if (b.hasAttribute('data-md')) {
      var s = body.selectionStart, lineStart = body.value.lastIndexOf('\n', s - 1) + 1;
      body.setRangeText(b.getAttribute('data-md'), lineStart, lineStart, 'end'); body.focus();
    } else if (b.hasAttribute('data-md-wrap')) {
      insert(b.getAttribute('data-md-wrap'), b.getAttribute('data-md-wrap'));
    } else if (b.hasAttribute('data-md-link')) {
      insert('[', '](https://)');
    } else if (b.hasAttribute('data-md-tab')) {
      var show = b.getAttribute('data-md-tab') === 'preview';
      form.querySelectorAll('[data-md-tab]').forEach(function (t) { t.setAttribute('aria-selected', t === b ? 'true' : 'false'); });
      body.hidden = show; preview.hidden = !show;
      if (show) {
        preview.textContent = '…';
        fetch('/app/admin/articles/preview', { method: 'POST', credentials: 'same-origin',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: 'csrf=' + encodeURIComponent(csrf) + '&body=' + encodeURIComponent(body.value) })
          .then(function (r) { return r.json(); }).then(function (d) { preview.innerHTML = d.html; });
      }
    }
  });
  var up = form.querySelector('[data-md-upload]');
  up.addEventListener('change', function () {
    var f = up.files[0]; if (!f) return;
    var fd = new FormData(); fd.append('csrf', csrf); fd.append('alt', f.name.replace(/\.[^.]+$/, '')); fd.append('file', f);
    var label = up.parentNode; label.classList.remove('err');
    label.classList.add('busy');
    fetch('/app/admin/media', { method: 'POST', credentials: 'same-origin', body: fd })
      .then(function (r) { return r.json(); })
      .then(function (d) { label.classList.remove('busy'); up.value = ''; if (d.markdown) insert('\n' + d.markdown + '\n'); else { label.setAttribute('data-error', d.error); label.classList.add('err'); } });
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

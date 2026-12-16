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

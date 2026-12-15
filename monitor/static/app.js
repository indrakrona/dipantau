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

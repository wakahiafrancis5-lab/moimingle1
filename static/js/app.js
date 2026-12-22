// Floating hearts
(function () {
  var box = document.getElementById('hearts'); if (!box) return;
  var chars = ['♥', '♡', '💗', '💕'];
  for (var i = 0; i < 16; i++) {
    var s = document.createElement('span');
    s.textContent = chars[i % chars.length];
    s.style.left = Math.random() * 100 + '%';
    s.style.fontSize = (12 + Math.random() * 22) + 'px';
    s.style.animationDuration = (12 + Math.random() * 16) + 's';
    s.style.animationDelay = (-Math.random() * 20) + 's';
    box.appendChild(s);
  }
})();
// Dark mode toggle
(function () {
  var b = document.getElementById('themeBtn'); if (!b) return;
  function paint() { b.textContent = document.documentElement.dataset.theme === 'dark' ? '☀️' : '🌙'; }
  paint();
  b.addEventListener('click', function () {
    var dark = document.documentElement.dataset.theme !== 'dark';
    document.documentElement.dataset.theme = dark ? 'dark' : '';
    try { localStorage.theme = dark ? 'dark' : 'light'; } catch (e) {}
    paint();
  });
})();
// Auto-hide toasts
setTimeout(function () {
  document.querySelectorAll('.toast').forEach(function (t) { t.style.opacity = 0; setTimeout(function () { t.remove(); }, 500); });
}, 4500);

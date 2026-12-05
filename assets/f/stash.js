/* Final unit: after a midterm's question bank (and cards) load, set them aside so the next bank can load
   into the same globals. assets/f/final.js merges everything stashed here. */
(function () {
  var s = document.currentScript, id = s && s.getAttribute('data-unit');
  (window.__STASH = window.__STASH || []).push({ id: id, QB: window.QB, TOPICS: window.TOPICS, GROUPS: window.GROUPS, CARDS: window.CARDS });
  window.QB = []; window.GROUPS = {}; window.CARDS = undefined; window.TOPICS = undefined; window.EXAM_CONFIG = undefined;
})();

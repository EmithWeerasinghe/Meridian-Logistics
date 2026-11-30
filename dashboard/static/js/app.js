// Meridian dashboard — subtle, reduced-motion-aware interactions. No dependencies.
(function () {
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  ready(function () {
    // Time-of-day greeting (no personal data).
    var g = document.getElementById("greet");
    if (g) {
      var h = new Date().getHours();
      var part = h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
      g.textContent = part + ", operator";
    }

    // Progress bar: fill from 0 to its target so the increase animates.
    document.querySelectorAll("[data-bar]").forEach(function (el) {
      var target = Math.max(0, Math.min(100, parseInt(el.getAttribute("data-bar"), 10) || 0));
      if (reduce) { el.style.width = target + "%"; return; }
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { el.style.width = target + "%"; });
      });
    });

    // Completion ring: animate the stroke to 100%.
    document.querySelectorAll("[data-ring]").forEach(function (svg) {
      var fill = svg.querySelector(".fill");
      if (!fill) return;
      var c = 2 * Math.PI * 52;
      fill.style.strokeDasharray = c;
      fill.style.strokeDashoffset = reduce ? 0 : c;
      if (!reduce) {
        requestAnimationFrame(function () {
          requestAnimationFrame(function () { fill.style.strokeDashoffset = 0; });
        });
      }
    });

    // Auto-dismiss toasts.
    document.querySelectorAll(".flash").forEach(function (f) {
      setTimeout(function () {
        f.style.transition = "opacity .4s ease";
        f.style.opacity = "0";
        setTimeout(function () { f.remove(); }, 450);
      }, 4200);
    });
  });
})();

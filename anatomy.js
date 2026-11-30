/* Mellizo — "brain + body" animation in How we work.
   Data travels from a system (body) into the brain, the brain fires,
   and a signal travels back out to a limb, which then acts. */
(function () {
  var root = document.getElementById("anatomy");
  if (!root) return;
  var NS = "http://www.w3.org/2000/svg";
  var brain = root.querySelector(".ana-brain");
  var limbs = Array.prototype.slice.call(root.querySelectorAll(".limb"));
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var stacked = window.matchMedia ? matchMedia("(max-width: 1000px)") : { matches: false };

  if (reduce) { limbs.forEach(function (l) { l.classList.add("on"); }); return; }

  var svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "ana-svg");
  svg.setAttribute("aria-hidden", "true");
  root.appendChild(svg);
  var nerves = [];

  // One curved nerve from the brain's right edge to each limb's icon.
  function layout() {
    svg.innerHTML = "";
    nerves = [];
    if (stacked.matches) return;
    var r = root.getBoundingClientRect();
    var b = brain.getBoundingClientRect();
    svg.setAttribute("viewBox", "0 0 " + r.width + " " + r.height);
    var x0 = b.right - r.left, y0 = b.top - r.top + b.height / 2;
    limbs.forEach(function (l) {
      var ic = l.querySelector(".sic").getBoundingClientRect();
      var x1 = l.getBoundingClientRect().left - r.left, y1 = ic.top - r.top + ic.height / 2;
      var mx = (x0 + x1) / 2;
      var p = document.createElementNS(NS, "path");
      p.setAttribute("d", "M" + x0 + " " + y0 + " C" + mx + " " + y0 + " " + mx + " " + y1 + " " + x1 + " " + y1);
      p.setAttribute("class", "nerve");
      svg.appendChild(p);
      nerves.push(p);
    });
  }

  // Move a packet along a path; reverse = from limb to brain.
  function travel(path, reverse, cls, ms) {
    return new Promise(function (done) {
      if (!path) { setTimeout(done, ms); return; }
      var dot = document.createElementNS(NS, "circle");
      dot.setAttribute("r", cls === "in" ? 3 : 4.5);
      dot.setAttribute("class", "pk " + cls);
      svg.appendChild(dot);
      var len = path.getTotalLength(), t0 = null;
      function step(t) {
        if (t0 === null) t0 = t;
        var k = Math.min(1, (t - t0) / ms);
        var e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        var pt = path.getPointAtLength((reverse ? 1 - e : e) * len);
        dot.setAttribute("cx", pt.x); dot.setAttribute("cy", pt.y);
        if (k < 1) requestAnimationFrame(step); else { dot.remove(); done(); }
      }
      requestAnimationFrame(step);
    });
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  var i = 0, running = false, busy = false;
  function cycle() {
    var n = i % limbs.length, limb = limbs[n], nerve = nerves[n];
    i++;
    return travel(nerve, true, "in", 900)
      .then(function () {
        root.classList.remove("fire"); void root.offsetWidth; root.classList.add("fire");
        return wait(350);
      })
      .then(function () {
        if (nerve) nerve.classList.add("hot");
        return travel(nerve, false, "out", 800);
      })
      .then(function () {
        limbs.forEach(function (l) { l.classList.remove("on"); });
        limb.classList.add("on");
        return wait(1500);
      })
      .then(function () {
        if (nerve) nerve.classList.remove("hot");
        root.classList.remove("fire");
      });
  }
  function loop() {
    if (!running) { busy = false; return; }
    busy = true;
    cycle().then(loop);
  }

  layout();
  var rt;
  window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(layout, 150); });
  // Language switch changes text length, so re-measure.
  document.querySelectorAll("[data-set-lang]").forEach(function (b) { b.addEventListener("click", function () { setTimeout(layout, 0); }); });

  // Only animate while visible.
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (es) {
      var vis = es[0].isIntersecting;
      if (vis && !running) { running = true; layout(); if (!busy) loop(); }
      else if (!vis) running = false;
    }, { threshold: 0.2 }).observe(root);
  } else { running = true; loop(); }
})();

/* "Who owns the old Bell phone lines in each state" (Who Owns the Wires, part 6; Dec 9, 2026). Mounted on
   <div class="bm-mount" data-src="/assets/bell-map.json" data-map="/assets/us-map.json">. The data file is written by
   tools/make_bell_map.py: for each stop (a year when an owner changed), the company holding each state's former Bell
   local network, the boundaries between companies, where to put their names, the event and its sources; for each
   state, its full history. Shapes come from assets/us-map.json, the same file the state population map draws.
   Colors: gray for one of the seven 1984 companies before it merged with another, then one identity color per
   company family, kept across its names (SBC and AT&T; Bell Atlantic and Verizon; Qwest, CenturyLink and Lumen;
   FairPoint and Consolidated; Frontier). Identity only, never a judgment, and always paired with a name: on the map,
   in the key, on the small-state chips, in the readout and in the every-state table. Styles: .rb plus .bm in
   assets/site.css. */
(function () {
  var mount = document.querySelector(".bm-mount");
  if (!mount) return;
  var SVGNS = "http://www.w3.org/2000/svg";
  var SMALL = ["VT", "NH", "MA", "RI", "CT", "NJ", "DE", "MD", "DC"];
  var ORDER = ["att", "vz", "lu", "fr", "fp", "orig", "snet", "none"];
  var RENAMED = { "1995 sbc": 1, "2005 att": 1, "2020 lumen": 1 };
  var D = null, G = null, i = 0, ab = null, svg = null;

  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (text != null) n.textContent = text;
    return n;
  }
  function svgEl(tag, attrs) {
    var n = document.createElementNS(SVGNS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    return n;
  }
  function co(c) { return D.companies[c]; }
  function stop() { return D.stops[i]; }
  function ownerName(st) { return co(stop().owners[st]).name; }

  function history(st, year) {   /* "Bell Atlantic from 1984 · Verizon from 2000 · …": repeated names merged, renames said */
    var h = D.states[st].hist, items = [], seen = {}, cur = -1;
    h.forEach(function (e, j) {
      var n = co(e[1]).name, last = items[items.length - 1];
      if (last && last.n === n) { last.end = j; return; }
      items.push({ n: n, y: e[0], c: e[1], start: j, end: j });
    });
    h.forEach(function (e, j) { if (e[0] <= year) cur = j; });
    return items.map(function (it) {
      var t = it.n + (seen[it.n] ? " again" : "") + " from " + it.y + (RENAMED[it.y + " " + it.c] ? " (renamed)" : "");
      seen[it.n] = 1;
      return { t: t, on: cur >= it.start && cur <= it.end };
    });
  }

  function build(box) {
    box.appendChild(el("p", { class: "bm-h", id: "bm-h" }, "Who owns the old Bell phone lines in each state"));
    box.appendChild(el("p", { class: "bm-sub" }, "Each state is shaded by the company that owns most of its former Bell System local lines. " +
      "Other local phone companies serve parts of most states. Tap or click a state for its history."));
    var ctl = el("div", { class: "bm-ctl" });
    var prev = el("button", { type: "button", class: "rb-act bm-step", id: "bm-prev" }, "← Earlier");
    var range = el("input", { type: "range", id: "bm-yr", min: "0", max: String(D.stops.length - 1), step: "1", value: "0", "aria-label": "Year" });
    var next = el("button", { type: "button", class: "rb-act bm-step", id: "bm-next" }, "Later →");
    ctl.appendChild(prev); ctl.appendChild(range); ctl.appendChild(next);
    box.appendChild(ctl);
    var ends = el("div", { class: "bm-ends", "aria-hidden": "true" });
    ends.appendChild(el("span", {}, String(D.stops[0].year))); ends.appendChild(el("span", {}, String(D.stops[D.stops.length - 1].year)));
    box.appendChild(ends);
    var ev = el("p", { class: "bm-ev", id: "bm-ev", "aria-live": "polite" });
    box.appendChild(ev);

    svg = svgEl("svg", { viewBox: G.viewBox.join(" "), class: "bm-svg", id: "bm-svg", role: "img" });
    var defs = svgEl("defs", {}), pat = svgEl("pattern", { id: "bm-hatch", width: "7", height: "7", patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
    pat.appendChild(svgEl("rect", { width: "7", height: "7", class: "bm-hbg" }));
    pat.appendChild(svgEl("line", { x1: "0", y1: "0", x2: "0", y2: "7", class: "bm-hln" }));
    defs.appendChild(pat); svg.appendChild(defs);
    var g = svgEl("g", { "aria-hidden": "true" });
    Object.keys(G.states).forEach(function (k) {
      if (!D.states[k]) return;
      var p = svgEl("path", { d: G.states[k], "data-ab": k }), tt = svgEl("title", {});
      tt.textContent = D.states[k].name; p.appendChild(tt);
      g.appendChild(p);
    });
    svg.appendChild(g);
    svg.appendChild(svgEl("path", { class: "bm-bound", id: "bm-bound", d: "", "aria-hidden": "true" }));
    svg.appendChild(svgEl("path", { class: "bm-sel", id: "bm-sel", d: "", "aria-hidden": "true" }));
    svg.appendChild(svgEl("g", { class: "bm-labs", id: "bm-labs", "aria-hidden": "true" }));
    box.appendChild(svg);

    var sm = el("p", { class: "bm-small", id: "bm-small" });
    sm.appendChild(el("span", {}, "Small states:"));
    SMALL.forEach(function (k) {
      var b = el("button", { type: "button", class: "bm-chip", "data-ab": k, title: D.states[k].name }, k);   /* spoken "VT Vermont" (WCAG 2.5.3) */
      b.appendChild(el("span", { class: "sr-only" }, " " + D.states[k].name));
      sm.appendChild(b);
    });
    box.appendChild(sm);
    box.appendChild(el("div", { class: "bm-key", id: "bm-key", "aria-hidden": "true" }));
    box.appendChild(el("p", { class: "sr-only", id: "bm-keytxt" }));
    box.appendChild(el("div", { class: "bm-out", id: "bm-out" }));
    box.appendChild(el("p", { class: "bm-src", id: "bm-src" }));
    var det = el("details", { class: "bm-list" }), tb = el("table", { class: "rb-t" });
    det.appendChild(el("summary", { id: "bm-sum" }, "Every state"));
    tb.appendChild(el("caption", { class: "sr-only", id: "bm-cap" }));
    var hr = el("tr", {});
    ["State", "Company", "History"].forEach(function (h) { hr.appendChild(el("th", { scope: "col" }, h)); });
    var th = el("thead", {}); th.appendChild(hr); tb.appendChild(th);
    tb.appendChild(el("tbody", { id: "bm-tb" }));
    det.appendChild(tb);
    box.appendChild(det);

    function go(j) { i = Math.max(0, Math.min(D.stops.length - 1, j)); range.value = String(i); render(); }
    prev.addEventListener("click", function () { go(i - 1); });
    next.addEventListener("click", function () { go(i + 1); });
    range.addEventListener("input", function () { go(+range.value); });
    box.addEventListener("click", function (e) {
      var t = e.target.closest("[data-ab]"); if (!t) return;
      ab = t.getAttribute("data-ab"); render();
    });
    function peek(e) { var t = e.target.closest("[data-ab]"); if (t) readout(t.getAttribute("data-ab")); }
    function back() { readout(ab); }
    svg.addEventListener("mouseover", peek); svg.addEventListener("mouseleave", back);
    sm.addEventListener("mouseover", peek); sm.addEventListener("mouseleave", back);
    if (window.ResizeObserver) new ResizeObserver(function () { labels(); }).observe(svg);
  }

  function famOf(st) { return co(stop().owners[st]).fam; }

  function labels() {
    var g = document.getElementById("bm-labs");
    if (!g) return;
    while (g.firstChild) g.removeChild(g.firstChild);
    var w = svg.getBoundingClientRect().width || 640, k = w / G.viewBox[2];
    var px = w < 480 ? 11 : 12.5, fs = px / k, narrow = w < 480;
    stop().labels.forEach(function (L) {
      if (L.to && narrow) return;   /* on a phone the small groups go by their unique color, in the key and on the chips */
      var name = co(L.c).name, lines = [name];
      if (narrow && name.indexOf(" ") > 0 && name.length > 9) lines = [name.slice(0, name.lastIndexOf(" ")), name.slice(name.lastIndexOf(" ") + 1)];
      var x = L.x, y = L.y;
      if (!L.to) {
        var half = Math.max.apply(null, lines.map(function (l) { return l.length; })) * fs * 0.3;   /* keep a centered name inside the frame */
        x = Math.max(half + 2, Math.min(G.viewBox[2] - half - 2, x));
      }
      var t = svgEl("text", { x: String(x), y: String(y - (lines.length - 1) * fs * 0.55), class: "bm-lab", "text-anchor": L.a, style: "font-size:" + fs.toFixed(1) + "px;stroke-width:" + (fs * 0.26).toFixed(1) + "px" });
      lines.forEach(function (ln, j) {
        var s = svgEl("tspan", { x: String(x), dy: j ? String(fs * 1.1) : "0" }); s.textContent = ln; t.appendChild(s);
      });
      if (L.to) {   /* a leader from the name to the group: drawn under the name, ending at its foot */
        g.appendChild(t);
        var bb = t.getBBox();
        var lx = bb.x + bb.width / 2, ly = bb.y + bb.height + 1 / k;
        g.insertBefore(svgEl("line", { x1: String(L.to[0]), y1: String(L.to[1]), x2: String(lx), y2: String(ly), class: "bm-lead" }), t);
        g.insertBefore(svgEl("circle", { cx: String(L.to[0]), cy: String(L.to[1]), r: String(2.4 / k), class: "bm-dot" }), t);
        return;
      }
      g.appendChild(t);
    });
  }

  function readout(st) {
    var out = document.getElementById("bm-out"), s = stop();
    out.innerHTML = "";
    if (!st) {
      out.appendChild(el("p", { class: "bm-hint" }, "Tap or click a state, or pick one of the small states above, for every company that has owned its Bell lines."));
      return;
    }
    var p = el("p", {}), b = el("b", {}, D.states[st].name + ", " + s.year + ":");
    p.appendChild(b); p.appendChild(document.createTextNode(" " + (s.owners[st] === "none" ? "no Bell company." : ownerName(st) + ".")));
    out.appendChild(p);
    if (s.owners[st] !== "none" || D.states[st].hist.length > 1) {
      var h = el("p", { class: "bm-hist" });
      history(st, s.year).forEach(function (o, j) {
        if (j) h.appendChild(document.createTextNode(" · "));
        h.appendChild(o.on ? el("b", {}, o.t) : document.createTextNode(o.t));
      });
      if (s.owners[st] !== "none") out.appendChild(h);
    }
    if (D.states[st].note) {
      var np = el("p", { class: "bm-note" }, D.states[st].note + " ");
      (D.states[st].noteSrc || []).forEach(function (id, j) {
        np.appendChild(document.createTextNode(j ? " · " : "("));
        np.appendChild(el("a", { href: D.sources[id].u }, D.sources[id].t));
        if (j === D.states[st].noteSrc.length - 1) np.appendChild(document.createTextNode(")"));
      });
      out.appendChild(np);
    }
  }

  function render() {
    var s = stop(), k, j, els;
    var r = document.getElementById("bm-yr");
    r.setAttribute("aria-valuetext", String(s.year));
    document.getElementById("bm-prev").disabled = i === 0;
    document.getElementById("bm-next").disabled = i === D.stops.length - 1;
    var ev = document.getElementById("bm-ev");
    ev.innerHTML = "";
    ev.appendChild(el("b", { class: "bm-yr" }, String(s.year)));
    ev.appendChild(document.createTextNode(" " + s.event));
    els = svg.querySelectorAll("[data-ab]");
    for (j = 0; j < els.length; j++) { k = els[j].getAttribute("data-ab"); els[j].setAttribute("class", "f-" + famOf(k)); }
    els = document.querySelectorAll(".bm-chip");
    for (j = 0; j < els.length; j++) {
      k = els[j].getAttribute("data-ab");
      els[j].className = "bm-chip f-" + famOf(k);
      els[j].setAttribute("aria-pressed", String(k === ab));
      els[j].title = D.states[k].name + ": " + ownerName(k);
    }
    document.getElementById("bm-bound").setAttribute("d", s.bounds);
    document.getElementById("bm-sel").setAttribute("d", (ab && G.states[ab]) || "");
    labels();

    /* the key: each company in this year, with its count */
    var cnt = {}, dc = {};
    Object.keys(s.owners).forEach(function (st) {
      var c = s.owners[st];
      if (st === "DC") dc[c] = 1; else cnt[c] = (cnt[c] || 0) + 1;
      if (!(c in cnt)) cnt[c] = cnt[c] || 0;
    });
    var cs = Object.keys(cnt).sort(function (a, b) {
      var fa = ORDER.indexOf(co(a).fam), fb = ORDER.indexOf(co(b).fam);
      return fa !== fb ? fa - fb : (cnt[b] - cnt[a] || (co(a).name < co(b).name ? -1 : 1));
    });
    var key = document.getElementById("bm-key"), words = [];
    key.innerHTML = "";
    cs.forEach(function (c) {
      var n = cnt[c], txt = c === "none" ? "No Bell company (AK, HI)" :
        co(c).name + " · " + (n ? n + (n === 1 ? " state" : " states") : "") + (dc[c] ? (n ? " and DC" : "DC") : "");
      var it = el("span", {});
      it.appendChild(el("i", { class: "bm-sw f-" + co(c).fam }));
      it.appendChild(document.createTextNode(txt));
      key.appendChild(it);
      words.push(txt.replace(" · ", ", "));
    });
    document.getElementById("bm-keytxt").textContent = "In " + s.year + ": " + words.join("; ") + ".";
    svg.setAttribute("aria-label", "Map of the states in " + s.year + ", each shaded by the company that owned its former Bell lines. The key and the every-state table give the same information.");

    readout(ab);
    var src = document.getElementById("bm-src");
    src.innerHTML = "";
    src.appendChild(document.createTextNode("Sources for " + s.year + ": "));
    s.sources.forEach(function (id, j) {
      if (j) src.appendChild(document.createTextNode(" · "));
      src.appendChild(el("a", { href: D.sources[id].u }, D.sources[id].t));
    });

    document.getElementById("bm-sum").textContent = "Every state in " + s.year;
    document.getElementById("bm-cap").textContent = "Every state: the company that owned its former Bell lines in " + s.year + ", and its full history";
    var tb = document.getElementById("bm-tb");
    tb.innerHTML = "";
    Object.keys(D.states).sort(function (a, b) { return D.states[a].name < D.states[b].name ? -1 : 1; }).forEach(function (st) {
      var tr = el("tr", st === ab ? { class: "bm-on" } : {});
      tr.appendChild(el("td", {}, D.states[st].name));
      tr.appendChild(el("td", {}, s.owners[st] === "none" ? "None" : ownerName(st)));
      tr.appendChild(el("td", {}, s.owners[st] === "none" ? (D.states[st].note || "") :
        history(st, s.year).map(function (o) { return o.t; }).join(" · ")));
      tb.appendChild(tr);
    });
  }

  function start() {
    mount.innerHTML = "";
    var box = el("div", { class: "rb bm", role: "region", "aria-labelledby": "bm-h" });
    mount.appendChild(box);
    build(box);
    render();
  }

  var want = 2, src = mount.getAttribute("data-src"), map = mount.getAttribute("data-map");
  function done() { if (--want === 0) start(); }
  fetch(src).then(function (r) { return r.json(); }).then(function (j) { D = j; done(); });
  fetch(map).then(function (r) { return r.json(); }).then(function (j) { G = j; done(); });
})();

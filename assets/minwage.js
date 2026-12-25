/* What the Minimum Wage Buys, State by State (/tools/minimum-wage-by-state.html), Jan 2027.
   Mounts on .mw-mount (data-src = assets/minwage.json from tools/make_minwage.py; data-map = assets/us-map.json,
   the state population tool's shapes). Built on that tool's box, map, key, chart and table classes (.rb .sp in
   site.css); what is this tool's own is under .mw. The map is for pointing: the State picker and the small-state
   chips are the keyboard route, as in states.js. Every sentence is computed from the data file; nothing is typed
   in here but wording. The address carries the state and the measure after # (#k=ca&m=loc) only when the reader
   copies a link or changes the picker; nothing is stored or sent. */
(function () {
  var mount = document.querySelector(".mw-mount");
  if (!mount) return;
  var SVGNS = "http://www.w3.org/2000/svg";
  var D = null, G = null, S = null, ab = "NC", mk = "set", FED = 0, NFED = 0;
  var SMALL = ["VT", "NH", "MA", "RI", "CT", "NJ", "DE", "MD", "DC"];
  var BANDS = ["mw-t0", "mw-t1", "mw-t2", "mw-t3", "mw-t4"];

  function el(tag, attrs, text) {
    var e = document.createElement(tag), k;
    for (k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  function svgEl(tag, attrs) {
    var e = document.createElementNS(SVGNS, tag), k;
    for (k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }
  function usd(v) { return "$" + v.toFixed(2); }
  function usd0(v) { return "$" + Math.round(v).toLocaleString("en-US"); }
  function dime(v) { return "$" + (Math.round(v * 10) / 10).toFixed(2); }   /* today's-dollar figures in sentences: to the dime, since the yearly series can't claim cents */
  function pct0(v) { return Math.round(v) + "%"; }
  function pct1(v) { return v.toFixed(1) + "%"; }
  function ord(n) { return n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : n % 10 === 1 ? "st" : n % 10 === 2 ? "nd" : n % 10 === 3 ? "rd" : "th"); }
  function last(a) { return a[a.length - 1]; }
  function cur() { return ab === "US" ? D.us : S[ab]; }
  function the(k) { return k === "US" ? "the United States" : k === "DC" ? "the District of Columbia" : S[k].name; }
  function The(k) { return k === "DC" ? "The District of Columbia" : S[k].name; }
  function poss(k) { return k === "DC" ? "The District of Columbia’s" : S[k].name + "’s"; }
  function place(k) { return k === "US" ? "the country’s" : k === "DC" ? "the District’s" : "the state’s"; }
  function nowRate(s) { return last(s.e); }                                  /* January 1 of D.year */
  function rateIn(s, y) { return s.e[y - D.y0]; }
  function fullYear(s, y) { return 2080 * rateIn(s, y); }
  function incLast(s) { return last(s.i); }
  function incYear() { return D.inc_y0 + D.us_inc.length - 1; }

  /* ---------- the four measures ---------- */
  var M = {
    set: {
      b: "As set",
      title: function () { return "The minimum wage in each state, January " + D.year; },
      sub: function () { return "Dollars an hour on January 1, " + D.year + ": the state’s own rate or the federal " + usd(FED) + ", whichever is higher. Tap or click a state to pick it."; },
      v: function (s) { return nowRate(s); },
      cuts: [7.255, 12, 15, 17], labs: ["", "$12", "$15", "$17"], first: function () { return usd(FED); },
      ends: function () { return ["Federal minimum", "Higher"]; },
      f: usd, col: "Dollars an hour",
      say: function (k, v) {
        if (k === "US") return "The federal minimum wage is " + usd(FED) + " an hour; " + (51 - NFED - (nowRate(S.DC) > FED ? 1 : 0)) + " states and the District of Columbia set a higher one.";
        return v <= FED ? "In " + the(k) + " the minimum wage is the federal " + usd(FED) + " an hour."
          : "In " + the(k) + " the minimum wage is " + usd(v) + " an hour, " + usd(v - FED) + " more than the federal minimum.";
      }
    },
    loc: {
      b: "At local prices",
      title: function () { return "The minimum wage at each state’s price level, January " + D.year; },
      sub: function () { return "The January " + D.year + " minimum, adjusted for how the state’s prices compare with the national average (" + D.rpp_year + " price levels, the latest). A dollar then means the same in every state."; },
      v: function (s) { return nowRate(s) / s.r * 100; },
      cuts: [9, 11, 13, 15], labs: ["$9", "$11", "$13", "$15"],
      ends: function () { return ["Lower", "Higher"]; },
      f: usd, col: "Dollars an hour, at national-average prices",
      say: function (k, v) {
        if (k === "US") return "At national-average prices the federal " + usd(FED) + " is worth " + usd(FED) + ", by definition. The states differ because their prices do.";
        var s = S[k], p = s.r - 100;
        return "In " + the(k) + " prices run " + Math.abs(p).toFixed(1) + "% " + (p < 0 ? "below" : "above") + " the national average, so " + usd(nowRate(s)) + " there buys what " + usd(v) + " buys at average prices.";
      }
    },
    pov: {
      b: "Against the poverty line",
      title: function () { return "A full-time year at the minimum against the poverty line, " + D.pov.year; },
      sub: function () { return "2,080 hours at each state’s January " + D.pov.year + " minimum, as a share of the poverty line for one person under 65: " + usd0(D.pov.p1) + " in " + D.pov.year + ", the latest. The line is the same in every state."; },
      v: function (s) { return fullYear(s, D.pov.year) / D.pov.p1 * 100; },
      cuts: [100, 130, 160, 190], labs: ["100%", "130%", "160%", "190%"],
      ends: function () { return ["Lower", "Higher"]; },
      f: pct0, col: "Share of the one-person poverty line",
      say: function (k, v) {
        var s = k === "US" ? D.us : S[k];
        return (k === "US" ? "A full-time year at the federal minimum paid " : "In " + the(k) + " a full-time year at the January " + D.pov.year + " minimum paid ") + usd0(fullYear(s, D.pov.year)) + " before taxes" + (k === "US" ? " in " + D.pov.year : "") + ", " + pct0(v) + " of the poverty line for one person.";
      }
    },
    inc: {
      b: "Against household income",
      title: function () { return "A full-time year at the minimum against household income, " + incYear(); },
      sub: function () { return "2,080 hours at each state’s January " + incYear() + " minimum, as a share of the state’s median household income that year. A household’s income often comes from more than one worker."; },
      v: function (s) { return fullYear(s, incYear()) / incLast(s) * 100; },
      cuts: [20, 25, 30, 35], labs: ["20%", "25%", "30%", "35%"],
      ends: function () { return ["Lower", "Higher"]; },
      f: pct1, col: "Share of median household income",
      say: function (k, v) {
        var s = k === "US" ? D.us : S[k];
        return (k === "US" ? "A full-time year at the federal minimum paid " : "In " + the(k) + " a full-time year at the January " + incYear() + " minimum paid ") + usd0(fullYear(s, incYear())) + " before taxes" + (k === "US" ? " in " + incYear() : "") + ", " + pct1(v) + " of " + place(k) + " median household income, " + usd0(incLast(s)) + ".";
      }
    }
  };
  var MKS = ["set", "loc", "pov", "inc"];
  function band(k, v) {   /* banded on the figure as shown, so the shade and the number agree */
    var c = M[k].cuts, shown = parseFloat(M[k].f(v).replace(/[$%,]/g, "")), i = 0;
    while (i < 4 && shown >= c[i]) i++;
    return BANDS[i];
  }
  function mapLine(k) { return M[mk].say(k, M[mk].v(k === "US" ? D.us : S[k])); }

  /* ---------- sentences under the picker ---------- */
  function rankWords(k) {   /* among the 50 states and DC, by the January rate; ties say so */
    var v = nowRate(S[k]), above = 0, same = 0, o;
    for (o in S) { if (nowRate(S[o]) > v + 1e-9) above++; else if (o !== k && Math.abs(nowRate(S[o]) - v) < 1e-9) same++; }
    var r = above + 1;
    if (r === 1) return same ? "tied for the highest" : "the highest";
    return (same ? "tied for the " : "the ") + ord(r) + " highest";
  }
  function oneOf() { return "It is one of " + NFED + " states where the federal rate is the minimum. The federal rate last rose in July 2009."; }
  function leadOne(k) {
    if (k === "US") return "The federal minimum wage is " + usd(FED) + " an hour. It applies wherever a state has not set a higher one, which on January 1, " + D.year + " means " + NFED + " states. It last rose in July 2009.";
    var s = S[k], e = nowRate(s);
    if (e > FED + 1e-9) return poss(k) + " minimum wage is " + usd(e) + " an hour on January 1, " + D.year + ", " + usd(e - FED) + " more than the federal " + usd(FED) + ". That is " + rankWords(k) + " among the 50 states and the District of Columbia." + (s.also ? " " + s.also : "");
    if (s.law === 0) return The(k) + " has no minimum wage law of its own, so the federal " + usd(FED) + " an hour applies. " + oneOf();
    if (s.own != null) return poss(k) + " own minimum wage is " + usd(s.own) + " an hour, less than the federal " + usd(FED) + ", so the federal rate applies to most jobs there. " + oneOf();
    return poss(k) + " minimum wage is " + usd(FED) + " an hour, the same as the federal minimum. " + oneOf();
  }
  function realSeries(s) { return s.e.map(function (v, i) { return v * D.defl[i]; }); }
  function leadTwo(k) {
    var s = k === "US" ? D.us : S[k], real = realSeries(s), pk = 0, i;
    for (i = 1; i < real.length; i++) if (real[i] > real[pk] + 1e-9) pk = i;
    var what = k === "US" ? "the federal minimum" : "the minimum wage in " + the(k);
    if (nowRate(s) >= real[pk] * 0.98) return "Measured in " + D.dollars + " dollars, " + what + " is at or near its highest in these figures, which begin in " + D.y0 + ".";   /* within 2%: the latest January is not yet in the price index, so a near-tie is not called */
    return "Measured in " + D.dollars + " dollars, " + what + " bought the most in " + (D.y0 + pk) + (pk === 0 ? ", the first year of these figures" : "") + ": it was " + usd(s.e[pk]) + " then, about " + dime(real[pk]) + " in today’s money. Today’s " + usd(nowRate(s)) + " buys " + pct0(nowRate(s) / real[pk] * 100) + " of that.";
  }

  /* ---------- charts (the population tool's line chart, with a second line) ---------- */
  function niceTicks(hi, count) {
    var step = Math.pow(10, Math.floor(Math.log(hi / count) / Math.LN10)), err = hi / count / step;
    step *= err >= 7.5 ? 10 : err >= 3.5 ? 5 : err >= 1.5 ? 2 : 1;
    var t = [], v = 0;
    for (; v <= hi + step / 1e6; v += step) t.push(Math.round(v * 1e6) / 1e6);
    return t;
  }
  function tipFor(box) { var tip = box.querySelector(".tip"); if (!tip) { tip = el("div", { class: "tip" }); box.appendChild(tip); } return tip; }
  function placeTip(tip, box, cx, cy) {
    tip.style.display = "block";
    var bw = box.clientWidth, tw = tip.offsetWidth, th = tip.offsetHeight;
    var x = Math.max(0, Math.min(cx + 12, bw - tw)), yy = cy - th - 10;
    if (yy < 0) yy = cy + 14;
    tip.style.left = x + "px"; tip.style.top = yy + "px";
  }
  /* lines: [{name, v:[...], cls, raw:[...] optional}], first line is the picked state's */
  function drawLines(box, first, lines, tick, tipLine, label) {
    var old = box.querySelector("svg"); if (old) old.remove();
    var tip = tipFor(box);
    var width = Math.max(240, box.clientWidth || 480), height = 190, mL = 40, mR = 14, mT = 12, mB = 24;
    var iw = width - mL - mR, ih = height - mT - mB, n = lines[0].v.length, lastYear = first + n - 1, hi = 0, j;
    lines.forEach(function (l) { for (j = 0; j < n; j++) if (l.v[j] != null && l.v[j] > hi) hi = l.v[j]; });
    hi *= 1.08;
    var xs = function (yr) { return mL + (yr - first) / (lastYear - first) * iw; };
    var ys = function (v) { return mT + (hi - v) / hi * ih; };
    var svg = svgEl("svg", { viewBox: "0 0 " + width + " " + height, width: width, height: height, role: "img", "aria-label": label });
    var axis = svgEl("g", { class: "axis" });
    niceTicks(hi, 4).forEach(function (v) {
      svg.appendChild(svgEl("line", { class: v === 0 ? "zero" : "grid-line", x1: mL, x2: width - mR, y1: ys(v), y2: ys(v) }));
      var tx = svgEl("text", { x: mL - 6, y: ys(v) + 4, "text-anchor": "end" }); tx.textContent = tick(v); axis.appendChild(tx);
    });
    for (j = Math.ceil(first / 10) * 10; j <= lastYear; j += 10) {
      var tx2 = svgEl("text", { x: xs(j), y: height - 6, "text-anchor": "middle" }); tx2.textContent = j; axis.appendChild(tx2);
    }
    svg.appendChild(axis);
    lines.slice().reverse().forEach(function (l) {
      var path = "";
      for (j = 0; j < n; j++) { if (l.v[j] == null) continue; path += (path ? "L" : "M") + xs(first + j).toFixed(1) + "," + ys(l.v[j]).toFixed(1); }
      svg.appendChild(svgEl("path", { class: l.cls, d: path }));
    });
    svg.appendChild(svgEl("circle", { class: "end", cx: xs(lastYear), cy: ys(lines[0].v[n - 1]), r: 4 }));
    var xhair = svgEl("line", { class: "xhair", x1: 0, x2: 0, y1: mT, y2: mT + ih, visibility: "hidden" });
    var hdot = svgEl("circle", { class: "hover-dot", r: 4, visibility: "hidden" });
    var hit = svgEl("rect", { class: "hit", x: mL, y: mT, width: iw, height: ih });
    svg.appendChild(xhair); svg.appendChild(hdot); svg.appendChild(hit);
    function show(clientX) {
      var rect = svg.getBoundingClientRect();
      var yr = Math.round(first + ((clientX - rect.left) * (width / rect.width) - mL) / iw * (lastYear - first));
      yr = Math.max(first, Math.min(lastYear, yr));
      var v = lines[0].v[yr - first]; if (v == null) return;
      var cx = xs(yr), cy = ys(v);
      xhair.setAttribute("x1", cx); xhair.setAttribute("x2", cx); xhair.setAttribute("visibility", "visible");
      hdot.setAttribute("cx", cx); hdot.setAttribute("cy", cy); hdot.setAttribute("visibility", "visible");
      tip.textContent = "";
      tip.appendChild(el("b", {}, String(yr)));
      lines.forEach(function (l) { tip.appendChild(el("br", {})); tip.appendChild(document.createTextNode(tipLine(l, yr - first))); });
      placeTip(tip, box, cx * (rect.width / width), cy * (rect.height / height));
    }
    function hide() { xhair.setAttribute("visibility", "hidden"); hdot.setAttribute("visibility", "hidden"); tip.style.display = "none"; }
    hit.addEventListener("mousemove", function (e) { show(e.clientX); });
    hit.addEventListener("touchstart", function (e) { show(e.touches[0].clientX); }, { passive: true });
    hit.addEventListener("mouseleave", hide);
    hit.addEventListener("touchend", hide);
    box.appendChild(svg);
  }
  function keyRow(id, lines) {
    var k = document.getElementById(id); k.textContent = "";
    lines.forEach(function (l) { var sp = el("span", {}); sp.appendChild(el("span", { class: "sw " + l.sw })); sp.appendChild(document.createTextNode(l.name)); k.appendChild(sp); });
  }
  function drawCharts() {
    var s = cur(), atFed = ab !== "US" && Math.abs(nowRate(s) - FED) < 1e-9 && s.e.every(function (v, i) { return Math.abs(v - D.fed[i]) < 1e-9; });
    var name = ab === "US" ? "Federal minimum" : s.name;
    var fedReal = D.fed.map(function (v, i) { return v * D.defl[i]; });
    var l1 = [{ name: atFed ? s.name + " (the federal minimum in every year)" : name, v: realSeries(s), raw: s.e, cls: "line", sw: "k-st" }];
    if (ab !== "US" && !atFed) l1.push({ name: "Federal minimum", v: fedReal, raw: D.fed, cls: "mw-fed", sw: "k-fed" });
    drawLines(document.getElementById("mw-c1"), D.y0, l1, function (v) { return "$" + v; },
      function (l, i) { return l.name.replace(/ \(.*/, "") + ": " + usd(l.v[i]) + " (" + usd(l.raw[i]) + " then)"; },
      (ab === "US" ? "The federal minimum wage" : "The minimum wage in " + the(ab)) + " in " + D.dollars + " dollars, " + D.y0 + " to " + D.year + ": " + dime(l1[0].v[0]) + " in " + D.y0 + ", " + usd(last(l1[0].v)) + " in " + D.year + ".");
    keyRow("mw-c1k", l1);
    var off = D.inc_y0 - D.y0, share = function (rates, inc) { return inc.map(function (v, i) { return v ? 2080 * rates[i + off] / v * 100 : null; }); };
    var usShare = share(D.fed, D.us_inc);
    var l2 = [{ name: ab === "US" ? "United States, at the federal minimum" : s.name, v: ab === "US" ? usShare : share(s.e, s.i), cls: "line", sw: "k-st" }];
    if (ab !== "US") l2.push({ name: "United States, at the federal minimum", v: usShare, cls: "mw-fed", sw: "k-fed" });
    drawLines(document.getElementById("mw-c2"), D.inc_y0, l2, function (v) { return v + "%"; },
      function (l, i) { return l.name + ": " + pct1(l.v[i]); },
      "A full-time year at the minimum as a share of median household income, " + (ab === "US" ? "United States" : s.name) + ", " + D.inc_y0 + " to " + incYear() + ": " + pct1(l2[0].v[0]) + " in " + D.inc_y0 + ", " + pct1(last(l2[0].v)) + " in " + incYear() + ".");
    keyRow("mw-c2k", l2);
  }

  /* ---------- render ---------- */
  function renderMap() {
    var m = M[mk], k;
    document.getElementById("mw-mt").textContent = m.title();
    document.getElementById("mw-msub").textContent = m.sub();
    if (G) {
      Array.prototype.forEach.call(document.querySelectorAll("#mw-msvg [data-ab]"), function (p) { p.setAttribute("class", band(mk, m.v(S[p.getAttribute("data-ab")]))); });
      document.getElementById("mw-msel").setAttribute("d", ab === "US" ? "" : G.states[ab] || "");
    }
    Array.prototype.forEach.call(document.querySelectorAll("#mw-msmall [data-ab]"), function (b) {
      k = b.getAttribute("data-ab");
      b.className = "sp-mchip " + band(mk, m.v(S[k])); b.setAttribute("aria-pressed", String(k === ab));
    });
    var ticks = document.getElementById("mw-mticks"); ticks.textContent = "";
    if (m.first) ticks.appendChild(el("span", { style: "left:10%" }, m.first()));
    m.labs.forEach(function (t, i) { if (t) ticks.appendChild(el("span", { style: "left:" + ((i + 1) * 20) + "%" }, t)); });
    var ends = m.ends(); document.getElementById("mw-mlo").textContent = ends[0]; document.getElementById("mw-mhi").textContent = ends[1];
    document.getElementById("mw-mkeytxt").textContent = "Key: five shades, from the lowest figures to the highest, with steps at " +
      m.labs.filter(Boolean).join(", ").replace(/, ([^,]*)$/, " and $1") + "." + (mk === "set" ? " The first shade is the states at the federal " + usd(FED) + "." : "");
    document.getElementById("mw-mout").textContent = mapLine(ab);
    var rows = Object.keys(S).map(function (o) { return [o, m.v(S[o])]; }).sort(function (a, b) { return b[1] - a[1] || (S[a[0]].name < S[b[0]].name ? -1 : 1); });
    document.getElementById("mw-mcap").textContent = m.title() + ": every state, highest to lowest";
    document.getElementById("mw-mth").textContent = m.col;
    var tb = document.getElementById("mw-mtb"); tb.textContent = "";
    rows.forEach(function (r) {
      var tr = el("tr", r[0] === ab ? { class: "sp-rank" } : {});
      tr.appendChild(el("td", {}, S[r[0]].name)); tr.appendChild(el("td", {}, m.f(r[1]))); tb.appendChild(tr);
    });
    var tf = document.getElementById("mw-mtf"); tf.textContent = "";
    var fr = el("tr", {}); fr.appendChild(el("td", {}, mk === "set" || mk === "loc" ? "Federal minimum" : "United States, at the federal minimum")); fr.appendChild(el("td", {}, m.f(m.v(D.us)))); tf.appendChild(fr);
  }
  function renderState() {
    var s = cur(), lead = document.getElementById("mw-lead"), yP = D.pov.year, yI = incYear();
    lead.textContent = "";
    lead.appendChild(el("p", {}, leadOne(ab)));
    lead.appendChild(el("p", {}, leadTwo(ab)));
    var where = ab === "US" ? "at the federal minimum" : "in " + the(ab);
    document.getElementById("mw-c1h").textContent = (ab === "US" ? "The federal minimum wage" : "The minimum wage in " + the(ab)) + " since " + D.y0 + ", in " + D.dollars + " dollars";
    document.getElementById("mw-th").textContent = "What a full-time year at the minimum comes to " + where;
    var yr = fullYear(s, yP), tb = document.getElementById("mw-tb"); tb.textContent = "";
    var p = s.r - 100;
    [["A full-time year at the January " + yP + " minimum, " + usd(rateIn(s, yP)) + " an hour: 2,080 hours, before taxes", usd0(yr), ""],
     ["As a share of the " + yP + " poverty line for one person", pct0(yr / D.pov.p1 * 100), "Line: " + usd0(D.pov.p1)],
     ["For two people (householder under 65)", pct0(yr / D.pov.p2 * 100), "Line: " + usd0(D.pov.p2)],
     ["For a family of four", pct0(yr / D.pov.p4 * 100), "Line: " + usd0(D.pov.p4)],
     ["As a share of " + place(ab) + " median household income, " + yI, pct1(fullYear(s, yI) / incLast(s) * 100), "Median: " + usd0(incLast(s))],
     ["What the January " + D.year + " minimum, " + usd(nowRate(s)) + " an hour, buys at national-average prices", usd(nowRate(s) / s.r * 100),
      ab === "US" ? "The national average, by definition" : "Prices here in " + D.rpp_year + ": " + Math.abs(p).toFixed(1) + "% " + (p < 0 ? "below" : "above") + " the U.S. average"]
    ].forEach(function (r) {
      var tr = el("tr", {}); tr.appendChild(el("th", { scope: "row" }, r[0]));
      var td = el("td", { class: "rb-tbill" }, r[1]); if (r[2]) td.appendChild(el("span", { class: "rb-tsub" }, r[2])); tr.appendChild(td); tb.appendChild(tr);
    });
    document.getElementById("mw-tcap").textContent = "A full-time year at the minimum wage " + where + ", against the poverty line, household income and local prices";
    document.getElementById("mw-c2h").textContent = "A full-time year at the minimum as a share of household income, since " + D.inc_y0;
    drawCharts();
  }
  function setHash() { if (history.replaceState) history.replaceState(null, "", "#k=" + ab.toLowerCase() + (mk === "set" ? "" : "&m=" + mk)); }
  function pick(k, quiet) {
    ab = k; document.getElementById("mw-sel").value = k;
    document.getElementById("mw-copied").textContent = "";
    renderMap(); renderState(); if (!quiet) setHash();
  }

  function build() {
    var box = el("div", { class: "rb sp mw" }), sec = el("div", { class: "sp-map" });
    sec.appendChild(el("h3", { class: "sp-ct sp-mt", id: "mw-mt" }));
    sec.appendChild(el("p", { class: "sp-note sp-msub", id: "mw-msub" }));
    var seg = el("div", { class: "rb-seg sp-mseg", role: "group", "aria-label": "Shade the map by" });
    MKS.forEach(function (k) { seg.appendChild(el("button", { type: "button", "data-k": k, "aria-pressed": String(k === mk) }, M[k].b)); });
    sec.appendChild(seg);
    if (G) {
      var svg = svgEl("svg", { viewBox: G.viewBox.join(" "), class: "sp-msvg", id: "mw-msvg", role: "img", "aria-label": "Map of the states, shaded by the measure chosen above. The same figures are in the list under the map." });
      var g = svgEl("g", { "aria-hidden": "true" });
      Object.keys(G.states).forEach(function (k) {
        if (!S[k]) return;
        var p = svgEl("path", { d: G.states[k], "data-ab": k }), tt = svgEl("title", {}); tt.textContent = S[k].name; p.appendChild(tt); g.appendChild(p);
      });
      svg.appendChild(g);
      svg.appendChild(svgEl("path", { class: "sp-msel", id: "mw-msel", d: "", "aria-hidden": "true" }));
      sec.appendChild(svg);
    }
    var sm = el("p", { class: "sp-msmall", id: "mw-msmall" });
    sm.appendChild(el("span", {}, "Small states:"));
    SMALL.forEach(function (k) {
      if (!S[k]) return;
      var b = el("button", { type: "button", class: "sp-mchip", "data-ab": k, title: S[k].name }, k);
      b.appendChild(el("span", { class: "sr-only" }, " " + S[k].name)); sm.appendChild(b);
    });
    sec.appendChild(sm);
    var key = el("div", { class: "sp-mkey", "aria-hidden": "true" }), bar = el("div", { class: "sp-mbar mw-bar" }), ends = el("div", { class: "sp-mends" });
    BANDS.forEach(function (c) { bar.appendChild(el("span", { class: c })); });
    ends.appendChild(el("span", { id: "mw-mlo" })); ends.appendChild(el("span", { id: "mw-mhi" }));
    key.appendChild(bar); key.appendChild(el("div", { class: "sp-mticks", id: "mw-mticks" })); key.appendChild(ends);
    sec.appendChild(key);
    sec.appendChild(el("p", { class: "sr-only", id: "mw-mkeytxt" }));
    sec.appendChild(el("p", { class: "sp-mout", id: "mw-mout", "aria-live": "polite" }));
    var det = el("details", { class: "sp-mlist" }), tbl = el("table", { class: "rb-t" });
    det.appendChild(el("summary", {}, "Every state, highest to lowest"));
    tbl.appendChild(el("caption", { class: "sr-only", id: "mw-mcap" }));
    var hr = el("tr", {}); hr.appendChild(el("th", { scope: "col" }, "State")); hr.appendChild(el("th", { scope: "col", id: "mw-mth" }));
    var th = el("thead", {}); th.appendChild(hr); tbl.appendChild(th);
    tbl.appendChild(el("tbody", { id: "mw-mtb" })); tbl.appendChild(el("tfoot", { id: "mw-mtf" }));
    det.appendChild(tbl); sec.appendChild(det);
    box.appendChild(sec);

    var row = el("div", { class: "mw-pick" });
    row.appendChild(el("label", { for: "mw-sel" }, "State"));
    var sel = el("select", { id: "mw-sel" });
    sel.appendChild(el("option", { value: "US" }, "United States"));
    Object.keys(S).sort(function (a, b) { return S[a].name < S[b].name ? -1 : 1; }).forEach(function (k) { sel.appendChild(el("option", { value: k }, S[k].name)); });
    row.appendChild(sel); box.appendChild(row);
    box.appendChild(el("div", { class: "sp-lead", id: "mw-lead" }));
    box.appendChild(el("p", { class: "sp-note" }, "Some cities and counties set a higher minimum than their state’s, and in most states tipped workers can be paid a lower hourly wage. Neither is counted here."));
    box.appendChild(el("h3", { class: "sp-ct", id: "mw-c1h" }));
    box.appendChild(el("div", { class: "sp-chart", id: "mw-c1" }));
    box.appendChild(el("p", { class: "sp-key", id: "mw-c1k" }));
    box.appendChild(el("h3", { class: "sp-ct", id: "mw-th" }));
    var t2 = el("table", { class: "rb-t mw-rulers" });
    t2.appendChild(el("caption", { class: "sr-only", id: "mw-tcap" }));
    t2.appendChild(el("tbody", { id: "mw-tb" })); box.appendChild(t2);
    box.appendChild(el("h3", { class: "sp-ct", id: "mw-c2h" }));
    box.appendChild(el("div", { class: "sp-chart", id: "mw-c2" }));
    box.appendChild(el("p", { class: "sp-key", id: "mw-c2k" }));
    box.appendChild(el("p", { class: "sp-note" }, "A full-time year here is 2,080 hours, 40 a week for 52 weeks; many people paid the minimum work fewer. The figures are before taxes and leave out tax credits and benefits."));
    var share = el("p", { class: "sp-share" }), copy = el("button", { type: "button", class: "rb-act" }, "Copy a link with this state");
    share.appendChild(copy); share.appendChild(el("span", { class: "sp-copied", id: "mw-copied", "aria-live": "polite" })); box.appendChild(share);
    mount.innerHTML = ""; mount.appendChild(box);

    seg.addEventListener("click", function (e) {
      var b = e.target.closest("button[data-k]"); if (!b) return;
      mk = b.getAttribute("data-k");
      Array.prototype.forEach.call(seg.children, function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      renderMap(); setHash();
    });
    sec.addEventListener("click", function (e) { var t = e.target.closest("[data-ab]"); if (t) pick(t.getAttribute("data-ab")); });
    function peek(e) { var t = e.target.closest("[data-ab]"); if (t) document.getElementById("mw-mout").textContent = mapLine(t.getAttribute("data-ab")); }
    function back() { document.getElementById("mw-mout").textContent = mapLine(ab); }
    if (G) { var ms = document.getElementById("mw-msvg"); ms.addEventListener("mouseover", peek); ms.addEventListener("mouseleave", back); }
    sm.addEventListener("mouseover", peek); sm.addEventListener("mouseleave", back);
    sel.addEventListener("change", function () { pick(sel.value); });
    copy.addEventListener("click", function () {
      var u = location.href.split("#")[0] + "#k=" + ab.toLowerCase() + (mk === "set" ? "" : "&m=" + mk), out = document.getElementById("mw-copied");
      var fallback = function () { out.innerHTML = '<label for="mw-link">Copy this link:</label> <input type="text" id="mw-link" readonly>'; var i = document.getElementById("mw-link"); i.value = u; i.focus(); i.select(); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(function () { out.textContent = "Link copied."; }, fallback);
      else fallback();
    });
    var timer = null;
    window.addEventListener("resize", function () { clearTimeout(timer); timer = setTimeout(drawCharts, 150); });
    pick(ab, true);
  }

  var hk = (location.hash.match(/k=([a-z]{2})/i) || [])[1], hm = (location.hash.match(/m=([a-z]{3})/i) || [])[1];
  var src = mount.getAttribute("data-src") || "/assets/minwage.json", msrc = mount.getAttribute("data-map");
  var shapes = msrc ? fetch(msrc).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(function () { return null; }) : Promise.resolve(null);
  fetch(src).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
    D = d; S = d.states; FED = last(d.fed);
    NFED = Object.keys(S).filter(function (k) { return Math.abs(nowRate(S[k]) - FED) < 1e-9; }).length;
    D.us = { name: "United States", e: d.fed, r: 100, i: d.us_inc };
    if (hk && (S[hk.toUpperCase()] || hk.toUpperCase() === "US")) ab = hk.toUpperCase();
    if (hm && M[hm.toLowerCase()]) mk = hm.toLowerCase();
    return shapes;
  }).then(function (g) {
    G = g && g.states && g.viewBox ? g : null;   /* no shapes: the tool runs without the map */
    build();
  }).catch(function () {
    mount.innerHTML = '<p class="rb-noscript">The state figures didn’t load. This is usually temporary; reload the page to try again.</p>';
  });
})();

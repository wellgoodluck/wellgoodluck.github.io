/* The Money Traps tools (Nov 9, 2026; revised after review), the payment tool (Nov 11), the savings tool (Nov 19), the
   take-home tool (Nov 19), the leads tool (Dec 13) and the gig-hour tool (Dec 26): one script for nine calculators, each mounted on <div class="mt-mount" data-tool="card|car|plan|match|rate|save|hour|leads|gig">. Nothing the reader types is stored or sent; the page makes no
   requests. A link with the numbers is built only when the reader asks for one, and it carries them after "#", which
   browsers never send to a server. Styles: the shared calculator box (.rb, .ku layout) in assets/site.css, plus .mt. */
(function () {
  var mount = document.querySelector(".mt-mount");
  if (!mount) return;
  var which = mount.getAttribute("data-tool");
  var $ = function (id) { return document.getElementById(id); };
  var MAX = 1e8;   /* $100 million: the largest amount any box takes */

  /* ---------- formatting ---------- */
  function parse(v) { var s = String(v).replace(/[$,%\s]/g, ""); if (s === "") return null; var n = Number(s); return isFinite(n) ? n : NaN; }
  function money(v, cents) { var a = Math.abs(v), d = cents ? 2 : 0; return (v < 0 ? "−" : "") + "$" + a.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function cash(v) { return money(v, Math.round(v * 100) % 100 !== 0 && Math.abs(v) < 10000); }   /* cents only when they matter */
  function hundreds(v) { return money(Math.round(v / 100) * 100); }
  function num(v) { return v.toLocaleString("en-US", { maximumFractionDigits: 2 }); }
  function pc(v) { return num(v) + "%"; }
  function dur(m) {
    var y = Math.floor(m / 12), r = m % 12, a = [];
    if (y) a.push(y + (y === 1 ? " year" : " years"));
    if (r) a.push(r + (r === 1 ? " month" : " months"));
    return a.join(" and ") || "0 months";
  }
  function short(m) { var y = Math.floor(m / 12), r = m % 12; return (y ? y + " yr" + (y === 1 ? "" : "s") : "") + (y && r ? " " : "") + (r || !y ? r + " mo" : ""); }
  function andList(a) { return a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]; }
  /* "0.22" in a rate box is read as 0.22%; say so only when the hundredfold reading is a plausible rate */
  function decCheck(id, x, top) { var raw = $(id).value; return x > 0 && x < 1 && /\./.test(raw) && x * 100 <= top ? "Check: " + raw.trim() + " is read as " + num(x) + "%. For " + num(x * 100) + "%, type " + num(x * 100) + "." : ""; }

  /* ---------- markup helpers ---------- */
  /* f: id, key (share link), label, pre ("$") or post ("%"), hint, optional, ex (example value), name ("Still the example's: …"),
     dflt (a setting with a usual value, kept out of the example line) */
  function field(f) {
    var hint = f.hint ? '<span class="rb-hint" id="' + f.id + '-h">' + f.hint + "</span>" : "";
    return '<div class="rb-f"><label for="' + f.id + '" id="' + f.id + '-l">' + f.label + (f.optional ? ' <span class="rb-opt">(optional)</span>' : "") + "</label>" +
      '<span class="rb-in">' + (f.pre ? f.pre + " " : "") + '<input type="text" inputmode="decimal" id="' + f.id + '" class="' + (f.cls || "") + '" autocomplete="off">' + (f.post ? " " + f.post : "") + "</span>" + hint + "</div>";
  }
  function select(id, label, opts) {
    return '<div class="rb-f"><label for="' + id + '">' + label + '</label><select id="' + id + '">' +
      opts.map(function (o) { return '<option value="' + o[0] + '">' + o[1] + "</option>"; }).join("") + "</select></div>";
  }
  function row(dt, dd, sub) { return "<dt>" + dt + (sub ? '<span class="ku-sub">' + sub + "</span>" : "") + '</dt><dd><span class="rb-big">' + dd + "</span></dd>"; }
  function shell(h, form, notes) {
    return ['<section class="rb ku mt" aria-labelledby="mt-h">',
      '<h2 id="mt-h" class="ku-h">' + h + "</h2>",
      '<div id="mt-form">' + form + "</div>",
      '<div class="rb-sumwrap"><a class="rb-sum off" id="mt-sum" href="#mt-out"><span id="mt-sumt"></span> <span class="rb-sumgo">Details <span aria-hidden="true">↓</span></span></a></div>',
      '<div class="rb-out" id="mt-out" tabindex="-1">',
      '<p class="rb-ex" id="mt-ex" hidden></p>',
      '<p class="ku-lead" id="mt-lead"></p>',
      '<p class="rb-warn" id="mt-w" hidden></p>',
      '<div id="mt-res"></div>',
      '<p class="rb-err" id="mt-e" hidden></p>',
      '<p class="rb-dnote" id="mt-extra" hidden></p>',
      "</div>",
      '<p class="sr" aria-live="polite" id="mt-live"></p>',
      '<div class="ku-share" id="mt-share"><button type="button" class="rb-act" id="mt-copy">Copy a link with these numbers</button><span class="rb-hint">The link carries the numbers you typed, so anyone you send it to will see them.</span><p class="ku-copied" id="mt-copied" role="status"></p></div>',
      notes || "",
      "</section>"].join("\n");
  }

  /* ---------- the four tools ---------- */
  var T = {};

  /* 1. Paying off a card */
  T.card = {
    h: "Pay off a card balance",
    fields: [
      { id: "mt-bal", key: "b", label: "Balance", pre: "$", ex: 2000, name: "the balance", cls: "rb-wide" },
      { id: "mt-apr", key: "r", label: "Interest rate (APR)", post: "%", ex: 22.36, name: "the rate", hint: "On your statement, near the interest charges. Use the rate for purchases." },
      { id: "mt-pay", key: "p", label: "What you'd pay each month", pre: "$", ex: 100, name: "the monthly payment", optional: true, hint: "Leave it blank to see the minimum only." },
      { id: "mt-mp", key: "mp", label: "Percent of the balance", post: "%", ex: 1, name: "the minimum's percent", dflt: true },
      { id: "mt-mf", key: "mf", label: "At least", pre: "$", ex: 25, name: "the minimum's floor", dflt: true }
    ],
    form: function () {
      var F = this.fields;
      return field(F[0]) + field(F[1]) + field(F[2]) +
        '<details id="mt-more"><summary>More detail: your card\'s minimum payment</summary>' +
        '<p class="rb-note">The minimum here is that month\'s interest plus a percent of the balance, with a dollar floor, a common formula. Your card agreement gives your card\'s own.</p>' +
        '<div class="rb-pair">' + field(F[3]) + field(F[4]) + "</div></details>";
    },
    notes: '<p class="rb-note">This assumes no new charges, no fees and the same rate throughout. Interest is figured monthly at one-twelfth of the yearly rate; cards figure it daily, so your statement\'s numbers can differ a little.</p>',
    run: function (v) {
      var B = v["mt-bal"], apr = v["mt-apr"], pay = v["mt-pay"], pct = v["mt-mp"], floor = v["mt-mf"];
      if (B == null || !(B > 0) || B > MAX) return { err: "Enter the balance in dollars, up to $100 million.", f: "mt-bal" };
      if (apr == null || isNaN(apr) || apr < 0 || apr > 100) return { err: "Enter the rate as a yearly percent under 100, like 22.36.", f: "mt-apr" };
      if (isNaN(pay) || (pay != null && (pay <= 0 || pay > MAX))) return { err: "Enter the monthly payment in dollars, or leave it blank.", f: "mt-pay" };
      if (pct == null || isNaN(pct) || pct <= 0 || pct > 100) return { err: "Enter the minimum's percent of the balance, like 1.", f: "mt-mp", open: true };
      if (floor == null || isNaN(floor) || floor < 0 || floor > MAX) return { err: "Enter the minimum's dollar floor, like 25, or 0 for none.", f: "mt-mf", open: true };
      var r = apr / 100 / 12;
      function run(fixed) {
        var b = B, m = 0, I = 0, first = null;
        while (b > 0.005 && m < 1200) {
          var i = b * r, due = b + i, p = fixed == null ? Math.max(i + pct / 100 * b, floor) : fixed;
          p = Math.min(p, due); if (first == null) first = p;
          b = due - p; I += i; m++;
        }
        return { m: m, I: I, first: first, done: b <= 0.005, left: b };
      }
      var mn = run(null), w = decCheck("mt-apr", apr, 100), lead, sum;
      var minTime = mn.done ? dur(mn.m) : "not paid off in 100 years";
      var rows = row("Paying only the minimum", minTime, (mn.done ? (r ? money(mn.I) + " in interest · " : "") + money(B + mn.I) + " in all · " : money(mn.left) + " still owed after 100 years · ") + "first minimum " + cash(mn.first));
      if (pay != null) {
        var i0 = B * r;
        if (pay <= i0) return { err: "At " + cash(pay) + " a month the balance never goes down: the first month's interest alone is " + cash(i0) + ". Enter more than that.", f: "mt-pay" };
        if (pay < mn.first - 0.005) return { err: cash(pay) + " is less than the first minimum payment, " + cash(mn.first) + ". Enter at least that.", f: "mt-pay" };
        var fx = run(pay), saveI = mn.I - fx.I, saveM = mn.m - fx.m;
        rows += row("Paying " + cash(pay) + " a month", dur(fx.m), (r ? money(fx.I) + " in interest · " : "") + money(B + fx.I) + " in all");
        lead = "Paying " + cash(pay) + " a month, you'd be done in " + dur(fx.m) + (r ? " and pay " + money(fx.I) + " in interest" : "");
        if (!mn.done) lead += ". Paying only the minimum, the card wouldn't be paid off in 100 years.";
        else if (saveM > 0) lead += r ? ", " + money(saveI) + " less than paying only the minimum, and " + dur(saveM) + " sooner." : ", " + dur(saveM) + " sooner than paying only the minimum.";
        else lead += ".";
        sum = cash(pay) + " a month: " + short(fx.m) + (r ? " · " + money(fx.I) + " interest" : "");
      } else {
        lead = mn.done ? "Paying only the minimum, you'd be done in " + dur(mn.m) + (r ? " and pay " + money(mn.I) + " in interest." : ".")
          : "Paying only the minimum, the card wouldn't be paid off in 100 years.";
        sum = "Minimum only: " + (mn.done ? short(mn.m) + (r ? " · " + money(mn.I) + " interest" : "") : "not paid off in 100 years");
      }
      return { lead: lead, sum: sum, res: '<dl class="rb-res">' + rows + "</dl>", warn: w, spoken: lead,
        extra: 'The <a href="../articles/credit-card-minimum-payments.html">minimum payment box</a> on your statement shows your card issuer\'s own estimate of paying only the minimum.' };
    }
  };

  /* 2. A car loan by length */
  T.car = {
    h: "Compare loan lengths",
    fields: [
      { id: "mt-price", key: "c", label: "Price, with any taxes and fees you'd finance", pre: "$", ex: 35000, name: "the price", cls: "rb-wide", hint: "If you owe more on a trade-in than it's worth, add the difference here." },
      { id: "mt-down", key: "d", label: "Down payment and trade-in", pre: "$", ex: null, name: "the down payment", optional: true, cls: "rb-wide" },
      { id: "mt-apr", key: "r", label: "Interest rate (APR)", post: "%", ex: 6.9, name: "the rate", hint: "From the offer you have, or your bank or credit union." }
    ],
    form: function () { var F = this.fields; return field(F[0]) + field(F[1]) + field(F[2]); },
    notes: '<p class="rb-note">Payments are the standard monthly loan payment at the rate shown, with no extra fees. A dealer\'s quote can differ by a few dollars.</p>',
    run: function (v) {
      var P = v["mt-price"], D = v["mt-down"] == null ? 0 : v["mt-down"], a = v["mt-apr"];
      if (P == null || !(P > 0) || P > MAX) return { err: "Enter the price in dollars, up to $100 million.", f: "mt-price" };
      if (isNaN(D) || D < 0) return { err: "Enter the down payment in dollars, or leave it blank.", f: "mt-down" };
      if (D >= P) return { err: "The down payment covers the whole price, so there's nothing to borrow.", f: "mt-down" };
      if (a == null || isNaN(a) || a < 0 || a > 40) return { err: "Enter the rate as a yearly percent under 40, like 6.9.", f: "mt-apr" };
      var L = P - D, r = a / 100 / 12, out = [];
      [48, 60, 72, 84].forEach(function (n) {
        var p = r ? L * r / (1 - Math.pow(1 + r, -n)) : L / n;
        var owe = function (k) { return k >= n ? 0 : r ? L * Math.pow(1 + r, k) - p * (Math.pow(1 + r, k) - 1) / r : L - p * k; };
        out.push({ n: n, p: p, I: p * n - L, o5: Math.max(owe(60), 0) });
      });
      var t = '<div class="table-scroll"><table class="rb-t"><caption class="sr">The loan at four lengths</caption><thead><tr><th>Loan length</th><th>Monthly payment</th><th>Total interest</th><th>Still owed after 5 years</th></tr></thead><tbody>' +
        out.map(function (o) { return "<tr><td>" + o.n / 12 + " years</td><td class=\"rb-tbill\">" + money(o.p) + "</td><td>" + money(o.I) + "</td><td>" + money(o.o5) + "</td></tr>"; }).join("") +
        "</tbody></table></div>";
      /* differences from the rounded table figures, so the sentence matches the table */
      var f = out[1], s = out[3], dp = Math.round(f.p) - Math.round(s.p), dI = Math.round(s.I) - Math.round(f.I);
      var lead = (L === P ? "" : "Borrowing " + money(L) + ". ") + "The 7-year loan's payment is " + money(dp) + " a month less than the 5-year loan's" + (r ? ", and it costs " + money(dI) + " more in interest." : ".");
      return { lead: lead, sum: "7 years vs. 5: " + money(dp) + " a month less" + (r ? " · " + money(dI) + " more interest" : ""), res: t, warn: decCheck("mt-apr", a, 40),
        spoken: lead + " After five years you'd still owe " + money(s.o5) + " on the 7-year loan.",
        extra: "After five years you'd still owe " + money(s.o5) + " on the 7-year loan. A new car has <a href=\"https://tflcar.com/2026/03/used-car-depreciation-five-years-iseecars-study/\">typically lost around 40% of its value</a> by then." };
    }
  };

  /* 3. What a payment plan costs */
  var LATER = { 52: "A week later", 26: "Two weeks later", 24: "Half a month later", 12: "A month later" };
  T.plan = {
    h: "Add up a payment plan",
    kinds: {
      rto: { b: "Rent-to-own", amt: "Price if you bought it today", nm: "the price", ex: { "mt-amt": 612, "mt-pmt": 38.99, "mt-n": 48 }, freq: "52", first: "0", hint: "The store's cash price, or what the same item costs elsewhere." },
      payday: { b: "Payday loan", amt: "Cash you get", nm: "the cash you get", ex: { "mt-amt": 300, "mt-pmt": 345, "mt-n": 1 }, freq: "26", first: "1", hint: "A payday loan is usually one payment, the loan plus the fee, on your next payday." },
      bnpl: { b: "Pay in 4", amt: "Price", nm: "the price", ex: { "mt-amt": 180, "mt-pmt": 45, "mt-n": 4 }, freq: "26", first: "0", hint: "Pay-in-4 plans usually take the first payment at checkout." },
      other: { b: "Something else", amt: "Price, or the cash you get", nm: "the price", ex: { "mt-amt": 1000, "mt-pmt": 95, "mt-n": 12 }, freq: "12", first: "1", hint: "Any plan of equal payments: a loan, a lease or an installment plan." }
    },
    fields: [
      { id: "mt-amt", key: "a", label: "Price if you bought it today", pre: "$", name: "the price", cls: "rb-wide" },
      { id: "mt-pmt", key: "p", label: "Each payment", pre: "$", name: "the payment" },
      { id: "mt-n", key: "n", label: "Number of payments", name: "the number of payments" }
    ],
    selects: [{ id: "mt-freq", key: "f", name: "how often" }, { id: "mt-first", key: "s", name: "the first payment" }],
    form: function () {
      var F = this.fields, K = this.kinds;
      return '<div class="rb-seg ku-kinds" role="group" aria-label="What kind of plan?">' +
        Object.keys(K).map(function (k, i) { return '<button type="button" data-k="' + k + '" aria-pressed="' + (i === 0) + '">' + K[k].b + "</button>"; }).join("") +
        '</div><p class="rb-hint" id="mt-kh"></p>' +
        field(F[0]) + '<div class="rb-pair">' + field(F[1]) + field(F[2]) + "</div>" +
        '<div class="rb-pair">' + select("mt-freq", "How often", [["52", "Every week"], ["26", "Every two weeks"], ["24", "Twice a month"], ["12", "Every month"]]) +
        select("mt-first", "First payment", [["0", "When you get it"], ["1", "A week later"]]) + "</div>";
    },
    notes: '<p class="rb-note">The yearly rate is the annual percentage rate a loan with these payments would carry, figured close to the method in the federal disclosure rules and counting everything above the price as the cost of borrowing. Rent-to-own and some paycheck apps usually aren\'t treated as loans under federal law, so they don\'t have to show a rate.</p>',
    run: function (v) {
      var A = v["mt-amt"], p = v["mt-pmt"], n = v["mt-n"], per = +$("mt-freq").value, today = $("mt-first").value === "0", K = this.kinds[kind];
      var what = K.nm.replace(/^the /, "");
      if (A == null || !(A > 0) || A > MAX) return { err: "Enter the " + what + " in dollars, up to $100 million.", f: "mt-amt" };
      if (p == null || !(p > 0) || p > MAX) return { err: "Enter the amount of each payment, in dollars.", f: "mt-pmt" };
      if (n == null || !(n >= 1) || n !== Math.floor(n) || n > 600) return { err: "Enter the number of payments as a whole number, like 48.", f: "mt-n" };
      var tot = p * n, extra = tot - A, times = tot / A, rate = null, why = "", rs;
      var fin = A - (today ? p : 0), m = today ? n - 1 : n;
      /* a single payment two weeks (or a week) out: the rate's period is the loan's term in days, as the disclosure rules do */
      var yr = m === 1 && n === 1 && (per === 26 || per === 52) ? 365 / (per === 26 ? 14 : 7) : per;
      if (m === 0) why = "with one payment when you get it, there's no time to put a rate on";
      else if (fin <= 0) why = "the first payment covers the price, so there's no loan to put a rate on";
      else if (Math.abs(extra) < 0.005) rate = 0;
      else {
        var f = function (r) { var s = 0; for (var k = 1; k <= m; k++) s += p / Math.pow(1 + r, k); return s - fin; };
        var lo = -0.99, hi = 50;
        if (f(hi) > 0) rate = Infinity;
        else { for (var it = 0; it < 200; it++) { var mid = (lo + hi) / 2; if (f(mid) > 0) lo = mid; else hi = mid; } rate = (lo + hi) / 2 * yr; }
      }
      if (rate === null) rs = "–";
      else if (rate === Infinity || rate > 10) rs = "more than 1,000%";
      else if (Math.abs(rate) < 0.0005) rs = "0%";
      else if (rate < 0) rs = "below 0%";
      else rs = rate >= 1 ? Math.round(rate * 100).toLocaleString("en-US") + "%" : (rate * 100).toFixed(1) + "%";
      var forWhat = kind === "payday" ? "for " + cash(A) + " in cash" : "for something priced at " + cash(A), lead;
      if (Math.abs(extra) < 0.005) lead = "You'd pay " + cash(tot) + " " + forWhat + ": nothing extra for paying over time.";
      else if (extra < 0) lead = "You'd pay " + cash(tot) + " " + forWhat + ", " + cash(-extra) + " less than the " + what + ".";
      else lead = "You'd pay " + cash(tot) + " " + forWhat + ", " + cash(extra) + " more" + (times >= 1.95 ? ", about " + num(Math.round(times * 10) / 10) + " times as much." : ".") +
        (rate != null && rate > 0 ? " As a yearly rate, that's " + (rs.indexOf("more") === 0 ? rs : "about " + rs) + "." : "");
      var share = Math.round(Math.abs(extra) / A * 100);
      var rows = row("Total you'd pay", cash(tot), n + (n === 1 ? " payment" : " payments") + " of " + cash(p)) +
        row("Extra over the " + what, extra < 0 ? "−" + cash(-extra) : cash(extra), Math.abs(extra) < 0.005 ? "" : (extra < 0 ? "−" : "") + share.toLocaleString("en-US") + "% of the " + what) +
        row("Yearly rate it works out to", rs, rate == null ? why : "as an annual percentage rate (APR)");
      var weeks = m * 52 / per, span = weeks < 1 ? "" : weeks < 9 ? Math.round(weeks) + (Math.round(weeks) === 1 ? " week" : " weeks") : dur(Math.round(weeks * 12 / 52));
      var ext = !span ? "" : (kind === "rto" ? "You'd own it after about " + span + "." : "Paid off in about " + span + ".");
      return { lead: lead, sum: cash(tot) + " in all · " + cash(extra) + " extra" + (rate != null && rate > 0 ? " · " + rs + " a year" : ""), res: '<dl class="rb-res">' + rows + "</dl>", spoken: lead, extra: ext };
    }
  };

  /* 4. The employer match */
  T.match = {
    h: "Check your match",
    fields: [
      { id: "mt-sal", key: "s", label: "Yearly pay", pre: "$", ex: 45000, name: "the pay", cls: "rb-wide" },
      { id: "mt-a1", key: "m1", label: "Adds this share of what you put in", post: "%", ex: 50, name: "the match rate", desc: "mt-fh" },
      { id: "mt-l1", key: "u1", label: "On up to this share of your pay", post: "%", ex: 6, name: "the match limit", desc: "mt-fh" },
      { id: "mt-a2", key: "m2", label: "Then adds this share", post: "%", ex: null, name: "the second step's rate", optional: true },
      { id: "mt-l2", key: "u2", label: "On the next share of your pay", post: "%", ex: null, name: "the second step's limit", optional: true },
      { id: "mt-c", key: "c", label: "Share of your pay you put in", post: "%", ex: 3, name: "what you put in" },
      { id: "mt-age", key: "g", label: "Your age now", ex: 25, name: "the age" },
      { id: "mt-ret", key: "t", label: "Retire at", ex: 65, name: "the retirement age" },
      { id: "mt-ret6", key: "x", label: "Yearly return", post: "%", ex: 6, name: "the return", hint: "An assumption, not a promise. Real returns go up and down." }
    ],
    form: function () {
      var F = this.fields;
      return field(F[0]) +
        '<fieldset class="ku-when"><legend>Your employer\'s match</legend><p class="rb-hint" id="mt-fh">Your plan\'s summary or your HR site gives the formula, often as "50% of the first 6%".</p>' +
        '<div class="rb-pair">' + field(F[1]) + field(F[2]) + "</div>" +
        '<details id="mt-more"><summary>A second step, if your plan has one</summary><p class="rb-note">Some plans match in two steps, such as 100% of the first 3% of pay and 50% of the next 2%.</p>' +
        '<div class="rb-pair">' + field(F[3]) + field(F[4]) + "</div></details></fieldset>" +
        '<fieldset class="ku-when"><legend>What you put in</legend>' + field(F[5]) + "</fieldset>" +
        '<fieldset class="ku-when"><legend>What a missed match could grow to</legend><div class="rb-pair">' + field(F[6]) + field(F[7]) + "</div>" + field(F[8]) + "</fieldset>";
    },
    notes: '<p class="rb-note">Growth assumes the same amount each year, invested at the start of each year at the return shown, with no taxes or fees. Matching money may not be yours right away: if it vests all at once, a plan can make you wait up to three years; if it vests a bit each year, up to six.</p>',
    run: function (v) {
      var S = v["mt-sal"], a1 = v["mt-a1"], l1 = v["mt-l1"], a2 = v["mt-a2"], l2 = v["mt-l2"], c = v["mt-c"];
      if (S == null || !(S > 0) || S > MAX) return { err: "Enter your yearly pay in dollars, up to $100 million.", f: "mt-sal" };
      if (a1 == null || isNaN(a1) || a1 < 0 || a1 > 200) return { err: "Enter the match as a percent of what you put in, like 50.", f: "mt-a1" };
      if (l1 == null || isNaN(l1) || l1 <= 0 || l1 > 100) return { err: "Enter how much of your pay the match covers, like 6.", f: "mt-l1" };
      var two = a2 != null || l2 != null;
      if (two && (a2 == null || isNaN(a2) || a2 < 0 || a2 > 200)) return { err: "Enter the second step's match as a percent, like 50, or leave both boxes blank.", f: "mt-a2", open: true };
      if (two && (l2 == null || isNaN(l2) || l2 <= 0 || l1 + l2 > 100)) return { err: "Enter how much more of your pay the second step covers, like 2, or leave both boxes blank.", f: "mt-l2", open: true };
      if (c == null || isNaN(c) || c < 0 || c > 100) return { err: "Enter what you put in as a percent of your pay, like 3 (or 0).", f: "mt-c" };
      if (!two) { a2 = 0; l2 = 0; }
      var mf = function (x) { return S * (a1 / 100 * Math.min(x, l1) + a2 / 100 * Math.min(Math.max(x - l1, 0), l2)) / 100; };
      var full = l1 + l2, got = mf(c), max = mf(full), miss = max - got, you = S * c / 100;
      var w = decCheck("mt-a1", a1, 200) || decCheck("mt-l1", l1, 100) || decCheck("mt-c", c, 100) ||
        (you > 24500 ? "Check: " + money(you) + " is more than the 2026 limit on your own contributions, $24,500 (higher if you're 50 or older)." : "");
      var rows = row("You put in", money(you), pc(c) + " of " + money(S)) + row("Your employer adds", money(got)) +
        row("The full match", money(max), "if you put in " + pc(full) + " or more") + row("Left behind each year", money(miss));
      var lead, grow = "", extra = "", soft = null, sum;
      if (max <= 0) { lead = "With these settings your employer adds nothing."; sum = "No match with these settings"; }
      else if (miss < 0.5) { lead = "You're getting the full match: " + money(got) + " a year from your employer."; sum = "Full match: " + money(got) + " a year"; extra = "The growth boxes are used only when part of the match is left behind."; }
      else {
        lead = "You're leaving " + money(miss) + " a year of your employer's match behind. Putting in " + pc(full) + " of your pay would get all of it.";
        sum = money(miss) + " a year left behind";
        var need = S * full / 100;
        extra = "Putting in " + pc(full) + " of " + money(S) + " is " + money(need) + " a year, about " + money(need / 26) + " a paycheck if you're paid every two weeks.";
        var age = v["mt-age"], ret = v["mt-ret"], g = v["mt-ret6"];
        if (age == null || isNaN(age) || age < 14 || age > 90 || age !== Math.floor(age)) soft = { err: "To see what it could grow to, enter your age now as a whole number, like 25.", f: "mt-age" };
        else if (ret == null || isNaN(ret) || ret !== Math.floor(ret) || ret <= age || ret > 100) soft = { err: "To see what it could grow to, enter a retirement age older than your age now, like 65.", f: "mt-ret" };
        else if (g == null || isNaN(g) || g < 0 || g > 20) soft = { err: "To see what it could grow to, enter a yearly return between 0 and 20 percent, like 6.", f: "mt-ret6" };
        else {
          var n = ret - age, r = g / 100, fv = r ? miss * (Math.pow(1 + r, n) - 1) / r * (1 + r) : miss * n;
          rows += row("What that could grow to", "about " + hundreds(fv), money(miss) + " a year from " + age + " to " + ret + " at " + pc(g) + " a year, in future dollars");
          grow = " Invested from " + age + " to " + ret + " at " + pc(g) + " a year, it could grow to about " + hundreds(fv) + ".";
          extra += " The growth is in future dollars: prices will rise too, so it would buy less than that sum does today.";
        }
      }
      return { lead: lead, sum: sum, res: '<dl class="rb-res">' + rows + "</dl>", warn: w, spoken: lead + grow, extra: extra, soft: soft };
    }
  };


  /* 5. What a rate change does to a payment (Nov 11). The starting rates are Freddie Mac's weekly averages, written onto
     the mount by tools/build_articles.py (data-r30, data-y30, data-r15, data-y15, data-week), so the page still makes no
     requests. The loan-length switch appears only when the 15-year average is there. */
  var RD = (function () {
    var g = function (k) { var x = parseFloat(mount.getAttribute(k)); return isFinite(x) && x > 0 ? x : null; };
    return { 30: { r: g("data-r30"), y: g("data-y30") }, 15: { r: g("data-r15"), y: g("data-y15") }, wk: mount.getAttribute("data-week") || "" };
  })();
  function rate2(x) { return x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 }) + "%"; }   /* 6.5 prints as 6.50% */
  function pmt(L, a, n) { var r = a / 1200; return r ? L * r / (1 - Math.pow(1 + r, -n)) : L / n; }
  function carries(p, a, n) { var r = a / 1200; return r ? p * (1 - Math.pow(1 + r, -n)) / r : p * n; }
  T.rate = {
    h: "Your loan at this rate, and a point either side",
    fields: [
      { id: "mt-hp", key: "h", label: "Home price", pre: "$", ex: 400000, name: "the home price", cls: "rb-wide" },
      { id: "mt-dn", key: "d", label: "Down payment", ex: 20, name: "the down payment",
        say: function (x) { return $("mt-du").value === "p" ? pc(x) : cash(x); },
        post: '<select id="mt-du" aria-label="Down payment in percent or in dollars"><option value="p">% of the price</option><option value="d">dollars</option></select>' },
      { id: "mt-rt", key: "r", label: "Interest rate", post: "%", ex: RD[30].r, name: "the rate", say: rate2, hint: "The yearly rate on the loan." }
    ],
    selects: [{ id: "mt-du", key: "u", name: "percent or dollars" }].concat(RD[15].r ? [{ id: "mt-term", key: "t", name: "the loan length" }] : []),
    form: function () {
      var F = this.fields;
      return field(F[0]) + field(F[1]) + (RD[15].r ? select("mt-term", "Loan length", [["30", "30 years"], ["15", "15 years"]]) : "") + field(F[2]);
    },
    notes: '<p class="rb-note">This is principal and interest only. It leaves out property tax, homeowner\'s insurance, mortgage insurance and any homeowners\' association dues, which are usually collected with the payment. It is arithmetic, not a quote or advice; a lender\'s offer depends on your credit, the loan type and the points you pay.</p>',
    term: function () { var el = $("mt-term"); return el ? Number(el.value) : 30; },
    init: function (calc) {
      var F = this.fields, me = this, cur = 30;
      /* keep: the numbers came from a link, so the rate box is left alone */
      me.sync = function (keep) {
        var t = me.term(), held = parse($("mt-rt").value) === RD[cur].r;   /* the rate follows the loan length only while it is still the average */
        F[2].ex = RD[t].r; cur = t;
        if (RD[t].r && RD.wk) $("mt-rt-h").textContent = "Starts at Freddie Mac's average for a " + t + "-year fixed loan, week ending " + RD.wk + ".";
        if (held && !keep && RD[t].r) $("mt-rt").value = RD[t].r.toFixed(2);
        calc();
      };
      if ($("mt-term")) $("mt-term").addEventListener("change", function () { me.sync(false); });
    },
    run: function (v) {
      var P = v["mt-hp"], d = v["mt-dn"], a = v["mt-rt"], pctDown = $("mt-du").value === "p", t = this.term(), n = t * 12;
      if (P == null || !(P > 0) || P > MAX) return { err: "Enter the home price in dollars, up to $100 million.", f: "mt-hp" };
      if (d == null) d = 0;
      if (isNaN(d) || d < 0) return { err: "Enter the down payment, or leave it blank for none.", f: "mt-dn" };
      var D = pctDown ? P * d / 100 : d;
      if (D >= P) return { err: "The down payment covers the whole price, so there's nothing to borrow.", f: "mt-dn" };
      if (a == null || isNaN(a) || a < 0 || a > 25) return { err: "Enter the rate as a yearly percent under 25, like " + (RD[t].r || 7).toFixed(2) + ".", f: "mt-rt" };
      var L = P - D, p = pmt(L, a, n), lo = a - 1, hi = a + 1, isAvg = a === RD[t].r;
      var lead = "On a " + t + "-year loan of " + money(L) + ", principal and interest at " + rate2(a) + " is about " + money(p) + " a month.";
      var rows = "", say = "";
      if (lo >= 0) { rows += row("One point lower, at " + rate2(lo), money(pmt(L, lo, n)) + " a month"); say += " One point lower, at " + rate2(lo) + ", it would be about " + money(pmt(L, lo, n)) + "."; }
      rows += row("One point higher, at " + rate2(hi), money(pmt(L, hi, n)) + " a month"); say += " One point higher, at " + rate2(hi) + ", about " + money(pmt(L, hi, n)) + ".";
      if (isAvg && RD[t].y) rows += row("At the average a year ago, " + rate2(RD[t].y), money(pmt(L, RD[t].y, n)) + " a month");
      var same = "The same " + money(p) + " a month would carry a loan of about " + hundreds(carries(p, hi, n)) + " at " + rate2(hi) +
        (lo >= 0 ? " and about " + hundreds(carries(p, lo, n)) + " at " + rate2(lo) : "") + ".";
      var total = a > 0 ? "Over " + t + " years, interest at " + rate2(a) + " adds up to about " + hundreds(p * n - L) + ", on top of the " + money(L) + " borrowed." : "";
      var w = [decCheck("mt-rt", a, 25)];
      if (D < 0.2 * P) w.push("With less than 20% down, a conventional loan usually requires mortgage insurance, which this figure leaves out.");
      return { lead: lead, sum: t + " years at " + rate2(a) + ": " + money(p) + " a month",
        res: '<dl class="rb-res">' + rows + '</dl><p class="rb-dnote">' + same + "</p>" + (total ? '<p class="rb-dnote">' + total + "</p>" : ""),
        warn: w.filter(Boolean).join(" "), spoken: lead + say };
    }
  };

  /* 6. What savings grow to (Nov 19, Money Basics). Interest is added monthly at the rate that compounds to the APY over
     twelve months; deposits at the end of each month, the starting amount at the start. Every shown figure is whole
     dollars, and interest is shown as balance less deposits, so the three always add up. */
  function grow(S, D, apy, yrs) {
    var m = Math.pow(1 + apy / 100, 1 / 12) - 1, b = S, put = S, ys = [], cross = null;
    for (var y = 1; y <= yrs; y++) {
      var b0 = b;
      for (var k = 0; k < 12; k++) b = b * (1 + m) + D;
      put += 12 * D;
      var yi = b - b0 - 12 * D;                                  /* interest earned during this year */
      if (cross == null && D > 0 && apy > 0 && yi > 12 * D) cross = { y: y, i: yi };
      ys.push({ y: y, put: Math.round(put), bal: Math.round(b) });
    }
    return { bal: Math.round(b), put: Math.round(put), ys: ys, cross: cross };
  }
  function years(n) { return n + (n === 1 ? " year" : " years"); }
  function yrs1(x) { return x < 100 ? num(Math.round(x * 10) / 10) : Math.round(x).toLocaleString("en-US"); }   /* 17.7, 183 */
  /* Nov 19 follow-up: two fill-in rates for the compare box (the national average, and the Fed's weekly 3-month Treasury
     yield written onto the mount by tools/build_articles.py as data-tb, hidden without it), and the buying-power line
     from the 12-month CPI change as the page text prints it (data-cpi12, data-cpim; left out without it). */
  var NAT = 0.38, TB = parseFloat(mount.getAttribute("data-tb")), CPI12 = mount.getAttribute("data-cpi12"), CPIM = mount.getAttribute("data-cpim");
  if (!(TB > 0)) TB = null;
  function buying(r, P, full) {                                  /* "gains about 0.3% in buying power a year", "loses about 3.2%" */
    var g = ((1 + r / 100) / (1 + P / 100) - 1) * 100, x = (Math.round(Math.abs(g) * 10) / 10).toFixed(1);
    if (Math.abs(g) < 0.05) return "about keeps even";
    return (g > 0 ? "gains" : "loses") + " about " + x + "%" + (full ? " in buying power a year" : "");
  }
  T.save = {
    h: "See what your savings could grow to",
    fields: [
      { id: "mt-st", key: "s", label: "Starting amount", pre: "$", ex: null, name: "the starting amount", optional: true, hint: "What's in the account now, if anything." },
      { id: "mt-dep", key: "d", label: "Added each month", pre: "$", ex: 100, name: "the monthly deposit", hint: "Enter 0 if you won't add any." },
      { id: "mt-apy", key: "r", label: "Yearly rate (APY)", post: "%", ex: 4, name: "the rate", hint: "On your statement or the bank's site." },
      { id: "mt-cmp", key: "c", label: "Compare with another rate", post: "%", ex: NAT, name: "the rate to compare", optional: true, hint: "Such as your current account's. The example uses the national average." },
      { id: "mt-yrs", key: "y", label: "Number of years", ex: 5, name: "the years" }
    ],
    form: function () {
      var F = this.fields;
      var fill = '<div class="mt-fill"><span id="mt-fill-l">Or fill in:</span> <span class="rb-seg" role="group" aria-labelledby="mt-fill-l">' +
        '<button type="button" data-v="' + NAT + '" aria-pressed="false">National average (' + NAT + '%)</button>' +
        (TB ? '<button type="button" data-v="' + TB + '" aria-pressed="false">3-month Treasury bill (' + TB.toFixed(2) + '%)</button>' : "") + "</span></div>";
      return '<div class="rb-pair mt-pair2">' + field(F[0]) + field(F[1]) + "</div>" +
        '<div class="rb-pair mt-pair2">' + field(F[2]) + field(F[3]) + "</div>" + fill + field(F[4]);
    },
    notes: '<p class="rb-note">This assumes the rate stays the same and leaves out taxes and fees. Deposits are added at the end of each month.</p>',
    yrsOpen: null,                                               /* the reader's own choice to open or fold the table, once made */
    init: function (calc) {
      var me = this;
      mount.addEventListener("click", function (ev) {
        var s = ev.target.closest && ev.target.closest("#mt-yrs-d > summary");
        if (s) me.yrsOpen = !s.parentNode.open;                   /* the state it is about to take */
        var b = ev.target.closest && ev.target.closest(".mt-fill button");
        if (b) { show("mt-cmp", Number(b.getAttribute("data-v"))); calc(); }
      });
    },
    post: function () {                                          /* a fill-in button reads pressed while the box holds its rate */
      var x = parse($("mt-cmp").value);
      [].forEach.call(mount.querySelectorAll(".mt-fill button"), function (b) { b.setAttribute("aria-pressed", String(x === Number(b.getAttribute("data-v")))); });
    },
    run: function (v) {
      var S = v["mt-st"], D = v["mt-dep"], a = v["mt-apy"], c = v["mt-cmp"], n = v["mt-yrs"];
      if (S == null) S = 0;
      if (D == null) D = 0;
      if (isNaN(S) || S < 0 || S > MAX) return { err: "Enter the starting amount in dollars, up to $100 million, or leave it blank.", f: "mt-st" };
      if (isNaN(D) || D < 0 || D > MAX) return { err: "Enter what you'd add each month in dollars, up to $100 million, or 0.", f: "mt-dep" };
      if (!(S > 0) && !(D > 0)) return { err: "Enter a starting amount, a monthly deposit or both.", f: "mt-dep" };
      if (a == null || isNaN(a) || a < 0 || a > 25) return { err: "Enter the rate as a yearly percent from 0 to 25, like 4.", f: "mt-apy" };
      if (isNaN(c) || (c != null && (c < 0 || c > 25))) return { err: "Enter the rate to compare as a yearly percent from 0 to 25, or leave it blank.", f: "mt-cmp" };
      if (n == null || isNaN(n) || n !== Math.floor(n) || n < 1 || n > 60) return { err: "Enter the number of years as a whole number from 1 to 60, like 5.", f: "mt-yrs" };
      if (c === a) c = null;                                     /* the same rate twice compares nothing */
      var G = grow(S, D, a, n), I = G.bal - G.put, Y = years(n), H = c != null ? grow(S, D, c, n) : null;
      var lead;
      if (a === 0) lead = "In " + Y + " you'd have " + money(G.put) + ", just what you put in: at 0% there's no interest.";
      else if (!(D > 0)) lead = "In " + Y + ", " + cash(S) + " left alone would grow to about " + money(G.bal) + ", with " + money(I) + " in interest.";
      else lead = "In " + Y + " you'd have about " + money(G.bal) + ": the " + money(G.put) + " you put in plus " + money(I) + " in interest.";
      if (H) {
        var hi = H.bal - H.put;
        if (c === 0) lead += D > 0 ? " At 0%, you'd have just the " + money(H.put) + " you put in." : " At 0%, it would stay " + money(H.put) + ".";
        else lead += D > 0 ? " At " + pc(c) + ", the same deposits would grow to about " + money(H.bal) + ", with " + money(hi) + " in interest." : " At " + pc(c) + ", it would grow to about " + money(H.bal) + ".";
      }
      var how = !(D > 0) ? cash(S) + " at the start" : S > 0 ? cash(S) + " to start, then " + cash(D) + " a month for " + Y : cash(D) + " a month for " + Y;
      var rows = row("Balance after " + Y, money(G.bal), "at " + pc(a) + " a year (APY)") + row("What you put in", money(G.put), how) + row("Interest earned", money(I));
      if (H) {
        var d = (G.bal - G.put) - (H.bal - H.put);
        rows += row("At " + pc(c) + " instead", money(H.bal), money(H.bal - H.put) + " in interest, " + (d === 0 ? "the same" : money(Math.abs(d)) + (d > 0 ? " less" : " more")));
      }
      rows += a > 0 ? row("Money left alone doubles in", "about " + yrs1(Math.log(2) / Math.log(1 + a / 100)) + " years", "at " + pc(a) + "; the rule of 72 (72 ÷ " + num(a) + ") gives " + yrs1(72 / a))
        : row("Money left alone doubles in", "never, at 0%");
      var res = '<dl class="rb-res">' + rows + "</dl>";
      if (G.cross && G.cross.y > 1)
        res += '<p class="rb-dnote">In year ' + G.cross.y + ", interest adds about " + money(G.cross.i) + ", more than the " + cash(12 * D) + " you put in that year. From then on, interest adds more each year than your deposits do.</p>";
      var open = this.yrsOpen != null ? this.yrsOpen : n <= 10;
      var head = H ? "<th>Year</th><th>Put in so far</th><th>Balance at " + pc(a) + "</th><th>Balance at " + pc(c) + "</th>" : "<th>Year</th><th>Put in so far</th><th>Interest so far</th><th>Balance</th>";
      res += '<details id="mt-yrs-d"' + (open ? " open" : "") + "><summary>Year by year (" + Y + ')</summary><div class="table-scroll"><table class="rb-t"><caption class="sr">Year by year</caption><thead><tr>' + head + "</tr></thead><tbody>" +
        G.ys.map(function (o, i) {
          return "<tr><td>" + o.y + "</td><td>" + money(o.put) + "</td>" + (H ? "<td>" + money(o.bal) + "</td><td>" + money(H.ys[i].bal) + "</td>" : "<td>" + money(o.bal - o.put) + "</td><td>" + money(o.bal) + "</td>") + "</tr>";
        }).join("") + "</tbody></table></div></details>";
      var w = decCheck("mt-apy", a, 25) || (c != null ? decCheck("mt-cmp", c, 25) : "") ||
        (a > 5 ? "Check: at more than 5%, this is closer to an assumption about investing than a savings rate. Investments that can earn more can also lose money, and nobody can promise any rate." : "");
      var extra = "The balance is in future dollars: prices will rise too, so it would buy less than that sum does today. " +
        (a > 0 ? "The balance keeps up with prices only if they rise less than " + pc(a) + " a year." : "At 0%, it loses buying power whenever prices rise.");
      var P = parseFloat(CPI12);
      if (P > 0 && CPIM) {                                       /* last year's published change at that pace, never a forecast */
        var more = c != null ? ", and money earning " + pc(c) + " " + buying(c, P, false) : "";
        extra += a > 0 ? " Prices rose " + CPI12 + "% over the 12 months to " + CPIM + ". At that pace, money earning " + pc(a) + " " + buying(a, P, true) + more + "."
          : " Prices rose " + CPI12 + "% over the 12 months to " + CPIM + "; at that pace, money earning 0% " + buying(0, P, false) + " a year" + more + ".";
      }
      return { lead: lead, sum: Y + ": " + (a > 0 ? "about " + money(G.bal) + " · " + money(I) + " interest" : money(G.bal) + " · no interest"), res: res, warn: w, spoken: lead, extra: extra };
    }
  };

  /* 7. What you take home per hour (Nov 19). Take-home pay comes from the reader's pay stub, so there are no tax tables;
     the hours are the hours worked, paid or not, plus the commute, for each week worked. The national figure (BLS average
     hourly earnings, production and nonsupervisory, not seasonally adjusted) is written onto the mount by
     tools/build_articles.py (data-pay, data-paym) and left out without it. The hours box under the results turns a price
     into hours of the reader's own work. */
  var PAY = mount.getAttribute("data-pay"), PAYM = mount.getAttribute("data-paym");
  var EVERY = { 52: "every week", 26: "every two weeks", 24: "twice a month", 12: "once a month" };
  var WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  function word(n) { return n <= 10 ? WORDS[n] : n.toLocaleString("en-US"); }
  function hrs1(x) { var r = Math.round(x * 10) / 10; return r === Math.round(r) ? String(Math.round(r)) : r.toFixed(1); }   /* 5, 4.2 */
  function hoursOf(h) {                                          /* about 50 minutes · about 4.9 hours · about 67 hours */
    if (h < 1) { var mn = Math.max(5, Math.round(h * 60 / 5) * 5); return mn >= 60 ? "about 1 hour" : "about " + mn + " minutes"; }
    if (h < 10) { var x = hrs1(h); return "about " + x + (x === "1" ? " hour" : " hours"); }
    return "about " + Math.round(h).toLocaleString("en-US") + " hours";
  }
  function fortyWeeks(h) {                                       /* in 40-hour weeks, to the nearest quarter */
    var q = Math.round(h / 40 * 4) / 4, w = Math.floor(q), f = q - w;
    if (q < 1) return "";
    var s = f === 0 ? "about " + word(w) : f === 0.25 ? "a little over " + word(w) : f === 0.5 ? "about " + word(w) + " and a half" : "almost " + word(w + 1);
    return s + " 40-hour " + (w === 1 && f < 0.5 ? "week" : "weeks");
  }
  T.hour = {
    h: "Work out what you keep per hour",
    maxNames: 2,
    fields: [
      { id: "mt-th", key: "t", label: "Take-home pay per paycheck", pre: "$", ex: 1850, name: "the take-home pay", cls: "rb-wide", hint: "The net pay line on your stub, after taxes, insurance and retirement." },
      { id: "mt-hw", key: "h", label: "Hours you work in a typical week", ex: 45, name: "the hours", hint: "Including hours you aren't paid for, like staying late or answering email at home." },
      { id: "mt-cm", key: "m", label: "Commute, minutes each way", ex: 30, name: "the commute", hint: "Door to door. Enter 0 if you work from home." },
      { id: "mt-cd", key: "d", label: "Days you commute a week", ex: 5, name: "the commuting days" },
      { id: "mt-cc", key: "c", label: "Getting to work, a month", pre: "$", ex: 250, name: "the cost of getting to work", hint: "Gas, parking, tolls and fares. Leave out car payments and insurance you'd pay anyway." },
      { id: "mt-oc", key: "o", label: "Other costs of working, a month", pre: "$", ex: null, name: "the other costs", optional: true, hint: "Anything you pay only because you work." },
      { id: "mt-wo", key: "w", label: "Weeks off with pay a year", ex: 2, name: "the weeks off", hint: "Vacation and paid holidays. Unpaid time off already shows in your pay." },
      { id: "mt-gp", key: "g", label: "Pay before taxes per paycheck", pre: "$", ex: 2500, name: "the pay before taxes", optional: true, cls: "rb-wide", hint: "The gross pay line. Adds a comparison with the national figure." },
      { id: "mt-pr", key: "p", label: "Price", pre: "$", ex: 15, name: "the price", cls: "rb-wide" }
    ],
    selects: [{ id: "mt-fq", key: "f", name: "how often you're paid" }, { id: "mt-pf", key: "q", name: "how often you pay it" }],
    form: function () {
      var F = this.fields;
      return '<div class="rb-pair mt-pair2">' + field(F[0]) + select("mt-fq", "Paid", [["52", "Every week"], ["26", "Every two weeks"], ["24", "Twice a month"], ["12", "Once a month"]]) + "</div>" +
        '<div class="mt-trio">' + field(F[1]) + field(F[2]) + field(F[3]) + "</div>" +
        '<div class="rb-pair mt-pair2">' + field(F[4]) + field(F[5]) + "</div>" + field(F[6]) +
        '<details id="mt-more" open><summary>More detail: your pay before taxes</summary>' + field(F[7]) + "</details>";
    },
    notes: function (F) {
      return '<div class="mt-conv"><h3 class="ku-h" id="mt-conv-h">What something costs in hours of work</h3>' +
        '<div class="rb-pair mt-pair2">' + field(F[8]) + select("mt-pf", "How often", [["o", "Once"], ["m", "Every month"], ["y", "Every year"]]) + "</div>" +
        '<p class="mt-convout" id="mt-convout"></p></div>';
    },
    init: function () { $("mt-fq").value = "26"; $("mt-pf").value = "m"; },
    run: function (v) {
      var th = v["mt-th"], per = Number($("mt-fq").value), hw = v["mt-hw"], cm = v["mt-cm"], cd = v["mt-cd"], cc = v["mt-cc"], oc = v["mt-oc"], wo = v["mt-wo"], gp = v["mt-gp"], pr = v["mt-pr"];
      if (th == null || !(th > 0) || th > 1e6) return { err: "Enter your take-home pay per paycheck in dollars, up to $1 million.", f: "mt-th" };
      if (hw == null || isNaN(hw) || hw < 1 || hw > 120) return { err: "Enter the hours you work in a typical week, from 1 to 120.", f: "mt-hw" };
      if (cm == null || isNaN(cm) || cm < 0 || cm > 300) return { err: "Enter the commute in minutes each way, from 0 to 300.", f: "mt-cm" };
      if (cd == null && cm === 0) cd = 0;
      if (cd == null || isNaN(cd) || cd < 0 || cd > 7) return { err: "Enter the days you commute a week, from 0 to 7.", f: "mt-cd" };
      if (cc == null || isNaN(cc) || cc < 0 || cc > MAX) return { err: "Enter what getting to work costs a month in dollars, or 0.", f: "mt-cc" };
      if (isNaN(oc) || (oc != null && (oc < 0 || oc > MAX))) return { err: "Enter other costs of working a month in dollars, or leave it blank.", f: "mt-oc" };
      if (wo == null || isNaN(wo) || wo < 0 || wo > 20 || wo !== Math.floor(wo)) return { err: "Enter weeks off with pay as a whole number from 0 to 20.", f: "mt-wo" };
      if (isNaN(gp) || (gp != null && (gp <= th || gp > 1e6))) return { err: "Enter pay before taxes per paycheck, more than your take-home, or leave it blank.", f: "mt-gp", open: true };
      var weeks = 52 - wo, year = th * per, cost = 12 * (cc + (oc || 0)), left = year - cost;
      var workH = hw * weeks, perWk = cm * 2 * cd / 60, commH = perWk * weeks, allH = workH + commH;
      var atWork = year / workH, per1 = left / allH, fmt = function (x) { return money(x, true); };
      var lead, second = "", sum;
      if (left <= 0) { lead = "Counting what it costs to get to work, there's nothing left per hour: the costs come to more than your take-home pay."; sum = "Nothing left per hour"; }
      else {
        if (commH > 0 && cost > 0) lead = "Counting your commute and what it costs to get there, you take home about " + fmt(per1) + " for each hour you give to work.";
        else if (commH > 0) lead = "Counting your commute, you take home about " + fmt(per1) + " for each hour you give to work.";
        else if (cost > 0) lead = "Counting the costs of working, you take home about " + fmt(per1) + " for each hour you work.";
        else lead = "You take home about " + fmt(per1) + " for each hour you work.";
        if (commH > 0) second = " Leaving out the commute and its costs, it's about " + fmt(atWork) + " an hour.";
        else if (cost > 0) second = " Leaving out those costs, it's about " + fmt(atWork) + " an hour.";
        sum = "about " + fmt(per1) + " an hour" + (commH > 0 ? ", counting the commute" : "");
      }
      var rows = row("Take-home a year", money(year), cash(th) + " " + EVERY[per]);
      if (cost > 0) rows += row("Costs of working", "−" + money(cost), [cc ? cash(cc) + " a month to get to work" : "", oc ? cash(oc) + " a month other costs" : ""].filter(Boolean).join(" and ")) + row("Left", money(left));
      rows += row("Hours at work", Math.round(workH).toLocaleString("en-US"), num(hw) + " a week for " + weeks + (weeks === 1 ? " week" : " weeks"));
      if (commH > 0) rows += row("Hours commuting", Math.round(commH).toLocaleString("en-US"), hrs1(perWk) + " a week") + row("Hours given to work", Math.round(allH).toLocaleString("en-US"));
      rows += row("Per hour", left > 0 ? fmt(per1) : "–");
      var ex = [];
      if (commH > 0) {
        var yr = commH >= 100 ? Math.round(commH / 10) * 10 : Math.round(commH), fw = fortyWeeks(commH);
        ex.push("Your commute adds " + hrs1(perWk) + (hrs1(perWk) === "1" ? " hour" : " hours") + " a week, about " + yr.toLocaleString("en-US") + " hours a year" + (fw ? ": " + fw : "") + ".");
      }
      if (gp != null) {
        var gy = gp * per, kept = Math.round(Math.max(left, 0) / gy * 100);
        ex.push("Before taxes and deductions, your pay comes to about " + fmt(gy / workH) + " for each hour you work. About " + kept + "¢ of each dollar of it is left after taxes, deductions" + (cost > 0 ? " and the costs of working." : "."));
        if (PAY && PAYM) ex.push("The national average for production and nonsupervisory workers was $" + PAY + " an hour in " + PAYM + ", before taxes, counted per hour paid.");
      }
      var w = hw > 80 ? "Check: " + num(hw) + " hours a week is more than most full-time work. Is that the number you meant?"
        : cm > 120 ? "Check: " + num(cm) + " minutes each way is a " + hrs1(cm * 2 / 60) + "-hour round trip. Is that the number you meant?"
        : gp != null && gp > 3 * th ? "Check: take-home is less than a third of pay before taxes. If your stub's net pay is after a large one-time deduction, use a typical check." : "";
      /* the hours box: a price in hours of the reader's own work */
      var soft = null, conv = "";
      if (isNaN(pr) || (pr != null && (pr < 0 || pr > 1e7))) soft = { err: "Enter a price in dollars, up to $10 million.", f: "mt-pr" };
      else if (pr != null && pr > 0) {
        if (left <= 0) conv = "With nothing left per hour after the costs of working, there's no figure to turn this into hours.";
        else {
          var h = pr / per1, q = $("mt-pf").value, wk = hw + perWk, wks = function (x) { return x >= wk ? ", about " + (x / wk < 10 ? (Math.round(x / wk * 10) / 10).toFixed(1) : Math.round(x / wk)) + " of your work weeks" : ""; };
          if (q === "m") conv = cash(pr) + " a month comes to " + hoursOf(h) + " of your work a month, " + hoursOf(12 * h) + " a year.";
          else if (q === "y") conv = cash(pr) + " a year comes to " + hoursOf(h) + " of your work" + wks(h) + ".";
          else conv = cash(pr) + " comes to " + hoursOf(h) + " of your work" + wks(h) + ".";
        }
      }
      this.conv = conv;
      return { lead: lead + second, sum: sum, res: '<dl class="rb-res">' + rows + "</dl>", warn: w, spoken: lead + second + (conv ? " " + conv : ""), extra: ex.join(" "), soft: soft };
    },
    post: function (R) { $("mt-convout").textContent = R.err ? "" : this.conv || ""; }
  };

  /* 8. Paying for leads (Dec 13, 2026; revised after two UX reviews, Dec 13) */
  function repeatPhrase(b) {
    var n = Math.round(1 / b);
    if (b < 1 && Math.abs(1 / b - n) < 1e-9) return "1 repeat job every " + n + " years";
    return num(b) + (b === 1 ? " repeat job" : " repeat jobs") + " a year";
  }
  T.leads = {
    h: "Work out what leads cost for each job you book",
    maxNames: 2,
    shareHint: "The link carries your lead spending, job prices and costs, so anyone who opens it will see them.",
    fields: [
      { id: "mt-lp", key: "p", label: "What you paid for leads in a month", pre: "$", ex: 600, name: "what you paid", cls: "rb-wide", hint: "Last month's bill or a typical month's, whether the service charges for each lead, a set amount or by the click. Use the same month for the leads and jobs below. A yearly membership goes under More detail." },
      { id: "mt-ln", key: "l", label: "New leads you got", ex: 12, name: "the leads", hint: "Requests, calls or messages from new customers that the service sent that month." },
      { id: "mt-jw", key: "w", label: "Jobs you booked from them", ex: 3, name: "the jobs booked", hint: "Count each new customer once, even if the work comes later." },
      { id: "mt-jr", key: "r", label: "What a typical job brings in", pre: "$", ex: 600, name: "what a job brings in", cls: "rb-wide" },
      { id: "mt-jc", key: "c", label: "What the job costs you", pre: "$", ex: 380, name: "the job's costs", cls: "rb-wide", hint: "Parts, materials, helpers' pay and fuel. Leave out your own time, overhead like insurance and the truck, and what you pay for leads." },
      { id: "mt-fee", key: "f", label: "Membership or other fees, a year", pre: "$", ex: null, name: "the yearly fees", optional: true, hint: "Some services charge a yearly membership on top of what you pay for leads." },
      { id: "mt-rep", key: "b", label: "Repeat jobs a new customer brings in a year", ex: null, name: "the repeat jobs", optional: true, hint: "Work that customer brings back without your paying the service again: 1, say, or 0.5 for one every two years." }
    ],
    form: function () {
      var F = this.fields;
      return field(F[0]) + '<div class="rb-pair mt-pair2">' + field(F[1]) + field(F[2]) + "</div>" +
        '<div class="rb-pair mt-pair2">' + field(F[3]) + field(F[4]) + "</div>" +
        '<details id="mt-more"><summary>More detail: yearly fees and repeat customers</summary>' + field(F[5]) + field(F[6]) + "</details>";
    },
    notes: '<p class="rb-note">This uses one typical job and one typical month. Leave out leads the service refunded or credited. It doesn\'t count the time spent answering leads that never turn into work.</p>',
    /* Dec 13: a shared link (or anything typed) with fees or repeat jobs opens More detail, so the figures driving the result are in view */
    post: function () { var m = $("mt-more"); if (m && !m.open && (($("mt-fee").value || "").trim() || ($("mt-rep").value || "").trim())) m.open = true; },
    run: function (v) {
      var paid = v["mt-lp"], L = v["mt-ln"], W = v["mt-jw"], R = v["mt-jr"], C = v["mt-jc"], fee = v["mt-fee"], b = v["mt-rep"], soft = null;
      if (paid == null || isNaN(paid) || paid < 0) return { err: "Enter what you paid for leads in a month, in dollars, or 0.", f: "mt-lp" };
      if (paid > 1e6) return { err: "This tool takes up to $1,000,000 a month.", f: "mt-lp" };
      if (L == null || isNaN(L) || L < 0) return { err: "Enter the number of new leads you got that month, or 0.", f: "mt-ln" };
      if (L > 10000) return { err: "This tool takes up to 10,000 leads a month.", f: "mt-ln" };
      if (W == null || isNaN(W) || W < 0) return { err: "Enter the jobs you booked from those leads, or 0.", f: "mt-jw" };
      if (W > L) return { err: num(W) + (W === 1 ? " job" : " jobs") + " from " + num(L) + (L === 1 ? " lead" : " leads") + " is more jobs than leads. Count only jobs booked from " + (L === 1 ? "that lead." : "those " + num(L) + "."), f: "mt-jw" };
      if (R == null || !(R > 0) || R > MAX) return { err: "Enter what a typical job brings in, in dollars.", f: "mt-jr" };
      if (C == null || isNaN(C) || C < 0 || C > MAX) return { err: "Enter what the job costs you, in dollars, or 0.", f: "mt-jc" };
      if (C > R) return { err: "The job costs " + money(C - R) + " more than it brings in, so no number of jobs can cover what the leads cost. Check the two job figures.", f: "mt-jc" };
      if (C === R) return { err: "The job leaves nothing after its costs, so no number of jobs can cover what the leads cost. Check the two job figures.", f: "mt-jc" };
      if (isNaN(fee) || (fee != null && (fee < 0 || fee > MAX))) { soft = { err: "Enter the yearly fees in dollars, or leave it blank. The result leaves them out for now.", f: "mt-fee", open: true }; fee = null; }
      if (isNaN(b) || (b != null && b < 0)) { soft = soft || { err: "Enter the repeat jobs as a number, like 1, or leave it blank. The result leaves them out for now.", f: "mt-rep", open: true }; b = null; }
      else if (b != null && b > 100) { soft = soft || { err: "This tool takes up to 100 repeat jobs a year. The result leaves them out for now.", f: "mt-rep", open: true }; b = null; }
      var spend = paid + (fee || 0) / 12, prof = R - C, perLead = L > 0 ? paid / L : null;
      var paidSub = cash(paid) + " paid" + (fee ? " plus " + cash(fee / 12) + " a month of yearly fees" : "") + (perLead != null && perLead > 0 ? " · " + cash(perLead) + " a lead" : "");
      var jobSub = "out of " + money(prof) + " left on a job (" + money(R) + " brought in, " + money(C) + " to do it)";
      var noRep = b ? ", not counting repeat work" : "";
      if (spend === 0) {
        var l0 = "With nothing paid for leads, each job leaves its full " + money(prof) + " after costs" + (W > 0 ? ": " + money(W * prof) + " a month from " + num(W) + (W === 1 ? " job." : " jobs.") : ".");
        return { lead: l0, sum: money(prof) + " a job after costs", res: '<dl class="rb-res">' + row("Left on a job after its costs", money(prof), money(R) + " brought in, " + money(C) + " to do it") + "</dl>", spoken: l0, soft: soft };
      }
      var needJobs = Math.ceil(spend / prof - 1e-9), lead, sum, rows;
      if (W === 0) {
        lead = (L === 0 ? "With no leads sent, the " : "With no jobs booked, the ") + money(spend) + " paid for leads bought no work. It takes " + needJobs + (needJobs === 1 ? " job" : " jobs") + " a month, at " + money(prof) + " each after costs, to cover it.";
        rows = row("Paid for leads, a month", money(spend), (fee ? cash(paid) + " plus " + cash(fee / 12) + " a month of yearly fees · " : "") + (L === 0 ? "no leads sent" : "no jobs booked from " + num(L) + (L === 1 ? " lead" : " leads"))) +
          row("Jobs a month to cover the leads", String(needJobs), "at " + money(prof) + " left on each job after its costs");
        return { lead: lead, sum: (L === 0 ? "No leads sent · " : "No jobs booked · ") + money(spend) + " paid", res: '<dl class="rb-res">' + rows + "</dl>", spoken: lead, soft: soft };
      }
      var perJob = spend / W, net = W * prof - spend, keep = prof - perJob;
      var even = Math.abs(net) < 1;
      var one = W === 1, keepR = Math.round(keep), aboutJob = !one && Math.abs(keep - keepR) >= 0.005 ? "about " : "";
      if (even) lead = "Each job's " + money(perJob) + " in leads uses up the " + money(prof) + " the job leaves after its costs, so nothing is left for overhead or to pay you for the work.";
      else if (net > 0) lead = "Each job you book costs " + money(perJob) + " in leads, out of the " + money(prof) + " the job leaves after its costs. That leaves " + (one ? money(keep) + " from the one job" : aboutJob + money(keep) + " a job, " + money(net) + " a month,") + " for overhead and to pay you for the work.";
      else lead = "Each job you book costs " + money(perJob) + " in leads, more than the " + money(prof) + " the job leaves after its costs. After their costs, the jobs leave " + money(-net) + " a month less than the leads cost.";
      rows = row("Left after leads, a month", even ? "$0" : money(net), (one ? "from 1 job" : money(keep) + " a job") + noRep);   /* Tom, Dec 13: a loss shows a minus sign */
      rows += row("Leads cost for each job booked", money(perJob), paidSub + " · " + num(W) + " of your " + num(L) + " leads booked · " + jobSub);
      if (even) needJobs = W;                                      /* within a dollar of even: the jobs booked cover it */
      var diff = needJobs - W;
      rows += row("Jobs a month to cover the leads", String(needJobs), (diff > 0 ? diff + " more than you booked" : "you booked " + num(W)) + noRep);
      sum = even ? "Leads use up all " + money(prof) + " a job leaves" : (net > 0 ? money(net) + " a month left" : money(-net) + " a month short") + " · " + money(perJob) + " in leads per job";
      if (b) {
        var yr = W * prof * (1 + b) - spend, rp = repeatPhrase(b);
        lead += " " + (yr >= 0 ? "Counting " : "Even counting ") + rp + " from each new customer, the jobs from these leads leave " + money(Math.abs(yr)) + (yr >= 0 ? " more" : " less") + " than the leads cost, over the next year.";
        rows += row("Over a year, with repeat work", money(yr), rp + " from each new customer");
        sum = (even ? "Even after leads" : net > 0 ? money(net) + " a month left" : money(-net) + " a month short") + " · with repeat work, " + money(Math.abs(yr)) + (yr >= 0 ? " ahead" : " behind") + " over a year";
      }
      return { lead: lead, sum: sum, res: '<dl class="rb-res">' + rows + "</dl>", spoken: lead, soft: soft };
    }
  };

  /* 9. What a gig hour pays (Dec 26, 2026; mocked and reviewed Dec 25). The IRS business mileage rate
     comes from the mount (data-rate, in cents; data-ratep, the months it covers) so the build can keep it current. */
  var GRATE = Number(mount.getAttribute("data-rate")) || 76, GRATEP = mount.getAttribute("data-ratep") || "July to December 2026";
  /* hours typed as 37.5, 37:30 or 37h 30m */
  function hm(raw) {
    var s = String(raw == null ? "" : raw).trim().toLowerCase(); if (s === "") return null;
    var m = s.match(/^(\d+)\s*:\s*(\d{0,2})$/) || s.match(/^(\d+)\s*h(?:ours?|rs?)?\s*(?:(\d{1,2})\s*m(?:in(?:utes?|s)?)?)?$/);
    if (m) { var mins = Number(m[2] || 0); return mins < 60 ? Number(m[1]) + mins / 60 : NaN; }
    return parse(s);
  }
  T.gig = {
    h: "Work out what one week left for each hour",
    maxNames: 2,
    shareHint: "The link carries your pay, tips, hours and miles, so anyone who opens it will see them.",
    fields: [
      { id: "mt-gp", key: "p", label: "What the apps paid you for the week, before tips", pre: "$", ex: 620, name: "the pay", cls: "rb-wide", hint: "Fares, delivery pay, bonuses and promotions, from the app's weekly summary. Add your apps together." },
      { id: "mt-gt", key: "t", label: "Tips for the week", pre: "$", ex: 180, name: "the tips", cls: "rb-wide", hint: "In the app and in cash. Enter 0 if there were none." },
      { id: "mt-gh", key: "h", label: "Hours online", ex: 38, name: "the hours online", hint: "All the time you were logged in and available, waiting included. If two apps were open at once, count the hour once. 37:30 or 37.5 both work." },
      { id: "mt-gx", key: "x", label: "Hours on a trip or delivery", ex: null, name: "the hours on trips", optional: true, hint: "Apps often call this active or engaged time. Leave it blank if you don't have it." },
      { id: "mt-gm", key: "m", label: "Miles driven for the work", ex: 520, name: "the miles", hint: "From leaving for your first pickup to your last drop-off, the miles between trips included. If you only have the app's trip miles, the miles between trips aren't in them. Enter 0 for a bicycle or on foot." },
      { id: "mt-gc", key: "c", label: "What a mile costs you", post: "¢", ex: null, name: "your cost per mile", optional: true, hint: "In cents. Left blank, this uses the IRS rate for " + GRATEP + ", " + num(GRATE) + " cents, which stands in for gas, upkeep, insurance and the car's loss of value. The tax line uses the IRS rate either way." },
      { id: "mt-go", key: "o", label: "Other costs of the work for the week", pre: "$", ex: null, name: "the other costs", optional: true, cls: "rb-wide", hint: "Tolls and parking the app didn't pay back, and the work's share of your phone bill. Leave out anything already in your cost per mile." }
    ],
    form: function () {
      var F = this.fields;
      return '<div class="rb-pair mt-pair2">' + field(F[0]) + field(F[1]) + "</div>" +
        '<div class="rb-pair mt-pair2">' + field(F[2]) + field(F[3]) + "</div>" + field(F[4]) +
        '<details id="mt-more"><summary>More detail: your own cost per mile and other costs</summary>' + field(F[5]) + field(F[6]) + "</details>";
    },
    notes: '<p class="rb-note">This uses one week. It leaves out federal and state income tax, which depend on the rest of your household\'s income, and any time the work takes that the app doesn\'t log. A wage at a job is quoted before the worker\'s own Social Security and Medicare tax of 7.65%, and the employer pays for its miles and costs, so these figures are not a direct match for an hourly wage. Entering a slow week and a busy week shows the range.</p>',
    init: function (calc) {
      ["mt-gh", "mt-gx"].forEach(function (id) {                   /* 37:30 becomes 37.5 once the reader leaves the box, so links and the example line can read it */
        $(id).addEventListener("change", function () { var raw = $(id).value, x = hm(raw); if (/[:hm]/i.test(raw) && x != null && !isNaN(x)) { $(id).value = String(Math.round(x * 100) / 100); calc(); } });
      });
    },
    post: function () { var m = $("mt-more"); if (m && !m.open && (($("mt-gc").value || "").trim() || ($("mt-go").value || "").trim())) m.open = true; },
    run: function (v) {
      var pay = v["mt-gp"], tips = v["mt-gt"], H = hm($("mt-gh").value), X = hm($("mt-gx").value), mi = v["mt-gm"], cpm = v["mt-gc"], oth = v["mt-go"], soft = null;
      var fmt = function (x) { return money(x, true); };
      if (pay == null || isNaN(pay) || pay < 0) return { err: "Enter what the apps paid you for the week, in dollars, or 0.", f: "mt-gp" };
      if (pay > 20000) return { err: "This tool takes up to $20,000 for a week.", f: "mt-gp" };
      if (tips == null) tips = 0;                                  /* a blank tips box is no tips */
      if (isNaN(tips) || tips < 0) return { err: "Enter the week's tips in dollars, or 0.", f: "mt-gt" };
      if (tips > 20000) return { err: "This tool takes up to $20,000 in tips for a week.", f: "mt-gt" };
      if (H == null || isNaN(H) || !(H > 0)) return { err: "Enter the hours you were online that week as a number, like 37.5 or 37:30.", f: "mt-gh" };
      if (H > 168) return { err: "A week has 168 hours. Enter the hours you were online in one week.", f: "mt-gh" };
      if (mi == null || isNaN(mi) || mi < 0) return { err: "Enter the miles you drove for the work, or 0.", f: "mt-gm" };
      if (mi > 10000) return { err: "This tool takes up to 10,000 miles for a week.", f: "mt-gm" };
      if (X != null && (isNaN(X) || X <= 0)) { soft = { err: "Enter the hours on a trip as a number, like 24 or 24:15, or leave it blank. The result leaves them out for now.", f: "mt-gx" }; X = null; }
      else if (X != null && X > H) { soft = { err: num(X) + " hours on a trip is more than the " + num(H) + " hours online. The result leaves the trip hours out for now.", f: "mt-gx" }; X = null; }
      var own = GRATE / 100, yours = false;
      if (cpm != null) {
        if (isNaN(cpm) || cpm < 0 || cpm > 500) soft = soft || { err: "Enter your cost per mile in cents, like 45, or leave it blank. The result uses the IRS rate for now.", f: "mt-gc", open: true };
        else { own = cpm / 100; yours = true; }
      }
      if (isNaN(oth) || (oth != null && (oth < 0 || oth > 20000))) { soft = soft || { err: "Enter your other costs in dollars, up to $20,000, or leave it blank. The result leaves them out for now.", f: "mt-go", open: true }; oth = null; }
      oth = oth || 0;
      var total = pay + tips, mile = mi * own, base = Math.max(0, total - mi * GRATE / 100 - oth), se = base * 0.9235 * 0.153;
      var costs = mile + oth + se, net = total - costs;
      if (Math.abs(net) < 0.005 || Math.abs(net / H) < 0.005) net = 0;   /* within half a cent of even, for the week or for an hour, is even */
      var perH = net / H, perX = X ? net / X : null, grossH = total / H, off = [];
      if (mile >= 0.005) off.push("the miles");
      if (oth) off.push("your other costs");
      if (se >= 0.005) off.push("self-employment tax");
      var lead, sum;
      if (total === 0 && costs < 0.005) { lead = "Nothing came in that week and no costs were entered."; sum = "Nothing in, nothing out"; }
      else if (total === 0) { lead = "Nothing came in that week, and the costs came to " + fmt(costs) + "."; sum = fmt(costs) + " in costs, nothing in"; }
      else if (net === 0) { lead = "The week's costs came to the same as what it brought in. Nothing was left for the hours."; sum = "Nothing left for the hours"; }
      else if (net < 0) {
        lead = "The week's costs came to " + fmt(-net) + " more than it brought in. That is " + fmt(-perH) + " short for each hour online.";
        sum = fmt(-net) + " short for the week";
      } else {
        lead = (off.length ? "After " + andList(off) + ", the week left about " : "The week left about ") + fmt(perH) + " for each hour online" + (perX != null ? " and " + fmt(perX) + " for each hour on a trip" : "") + "." +
          (off.length ? " Before " + (off.length > 1 ? "those were" : "that was") + " taken off, it was " + fmt(grossH) + (perX != null ? " and " + fmt(total / X) : "") + "." : "");
        sum = "about " + fmt(perH) + " an hour online" + (perX != null ? " · " + fmt(perX) + " an hour on a trip" : "");
      }
      var tipPc = total > 0 ? Math.round(100 * tips / total) : 0;
      var rows = row("Left for each hour online", fmt(perH), X != null ? "all " + num(H) + " hours online, waiting included" : "Counted over all " + num(H) + " hours online, waiting included. Add your hours on trips above to see it counted that way too.");
      if (perX != null) rows += row("Left for each hour on a trip", fmt(perX), num(X) + " of your " + num(H) + " hours online (" + Math.round(100 * X / H) + "%)");
      rows += row("Left for the week", fmt(net), "of " + fmt(total) + " in pay and tips");
      if (mi > 0) rows += row("Left for each mile driven", fmt(Math.abs(net / mi) < 0.005 ? 0 : net / mi), "pay and tips came to " + fmt(total / mi) + " a mile");
      rows += row("Pay and tips for each hour online, before costs", fmt(grossH), (perX != null ? fmt(total / X) + " for each hour on a trip" : "") + (perX != null && tips > 0 ? " · " : "") + (tips > 0 ? "tips were " + tipPc + "% of the week's " + fmt(total) : ""));
      if (mi > 0) rows += row("Cost of the miles", "−" + fmt(mile), num(mi) + " miles at " + num(own * 100) + "¢ a mile, " + (yours ? "your figure" : "the IRS rate. Your own cost may be lower or higher; enter it under More detail"));
      if (oth) rows += row("Other costs", "−" + fmt(oth));
      rows += row("Self-employment tax (Social Security and Medicare)", se >= 0.005 ? "−" + fmt(se) : "$0.00", base > 0
        ? "About 14.1% of " + fmt(base) + ": the week's pay and tips" + (mi > 0 || oth ? ", less " + andList([mi > 0 ? "the miles at the IRS rate" : "", oth ? "your other costs" : ""].filter(Boolean)) : "")
        : total === 0 ? "None: nothing came in" : "None. " + (mi > 0 ? "At the IRS rate of " + num(GRATE) + "¢ the miles" + (oth ? " and your other costs" : "") : "Your other costs") + " come to at least what the week brought in, so no tax is figured");
      if (se >= 0.005 && (mile >= 0.005 || oth)) rows += row("Left for each hour online, before self-employment tax", fmt((net + se) / H), "a wage at a job is quoted before the worker's share of this tax");
      var w = yours && cpm > 0 && cpm < 5 ? "Check: " + num(cpm) + " is read as " + num(cpm) + " cents a mile. For " + num(cpm * 100) + " cents, type " + num(cpm * 100) + "."
        : H < 1 ? "Check: under an hour is too short for a steady hourly figure." : "";
      var extra = "Whether waiting time counts as work is disputed." + (perX != null ? " Both ways of counting the hours are shown above." : " This tool shows the week both ways when you enter both kinds of hours.");
      return { lead: lead, sum: sum, res: '<dl class="rb-res">' + rows + "</dl>", warn: w, spoken: lead, extra: extra, soft: soft };
    }
  };

  /* ---------- wiring ---------- */
  var Tool = T[which];
  if (!Tool) return;
  var kind = Tool.kinds ? Object.keys(Tool.kinds)[0] : null, timer = null, lastEx = "", applied = "";
  mount.innerHTML = shell(Tool.h, Tool.form(), typeof Tool.notes === "function" ? Tool.notes(Tool.fields) : Tool.notes);
  if (Tool.shareHint) { var shH = mount.querySelector("#mt-share .rb-hint"); if (shH) shH.textContent = Tool.shareHint; }   /* Dec 13: a tool's own share warning */
  var SEL = Tool.selects || [];
  /* each box is described by its own hint, plus any shared hint (the kind hint, the match formula hint) */
  Tool.fields.forEach(function (f) { f.desc0 = [f.hint ? f.id + "-h" : "", f.desc || "", Tool.kinds && f.id === "mt-amt" ? "mt-kh" : ""].join(" ").trim(); });
  function exOf(f) { return Tool.kinds ? (Tool.kinds[kind].ex[f.id] != null ? Tool.kinds[kind].ex[f.id] : null) : f.ex; }
  function nameOf(f) { return Tool.kinds && f.id === "mt-amt" ? Tool.kinds[kind].nm : f.name; }
  function show(id, v) { $(id).value = v == null ? "" : Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 }); }
  function holdsEx(f) { var x = parse($(f.id).value), e = exOf(f); return e == null ? x === null : x === e; }
  function laterLabel() { var o = $("mt-first"); if (o) o.options[1].textContent = LATER[$("mt-freq").value]; }
  function setKind(k) {
    var K0 = Tool.kinds[kind], stale = Tool.fields.filter(holdsEx), fq = $("mt-freq").value === K0.freq, fs = $("mt-first").value === K0.first;
    kind = k; var K = Tool.kinds[k];
    [].forEach.call(mount.querySelectorAll(".ku-kinds button"), function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-k") === k)); });
    $("mt-amt-l").textContent = K.amt; $("mt-kh").textContent = K.hint;
    stale.forEach(function (f) { show(f.id, exOf(f)); });
    if (fq) $("mt-freq").value = K.freq;          /* each setting follows the new kind only if it still held the old kind's */
    if (fs) $("mt-first").value = K.first;
    laterLabel(); calc();
  }
  function exState() {
    var ex = Tool.fields.filter(function (f) { return !f.dflt; });
    var left = ex.filter(function (f) { return exOf(f) != null && holdsEx(f); });
    var blanks = ex.filter(function (f) { return exOf(f) == null; }).every(holdsEx);
    var sel = !Tool.kinds || ($("mt-freq").value === Tool.kinds[kind].freq && $("mt-first").value === Tool.kinds[kind].first);
    var all = left.length === ex.filter(function (f) { return exOf(f) != null; }).length && blanks && sel;
    var names = left.map(function (f) { return nameOf(f) + " (" + (f.say ? f.say(exOf(f)) : f.pre ? cash(exOf(f)) : f.post ? pc(exOf(f)) : exOf(f)) + ")"; });
    var k = Tool.maxNames;                                         /* Nov 19: a long list names the first few and counts the rest */
    if (k && names.length > k + 1) names = names.slice(0, k).concat([(names.length - k) + " other figures"]);
    return { all: all, left: names };
  }
  function mark(R) { var el = $(R.f); el.setAttribute("aria-invalid", "true"); el.setAttribute("aria-describedby", ((el.getAttribute("aria-describedby") || "") + " mt-e").trim()); if (R.open && $("mt-more")) $("mt-more").open = true; }
  function calc() {
    var v = {};
    Tool.fields.forEach(function (f) { v[f.id] = parse($(f.id).value); var el = $(f.id); el.removeAttribute("aria-invalid"); if (f.desc0) el.setAttribute("aria-describedby", f.desc0); else el.removeAttribute("aria-describedby"); });
    var R = Tool.run.call(Tool, v), ex = exState(), exEl = $("mt-ex");
    var exKey = ex.all ? "all" : ex.left.join("|");
    exEl.hidden = !exKey; exEl.innerHTML = ex.all ? "<strong>These are the example's figures.</strong> Replace them with yours." : exKey ? "<strong>Still the example's:</strong> " + andList(ex.left) + "." : "";
    var e = $("mt-e");
    if (R.err) {
      e.hidden = false; e.textContent = "! " + R.err; mark(R);
      $("mt-lead").hidden = true; $("mt-res").innerHTML = ""; $("mt-extra").hidden = true; $("mt-w").hidden = true; $("mt-share").hidden = true;
      $("mt-sumt").textContent = "No result yet: " + R.err; announce(R.err); place(); if (Tool.post) Tool.post(R); return;
    }
    e.hidden = !R.soft; e.textContent = R.soft ? "! " + R.soft.err : ""; if (R.soft) mark(R.soft);   /* a problem in an optional part keeps the main answer */
    $("mt-share").hidden = false; $("mt-copied").textContent = "";
    $("mt-lead").hidden = false; $("mt-lead").textContent = R.lead;
    $("mt-w").hidden = !R.warn; $("mt-w").textContent = R.warn || "";
    $("mt-res").innerHTML = R.res;
    $("mt-extra").hidden = !R.extra; $("mt-extra").innerHTML = R.extra || "";
    $("mt-sumt").textContent = (ex.all ? "Example: " : "") + R.sum;
    var exSay = exKey !== lastEx && exKey && exKey !== "all" ? " Still the example's: " + andList(ex.left) + "." : "";
    lastEx = exKey;
    announce((ex.all ? "Example figures. " : "") + R.spoken + (R.warn ? " " + R.warn : "") + (R.soft ? " " + R.soft.err : "") + exSay);
    if (Tool.post) Tool.post(R);                                   /* Nov 19: a tool's own after-step (fill-in buttons, the hours box) */
    place();
  }
  function announce(t) { clearTimeout(timer); timer = setTimeout(function () { $("mt-live").textContent = t; }, 700); }
  var queued = false;
  function place() {
    if (queued) return; queued = true;
    requestAnimationFrame(function () {
      queued = false;
      var H = window.innerHeight, top = $("mt-h").getBoundingClientRect().top, stuck = $("mt-sum").parentNode.getBoundingClientRect().top >= H - 1;
      var sum = $("mt-sum");   /* Dec 13: never hide the bar while it has keyboard focus (tabbing onto it scrolled the page and hid it) */
      sum.classList.toggle("off", !(top < H - 90 && stuck) && document.activeElement !== sum);
    });
  }
  window.addEventListener("scroll", place, { passive: true });
  $("mt-sum").addEventListener("focus", place);   /* focus can land while the bar is still fading out */
  $("mt-sum").addEventListener("blur", place);
  window.addEventListener("resize", place);
  $("mt-sum").addEventListener("click", function (ev) { ev.preventDefault(); $("mt-out").scrollIntoView({ block: "start" }); $("mt-out").focus({ preventScroll: true }); });

  /* share links: "#k=rto&a=612&p=38.99…" (the kind, if any, then each box by its key); a link with only a kind keeps that kind's examples */
  function link() {
    var parts = Tool.kinds ? ["k=" + kind] : [];
    Tool.fields.forEach(function (f) { var x = parse($(f.id).value); if (x != null && !isNaN(x)) parts.push(f.key + "=" + x); });
    SEL.forEach(function (s) { parts.push(s.key + "=" + $(s.id).value); });
    return location.href.split("#")[0] + "#" + parts.join("&");
  }
  function fromHash() {
    var raw = location.hash; if (!raw || raw === applied || raw === "#mt-out") return false;
    applied = raw;
    var h = {};
    try { raw.replace(/^#/, "").split("&").forEach(function (p) { var kv = p.split("="); if (kv[0]) h[kv[0]] = decodeURIComponent(kv[1] || ""); }); } catch (err) { return false; }
    var any = Tool.fields.some(function (f) { return h[f.key] != null; });
    if (Tool.kinds && Object.prototype.hasOwnProperty.call(Tool.kinds, h.k) && h.k !== kind) setKind(h.k);
    if (!any) return Tool.kinds && h.k != null;
    Tool.fields.forEach(function (f) { var x = Number(h[f.key]); $(f.id).value = h[f.key] != null && h[f.key] !== "" && isFinite(x) ? x.toLocaleString("en-US", { maximumFractionDigits: 6 }) : ""; });
    SEL.forEach(function (s) { var o = $(s.id); if (h[s.key] != null && [].some.call(o.options, function (x) { return x.value === h[s.key]; })) o.value = h[s.key]; });
    laterLabel();
    return true;
  }
  window.addEventListener("hashchange", function () { if (fromHash()) { if (Tool.sync) Tool.sync(true); else calc(); } });
  $("mt-copy").addEventListener("click", function () {
    var u = link(), out = $("mt-copied");
    var fallback = function () { out.innerHTML = '<label for="mt-link">Copy this link:</label> <input type="text" id="mt-link" readonly>'; $("mt-link").value = u; $("mt-link").focus(); $("mt-link").select(); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(function () { out.textContent = "Link copied."; }, fallback);
    else fallback();
  });

  Tool.fields.forEach(function (f) { $(f.id).addEventListener("input", calc); });
  SEL.forEach(function (s) { $(s.id).addEventListener("change", function () { if (s.id === "mt-freq") laterLabel(); calc(); }); });
  if (Tool.kinds) {
    [].forEach.call(mount.querySelectorAll(".ku-kinds button"), function (b) { b.addEventListener("click", function () { setKind(b.getAttribute("data-k")); }); });
    var K0 = Tool.kinds[kind]; $("mt-amt-l").textContent = K0.amt; $("mt-kh").textContent = K0.hint; $("mt-freq").value = K0.freq; $("mt-first").value = K0.first;
  }
  Tool.fields.forEach(function (f) { show(f.id, exOf(f)); });
  laterLabel();
  if (Tool.init) Tool.init(calc);                                  /* Nov 11: a tool can set itself up once its boxes exist */
  var linked = fromHash(); if (Tool.sync) Tool.sync(linked); else calc(); clearTimeout(timer);
})();

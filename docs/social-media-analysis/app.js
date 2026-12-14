/* Charts for the combined social media data story. Plain SVG, no dependencies. Reads window.IG, RD, YT, TR, TW (trends only: shares and peak-relative values). */
(function () {
  const IG = window.IG, RD = window.RD, YT = window.YT, TR = window.TR;
  const NS = "http://www.w3.org/2000/svg";
  const fmt = new Intl.NumberFormat("en-US");
  const pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
  const hourLabel = (h) => (h % 12 || 12) + (h < 12 ? "am" : "pm");
  const $ = (id) => document.getElementById(id);
  const COL = { ig: "var(--ig)", rd: "var(--rd)", yt: "var(--yt)" };

  // ---- helpers --------------------------------------------------------------
  function el(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function svg(container, w, h) {
    const s = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img" });
    $(container).replaceChildren(s);
    return s;
  }
  function text(parent, x, y, str, attrs = {}) {
    const t = el("text", Object.assign({ x, y }, attrs), parent);
    t.textContent = str;
    return t;
  }
  const tip = $("tip");
  function showTip(e, html) {
    tip.innerHTML = html;
    tip.style.opacity = 1;
    const r = tip.getBoundingClientRect();
    let x = e.clientX + 14, y = e.clientY + 14;
    if (x + r.width > innerWidth - 8) x = e.clientX - r.width - 14;
    if (y + r.height > innerHeight - 8) y = e.clientY - r.height - 14;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  const hideTip = () => (tip.style.opacity = 0);
  function hover(node, html) {
    node.addEventListener("mousemove", (e) => showTip(e, html()));
    node.addEventListener("mouseleave", hideTip);
  }
  const linear = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
  function yAxis(s, y, ticks, x0, x1, f) {
    ticks.forEach((t) => {
      el("line", { x1: x0, x2: x1, y1: y(t), y2: y(t), stroke: "var(--grid)" }, s);
      text(s, x0 - 6, y(t) + 4, f(t), { "text-anchor": "end" });
    });
  }
  function niceMax(v) {
    const p = Math.pow(10, Math.floor(Math.log10(v || 1)));
    return [1, 2, 2.5, 5, 10].map((m) => m * p).find((m) => m >= v);
  }
  function legend(id, series) {
    $(id).innerHTML = series.map((d) => `<span><i style="background:${d.color}"></i>${d.name}</span>`).join("");
  }
  function tiles(id, items) {
    $(id).innerHTML = items.map(([v, l]) => `<div class="tile"><div class="v">${String(v).charAt(0).toUpperCase() + String(v).slice(1)}</div><div class="l">${l}</div></div>`).join("");
  }
  const byYear = (years, vals) => Object.fromEntries(years.map((y, i) => [y, vals[i]]));

  // Line chart over years. series: [{name, color, data: {year: value}}]. events: [[fractional year, label]].
  function lines(id, series, { f = pct, max = null, events = [], y0 = 2013, H = 300 } = {}) {
    const all = series.flatMap((d) => Object.keys(d.data).map(Number));
    const lo = Math.max(y0, Math.min(...all)), hi = Math.max(...all);
    const W = 900, L = 48, R = 16, T = 12, B = 28;
    const s = svg(id, W, H);
    const x = linear(lo, hi, L + 12, W - R - 12);
    const vmax = max || niceMax(Math.max(...series.flatMap((d) => Object.values(d.data))));
    const y = linear(0, vmax, H - B, T);
    yAxis(s, y, [0, vmax / 4, vmax / 2, (3 * vmax) / 4, vmax], L, W - R, f);
    for (let yr = lo; yr <= hi; yr++) text(s, x(yr), H - 8, (hi - lo > 10 ? "'" + String(yr).slice(2) : String(yr)), { "text-anchor": "middle" });
    events.forEach(([t, label], i) => {
      el("line", { x1: x(t), x2: x(t), y1: T, y2: H - B, stroke: "var(--text-muted)", "stroke-dasharray": "4 4" }, s);
      text(s, x(t) + 6, T + 12 + i * 16, label, { class: "lbl" });
    });
    series.forEach((d) => {
      const pts = Object.entries(d.data).map(([k, v]) => [+k, v]).filter(([k]) => k >= lo).sort((a, b) => a[0] - b[0]);
      el("path", { d: pts.map(([k, v], i) => `${i ? "L" : "M"}${x(k)},${y(v)}`).join(""), fill: "none", stroke: d.color, "stroke-width": 2.5, "stroke-linejoin": "round" }, s);
      pts.forEach(([k, v]) => el("circle", { cx: x(k), cy: y(v), r: 3.5, fill: d.color, stroke: "var(--surface-1)", "stroke-width": 1.5 }, s));
    });
    const step = (x(hi) - x(lo)) / Math.max(1, hi - lo);
    for (let yr = lo; yr <= hi; yr++) {
      const hit = el("rect", { x: x(yr) - step / 2, y: T, width: step, height: H - T - B, fill: "transparent" }, s);
      hover(hit, () => `<b>${yr}</b><br>` + series.filter((d) => d.data[yr] != null)
        .map((d) => `<span class="chip" style="background:${d.color}"></span>${d.name} <span class="m">${f(d.data[yr])}</span>`).join("<br>"));
    }
    legend(id.replace(/-chart$/, "") + "-legend", series);
  }

  function bars(id, labels, vals, tipFmt, color, { labelEvery = 1, axisFmt = pct, W = 900, H = 220 } = {}) {
    const L = 44, R = 4, T = 8, B = 24;
    const s = svg(id, W, H);
    const max = niceMax(Math.max(...vals));
    const y = linear(0, max, H - B, T);
    yAxis(s, y, [0, max / 2, max], L, W - R, axisFmt);
    const bw = (W - L - R) / vals.length;
    vals.forEach((v, i) => {
      const x = L + i * bw + 2, top = y(v), base = H - B, w = bw - 4;
      const r = Math.min(4, (base - top) / 2, w / 2);
      el("path", { d: `M${x},${base}V${top + r}Q${x},${top} ${x + r},${top}H${x + w - r}Q${x + w},${top} ${x + w},${top + r}V${base}Z`, fill: color }, s);
      const hit = el("rect", { x: L + i * bw, y: T, width: bw, height: H - B - T, fill: "transparent" }, s);
      hover(hit, () => `<b>${labels[i]}</b><br>${tipFmt(v)}`);
      if (i % labelEvery === 0) text(s, x + w / 2, H - 6, labels[i], { "text-anchor": "middle" });
    });
  }

  // ---- data shaping -----------------------------------------------------------
  // Everything here is a share or a value relative to its peak year (peak = 1). No raw counts.
  const TW = window.TW;
  const Y = YT.per_year, A = IG.algorithm, RY = RD.per_year;
  const yt = (k) => Object.fromEntries(Y.filter((d) => d[k] != null).map((d) => [d.year, d[k]]));
  const ig = (k) => Object.fromEntries(A.map((d) => [d.year, d[k]]));
  const relPeak = (o) => { const m = Math.max(...Object.values(o)); return Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v / m])); };
  const rdSub = byYear(RD.subscribed.index, RD.subscribed.share);
  // Plain-language versions of a share, rounded.
  const words = (v) => {
    const f = [[1 / 10, "1 in 10"], [1 / 8, "1 in 8"], [1 / 6, "1 in 6"], [1 / 5, "1 in 5"], [1 / 4, "a quarter"], [1 / 3, "a third"], [2 / 5, "2 in 5"], [1 / 2, "half"], [3 / 5, "3 in 5"], [2 / 3, "two thirds"], [3 / 4, "three quarters"], [4 / 5, "4 in 5"], [9 / 10, "9 in 10"]];
    return f.reduce((b, c) => (Math.abs(c[0] - v) < Math.abs(b[0] - v) ? c : b))[1];
  };
  const round5 = (v) => Math.round(v * 20) * 5 + "%";
  const idx = (v) => Math.round(v * 100) + "% of peak";

  // ---- hero --------------------------------------------------------------------
  const igPeak = A.reduce((b, r) => (r.growth > b.growth ? r : b));
  const yt25 = Y.find((d) => d.year === 2025);

  // ---- 01 habit ------------------------------------------------------------------
  lines("habit-chart", [
    { name: "Reddit upvotes", color: COL.rd, data: byYear(RY.index, RY.upvotes) },
    { name: "YouTube likes", color: COL.yt, data: yt("likes") },
    { name: "Instagram likes", color: COL.ig, data: relPeak(ig("growth")) },
  ], { max: 1, y0: 2013, events: [[2020 + 7 / 12, "Reels launches"]] });
  const rdPeakI = RY.upvotes.indexOf(Math.max(...RY.upvotes));
  const reelPeak = A.find((d) => d.year === igPeak.year).reel_share;
  $("f-habit").innerHTML = `<b>Reddit faded as Instagram took off.</b> Reddit upvotes peaked in ${RY.index[rdPeakI]} and dropped to almost nothing by 2025. Instagram likes stayed flat for two years after Reels launched, then shot up to their peak in ${igPeak.year}, when about ${words(reelPeak)} likes were on Reels. YouTube stayed busy the whole time. Attention moved to whichever feed did the most picking for you.`;

  lines("talk", [
    { name: "Reddit posts & comments", color: COL.rd, data: byYear(RY.index, RY.written) },
    { name: "YouTube comments & chats", color: COL.yt, data: yt("talk") },
  ].concat(TW ? [{ name: "Tweets", color: "var(--tw)", data: TW.tweet_years }] : []), { max: 1 });
  $("f-talk").innerHTML = `<b>From participant to audience.</b> Recently it's been about ${Math.round(YT.likes_per_comment_recent / 10) * 10} YouTube likes for every comment` + (TW ? `, and hundreds of liked tweets for every one posted` : "") + `. Part of that is how much more there is to watch. About 6 billion people are online now, three quarters of the world (<a href="https://www.itu.int/itu-d/reports/statistics/2025/10/15/ff25-internet-use">ITU, 2025</a>), and since early 2025 about half of new articles on the web are mostly written by AI (<a href="https://www.axios.com/2026/05/15/human-vs-ai-written-articles">Graphite via Axios, 2026</a>). With that much being posted, there's less reason to add your own.`;

  const LQ = TR.lockdown.youtube, lq = Object.keys(LQ);
  bars("lockdown", lq.map((k) => k.replace("Q", " Q")), lq.map((k) => LQ[k]), idx, COL.yt, { labelEvery: 2 });
  (function markLockdown() {
    const s = $("lockdown").querySelector("svg"), i = lq.indexOf("2020Q1"), bw = (900 - 44 - 4) / lq.length, x = 44 + (i + 0.67) * bw;
    el("line", { x1: x, x2: x, y1: 8, y2: 196, stroke: "var(--text-muted)", "stroke-dasharray": "4 4" }, s);
  })();
  $("f-lockdown").innerHTML = `<b>The pandemic went to YouTube and Reddit, not Instagram.</b> Instagram's jump came two years later with Reels: the feed pulled people in, not the free time.`;

  // ---- 02 algorithm ---------------------------------------------------------------
  lines("top10", [
    { name: "YouTube", color: COL.yt, data: yt("top10_share") },
    { name: "Instagram", color: COL.ig, data: ig("top10_share") },
  ], { max: 1 });
  legend("top10-legend", [{ name: "YouTube", color: COL.yt }, { name: "Instagram", color: COL.ig }]);
  lines("subs", [
    { name: "Reddit (subscribed subreddits)", color: COL.rd, data: rdSub },
    { name: "YouTube (subscribed channels)", color: COL.yt, data: yt("subscribed_share") },
    { name: "Instagram (followed accounts)", color: COL.ig, data: ig("followed_share") },
  ], { max: 1 });
  legend("subs-legend", [{ name: "Reddit (subscribed subreddits)", color: COL.rd }, { name: "YouTube (subscribed channels)", color: COL.yt }, { name: "Instagram (followed accounts)", color: COL.ig }]);
  $("f-algo").innerHTML = `<b>Favorites stopped mattering.</b> The top 10 creators went from most of the likes to under 10%. Reddit, where you pick your communities, held out longest.`;

  const NA = TR.never_again;
  lines("once", [
    { name: "Instagram accounts", color: COL.ig, data: NA.instagram },
    { name: "YouTube channels", color: COL.yt, data: NA.youtube },
  ], { max: 1, y0: 2016 });
  $("f-once").innerHTML = `<b>Creators became disposable.</b> By 2025, about ${words(NA.youtube[2025])} new creators never got a second like.`;

  // ---- 03 short-form ---------------------------------------------------------------
  lines("short-chart", [
    { name: "Instagram: Reels", color: COL.ig, data: ig("reel_share") },
    { name: "YouTube: tagged #shorts", color: COL.yt, data: Object.fromEntries(Y.filter((d) => d.year >= 2017).map((d) => [d.year, d.short_share])) },
  ], { max: 1, events: [[2020 + 7 / 12, "Reels"], [2021 + 2 / 12, "Shorts"]] });
  $("f-short").innerHTML = `<b>Short video took over in two years.</b> It's the format where the app picks every item for you.`;


  lines("style", [
    { name: "Emoji in title", color: COL.yt, data: TR.emoji.youtube },
    { name: "ALL-CAPS word in title", color: "var(--other)", data: TR.caps.youtube },
  ], { max: 0.5, y0: 2016 });
  $("f-style").innerHTML = `<b>Titles are written for the swipe.</b> ALL-CAPS clickbait gave way to emoji and hashtags. AI-written captions may push it further, since chatbots love emoji.`;

  // ---- 04 doomscrolling ----------------------------------------------------------------
  tiles("doom-tiles", [
    [words(IG.binge_share), "Instagram likes came in sessions of 20+"],
    [words(yt25.binge_share), "2025 YouTube likes came in sessions of 20+"],
  ].concat(YT.watch_unsubscribed_share ? [[words(YT.watch_unsubscribed_share), "recently watched YouTube videos were from channels not subscribed to"]] : []));
  const by = Y.filter((d) => d.year >= 2016 && d.year < new Date().getFullYear());
  lines("binge-chart", [
    { name: "Likes in a 20+ like session", color: COL.yt, data: Object.fromEntries(by.map((d) => [d.year, d.binge_share])) },
    { name: "Liked videos tagged #shorts", color: "var(--red)", data: Object.fromEntries(by.map((d) => [d.year, d.short_share])) },
  ], { max: 0.4, y0: 2016, events: [[2021 + 2 / 12, "Shorts launches"]] });
  const pre = Y.filter((d) => d.year >= 2018 && d.year <= 2021), preMax = Math.max(...pre.map((d) => d.binge_share));
  $("f-doom").innerHTML = `<b>Long sessions took off the same year short video did.</b> From 2018 to 2021, almost none of the YouTube likes came in long runs (${preMax < 0.02 ? "about 1% at most" : "at most " + round5(preMax)}). Then Shorts started showing up in the likes in 2022, and long runs climbed every year after, to about ${words(yt25.binge_share)} of likes by 2025. On Instagram, where about 9 in 10 likes are now on Reels, it's about ${words(IG.binge_share)}. The more of the feed is short clips, the longer the sessions get.`;

  // ---- 05 feedback ---------------------------------------------------------------------
  lines("neg", [
    { name: "Dislikes", color: COL.yt, data: yt("dislikes") },
    { name: '"Not interested"', color: "var(--s7)", data: yt("not_interested") },
  ], { max: 1, events: [[2021 + 10 / 12, "Dislike counts hidden"]] });
  $("f-feedback").innerHTML = `<b>The feed hears almost nothing but "yes".</b> Dislikes collapsed after 2021, so the model learns from what gets engagement.`;

  // ---- 06 AI ------------------------------------------------------------------------
  lines("ai-chart", [
    { name: "Instagram: Tech & AI", color: COL.ig, data: byYear(IG.years, IG.tech) },
    { name: "Reddit: Science, Tech & Data", color: COL.rd, data: byYear(RD.years, RD.tech) },
    { name: "YouTube: AI in title", color: COL.yt, data: Object.fromEntries(Y.filter((d) => d.year >= 2017).map((d) => [d.year, d.ai_share])) },
  ], { f: (v) => pct(v, 1) });
  $("f-ai").innerHTML = `<b>More of the feed is about AI.</b> The ranking system and the topic are now the same thing.`;

  // ---- 08 interests ------------------------------------------------------------------
  lines("ig-cat-chart", [
    { name: "Biggest-growing topic", color: COL.ig, data: byYear(IG.years, IG.rising) },
    { name: "Posts from friends", color: "var(--other)", data: byYear(IG.years, IG.friends) },
  ], { max: 0.25 });

  // ---- 07 money: Twitter ---------------------------------------------------------
  (function () {
    if (!TW || !$("money-tiles")) return;
    tiles("money-tiles", [
      ["Hundreds", "of interests Twitter inferred from likes"],
      [words(TW.interests_seen_share), "of them appear word-for-word in liked tweets"],
      ["Hundreds", "of Twitter ad audiences"],
      ["Thousands", "of advertisers matched the account to a customer list on Instagram"],
    ]);
    const S = TW.sectors;
    bars("tw-ads", S.map((d) => d.sector.split(/[ ,]/)[0]), S.map((d) => d.share), (v) => round5(v) + " of advertisers", "var(--tw)", { H: 200 });
    $("f-tw").innerHTML = `<b>Every like is a line in an ad profile.</b> The two biggest topics in Twitter's list made up ${round5(TW.top2_interest_share)} of the interests it inferred, but only about ${round5(TW.top2_like_share)} of liked tweets. The profile leans toward what advertisers want to buy, not what was liked.`;
  })();
})();

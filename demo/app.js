(function () {
  if (!window.SD || !window.SD.growth) {
    document.querySelector("main").insertAdjacentHTML("afterbegin",
      '<p style="padding:24px 0">The data file is out of date in your browser cache. Please reload the page (Cmd+Shift+R).</p>');
    return;
  }
  const D = window.SD, S = D.sellers, G = D.growth, C = D.causes, LV = D.levers;
  const TIERS = [["In decline", "--s-decline"], ["High", "--s-high"], ["Watch", "--s-watch"]];
  const tierVar = Object.fromEntries(TIERS);
  const SIG = { price_gap: "Price gap", oos_rate: "Stock-outs", campaign_rate: "Campaign participation", ship_days: "Delivery time", rating: "Rating" };
  const SIG_CAUSE = { price_gap: "price_gap", oos_rate: "stock_out", campaign_rate: "campaign_dropoff", ship_days: "slow_delivery", rating: "rating_decline" };
  const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const vnd = m => Math.abs(m) >= 1000 ? (m / 1000).toFixed(1) + "bn" : Math.round(m) + "m";
  const VND = m => "VND " + vnd(m);
  const pct = x => (x >= 0 ? "+" : "") + Math.round(x * 100) + "%";
  const lvl = (k, v) => k === "price_gap" ? (v >= 0 ? "+" : "") + (v * 100).toFixed(1) + "%" :
    (k === "oos_rate" || k === "campaign_rate") ? Math.round(v * 100) + "%" : k === "ship_days" ? v.toFixed(1) + " days" : v.toFixed(2) + "★";
  const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const el = (t, a = {}, h = "") => { const e = document.createElement(t); Object.assign(e, a); e.innerHTML = h; return e; };
  const effortDots = n => `<span class="effort">${[1, 2, 3, 4, 5].map(i => `<b class="${i <= n ? "on" : ""}"></b>`).join("")}</span>${n} of 5`;
  const legName = { traffic: "Traffic", conversion: "Conversion", basket: "Basket size" };

  document.getElementById("ci").textContent = D.meta.c_index.toFixed(2);
  document.getElementById("acc").textContent = Math.round(D.meta.accuracy * 100) + "%";
  document.getElementById("upl").textContent = pct(D.meta.uplift);
  document.getElementById("tru").textContent = pct(D.meta.truth);
  document.getElementById("nRecover").textContent = S.length + " flagged";
  document.getElementById("nGrow").textContent = G.length + " stable";

  const state = {
    mode: "recover",
    recover: { tiers: new Set(TIERS.map(t => t[0])), cat: "", cause: "", sort: "stake", dir: -1, sel: null },
    grow: { cat: "", lever: "", sort: "up", dir: -1, sel: null },
  };

  // ---------------------------------------------------------------- controls
  const chips = document.getElementById("tierChips");
  chips.style.display = "flex"; chips.style.gap = "8px";
  TIERS.forEach(([t, v]) => {
    const b = el("button", { className: "chip", type: "button" }, `<span class="dot" style="background:var(${v})"></span>${t}`);
    b.setAttribute("aria-pressed", "true");
    b.onclick = () => { const T = state.recover.tiers; T.has(t) ? T.delete(t) : T.add(t); b.setAttribute("aria-pressed", T.has(t)); render(); };
    chips.append(b);
  });
  const catSel = document.getElementById("cat"), causeSel = document.getElementById("cause"), leverSel = document.getElementById("lever");
  [...new Set(S.map(s => s.cat).concat(G.map(g => g.cat)))].sort().forEach(c => catSel.append(el("option", { value: c, textContent: c })));
  Object.entries(C).forEach(([k, v]) => causeSel.append(el("option", { value: k, textContent: v })));
  Object.entries(LV).forEach(([k, v]) => leverSel.append(el("option", { value: k, textContent: v })));
  catSel.onchange = () => { state[state.mode].cat = catSel.value; render(); };
  causeSel.onchange = () => { state.recover.cause = causeSel.value; render(); };
  leverSel.onchange = () => { state.grow.lever = leverSel.value; render(); };

  const mR = document.getElementById("mRecover"), mG = document.getElementById("mGrow");
  const setMode = m => {
    state.mode = m;
    mR.setAttribute("aria-selected", m === "recover"); mG.setAttribute("aria-selected", m === "grow");
    chips.style.display = m === "recover" ? "flex" : "none";
    causeSel.hidden = m !== "recover"; leverSel.hidden = m !== "grow";
    catSel.value = state[m].cat;
    header(); kpis(); render();
  };
  mR.onclick = () => setMode("recover"); mG.onclick = () => setMode("grow");

  function header() {
    const h = document.getElementById("h1"), l = document.getElementById("lede");
    if (state.mode === "recover") {
      h.textContent = "Which strategic sellers are slipping, why, and what we do about it this week";
      l.textContent = `Board as of week ${D.meta.score_week}. Click a seller for the diagnosis, the recommended plan and a one-page brief to take into the meeting.`;
    } else {
      h.textContent = "Where healthy sellers can grow, and the play that gets them there";
      l.textContent = `Each stable seller against the top quartile of its peers (same category and segment) on five levers. Click a seller for its biggest gap and the growth play.`;
    }
  }

  function kpis() {
    const K = document.getElementById("kpis"); K.innerHTML = "";
    let rows;
    if (state.mode === "recover") {
      const by = t => S.filter(s => s.tier === t).length;
      const stake = S.reduce((a, s) => a + s.stake, 0), rec = S.reduce((a, s) => a + s.rec, 0);
      const quick = S.filter(s => s.effort <= 2 && s.cause !== "unclear").length;
      rows = [
        ["Sellers monitored", D.meta.sellers, "each against its own baseline"],
        ["Flagged this week", S.length, `${by("In decline")} in decline · ${by("High")} high · ${by("Watch")} watch`],
        ["GMV at stake", VND(stake), "per 4 weeks vs. baseline"],
        ["Planned recovery", VND(rec), "if the chosen plans land"],
        ["Quick wins", quick, "plans one team can run"],
      ];
    } else {
      const up = G.reduce((a, g) => a + g.up, 0), base = G.reduce((a, g) => a + g.now * 4, 0);
      const cnt = {}; G.forEach(g => cnt[g.lever] = (cnt[g.lever] || 0) + 1);
      const top = Object.entries(cnt).sort((a, b) => b[1] - a[1])[0];
      rows = [
        ["Stable sellers", G.length, "screened against peers"],
        ["With a play worth 5%+", G.filter(g => g.up_pct >= 0.05).length, "of current GMV"],
        ["Planned upside", VND(up), `per 4 weeks · ${pct(up / base)} on these sellers`],
        ["Most common gap", top[1], `sellers trail peers most on ${LV[top[0]].toLowerCase()}`],
        ["Quick plays", G.filter(g => g.effort <= 2).length, "plays one team can run"],
      ];
    }
    rows.forEach(([k, v, d]) => K.append(el("div", { className: "kpi" }, `<div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div>`)));
  }

  // ---------------------------------------------------------------- table
  const HEAD = {
    recover: [["id", "Seller"], ["tier", "State"], ["risk", "Risk, next 12 wks"], ["cause", "Primary cause"], ["stake", "At stake / 4 wks", "num"]],
    grow: [["id", "Seller"], ["now", "GMV / week", "num"], ["lever", "Biggest gap"], ["up", "Planned upside / 4 wks", "num"]],
  };
  function thead() {
    const H = document.getElementById("thead");
    H.innerHTML = "<tr>" + HEAD[state.mode].map(([k, t, c]) => `<th data-k="${k}" class="${c || ""}">${t}</th>`).join("") + "</tr>";
    H.querySelectorAll("th").forEach(th => th.onclick = () => {
      const st = state[state.mode], k = th.dataset.k; st.dir = st.sort === k ? -st.dir : -1; st.sort = k; render();
    });
  }

  function rows() {
    const st = state[state.mode];
    const cmp = (va, vb) => (va > vb ? 1 : va < vb ? -1 : 0) * st.dir;
    if (state.mode === "recover") {
      const order = { "In decline": 3, High: 2, Watch: 1 };
      return S.filter(s => st.tiers.has(s.tier) && (!st.cat || s.cat === st.cat) && (!st.cause || s.cause === st.cause))
        .sort((a, b) => st.sort === "tier" ? cmp(order[a.tier], order[b.tier]) : cmp(a[st.sort], b[st.sort]));
    }
    return G.filter(g => (!st.cat || g.cat === st.cat) && (!st.lever || g.lever === st.lever)).sort((a, b) => cmp(a[st.sort], b[st.sort]));
  }

  function render() {
    thead();
    const st = state[state.mode], R = rows(), T = document.getElementById("rows");
    T.innerHTML = "";
    document.getElementById("count").textContent = `${R.length} sellers`;
    if (!R.find(s => s.id === st.sel)) st.sel = R.length ? R[0].id : null;
    R.forEach(s => {
      const html = state.mode === "recover" ? `
        <td><div class="sid">${s.id}</div><div class="sub">${s.cat} · ${s.seg}</div></td>
        <td><span class="pill"><i style="background:var(${tierVar[s.tier]})"></i>${s.tier}</span></td>
        <td>${s.dw ? `<span class="sub">declined wk ${s.dw}</span>` : `<div class="risk"><div class="bar"><span style="width:${Math.round(s.risk * 100)}%"></span></div>${Math.round(s.risk * 100)}%</div>`}</td>
        <td><span class="cause"><i style="background:var(--c-${s.cause})"></i>${C[s.cause]}</span></td>
        <td class="num num-cell">${vnd(s.stake)}</td>` : `
        <td><div class="sid">${s.id}</div><div class="sub">${s.cat} · ${s.seg}</div></td>
        <td class="num num-cell">${vnd(s.now)}</td>
        <td><span class="cause"><i style="background:var(--c-${SIG_CAUSE[s.lever]})"></i>${LV[s.lever]}</span></td>
        <td class="num num-cell">${vnd(s.up)} <span class="sub">${pct(s.up_pct)}</span></td>`;
      const tr = el("tr", { className: "row" + (s.id === st.sel ? " sel" : "") }, html);
      tr.onclick = () => { st.sel = s.id; render(); };
      T.append(tr);
    });
    const s = R.find(x => x.id === st.sel);
    state.mode === "recover" ? detailRecover(s) : detailGrow(s);
  }

  // ---------------------------------------------------------------- chart
  const CH = { W: 560, H: 170, pl: 40, pr: 12, pt: 10, pb: 24 };
  function geom(s) {
    const { W, H, pl, pr, pt, pb } = CH, n = s.gmv.length, max = Math.max(...s.gmv, s.base) * 1.12;
    return { n, max, X: i => pl + (i / (n - 1)) * (W - pl - pr), Y: v => pt + (1 - v / max) * (H - pt - pb) };
  }
  function lineChart(s) {
    const { W, H, pl, pr, pt, pb } = CH, { n, max, X, Y } = geom(s);
    const path = s.gmv.map((v, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1)).join(" ");
    const ticks = [0, max / 2, max].map(v => `<line x1="${pl}" x2="${W - pr}" y1="${Y(v)}" y2="${Y(v)}" stroke="${css("--line")}"/><text x="${pl - 6}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${css("--ink-2")}">${Math.round(v)}</text>`).join("");
    const xt = [1, 10, 20, 30, 40].map(w => `<text x="${X(w - 1)}" y="${H - 6}" text-anchor="${w === 1 ? "start" : w === 40 ? "end" : "middle"}" font-size="11" fill="${css("--ink-2")}">wk ${w}</text>`).join("");
    return `<div class="chart" id="lc"><svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Weekly GMV for ${s.id}">
      ${ticks}${xt}
      <rect x="${X(4)}" y="${pt}" width="${X(15) - X(4)}" height="${H - pt - pb}" fill="${css("--page")}"/>
      <text x="${X(4) + 6}" y="${pt + 13}" font-size="11" fill="${css("--ink-2")}">baseline</text>
      <line x1="${X(4)}" x2="${X(n - 1)}" y1="${Y(s.base)}" y2="${Y(s.base)}" stroke="${css("--ink-3")}" stroke-dasharray="3 3"/>
      <path d="${path}" fill="none" stroke="${css("--blue")}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
      <line id="cx" y1="${pt}" y2="${H - pb}" stroke="${css("--ink-3")}" opacity="0"/>
      <circle id="cd" r="4.5" fill="${css("--blue")}" stroke="#fff" stroke-width="2" opacity="0"/>
      <rect id="hit" x="${pl}" y="0" width="${W - pl - pr}" height="${H}" fill="transparent"/>
    </svg><div class="tip" id="tip"></div></div>`;
  }
  function wireChart(s) {
    const svg = document.querySelector("#lc svg"), hit = svg.querySelector("#hit"), tip = document.getElementById("tip");
    const cx = svg.querySelector("#cx"), cd = svg.querySelector("#cd");
    const { W, H, pl, pr } = CH, { n, X, Y } = geom(s);
    hit.onmousemove = e => {
      const r = svg.getBoundingClientRect(), sx = (e.clientX - r.left) * (W / r.width);
      const i = Math.max(0, Math.min(n - 1, Math.round((sx - pl) / (W - pl - pr) * (n - 1))));
      cx.setAttribute("x1", X(i)); cx.setAttribute("x2", X(i)); cx.setAttribute("opacity", 1);
      cd.setAttribute("cx", X(i)); cd.setAttribute("cy", Y(s.gmv[i])); cd.setAttribute("opacity", 1);
      tip.style.left = (X(i) / W * r.width) + "px"; tip.style.top = (Y(s.gmv[i]) / H * r.height) + "px";
      tip.textContent = `Week ${i + 1} · VND ${Math.round(s.gmv[i])}m (${pct(s.gmv[i] / s.base - 1)} vs. baseline)`;
      tip.style.opacity = 1;
    };
    hit.onmouseleave = () => { tip.style.opacity = 0; cx.setAttribute("opacity", 0); cd.setAttribute("opacity", 0); };
  }

  // ---------------------------------------------------------------- recover detail
  function detailRecover(s) {
    const box = document.getElementById("detail");
    if (!s) { box.innerHTML = `<p class="meta">No sellers match these filters.</p>`; return; }
    const b = s.brief;
    const legs = [["Traffic", s.legs.traffic], ["Conversion", s.legs.conversion], ["Basket size", s.legs.basket]];
    const sig = Object.entries(s.signals).map(([k, v]) => [k, Math.expm1(v)]).sort((a, b) => a[1] - b[1]);
    const worst = sig[0][0], scale = Math.max(0.3, ...sig.map(d => Math.abs(d[1])));
    const sigRows = sig.map(([k, v]) => {
      const w = Math.abs(v) / scale * 75, left = v < 0 ? 75 - w : 75;
      const col = k === worst && s.cause !== "unclear" ? `var(--c-${SIG_CAUSE[k]})` : "var(--neutral)";
      return `<div class="sig"><span>${SIG[k]}</span><div class="track"><span style="left:${left}%;width:${Math.max(w, 0.6)}%;background:${col}"></span><div class="zero"></div></div><span class="val">${pct(v)}</span></div>`;
    }).join("");
    const alts = b.alternatives.map(a => `<div class="alt"><span>${esc(a.name)}</span><span class="sub">effort ${a.effort} · ${vnd(a.recoverable_m)}</span><span class="fit ${a.fits ? "yes" : ""}">${a.fits ? "also fits" : "not this seller"}</span></div>`).join("");
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
        <div><h2>${s.id}</h2><div class="meta">${s.cat} · ${s.seg}</div></div>
        <span class="pill" style="font-size:13px"><i style="background:var(${tierVar[s.tier]})"></i>${s.dw ? `In decline since wk ${s.dw}` : `${s.tier} · ${Math.round(s.risk * 100)}% risk of decline in 12 wks`}</span>
      </div>
      <div class="section"><h3>Weekly GMV, seasonally adjusted (VND m)</h3>${lineChart(s)}</div>
      <div class="section"><h3>Where the change came from · GMV ${pct(s.now / s.base - 1)}</h3>
        <div class="legs">${legs.map(([k, v]) => `<div class="leg"><div class="k">${k}</div><div class="v" style="color:${v < -0.05 ? "var(--loss)" : "var(--ink)"}">${pct(Math.expm1(v))}</div></div>`).join("")}</div>
      </div>
      <div class="section"><h3>Operational signals behind it</h3>${sigRows}
        ${b.evidence ? `<div class="watch">${b.evidence.label}: ${b.evidence.base} at baseline, ${b.evidence.now} now.</div>` : ""}
        ${b.secondary ? `<div class="watch"><b>Also watch:</b> ${b.secondary.signal} ${b.secondary.base} → ${b.secondary.now}.</div>` : ""}
      </div>
      <div class="section"><h3>Recommended plan</h3>
        <div class="rx">
          <div class="act">${esc(b.action)}</div>
          <div class="why">Why this option: ${esc(b.why)}</div>
          <dl>
            <dt>Seller commits</dt><dd>${esc(b.seller_commits)}</dd>
            <dt>Platform provides</dt><dd>${esc(b.platform_provides)}</dd>
            <dt>Owner</dt><dd>${esc(b.owner)}</dd>
            <dt>Effort</dt><dd>${effortDots(b.effort)}</dd>
            <dt>First step</dt><dd>${esc(b.first_step)}</dd>
            <dt>Success KPI</dt><dd>${esc(b.kpi)}</dd>
            <dt>Money</dt><dd>${VND(s.stake)} at stake per 4 weeks${s.cause !== "unclear" ? ` · plan recovers ${vnd(s.rec)}` : ""}</dd>
          </dl>
          ${b.bridge ? `<div class="bridge"><b>This week, while the plan lands:</b> ${esc(b.bridge)}.</div>` : ""}
          ${alts ? `<div class="alts"><div class="sub" style="margin-bottom:2px">Other options considered</div>${alts}</div>` : ""}
          <div style="margin-top:14px;display:flex;gap:8px"><button class="btn" id="openBrief" type="button">Open action brief</button></div>
        </div>
      </div>`;
    wireChart(s);
    document.getElementById("openBrief").onclick = () => openSheet(recoverBrief(b));
  }

  // ---------------------------------------------------------------- grow detail
  function detailGrow(g) {
    const box = document.getElementById("detail");
    if (!g) { box.innerHTML = `<p class="meta">No sellers match these filters.</p>`; return; }
    const s = Object.assign({ base: g.gmv.slice(4, 16).reduce((a, v) => a + v, 0) / 12 }, g);
    const L = Object.entries(g.levers), maxGain = Math.max(0.02, ...L.map(([, v]) => v.gain));
    const lev = L.sort((a, b) => b[1].gain - a[1].gain).map(([k, v]) => `
      <div class="lever"><span>${LV[k]}</span><span>${lvl(k, v.now)} <span class="sub">vs. ${lvl(k, v.target)}</span></span>
        <div><div class="gbar" style="width:${Math.max(v.gain / maxGain * 100, 1)}%;background:${k === g.lever ? `var(--c-${SIG_CAUSE[k]})` : "var(--neutral)"}"></div></div>
        <span class="gain">${v.gain > 0 ? pct(Math.expm1(v.gain)) : "on par"}</span></div>`).join("");
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px">
        <div><h2>${g.id}</h2><div class="meta">${g.cat} · ${g.seg}</div></div>
        <span class="pill" style="font-size:13px"><i style="background:var(--s-stable)"></i>Stable · VND ${vnd(g.now)} a week</span>
      </div>
      <div class="section"><h3>Weekly GMV, seasonally adjusted (VND m)</h3>${lineChart(s)}</div>
      <div class="section"><h3>Against the top quartile of ${g.cat} · ${g.seg} peers</h3>
        <div class="lever head"><span>Lever</span><span>This seller vs. peers</span><span>GMV upside if matched</span><span></span></div>${lev}
      </div>
      <div class="section"><h3>Growth play</h3>
        <div class="rx">
          <div class="act">${esc(g.play)}</div>
          <div class="why">Biggest gap to peers is ${LV[g.lever].toLowerCase()}. Planned to close half of it in a pilot.</div>
          <dl>
            <dt>Seller commits</dt><dd>${esc(g.seller_commits)}</dd>
            <dt>Platform provides</dt><dd>${esc(g.platform_provides)}</dd>
            <dt>Owner</dt><dd>${esc(g.owner)}</dd>
            <dt>Effort</dt><dd>${effortDots(g.effort)}</dd>
            <dt>First step</dt><dd>${esc(g.first_step)}</dd>
            <dt>Success KPI</dt><dd>${esc(g.kpi)}</dd>
            <dt>Planned upside</dt><dd>${VND(g.up)} per 4 weeks (${pct(g.up_pct)})</dd>
          </dl>
          <div style="margin-top:14px"><button class="btn" id="openBrief" type="button">Open growth brief</button></div>
        </div>
      </div>`;
    wireChart(s);
    document.getElementById("openBrief").onclick = () => openSheet(growBrief(g));
  }

  // ---------------------------------------------------------------- briefs
  const sheet = document.getElementById("sheet"), overlay = document.getElementById("overlay");
  function openSheet(html) {
    sheet.innerHTML = `<div class="bar"><button class="btn" id="pr" type="button">Print or save as PDF</button><button class="btn ghost" id="cl" type="button">Close</button></div>${html}
      <div class="foot">Generated by Seller Doctor from synthetic data. Recovery and upside shares are planning assumptions, to be replaced by measured uplift from the first cohort.</div>`;
    overlay.classList.add("open");
    document.getElementById("pr").onclick = () => window.print();
    document.getElementById("cl").onclick = closeSheet;
  }
  function closeSheet() { overlay.classList.remove("open"); }
  overlay.onclick = e => { if (e.target === overlay) closeSheet(); };
  document.addEventListener("keydown", e => { if (e.key === "Escape") closeSheet(); });

  const kv = rows => `<table class="kv"><tbody>${rows.filter(Boolean).map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join("")}</tbody></table>`;
  const timeline = rows => `<table><thead><tr><th>Week</th><th>What happens</th><th>Who</th></tr></thead><tbody>${rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join("")}</tbody></table>`;

  function recoverBrief(b) {
    const main = Object.entries(b.legs).sort((x, y) => x[1] - y[1])[0][0];
    const ask = b.cause === "unclear"
      ? `A 30-minute call this week to find out why GMV is ${pct(b.change)} against the seller's own baseline, before we spend anything.`
      : `Agree on this plan, <b>${esc(b.action)}</b>, to win back about ${VND(b.rec)} of the ${VND(b.stake)} lost every four weeks.`;
    const alts = b.alternatives.length ? `<h2>Options considered</h2><table><thead><tr><th>Option</th><th>Effort</th><th>Planned recovery</th><th>Fits this seller?</th></tr></thead><tbody>${b.alternatives.map(a => `<tr><td>${esc(a.name)}</td><td>${a.effort} of 5</td><td>${VND(a.recoverable_m)}</td><td>${a.fits ? "Yes" : "No"}. ${esc(a.why)}</td></tr>`).join("")}</tbody></table>` : "";
    return `
      <h1>Action brief · ${b.id}</h1>
      <div class="sub2">${b.category} · ${b.segment} · ${b.state} · prepared week ${b.week}</div>
      <div class="ask"><b>The ask:</b> ${ask}</div>
      <h2>Situation</h2>
      <ul>
        <li><b>GMV</b> ${VND(b.now_wk)} a week against a baseline of ${VND(b.base_wk)} (${pct(b.change)}), seasonally adjusted: ${VND(b.stake)} per four weeks.</li>
        <li><b>Where it went</b> ${Object.entries(b.legs).map(([k, v]) => `${legName[k]} ${pct(v)}`).join(", ")}. The loss sits mainly in ${legName[main].toLowerCase()}.</li>
        <li><b>Why</b> ${b.evidence ? `${b.evidence.label} moved from ${b.evidence.base} to ${b.evidence.now}: ${b.cause_label.toLowerCase()}.` : "None of the five operational signals explains the drop on its own."}</li>
        ${b.secondary ? `<li><b>Also watch</b> ${b.secondary.signal} moved from ${b.secondary.base} to ${b.secondary.now}.</li>` : ""}
      </ul>
      <h2>Recommended plan: ${esc(b.action)}</h2>
      <div class="why" style="margin-bottom:8px">Why this option: ${esc(b.why)}</div>
      ${kv([
        ["Seller commits", esc(b.seller_commits)],
        ["Platform provides", esc(b.platform_provides)],
        ["Owner team", esc(b.owner)],
        ["Effort", `${b.effort} of 5`],
        b.cause !== "unclear" && ["Planned recovery", `${VND(b.rec)} per 4 weeks; weekly GMV back to about ${VND(b.target_wk)}`],
        b.bridge && ["This week, while the plan lands", `${esc(b.bridge)}. ${esc(b.bridge_step)}`],
      ])}
      <h2>30-day timeline</h2>
      ${timeline([
        ["1", `${esc(b.first_step)} Agree the plan and KPI targets with the seller.`, `KAM, ${esc(b.owner)}`],
        ["2", `Launch. Seller: ${esc(b.seller_commits)} Platform: ${esc(b.platform_provides)}`, `Seller, ${esc(b.owner)}`],
        ["3", `Mid-point check on the KPI.${b.fallback ? ` If it is not moving, switch to: ${esc(b.fallback)}.` : ""}`, "KAM"],
        ["4", "Review GMV against baseline and against holdout sellers; continue, scale or stop.", "KAM, team lead"],
      ])}
      <h2>Weekly KPIs</h2>
      <ul><li>${esc(b.kpi)}</li>${b.cause !== "unclear" ? `<li>Weekly GMV from ${VND(b.now_wk)} towards ${VND(b.target_wk)}</li><li>${legName[main]} back towards baseline (now ${pct(b.legs[main])})</li>` : ""}</ul>
      ${alts}`;
  }

  function growBrief(g) {
    const rows = Object.entries(g.levers).sort((a, b) => b[1].gain - a[1].gain)
      .map(([k, v]) => `<tr><td>${LV[k]}</td><td>${lvl(k, v.now)}</td><td>${lvl(k, v.target)}</td><td>${v.gain > 0 ? pct(Math.expm1(v.gain)) : "on par"}</td></tr>`).join("");
    return `
      <h1>Growth brief · ${g.id}</h1>
      <div class="sub2">${g.cat} · ${g.seg} · Stable · prepared week ${D.meta.score_week}</div>
      <div class="ask"><b>The ask:</b> Agree on a pilot, <b>${esc(g.play)}</b>, to add about ${VND(g.up)} every four weeks (${pct(g.up_pct)}).</div>
      <h2>Where this seller stands against its peers</h2>
      <table><thead><tr><th>Lever</th><th>This seller</th><th>Peer top quartile</th><th>GMV upside if matched</th></tr></thead><tbody>${rows}</tbody></table>
      <div class="why" style="margin-top:6px">Peers: ${g.cat} · ${g.seg} stores. The play targets the biggest gap and is planned to close half of it.</div>
      <h2>Growth play: ${esc(g.play)}</h2>
      ${kv([
        ["Seller commits", esc(g.seller_commits)],
        ["Platform provides", esc(g.platform_provides)],
        ["Owner team", esc(g.owner)],
        ["Effort", `${g.effort} of 5`],
        ["Planned upside", `${VND(g.up)} per 4 weeks; weekly GMV from ${VND(g.now)} to about ${VND(g.now * (1 + g.up_pct))}`],
      ])}
      <h2>30-day pilot</h2>
      ${timeline([
        ["1", `${esc(g.first_step)} Agree the pilot scope and KPI target with the seller.`, `KAM, ${esc(g.owner)}`],
        ["2", `Launch. Seller: ${esc(g.seller_commits)} Platform: ${esc(g.platform_provides)}`, `Seller, ${esc(g.owner)}`],
        ["3", "Mid-point check on the lever KPI; adjust the offer if it is not moving.", "KAM"],
        ["4", "Compare GMV with similar sellers not in the pilot; scale, adjust or stop.", "KAM, team lead"],
      ])}
      <h2>Weekly KPIs</h2>
      <ul><li>${esc(g.kpi)}</li><li>Weekly GMV from ${VND(g.now)} towards ${VND(g.now * (1 + g.up_pct))}</li></ul>`;
  }

  setMode("recover");
})();

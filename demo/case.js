(function () {
  const C = window.CASE;
  if (!C) { document.querySelector("main").innerHTML = "<p>Case data is missing or out of date. Please reload (Cmd+Shift+R).</p>"; return; }
  const B = C.brief, WR = C.weekly_report, AL = C.align, RV = C.review, TR = C.tracker, RS = C.results, GR = C.grow;
  const LBL = C.cause_labels;
  const $ = id => document.getElementById(id);
  const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const vnd = m => Math.abs(m) >= 1000 ? (m / 1000).toFixed(1) + "bn" : Math.round(m) + "m";
  const VND = m => "VND " + vnd(m);
  const pct = x => (x >= 0 ? "+" : "") + Math.round(x * 100) + "%";
  const p0 = x => Math.round(x * 100) + "%";
  const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const cause = c => `<span class="cause"><i style="background:var(--c-${c})"></i>${esc(LBL[c])}</span>`;
  const TIER = { "In decline": "--s-decline", "High": "--s-high", "Watch": "--s-watch" };
  const ST = { "On track": "--s-good", "Watch": "--s-watch", "Behind": "--s-decline", "Prep": "--neutral" };
  const status = s => `<span class="status"><i style="background:var(${ST[s]})"></i>${s}</span>`;
  const head = (when, sub, title, desc, label) => `
    <div class="stage-head"><div class="when">${sub}<b>${when}</b></div>
    <div>${label || ""}<h2>${title}</h2><p>${desc}</p></div></div>`;
  const SIG = { price_gap: "Price gap", oos_rate: "Stock-outs", campaign_rate: "Campaigns joined", ship_days: "Delivery time", rating: "Rating" };
  const lvl = (k, v) => k === "price_gap" ? (v >= 0 ? "+" : "") + (v * 100).toFixed(1) + "%" :
    (k === "oos_rate" || k === "campaign_rate") ? Math.round(v * 100) + "%" : k === "ship_days" ? v.toFixed(1) + " days" : v.toFixed(2) + "★";

  // ------------------------------------------------------------------ chart
  function lineChart(el, o) {
    const W = Math.max(el.clientWidth || 600, 280), H = o.h || 220, m = { l: 44, r: 14, t: 14, b: 24 };
    const xs = o.x, n = xs.length;
    const all = o.series.flatMap(s => s.v.filter(v => v != null)).concat((o.refs || []).map(r => r.y));
    let lo = o.ymin != null ? o.ymin : 0, hi = Math.max(...all) * 1.08;
    if (o.ymax) hi = o.ymax;
    const X = i => m.l + (W - m.l - m.r) * (i / (n - 1));
    const Y = v => m.t + (H - m.t - m.b) * (1 - (v - lo) / (hi - lo));
    const fmt = o.fmt || (v => Math.round(v));
    let s = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(o.aria || "")}">`;
    if (o.band) {
      const a = xs.indexOf(o.band[0]), b = xs.indexOf(o.band[1]);
      s += `<rect x="${X(a)}" y="${m.t}" width="${X(b) - X(a)}" height="${H - m.t - m.b}" fill="#f2f4f7"/>`;
      s += `<text x="${X(a) + 6}" y="${m.t + 12}" font-size="11" fill="${css("--ink-2")}">${o.bandLabel || ""}</text>`;
    }
    for (let k = 0; k <= 3; k++) {
      const v = lo + (hi - lo) * k / 3, y = Y(v);
      s += `<line x1="${m.l}" x2="${W - m.r}" y1="${y}" y2="${y}" stroke="${css("--line")}"/>`;
      s += `<text x="${m.l - 8}" y="${y + 4}" font-size="11" text-anchor="end" fill="${css("--ink-3")}">${fmt(v)}</text>`;
    }
    const step = n > 30 ? 10 : n > 14 ? 4 : 2;
    xs.forEach((w, i) => { const last = i === n - 1; if ((i % step === 0 && n - 1 - i >= step / 2 + 1) || last) s += `<text x="${X(i)}" y="${H - 6}" font-size="11" text-anchor="${last ? "end" : i === 0 ? "start" : "middle"}" fill="${css("--ink-3")}">wk ${w}</text>`; });
    (o.refs || []).forEach(r => {
      s += `<line x1="${m.l}" x2="${W - m.r}" y1="${Y(r.y)}" y2="${Y(r.y)}" stroke="${css("--ink-3")}" stroke-dasharray="3 4"/>`;
      s += `<text x="${W - m.r}" y="${Y(r.y) - 5}" font-size="11" text-anchor="end" fill="${css("--ink-2")}">${r.label}</text>`;
    });
    if (o.vline) {
      const i = xs.indexOf(o.vline.x);
      s += `<line x1="${X(i)}" x2="${X(i)}" y1="${m.t}" y2="${H - m.b}" stroke="${css("--ink-2")}" stroke-width="1"/>`;
      s += `<text x="${X(i) + 5}" y="${m.t + 12}" font-size="11" fill="${css("--ink-2")}">${o.vline.label}</text>`;
    }
    o.series.forEach(se => {
      let d = "", pen = false;
      se.v.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? "L" : "M") + X(i).toFixed(1) + "," + Y(v).toFixed(1); pen = true; });
      s += `<path d="${d}" fill="none" stroke="${se.color}" stroke-width="${se.w || 2}" ${se.dash ? 'stroke-dasharray="5 4"' : ""} stroke-linejoin="round" stroke-linecap="round"/>`;
    });
    s += `<line class="hx" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" stroke="${css("--ink-3")}" opacity="0"/>`;
    s += `<rect class="hit" x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/></svg><div class="tip"></div>`;
    el.innerHTML = s;
    const tip = el.querySelector(".tip"), hx = el.querySelector(".hx"), hit = el.querySelector(".hit");
    hit.addEventListener("mousemove", e => {
      const r = el.querySelector("svg").getBoundingClientRect();
      const i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left - m.l) / (W - m.l - m.r) * (n - 1))));
      const rows = o.series.filter(se => se.v[i] != null).map(se => `<span style="color:${se.tipColor || se.color}">●</span> ${se.name}: ${fmt(se.v[i])}`);
      tip.innerHTML = `<b>Week ${xs[i]}</b><br>` + rows.join("<br>");
      tip.style.left = X(i) + "px"; tip.style.top = m.t + 4 + "px"; tip.style.transform = X(i) > W * 0.65 ? "translate(calc(-100% - 10px), 0)" : "translate(10px, 0)"; tip.style.opacity = 1;
      hx.setAttribute("x1", X(i)); hx.setAttribute("x2", X(i)); hx.setAttribute("opacity", 1);
    });
    hit.addEventListener("mouseleave", () => { tip.style.opacity = 0; hx.setAttribute("opacity", 0); });
  }
  const legend = items => `<div class="legend">${items.map(([n, c, d]) => `<span><i class="${d ? "dash" : ""}" style="background:${c}"></i>${n}</span>`).join("")}</div>`;
  const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);

  // ------------------------------------------------------------------ header
  const metPost = RS.me_post / RS.me_base;
  $("lede").textContent = `Seller ${C.id} is an ${B.category} ${B.segment} store whose weekly GMV fell by half. This page follows it through the five documents the role produces in a normal cycle, all generated from the same synthetic run as the triage board.`;
  const steps = [
    ["s1", `Wk ${C.week} · Mon`, "Health report", "to the team lead"],
    ["s2", `Wk ${C.week}`, "Owner alignment", "to the owner team"],
    ["s3", `Wk ${C.week + 1}`, "Business review", "with the seller"],
    ["s4", `Wk ${C.launch}–${C.review_end}`, "Execution", "weekly tracker"],
    ["s5", `Wk ${C.review_end + 1}`, "Results review", "to leadership"],
    ["s6", `Wk ${C.week}`, "Growth play", "a healthy account"],
  ];
  $("steps").innerHTML = steps.map(([id, w, t, n]) => `<a href="#${id}"><div class="w">${w}</div><div class="t">${t}</div><div class="n">${n}</div></a>`).join("");
  $("intro").innerHTML = `
    <div>
      <p>On Monday of week ${C.week} the board flags ${C.id}. The diagnosis is clear: the store stopped joining campaigns, traffic fell ${p0(-B.legs.traffic)}, and weekly GMV is down ${p0(-B.change)} against its own baseline. Knowing that is only the start of the job.</p>
      <p>The work that follows is mostly coordination: getting a decision from the team lead, getting the owner team to commit resources before the seller hears an offer, running a review the seller finds worth their time, tracking the plan without micromanaging it, and reporting honestly whether it worked.</p>
    </div>
    <div class="facts">
      <div><span>Seller</span><span>${C.id} · ${B.category} · ${B.segment}</span></div>
      <div><span>Found</span><span>${esc(B.cause_label)}</span></div>
      <div><span>Plan</span><span>${esc(B.action)}</span></div>
      <div><span>Owner team</span><span>${esc(B.owner)}</span></div>
      <div><span>Weekly GMV, wk ${C.week}</span><span>${VND(B.now_wk)} (${p0(B.now_wk / B.base_wk)} of baseline)</span></div>
      <div><span>Weekly GMV, wk ${C.review_end - 3}–${C.review_end}</span><span><b>${VND(RS.me_post)} (${p0(metPost)} of baseline)</b></span></div>
    </div>`;

  // ------------------------------------------------------------------ 1. weekly report
  const tierTxt = Object.entries(WR.by_tier).map(([k, v]) => `${v} ${k.toLowerCase()}`).join(" · ");
  $("s1").innerHTML = head(`Wk ${C.week}`, "Monday", "Weekly seller health report",
    "Internal, one page, to the team lead. Who is slipping, how much money is involved, and the decisions I need this week.", '<span class="label">Internal</span>') + `
    <div class="body"><div class="doc">
      <div class="hdr"><span>To</span><span>Team lead, Key Strategic Sellers</span><span>From</span><span>Ta Ngoc Gia Nhu</span>
        <span>Subject</span><span><b>Seller health, week ${C.week}: ${WR.flagged} sellers flagged, ${VND(WR.stake)} at stake per four weeks</b></span></div>
      <p class="lead">Portfolio GMV is ${p0(-WR.gmv_change)} below baseline, which looks like a soft quarter. Underneath, ${WR.new_decline} sellers fell into a sustained decline in the last four weeks. The plans below cover ${VND(WR.rec)} of the ${VND(WR.stake)} at stake; ${WR.quick} of them are quick wins one team can run.</p>
      <div class="tiles">
        <div class="tile"><div class="k">Flagged this week</div><div class="v">${WR.flagged}</div><div class="d">${tierTxt}</div></div>
        <div class="tile"><div class="k">New declines, last 4 weeks</div><div class="v">${WR.new_decline}</div><div class="d">below 70% of own baseline for 3 weeks</div></div>
        <div class="tile"><div class="k">GMV at stake</div><div class="v">${VND(WR.stake)}</div><div class="d">per 4 weeks vs. baseline</div></div>
        <div class="tile"><div class="k">Planned recovery</div><div class="v">${VND(WR.rec)}</div><div class="d">if the chosen plans land</div></div>
      </div>
      <h4>Top ten to act on this week, by recoverable GMV per unit of effort</h4>
      <table><thead><tr><th>Seller</th><th>State</th><th>Cause</th><th>Plan</th><th>Owner</th><th class="num">Recoverable / 4 wks</th><th>Group</th></tr></thead><tbody>
      ${WR.top.map(r => `<tr><td><b>${r.id}</b><div class="sub">${r.cat} · ${r.seg}</div></td>
        <td><span class="status"><i style="background:var(${TIER[r.tier]})"></i>${r.tier}</span></td><td>${cause(r.cause)}</td>
        <td>${esc(r.action)}</td><td class="sub">${esc(r.owner)}</td><td class="num">${vnd(r.rec)}</td>
        <td><span class="grp ${r.group === "Act now" ? "act" : ""}">${r.group}</span></td></tr>`).join("")}
      </tbody></table>
      <h4>Load by owner team</h4>
      <table><thead><tr><th>Owner team</th><th class="num">Plans</th><th class="num">Recoverable / 4 wks</th><th class="num">Average effort (1–5)</th></tr></thead><tbody>
      ${WR.owners.map(o => `<tr><td>${esc(o.owner)}</td><td class="num">${o.plans}</td><td class="num">${VND(o.rec)}</td><td class="num">${o.effort.toFixed(1)}</td></tr>`).join("")}
      </tbody></table>
      <h4>Decisions I need from you</h4>
      <ol>
        <li><b>Approve the follow-up design.</b> ${WR.treated} of the ${WR.eligible} sellers with a clear cause start this week; the rest are a holdout until week ${C.review_end}, so we can measure what the playbook adds.</li>
        <li><b>Agree capacity with each owner team</b>, starting with ${esc(AL.owner)}: ${AL.n_act} plans this cycle (note on the next stage).</li>
        <li><b>${WR.unclear} sellers have no single driver.</b> A 30-minute KAM call each before any spend; I will bring the data to each call.</li>
      </ol>
      <div class="callout grey">The demo splits 50/50 to show the measurement cleanly. With real sellers I would propose a holdout of 15–20%, exclude sellers in acute decline, and let a KAM pull any held-out seller that deteriorates sharply.</div>
    </div></div>`;

  // ------------------------------------------------------------------ 2. alignment
  const optTxt = Object.entries(AL.options).map(([k, v]) => `${v} × ${esc(k.toLowerCase())}`).join("; ");
  $("s2").innerHTML = head(`Wk ${C.week}`, "Tue–Wed", "Alignment with the owner team",
    "The fix sits with another team. They agree to the resources before the seller hears an offer, so the KAM never promises something nobody has committed to.", '<span class="label">Internal</span>') + `
    <div class="body"><div class="doc">
      <div class="hdr"><span>To</span><span>Lead, ${esc(AL.owner)}</span><span>Cc</span><span>KAM pod</span>
        <span>Subject</span><span><b>${AL.n_act} strategic sellers to bring back into the next two mega campaigns</b></span></div>
      <p class="lead">${AL.n_act} sellers in this cycle stopped joining campaigns. Their plans are worth about ${VND(AL.rec_act)} per four weeks. Below is what each needs from your team and what we will ask the seller to commit.</p>
      <table><thead><tr><th>Seller</th><th>Campaigns joined</th><th>Plan</th><th class="num">Recoverable / 4 wks</th></tr></thead><tbody>
      ${AL.sellers.map(r => `<tr${r.id === C.id ? ' style="background:var(--brand-soft)"' : ""}><td><b>${r.id}</b><div class="sub">${r.cat} · ${r.seg}</div></td>
        <td>${p0(r.base)} → <b>${p0(r.now)}</b><div class="sub">baseline → last 4 weeks</div></td><td>${esc(r.action)}</td><td class="num">${vnd(r.rec)}</td></tr>`).join("")}
      </tbody></table>
      <h4>What I am asking your team for</h4>
      <ul>
        <li>Reserved slots in the next two mega campaigns for these ${AL.n_act} sellers (${optTxt}).</li>
        <li>For the joint plans, ${C.id} included: a livestream window and co-funded ads credit. I suggest we size the credit together against the recoverable GMV above.</li>
        ${AL.bridge.n ? `<li>Starting this week, for the ${AL.bridge.n} sellers whose loss is in traffic and whose stock is in place: ${esc(AL.bridge.name.charAt(0).toLowerCase() + AL.bridge.name.slice(1))}. The seller matches the credit. Exposure goes through labelled ads and placements, not through changes to search or recommendation ranking.</li>` : ""}
        <li>One named contact for a 15-minute check-in every Monday until week ${C.review_end}.</li>
      </ul>
      <h4>Who does what</h4>
      <table><thead><tr><th>Step</th><th>${esc(AL.owner)}</th><th>KAM</th><th>BD (me)</th><th>Seller</th></tr></thead><tbody>
        <tr><td>Reserve slots and ads credit</td><td><b>Owns</b></td><td>Informed</td><td>Sends list and sizing</td><td>–</td></tr>
        <tr><td>Business review and sign-off</td><td>Consulted</td><td><b>Owns</b></td><td>Prepares deck and brief</td><td>Agrees plan</td></tr>
        <tr><td>Weekly KPI tracking</td><td>Informed</td><td>Informed</td><td><b>Owns</b></td><td>Shares stock and discount plan</td></tr>
        <tr><td>Mid-point check, week ${TR.mid}</td><td>Consulted</td><td>Decides with BD</td><td><b>Prepares</b></td><td>–</td></tr>
      </tbody></table>
      <div class="callout grey">The ${AL.n_hold} sellers with the same cause in the holdout stay on business as usual until week ${C.review_end}. They are listed separately so nobody contacts them by accident.</div>
    </div></div>`;

  // ------------------------------------------------------------------ 3. seller deck
  const pr = RV.peers;
  $("s3").innerHTML = head(`Wk ${C.week + 1}`, "Seller meeting", "Seller business review",
    "Shared with the seller. Their own numbers, a peer comparison they will recognise, and a clear ask at the end.", '<span class="label ext">Seller-facing</span>') + `
    <div class="body">
      <div class="deck">
        <div class="slide title"><div class="sub2">Partner business review · week ${C.week + 1}</div><h5>${C.id} × Shopee: getting campaign traffic back</h5>
          <div class="sub2">${B.category} · ${B.segment}</div><span class="no">1</span></div>
        <div class="slide"><h5>Weekly GMV is about half of where it was earlier in the year</h5><div class="sbody"><div class="chart" id="sl2"></div></div>
          <span class="brandline">Seasonally adjusted, VND m</span><span class="no">2</span></div>
        <div class="slide"><h5>The drop is in traffic. Shoppers who reach the store still buy as before</h5><div class="sbody">
          <div class="big3"><div><div class="k">Traffic</div><div class="v" style="color:var(--loss)">${pct(B.legs.traffic)}</div></div>
          <div><div class="k">Conversion</div><div class="v">${pct(B.legs.conversion)}</div></div>
          <div><div class="k">Basket size</div><div class="v">${pct(B.legs.basket)}</div></div></div>
          <div class="note">Last four weeks vs. weeks 5–16. Conversion and basket size are healthy, so price and product are not the problem.</div></div><span class="no">3</span></div>
        <div class="slide"><h5>Campaign weeks bring the shoppers. You joined ${p0(AL.sellers.find(s => s.id === C.id).now)} of them recently; similar stores joined ${p0(pr.sig_median)}</h5><div class="sbody">
          <div class="hbar"><span>You, weeks 5–16</span><div class="tr"><span style="width:${B.evidence ? parseFloat(B.evidence.base) : 0}%;background:var(--neutral)"></span></div><span class="val">${B.evidence.base}</span></div>
          <div class="hbar"><span>You, last 4 weeks</span><div class="tr"><span style="width:${parseFloat(B.evidence.now)}%;background:var(--loss)"></span></div><span class="val">${B.evidence.now}</span></div>
          <div class="hbar"><span>Similar stores, median</span><div class="tr"><span style="width:${pr.sig_median * 100}%;background:var(--blue)"></span></div><span class="val">${p0(pr.sig_median)}</span></div>
          <div class="hbar"><span>Similar stores, top quarter</span><div class="tr"><span style="width:${pr.sig_p75 * 100}%;background:var(--blue)"></span></div><span class="val">${p0(pr.sig_p75)}</span></div>
          <div class="note">${pr.n} ${B.category} ${B.segment} stores. Their median GMV is ${pct(pr.gmv_change_median)} against the same baseline period.</div></div><span class="no">4</span></div>
        <div class="slide"><h5>Proposal: ${esc(B.action.charAt(0).toLowerCase() + B.action.slice(1))}</h5><div class="sbody">
          <div class="commit"><div><b>You commit</b>${esc(B.seller_commits)}</div><div><b>Shopee provides</b>${esc(B.platform_provides)}</div></div>
          ${B.bridge ? `<div class="note"><b>Starting this week, before the campaigns:</b> ${esc(B.bridge_step)}</div>` : ""}
          ${B.bridge ? "" : `<div class="note">Effort is shared and time-boxed: one review after two weeks, a decision after four.</div>`}</div><span class="no">5</span></div>
        <div class="slide"><h5>What success looks like after four weeks, and what we need today</h5><div class="sbody">
          <table><tbody>
            <tr><td class="sub">Weekly GMV</td><td><b>${VND(B.now_wk)} → ${VND(B.target_wk)}</b></td></tr>
            <tr><td class="sub">Campaign participation</td><td><b>${B.evidence.now} → above 70%</b></td></tr>
            <tr><td class="sub">Weeks ${C.week + 1}–${C.week + 4}</td><td>Agree and reserve slots · launch · mid-point check · review</td></tr>
            <tr><td class="sub">Decision today</td><td><b>Confirm the two campaigns, discount depth and stock</b></td></tr>
          </tbody></table></div><span class="no">6</span></div>
      </div>
      <div class="callout grey">Left out on purpose: the risk score, the holdout and our internal recovery estimate. The seller sees their own numbers, peers they recognise and a specific offer; the model stays an internal tool. The one-page action brief from the board goes to the KAM as preparation.</div>
    </div>`;
  const wk40 = range(1, C.week);
  lineChart($("sl2"), { x: wk40, h: 150, series: [{ name: C.id, v: RV.gmv, color: css("--blue") }], band: [5, 16], bandLabel: "baseline",
    refs: [{ y: B.base_wk, label: `baseline ${Math.round(B.base_wk)}` }], aria: "Weekly GMV of the seller" });

  // ------------------------------------------------------------------ 4. tracker
  const midRow = TR.rows.find(r => r.week === TR.mid);
  const decWarn = TR.mid_decision !== "Continue";
  $("s4").innerHTML = head(`Wk ${C.launch}–${C.review_end}`, "Execution", "Weekly tracker and the mid-point check",
    "One line a week, reviewed with the KAM on Mondays. The plan only changes at the check agreed in advance, so nobody reacts to a single noisy week.", '<span class="label">Internal</span>') + `
    <div class="body"><div class="doc">
      <h3>${C.id}: weekly GMV against the planned path</h3>
      ${legend([["Actual, seasonally adjusted", css("--blue")], ["Planned path", css("--ink-3"), true]])}
      <div class="chart" id="trc"></div>
      <div class="decision"><span class="tag2 ${decWarn ? "warn" : ""}">Week ${TR.mid}: ${TR.mid_decision}</span>
        <div>Campaign participation is ${p0(midRow.signal)}, up from ${p0(TR.mid_start)} at week ${C.week} against a goal of ${p0(TR.mid_goal)}: ${Math.round(TR.mid_progress * 100)}% of the way there. GMV is ${VND(midRow.actual)} against ${VND(midRow.planned)} planned. The rule agreed in advance: switch to the fallback (<i>${esc(B.fallback)}</i>) if participation is less than halfway to the goal by this week. ${TR.mid_progress >= 0.5 ? "It is past halfway, so the plan continues." : "It is not, so we switch."}</div></div>
      <table><thead><tr><th>Week</th><th class="num">Planned GMV</th><th class="num">Actual GMV</th><th class="num">vs. plan</th><th class="num">Campaigns joined</th><th>Status</th></tr></thead><tbody>
      ${TR.rows.map(r => `<tr${r.week === TR.mid ? ' style="background:var(--brand-soft)"' : ""}><td>Week ${r.week}${r.week === C.launch ? " · launch" : r.week === TR.mid ? " · check" : ""}</td>
        <td class="num">${vnd(r.planned)}</td><td class="num">${vnd(r.actual)}</td><td class="num">${pct(r.actual / r.planned - 1)}</td>
        <td class="num">${p0(r.signal)}</td><td>${status(r.status)}</td></tr>`).join("")}
      </tbody></table>
      <p class="sub">Status: on track at 95% of plan or better, watch at 85–95%, behind below 85%. Campaign participation stays a little under the 70% goal; it goes on the agenda for the next campaign cycle rather than triggering a change.</p>
      <h4>Same problem, held out: ${TR.comp.id}</h4>
      <div class="two">
        <div><p>${TR.comp.id} (${TR.comp.cat} · ${TR.comp.seg}) was flagged the same week with the same cause and the same recommended plan, and fell into the holdout. It is the closest thing to "what would have happened anyway".</p>
          <p>By week ${C.review_end} ${C.id} is back to <b>${p0(TR.me_ratio[TR.me_ratio.length - 1])}</b> of its baseline; ${TR.comp.id} is at <b>${p0(TR.comp.ratio[TR.comp.ratio.length - 1])}</b>, and its campaign participation is still ${p0(TR.comp.sig[TR.comp.sig.length - 1])}.</p>
          <p class="sub">One pair of sellers proves nothing on its own; the cohort comparison in the results review does the real work.</p></div>
        <div>${legend([[C.id + " (plan)", css("--blue")], [TR.comp.id + " (holdout)", css("--neutral")]])}<div class="chart" id="cmp"></div></div>
      </div>
    </div></div>`;
  const tw = range(C.week - 4, C.review_end);
  const actual = tw.map(w => w <= C.week ? RV.gmv[w - 1] : TR.rows.find(r => r.week === w).actual);
  const planned = tw.map(w => w < C.week + 1 ? null : TR.rows.find(r => r.week === w).planned);
  lineChart($("trc"), { x: tw, h: 230, vline: { x: C.launch, label: "launch" }, refs: [{ y: B.base_wk, label: "baseline" }],
    series: [{ name: "Planned", v: planned, color: css("--ink-3"), dash: true }, { name: "Actual", v: actual, color: css("--blue"), w: 2.2 }],
    aria: "Actual vs planned weekly GMV" });
  lineChart($("cmp"), { x: TR.ratio_weeks, h: 200, fmt: v => Math.round(v * 100) + "%", vline: { x: C.launch, label: "launch" },
    refs: [{ y: 1, label: "own baseline" }], ymax: 1.2,
    series: [{ name: TR.comp.id, v: TR.comp.ratio, color: css("--neutral"), tipColor: "#9aa1ad" }, { name: C.id, v: TR.me_ratio, color: css("--blue") }],
    aria: "GMV as share of own baseline, plan vs holdout seller" });

  // ------------------------------------------------------------------ 5. results
  const nBeat = RS.per_cause.filter(r => r.measured >= r.planned).length;
  const nClear = RS.per_cause.filter(r => r.lo > 0).length;
  const beat = `${nBeat} of ${RS.per_cause.length} causes came in at or above their planning assumption and ${nClear} have an interval clear of zero; the groups are small, so the intervals are wide.`;
  $("s5").innerHTML = head(`Wk ${C.review_end + 1}`, "Review", "Results review for leadership",
    `The question is not whether ${C.id} recovered but whether the playbook beats doing nothing across the cohort, and which entries in it should change.`, '<span class="label">Internal</span>') + `
    <div class="body"><div class="doc">
      <div class="hdr"><span>To</span><span>Head of Key Strategic Sellers; team lead</span><span>From</span><span>Ta Ngoc Gia Nhu</span>
        <span>Subject</span><span><b>Week ${C.review_end + 1} review: sellers on the playbook grew ${p0(RS.att)} more than the holdout</b></span></div>
      <p class="lead">Over weeks ${C.launch}–${C.review_end}, sellers on the playbook grew ${p0(RS.att)} more than comparable held-out sellers (95% CI ${pct(RS.lo)} to ${pct(RS.hi)}), about ${VND(RS.incr)} of extra GMV across the ${WR.treated} sellers on the playbook. ${beat}</p>
      <div class="tiles">
        <div class="tile"><div class="k">Uplift vs. holdout</div><div class="v">${pct(RS.att)}</div><div class="d">95% CI ${pct(RS.lo)} to ${pct(RS.hi)}</div></div>
        <div class="tile"><div class="k">Extra GMV, wks ${C.launch}–${C.review_end}</div><div class="v">${VND(RS.incr)}</div><div class="d">estimated from the uplift</div></div>
        <div class="tile"><div class="k">Sellers measured</div><div class="v">${RS.n}</div><div class="d">${WR.treated} on playbook · ${RS.n - WR.treated} holdout</div></div>
        <div class="tile"><div class="k">${C.id}, last 4 weeks</div><div class="v">${VND(RS.me_post)}</div><div class="d">target was ${VND(RS.me_target)}</div></div>
      </div>
      <h4>Median GMV as a share of each seller's own baseline</h4>
      ${legend([["On the playbook", css("--blue")], ["Holdout", css("--neutral")]])}
      <div class="chart" id="coh"></div>
      <h4>By cause: plan vs. measured</h4>
      <table><thead><tr><th>Cause</th><th class="num">Sellers (plan / holdout)</th><th class="num">Planned uplift</th><th class="num">Measured uplift</th><th class="num">95% CI</th><th>What changes in the playbook</th></tr></thead><tbody>
      ${RS.per_cause.map(r => `<tr><td>${cause(r.cause)}</td><td class="num">${r.n_act} / ${r.n_hold}</td><td class="num">${pct(r.planned)}</td>
        <td class="num"><b>${pct(r.measured)}</b></td><td class="num">${pct(r.lo)} to ${pct(r.hi)}</td><td>${esc(r.verdict)}</td></tr>`).join("")}
      </tbody></table>
      <p class="sub">Planned uplift is the recovery the playbook assumed for these sellers, as a share of their current GMV. Groups are small: ${LBL.campaign_dropoff.toLowerCase()} has ${RS.per_cause.find(r => r.cause === "campaign_dropoff").n_act} sellers on the plan, so its interval is wide.</p>
      <h4>Recommendation</h4>
      <ol>
        <li><b>Go:</b> keep running the loop for this pod and keep the planning shares as they are until a second cohort narrows the intervals.</li>
        <li><b>Adjust:</b> shrink the holdout to 15–20% and exclude sellers in acute decline, now that the method is shown to work.</li>
        <li><b>Extend:</b> add two more KAM pods next quarter; the owner-team load table from week ${C.week} sets how many plans each team can take.</li>
      </ol>
      <div class="callout grey">In this simulation the recovery is planted, so the ${pct(RS.att)} checks the measurement, not the playbook. With real sellers this table is what decides go, adjust or stop.</div>
    </div></div>`;
  lineChart($("coh"), { x: RS.path_weeks, h: 230, fmt: v => Math.round(v * 100) + "%", vline: { x: C.launch, label: "launch" }, ymin: 0.5, ymax: 1.1,
    refs: [{ y: 1, label: "own baseline" }],
    series: [{ name: "Holdout", v: RS.hold, color: css("--neutral"), tipColor: "#9aa1ad" }, { name: "Playbook", v: RS.act, color: css("--blue"), w: 2.2 }],
    aria: "Median GMV relative to baseline, playbook vs holdout" });

  // ------------------------------------------------------------------ 6. growth
  const lv = Object.entries(GR.levers);
  const maxGain = Math.max(...lv.map(([, v]) => v.gain), 1e-6);
  $("s6").innerHTML = head(`Wk ${C.week}`, "Same week", "A growth play for a healthy account",
    "Most strategic sellers are not in trouble. The same data tells the KAM what to bring to a seller who is doing fine.", '<span class="label">Internal prep</span>') + `
    <div class="body"><div class="doc">
      <h3>${GR.id} · ${GR.cat} · ${GR.seg} · stable</h3>
      <p>Compared with the top quarter of similar stores, ${GR.id}'s biggest gap is <b>${SIG[GR.lever].toLowerCase()}</b>. Closing half of that gap is sized at <b>${pct(GR.up_pct)}</b>, about ${VND(GR.up)} per four weeks on ${VND(GR.now)} a week today.</p>
      <table><thead><tr><th>Lever</th><th class="num">${GR.id} now</th><th class="num">Peer top quarter</th><th>Estimated GMV gain if fully closed</th></tr></thead><tbody>
      ${lv.map(([k, v]) => `<tr${k === GR.lever ? ' style="background:var(--brand-soft)"' : ""}><td>${SIG[k]}</td><td class="num">${lvl(k, v.now)}</td><td class="num">${lvl(k, v.target)}</td>
        <td><div class="hbar" style="grid-template-columns:1fr 46px;margin:0"><div class="tr"><span style="width:${v.gain / maxGain * 100}%;background:${k === GR.lever ? css("--blue") : css("--neutral")}"></span></div><span class="val">${v.gain > 0 ? pct(Math.expm1(v.gain)) : "–"}</span></div></td></tr>`).join("")}
      </tbody></table>
      <h4>Proposed pilot: ${esc(GR.play)}</h4>
      <table class="kv"><tbody>
        <tr><td class="sub" style="width:170px">Seller commits</td><td>${esc(GR.seller_commits)}</td></tr>
        <tr><td class="sub">Platform provides</td><td>${esc(GR.platform_provides)}</td></tr>
        <tr><td class="sub">Owner</td><td>${esc(GR.owner)}</td></tr>
        <tr><td class="sub">First step</td><td>${esc(GR.first_step)}</td></tr>
        <tr><td class="sub">Success KPI</td><td>${esc(GR.kpi)}</td></tr>
      </tbody></table>
      <div class="callout grey">The sizing compares sellers with each other, so it is an association, not a measured effect. It is run as a four-week pilot with a matched group of similar stable sellers before anyone quotes the number to the seller as a promise.</div>
    </div></div>`;
})();

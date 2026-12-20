// Renders the display from suites.json and each suite's status JSON
// (data/status/<id>.json, written by ci/lib/status.py on whichever CI ran it):
// the systems schematic, the telemetry readouts, run time by suite and one
// panel per suite. Status colours: cyan nominal (passed), amber caution (the
// run broke), red critical (tests failed), grey standby (no run yet).
{
  const REPO = "https://github.com/lana-20/test-showcase";
  const NS = "http://www.w3.org/2000/svg";

  const getJSON = (url) =>
    fetch(url, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);

  const ago = (iso) => {
    const then = new Date(iso);
    if (Number.isNaN(then.getTime())) return "";
    const s = Math.round((Date.now() - then.getTime()) / 1000);
    for (const [name, size] of [["day", 86400], ["hour", 3600], ["minute", 60]]) {
      if (s >= size) {
        const n = Math.floor(s / size);
        return `${n} ${name}${n === 1 ? "" : "s"} ago`;
      }
    }
    return "just now";
  };
  const when = (iso) => {
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? "unknown" : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  };
  const duration = (ms) => {
    if (!ms && ms !== 0) return null;
    const s = Math.round(ms / 1000);
    return s < 60 ? `${s}\u00a0s` : `${Math.floor(s / 60)}\u00a0min ${s % 60}\u00a0s`; // a unit never wraps alone
  };
  const failedOf = (st) => st.failed + (st.broken || 0);
  const state = (st) => (!st ? "standby" : st.outcome === "passed" ? "nominal" : st.outcome === "failed" ? "critical" : "caution");
  const STATE_WORD = { nominal: "Nominal", caution: "Caution", critical: "Critical", standby: "Standby" };
  // Short names for the schematic, where space is tight.
  const short = (title) => title.replace(" · MCP", " MCP").replace(" · Python", " Python").replace(" · C# (.NET)", " .NET")
    .replace(" · Java", " Java").replace(" · TypeScript", " TS").replace(" · CLI", " CLI").replace("Selenium WebDriver BiDi", "Selenium BiDi");

  function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else node.setAttribute(k, v);
    }
    node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
    return node;
  }
  function svg(tag, attrs = {}, text) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function badge(status) {
    if (!status) return el("span", { class: "badge unknown", text: "No run yet" });
    const errorLabel = status.total ? "Run failed" : "No results";
    const label = { passed: "Passing", failed: "Failing", error: errorLabel }[status.outcome] ?? status.outcome;
    return el("span", { class: `badge ${status.outcome}`, text: label, title: status.reason || status.note || "" });
  }
  function tally(status) {
    if (!status) return null;
    const parts = [el("span", { class: "pass", text: `${status.passed} passed` }), " · ",
      el("span", { class: failedOf(status) ? "fail" : "", text: `${failedOf(status)} failed` })];
    if (status.skipped) parts.push(` · ${status.skipped} skipped`);
    return el("span", { class: "tally" }, ...parts);
  }
  function gaugeBar(status) {
    const bar = el("div", { class: "gauge-bar" });
    if (!status || !status.total) return bar;
    const pct = (n) => `${(100 * n) / status.total}%`;
    bar.append(el("i", { class: "p", style: `width:${pct(status.passed)}` }),
      el("i", { class: "f", style: `width:${pct(failedOf(status))}` }),
      el("i", { class: "s", style: `width:${pct(status.skipped || 0)}` }));
    bar.setAttribute("aria-hidden", "true");
    return bar;
  }

  // Where the run happened, said plainly. A target CI is only named as
  // "ready" until a run there actually produced the report.
  function ranOn(status, suite, ci) {
    const target = ci[suite.targetCi]?.name ?? suite.targetCi;
    if (!status) return el("span", { class: "muted", text: suite.pending ?? `${target} pipeline ready` });
    const actual = status.ran_on || { id: "unknown", name: "Unknown" };
    const name = status.ran_on?.url ? el("a", { href: status.ran_on.url, text: actual.name }) : actual.name;
    return el("span", {}, name,
      actual.id === suite.targetCi ? null : el("span", { class: "muted", text: ` · ${target} pipeline ready` }));
  }

  function shardBox(suite, status) {
    const box = el("div", { class: "shards" }, el("p", { class: "shards-note", text: suite.sharding }));
    const shards = status?.shards || [];
    if (shards.length) {
      box.append(el("ul", { class: "shard-list", "aria-label": "Shards" }, ...shards.map((sh) => el("li", {
        class: sh.outcome === "passed" ? "ok" : "bad",
        title: sh.label ? `Shard ${sh.index} of ${sh.of}: ${sh.label}` : `Shard ${sh.index} of ${sh.of}`,
      }, el("span", { class: "shard-name", text: sh.label ?? `${sh.index}/${sh.of}` }),
      el("span", { text: `${sh.passed}/${sh.total}` }),
      sh.duration_ms != null ? el("span", { class: "muted", text: duration(sh.duration_ms) }) : null))));
    }
    return box;
  }

  // Replay last run: types the suite's latest result out in a terminal, read
  // fresh from its status file, then opens its Allure report. It starts no run.
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const pause = (ms) => new Promise((r) => setTimeout(r, ms));
  function replayButton(node, suite, status) {
    const button = el("button", { type: "button", class: "replay", text: "Replay last run" });
    button.addEventListener("click", async () => {
      const term = node.querySelector(".term");
      button.disabled = true;
      term.hidden = false;
      term.textContent = "";
      const st = (await getJSON(`data/status/${suite.id}.json`)) || status;
      const lines = [`$ ci/run-${suite.id}.sh   # replaying the latest run`, `> reading data/status/${suite.id}.json`,
        `> ran ${ago(st.finished_at)} on ${st.ran_on?.name ?? "unknown"}${st.commit ? ` at ${st.commit.slice(0, 7)}` : ""}`];
      for (const sh of st.shards || []) lines.push(`> shard ${sh.label ?? `${sh.index}/${sh.of}`}: ${sh.passed}/${sh.total} passed${sh.duration_ms != null ? ` in ${duration(sh.duration_ms)}` : ""}`);
      lines.push(`> ${st.passed} passed · ${failedOf(st)} failed · ${st.skipped || 0} skipped${st.duration_ms != null ? ` in ${duration(st.duration_ms)}` : ""}`,
        `> ${{ passed: "PASS", failed: "FAIL" }[st.outcome] ?? "ERROR"}`, "> opening the Allure report");
      if (reduceMotion) {
        term.textContent = lines.join("\n");
      } else {
        let done = "";
        for (const line of lines) {
          for (let i = 0; i <= line.length; i += 3) {
            term.replaceChildren(done + line.slice(0, i), el("span", { class: "cursor", text: " " }));
            await pause(14);
          }
          done += `${line}\n`;
          await pause(160);
        }
      }
      await pause(reduceMotion ? 300 : 600);
      location.href = `reports/${suite.id}/`;
      button.disabled = false;
    });
    return button;
  }

  function card(suite, status, extras, ci) {
    const node = document.getElementById("suite-template").content.firstElementChild.cloneNode(true);
    node.id = suite.id;
    node.classList.add(`c-${suite.group}`);
    node.setAttribute("aria-labelledby", `${suite.id}-title`);
    const title = node.querySelector(".suite-title");
    title.id = `${suite.id}-title`;
    title.querySelector(".t").textContent = suite.title;
    title.querySelector(".lamp").classList.add(state(status));
    node.querySelector(".pnl-h .code").textContent = suite.id;
    node.querySelector(".check-head").append(badge(status), " ", tally(status) ?? "");
    node.querySelector(".gauge-bar").replaceWith(gaugeBar(status));
    node.querySelector(".proves").textContent = suite.proves;
    node.querySelector(".highlights").append(...(suite.highlights || []).map((h) => el("li", { text: h })));
    node.querySelector(".tags").append(...suite.tags.map((t) => el("li", { text: t })));
    node.querySelector(".desc").textContent = suite.description;

    const image = status?.image || suite.image;
    const rows = [
      ["Ran on", ranOn(status, suite, ci)],
      ["Last run", status ? el("span", { text: `${when(status.finished_at)} · ${ago(status.finished_at)}` }) : null],
      ["Duration", status ? duration(status.duration_ms) : null],
      ["Commit", status?.commit ? el("a", { href: `${REPO}/commit/${status.commit}` }, el("code", { text: status.commit.slice(0, 7) })) : null],
      ["Image", image ? el("code", { text: image.replace(/:[0-9a-f]{40}$/, "") })
        : el("span", { class: "muted", text: suite.noImage ?? "Runs on the emulator host" })],
    ];
    const dl = node.querySelector(".meta");
    for (const [k, v] of rows) if (v) dl.append(el("dt", { text: k }), el("dd", {}, v));

    const actions = node.querySelector(".actions");
    if (status) actions.append(replayButton(node, suite, status));
    if (status || !suite.optional) actions.append(el("a", { class: "report", href: `reports/${suite.id}/`, text: "Open Allure report" }));
    if (status?.merged_html) actions.append(el("a", { href: status.merged_html, text: "Merged HTML report" }));
    if (status?.ran_on?.url) actions.append(el("a", { href: status.ran_on.url, text: "CI run log" }));
    if (suite.sharding) node.insertBefore(shardBox(suite, status), node.querySelector(".extra"));

    const extraList = node.querySelector(".extra");
    (suite.extra || []).forEach((x, i) => {
      const st = extras[i];
      const row = el("div", { class: "row" }, el("span", { class: `lamp ${state(st)}` }), el("strong", { text: x.label }));
      if (st) row.append(badge(st), tally(st), el("a", { href: `reports/${x.id}/`, text: "Report" }));
      else row.append(el("span", { class: "muted", text: x.pending ?? "No run yet" })); // never claim a run that did not happen
      extraList.append(el("li", {}, row, x.about ? el("span", { class: "muted", text: x.about }) : null));
    });
    return node;
  }

  // The schematic: three orbits, web inside, agent tooling outside; one node per suite.
  function schematic(box, config, statuses) {
    const rings = config.groups.map((g) => ({ g, members: config.suites.map((s, i) => [s, statuses[i]]).filter(([s]) => s.group === g.id) }))
      .filter((r) => r.members.length);
    const total = statuses.filter(Boolean).reduce((n, s) => n + s.total, 0);
    const passed = statuses.filter(Boolean).reduce((n, s) => n + s.passed, 0);
    const draw = () => {
      const W = box.clientWidth, H = box.clientHeight;
      if (!W || !H) return;
      const narrow = W < 520;
      const RX = W / 2 - (narrow ? 18 : 118), RY = H / 2 - 30;
      const cx = W / 2, cy = H / 2;
      const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, "aria-hidden": "false" });
      const defs = svg("defs");
      const grad = svg("linearGradient", { id: "sw", x1: "0", y1: "0", x2: "1", y2: "0" });
      grad.append(svg("stop", { offset: "0", "stop-color": "#38d6ff", "stop-opacity": "0" }), svg("stop", { offset: "1", "stop-color": "#33d6ff", "stop-opacity": ".32" }));
      defs.append(grad);
      s.append(defs);
      // crosshair and range ticks
      s.append(svg("path", { d: `M${cx - RX - 10} ${cy}H${cx + RX + 10}M${cx} ${cy - RY - 10}V${cy + RY + 10}`, stroke: "#33408a", "stroke-dasharray": "2 6" }));
      const ticks = svg("g", { stroke: "#4054c4" });
      for (let k = 0; k < 72; k++) {
        const a = (k / 72) * 2 * Math.PI, len = k % 6 ? 4 : 10;
        const x1 = cx + (RX + 8) * Math.cos(a), y1 = cy + (RY + 8) * Math.sin(a);
        const x2 = cx + (RX + 8 + len) * Math.cos(a), y2 = cy + (RY + 8 + len) * Math.sin(a);
        ticks.append(svg("line", { x1, y1, x2, y2, "stroke-opacity": k % 6 ? ".5" : "1" }));
      }
      s.append(ticks);
      // radar sweep, scaled so it follows the ellipse
      const sweepHost = svg("g", { transform: `translate(${cx} ${cy}) scale(${RX / RY} 1)` });
      const sweep = svg("g", { class: "sweep" });
      sweep.append(svg("path", { d: `M0 0L${RY} 0A${RY} ${RY} 0 0 0 ${RY * Math.cos(-0.5)} ${RY * Math.sin(-0.5)}Z`, fill: "url(#sw)" }));
      sweepHost.append(sweep);
      s.append(sweepHost);

      // Chosen so no label touches another node or label at 3, 4 and 10 suites
      // a ring; check again when a suite is added.
      const fractions = [0.46, 0.75, 1];
      const offsets = [-70, -72, -70];
      const nodes = svg("g");
      rings.forEach((ring, r) => {
        const f = fractions[r] ?? 1, rx = RX * f, ry = RY * f;
        const gc = `var(--g-${ring.g.id})`;
        s.append(svg("ellipse", { cx, cy, rx, ry, fill: "none", stroke: gc, "stroke-width": "1.5", "stroke-opacity": ".85" }));
        const n = ring.members.length;
        ring.members.forEach(([suite, st], k) => {
          const a = ((offsets[r] ?? -90) + (360 * k) / n) * (Math.PI / 180);
          const x = cx + rx * Math.cos(a), y = cy + ry * Math.sin(a);
          const c = `var(--${state(st)})`;
          const link = svg("a", { href: `#${suite.id}` });
          link.append(svg("title", {}, `${suite.title}: ${STATE_WORD[state(st)]}${st ? `, ${st.passed} of ${st.total} passed` : ""}`));
          link.append(svg("circle", { cx: x, cy: y, r: 14, fill: "var(--glass)", stroke: gc, "stroke-width": "2", class: "halo" }));
          link.append(svg("circle", { cx: x, cy: y, r: 7, fill: c }));
          if (!narrow) {
            const cos = Math.cos(a), sin = Math.sin(a);
            const anchor = cos > 0.3 ? "start" : cos < -0.3 ? "end" : "middle";
            const dx = anchor === "start" ? 20 : anchor === "end" ? -20 : 0;
            const dy = anchor === "middle" ? (sin > 0 ? 32 : -22) : 5;
            link.append(svg("text", { x: x + dx, y: y + dy, "text-anchor": anchor }, short(suite.title)));
          }
          nodes.append(link);
        });
      });
      // core: the pass rate
      const core = Math.min(RX, RY) * 0.27;
      s.append(svg("circle", { cx, cy, r: core, fill: "var(--glass-2)", stroke: "var(--nominal)", "stroke-width": "2" }));
      if (total) {
        const rate = (100 * passed) / total;
        const label = `${rate % 1 ? rate.toFixed(1) : rate}%`;
        // A character is 0.64 of the font size wide: "100%" and "99.6%" both stay inside the circle.
        const size = Math.min(30, (1.6 * core) / (0.64 * label.length));
        const roomy = core > 40;
        s.append(svg("text", { x: cx, y: cy + (roomy ? 4 : 0.36 * size), "text-anchor": "middle", class: "core-n", style: `font-size: ${size.toFixed(1)}px` }, label));
        if (roomy) s.append(svg("text", { x: cx, y: cy + 21, "text-anchor": "middle", class: "core-l" }, `${total} tests`));
      }
      s.append(nodes);
      box.replaceChildren(s);
    };
    const ro = new ResizeObserver(draw);
    ro.observe(box);
  }

  // The suites only: an extra leg (the Kubernetes run) repeats a suite's tests.
  function telemetry(config, statuses) {
    const board = document.getElementById("readouts");
    const set = (k, text, cls, title) => {
      const dd = board.querySelector(`[data-k="${k}"]`);
      dd.textContent = text;
      if (cls) dd.parentElement.classList.add(cls);
      if (title) dd.title = title;
    };
    const ran = statuses.filter(Boolean);
    const line = document.getElementById("state-line");
    if (!ran.length) {
      for (const k of ["passed", "failed", "rate", "suites", "last", "ci", "slow"]) set(k, "–");
      line.textContent = "No status files yet";
      return;
    }
    const passed = ran.reduce((n, s) => n + s.passed, 0);
    const failed = ran.reduce((n, s) => n + failedOf(s), 0);
    const total = ran.reduce((n, s) => n + s.total, 0);
    const latest = ran.map((s) => s.finished_at).sort().at(-1);
    const nominal = statuses.filter((s) => state(s) === "nominal").length;
    const worst = statuses.some((s) => state(s) === "critical") ? "critical" : statuses.some((s) => state(s) === "caution") ? "caution"
      : statuses.some((s) => state(s) === "standby") ? "standby" : "nominal";
    const ciIds = new Set(config.suites.map((s) => s.targetCi));
    const slow = config.suites.map((s, i) => [s, statuses[i]]).filter(([, st]) => st?.duration_ms != null)
      .sort((a, b) => b[1].duration_ms - a[1].duration_ms)[0];
    const rate = total ? (100 * passed) / total : 0;
    set("passed", passed.toLocaleString(), "nominal");
    set("failed", String(failed), failed ? "critical" : "nominal");
    set("rate", `${rate.toFixed(rate === 100 ? 0 : 1)}%`, rate === 100 ? "nominal" : "caution");
    const sd = board.querySelector('[data-k="suites"]');
    sd.replaceChildren(String(nominal), el("small", { text: `/ ${statuses.length}` }));
    sd.parentElement.classList.add(nominal === statuses.length ? "nominal" : "caution");
    set("last", ago(latest), null, when(latest));
    set("ci", String(ciIds.size));
    if (slow) set("slow", duration(slow[1].duration_ms), null, slow[0].title);
    const words = {
      nominal: "All systems nominal",
      caution: "Caution: a run broke",
      critical: `Critical: ${failed} test${failed === 1 ? "" : "s"} failing`,
      standby: "Some suites on standby",
    };
    line.className = `status-block ${worst}`;
    line.replaceChildren(words[worst], el("small", { text: `${passed} of ${total} tests passed · ${ago(latest)}` }));
    document.getElementById("fig-code").textContent = `${nominal} of ${statuses.length} nominal`;
    document.getElementById("systems-title").textContent =
      nominal === statuses.length ? `${statuses.length} suites, all passing` : `${nominal} of ${statuses.length} suites passing`;
  }

  // The test matrix: one row per suite, grouped like decks, one block per test.
  function runRows(config, statuses) {
    const list = document.getElementById("run-rows");
    let sum = 0, first = true;
    for (const group of config.groups) {
      const members = config.suites.map((s, i) => [s, statuses[i]]).filter(([s]) => s.group === group.id);
      if (!members.length) continue;
      if (!first) list.append(el("li", { class: "run-gap", "aria-hidden": "true" }));
      first = false;
      for (const [s, st] of members) {
        const cells = el("span", { class: "cells", role: "img",
          "aria-label": st ? `${st.passed} passed, ${failedOf(st)} failed, ${st.skipped || 0} skipped` : "No run yet" });
        if (st) {
          const blocks = [["p", st.passed], ["f", failedOf(st)], ["s", st.skipped || 0]];
          for (const [k, n] of blocks) for (let j = 0; j < n; j++) cells.append(el("i", { class: k }));
          sum += st.duration_ms || 0;
        }
        list.append(el("li", { class: `c-${group.id}`, style: `--g:var(--g-${group.id})` },
          el("a", { href: `#${s.id}` }, s.title),
          cells,
          el("span", { class: "v", text: st ? `${st.passed}/${st.total}` : "–" }),
          el("span", { class: "v", text: st ? duration(st.duration_ms) ?? "–" : "–" })));
      }
    }
    if (sum) document.getElementById("runs-code").textContent = `${duration(sum)} of test time`;
  }

  function render(config, statuses, extras) {
    const root = document.getElementById("suite-groups");
    for (const group of config.groups) {
      const members = config.suites.map((s, i) => [s, i]).filter(([s]) => s.group === group.id);
      if (!members.length) continue;
      const passing = members.filter(([, i]) => statuses[i]?.outcome === "passed").length;
      root.append(el("section", { class: `group c-${group.id}`, id: `group-${group.id}`, "aria-labelledby": `group-${group.id}-title` },
        el("header", { class: "group-h" },
          el("h3", { id: `group-${group.id}-title`, text: group.title }),
          el("span", { class: "tally", text: `${passing} of ${members.length} passing` }),
          el("p", { text: group.about })),
        el("div", { class: "cards" }, ...members.map(([s, i]) => card(s, statuses[i], extras[i], config.ci)))));
    }
    schematic(document.getElementById("schematic"), config, statuses);
    telemetry(config, statuses);
    runRows(config, statuses);
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }

  const clock = document.getElementById("clock");
  const tick = () => { clock.textContent = new Date().toISOString().slice(11, 19); };
  tick();
  setInterval(tick, 1000);

  (async () => {
    const config = await getJSON("suites.json");
    if (!config) return;
    const available = new Set((await getJSON("data/status/index.json")) || []);
    const status = (id) => (available.has(id) ? getJSON(`data/status/${id}.json`) : Promise.resolve(null));
    const statuses = await Promise.all(config.suites.map((s) => status(s.id)));
    const extras = await Promise.all(config.suites.map((s) => Promise.all((s.extra || []).map((x) => status(x.id)))));
    render(config, statuses, extras);
  })();
}

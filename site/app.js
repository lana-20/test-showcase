// Renders the suites, grouped, from suites.json and each suite's status JSON
// (data/status/<id>.json, written by ci/lib/status.py on whichever CI ran it),
// and fills the hero's scoreboard from the same files.
(() => {
  "use strict";
  const REPO = "https://github.com/lana-20/test-showcase";

  const getJSON = (url) =>
    fetch(url, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);

  function ago(iso) {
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
  }

  function when(iso) {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "unknown";
    return d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  }

  function duration(ms) {
    if (!ms && ms !== 0) return null;
    const s = Math.round(ms / 1000);
    return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`;
  }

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

  const failedOf = (st) => st.failed + (st.broken || 0);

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

  function card(suite, status, extras, ci) {
    const node = document.getElementById("suite-template").content.firstElementChild.cloneNode(true);
    node.id = suite.id;
    node.setAttribute("aria-labelledby", `${suite.id}-title`);
    const title = node.querySelector(".suite-title");
    title.id = `${suite.id}-title`;
    title.textContent = suite.title;
    node.querySelector(".proves").textContent = suite.proves;
    node.querySelector(".highlights").append(...(suite.highlights || []).map((h) => el("li", { text: h })));
    node.querySelector(".tags").append(...suite.tags.map((t) => el("li", { text: t })));
    node.querySelector(".desc").textContent = suite.description;

    node.querySelector(".check-head").append(badge(status), tally(status));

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
    if (status || !suite.optional) {
      actions.append(el("a", { class: "report", href: `reports/${suite.id}/`, text: "Open Allure report" }));
    }
    if (status?.merged_html) actions.append(el("a", { href: status.merged_html, text: "Merged HTML report" }));
    if (status?.ran_on?.url) actions.append(el("a", { href: status.ran_on.url, text: "CI run log" }));

    if (suite.sharding) node.querySelector(".check").insertBefore(shardBox(suite, status), actions);

    const extraList = node.querySelector(".extra");
    (suite.extra || []).forEach((x, i) => {
      const st = extras[i];
      const row = el("div", { class: "row" }, el("strong", { text: x.label }));
      if (st) {
        row.append(badge(st), tally(st), el("a", { href: `reports/${x.id}/`, text: "Report" }));
      } else {
        // Never claim a run that did not happen.
        row.append(el("span", { class: "muted", text: x.pending ?? "No run yet" }));
      }
      extraList.append(el("li", {}, row, x.about ? el("span", { class: "muted", text: x.about }) : null));
    });
    return node;
  }

  // How a sharded suite was split, and how each shard did.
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

  function scoreboard(all) {
    const board = document.getElementById("scoreboard");
    const set = (k, text, cls) => {
      const dd = board.querySelector(`[data-k="${k}"]`);
      dd.textContent = text;
      if (cls) dd.classList.add(cls);
    };
    const ran = all.filter(Boolean);
    if (!ran.length) {
      for (const k of ["passed", "failed", "last"]) set(k, "–");
      return;
    }
    const passed = ran.reduce((n, s) => n + s.passed, 0);
    const failed = ran.reduce((n, s) => n + failedOf(s), 0);
    const latest = ran.map((s) => s.finished_at).sort().at(-1);
    set("passed", passed.toLocaleString(), "good");
    set("failed", String(failed), failed ? "bad" : "good");
    set("last", ago(latest));
    board.querySelector(`[data-k="last"]`).title = when(latest);
  }

  function render(config, statuses, extras) {
    const root = document.getElementById("suite-groups");
    for (const group of config.groups) {
      const members = config.suites.map((s, i) => [s, i]).filter(([s]) => s.group === group.id);
      if (!members.length) continue;
      const passing = members.filter(([, i]) => statuses[i]?.outcome === "passed").length;
      const section = el("section", { class: "group", id: `group-${group.id}`, "aria-labelledby": `group-${group.id}-title` },
        el("header", { class: "group-head" },
          el("h3", { id: `group-${group.id}-title` }, group.title,
            el("span", { class: "count-note", text: `${members.length} suites · ${passing} passing` })),
          el("p", { text: group.about })),
        el("div", { class: "suite-list" }, ...members.map(([s, i]) => card(s, statuses[i], extras[i], config.ci))));
      section.style.setProperty("--g", `var(--g-${group.id}, var(--accent))`);
      root.append(section);
    }
    scoreboard([...statuses, ...extras.flat()]);
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }

  async function main() {
    const config = await getJSON("suites.json");
    if (!config) return;
    const available = new Set((await getJSON("data/status/index.json")) || []);
    const status = (id) => (available.has(id) ? getJSON(`data/status/${id}.json`) : Promise.resolve(null));
    const statuses = await Promise.all(config.suites.map((s) => status(s.id)));
    const extras = await Promise.all(config.suites.map((s) => Promise.all((s.extra || []).map((x) => status(x.id)))));
    render(config, statuses, extras);
  }
  main();
})();

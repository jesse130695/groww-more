// Groww More — Emerald vault UI. Plain JS, no build step.
const $ = (s, el = document) => el.querySelector(s);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const api = async (path, opts) => {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
};
const AMC_NAMES = { SBI: "SBI Mutual Fund", ICICI: "ICICI Prudential Mutual Fund", HDFC: "HDFC Mutual Fund" };
const state = { amc: null, scheme: null, busy: false };

/* ---------- tabs ---------- */
document.querySelectorAll("[data-tab]").forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll("[data-tab]").forEach((x) => x.setAttribute("aria-selected", x === b));
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === "tab-" + b.dataset.tab));
    if (b.dataset.tab === "compare") initCompare();
    if (b.dataset.tab === "statements") initStatements();
  })
);

/* ---------- home: AMC → scheme → fact card ---------- */
async function loadAmcs() {
  const amcs = await api("/api/amcs");
  $("#amc-grid").innerHTML = amcs
    .map((a) => `<button class="tile" data-amc="${esc(a.amc)}"><h3>${esc(AMC_NAMES[a.amc] || a.amc)}</h3><small>${a.schemes} schemes</small></button>`)
    .join("");
  $("#amc-grid").querySelectorAll("[data-amc]").forEach((b) => b.addEventListener("click", () => pickAmc(b.dataset.amc)));
}

async function pickAmc(amc) {
  state.amc = amc; state.scheme = null;
  const list = await api("/api/schemes?amc=" + encodeURIComponent(amc));
  $("#amc-grid").classList.add("hidden");
  $("#fact-card").classList.add("hidden");
  const g = $("#scheme-grid");
  g.innerHTML = list.map((s) => `<button class="tile" data-s="${esc(s.scheme)}"><h3>${esc(s.scheme)}</h3><small>${esc(s.category || "")}</small></button>`).join("");
  g.classList.remove("hidden");
  g.querySelectorAll("[data-s]").forEach((b) => b.addEventListener("click", () => pickScheme(b.dataset.s)));
  crumbs(); loadExamples();
}

async function pickScheme(scheme) {
  state.scheme = scheme;
  const c = await api("/api/fact-card?scheme=" + encodeURIComponent(scheme));
  state.amc = c.amc;
  $("#scheme-grid").classList.add("hidden");
  const fc = $("#fact-card");
  fc.innerHTML = `<div class="fact-head"><h3>${esc(c.scheme)}</h3>
      <a href="${esc(c.factsheet.url)}" target="_blank" rel="noopener">Latest factsheet ↗</a></div>
    <div class="facts">${c.fields.map((f) => `<div class="f ${f.missing ? "missing" : ""}">
      <div class="k">${esc(f.label)}</div>
      <div class="v">${f.missing ? "Not stated in our documents. See the factsheet." : esc(f.value)}</div>
      <div class="s">${f.source_url ? `<a href="${esc(f.source_url)}" target="_blank" rel="noopener">${esc(f.source_type || "Source")}</a>` : ""}${f.date ? " · " + esc(f.date) : ""}</div>
    </div>`).join("")}</div>`;
  fc.classList.remove("hidden");
  crumbs(); loadExamples();
}

function goHome() {
  state.amc = state.scheme = null;
  $("#amc-grid").classList.remove("hidden");
  $("#scheme-grid").classList.add("hidden");
  $("#fact-card").classList.add("hidden");
  crumbs(); loadExamples();
}

function crumbs() {
  const c = $("#crumbs");
  if (!state.amc) { c.innerHTML = '<span>Pick a fund house, or just ask below.</span>'; return; }
  c.innerHTML = `<button data-c="home">All fund houses</button> ›
    ${state.scheme ? `<button data-c="amc">${esc(AMC_NAMES[state.amc])}</button> › <span>${esc(state.scheme)}</span>` : `<span>${esc(AMC_NAMES[state.amc])}</span>`}`;
  c.querySelector('[data-c="home"]').onclick = goHome;
  const a = c.querySelector('[data-c="amc"]'); if (a) a.onclick = () => pickAmc(state.amc);
}

/* ---------- examples / suggestions ---------- */
const HOME_EXAMPLES = [
  "What is the exit load of HDFC Liquid Fund?",
  "What is the lock-in period of SBI ELSS Tax Saver Fund?",
  "How do I download my capital-gains statement?",
];
async function loadExamples() {
  let items = HOME_EXAMPLES;
  if (state.scheme) items = (await api("/api/suggest?scheme=" + encodeURIComponent(state.scheme))).items.slice(0, 3);
  $("#examples-wrap .label").textContent = state.scheme ? "Suggested for this scheme" : "Try asking";
  $("#examples").innerHTML = items.map((q) => `<button class="chip" type="button">${esc(q)}</button>`).join("");
  $("#examples").querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => ask(b.textContent)));
}

/* ---------- typeahead ---------- */
const input = $("#q"), ta = $("#typeahead");
let taItems = [], taIdx = -1, taTimer;
input.addEventListener("input", () => {
  clearTimeout(taTimer);
  const v = input.value.trim();
  if (v.length < 2) return hideTa();
  taTimer = setTimeout(async () => {
    const url = "/api/suggest?q=" + encodeURIComponent(v) + (state.scheme ? "&scheme=" + encodeURIComponent(state.scheme) : "");
    taItems = (await api(url)).items.slice(0, 5); taIdx = -1;
    if (!taItems.length || input.value.trim() !== v) return hideTa();
    ta.innerHTML = taItems.map((t, i) => `<li role="option" data-i="${i}">${esc(t)}</li>`).join("");
    ta.classList.remove("hidden");
    ta.querySelectorAll("li").forEach((li) => li.addEventListener("mousedown", (e) => { e.preventDefault(); input.value = taItems[li.dataset.i]; hideTa(); ask(input.value); }));
  }, 120);
});
input.addEventListener("keydown", (e) => {
  if (ta.classList.contains("hidden")) return;
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    taIdx = (taIdx + (e.key === "ArrowDown" ? 1 : -1) + taItems.length) % taItems.length;
    ta.querySelectorAll("li").forEach((li, i) => li.setAttribute("aria-selected", i === taIdx));
  } else if (e.key === "Enter" && taIdx >= 0) { e.preventDefault(); input.value = taItems[taIdx]; hideTa(); ask(input.value); }
  else if (e.key === "Escape") hideTa();
});
input.addEventListener("blur", () => setTimeout(hideTa, 100));
function hideTa() { ta.classList.add("hidden"); taIdx = -1; }

/* ---------- ask ---------- */
$("#ask-form").addEventListener("submit", (e) => { e.preventDefault(); hideTa(); ask(input.value); });

function docName() {
  if (state.scheme) return `the ${state.scheme} documents`;
  if (state.amc) return `${AMC_NAMES[state.amc]} documents`;
  return "the scheme documents";
}

async function ask(q) {
  q = (q || "").trim();
  if (!q || state.busy) return;
  state.busy = true; $(".primary").disabled = true; input.value = "";
  const th = $("#thread");
  th.insertAdjacentHTML("beforeend", `<div class="q">${esc(q)}</div>`);
  const ld = document.createElement("div");
  ld.className = "a loading"; ld.textContent = `Reading ${docName()}…`;
  th.appendChild(ld); ld.scrollIntoView({ behavior: "smooth", block: "nearest" });
  try {
    const r = await api("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: q, amc: state.amc, scheme: state.scheme }) });
    ld.replaceWith(answerCard(r));
  } catch (err) {
    ld.className = "a refusal"; ld.textContent = "Something went wrong. Please try again.";
  } finally {
    state.busy = false; $(".primary").disabled = false;
    th.lastElementChild.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

function answerCard(r) {
  const el = document.createElement("div");
  const refusalish = ["refusal", "returns", "pii", "out_of_scope", "not_found", "busy"].includes(r.type);
  el.className = "a" + (refusalish ? " refusal" : "");
  let h = `<p>${esc(r.answer)}</p>`;
  if (r.steps && r.steps.length) h += `<ol>${r.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>`;
  const meta = [];
  if (r.source_url)
    meta.push(`<a class="pill" href="${esc(r.source_url)}" target="_blank" rel="noopener" tabindex="0"><span>${esc(r.source_title || "Source")}</span> ↗${r.source_snippet ? `<span class="snip">“${esc(r.source_snippet)}…”</span>` : ""}</a>`);
  if (r.last_updated) meta.push(`<span>Last updated from sources: ${esc(r.last_updated)}</span>`);
  if (meta.length) h += `<div class="meta">${meta.join("")}</div>`;
  if (r.suggestions && r.suggestions.length)
    h += `<div class="chips">${r.suggestions.slice(0, refusalish ? 2 : 3).map((s) => `<button class="chip" type="button">${esc(s)}</button>`).join("")}</div>`;
  el.innerHTML = h;
  el.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => ask(b.textContent)));
  return el;
}

/* ---------- compare ---------- */
let cmpReady = false, allSchemes = [];
async function initCompare() {
  if (cmpReady) return;
  cmpReady = true;
  const amcs = await api("/api/amcs");
  for (const a of amcs) for (const s of await api("/api/schemes?amc=" + a.amc)) allSchemes.push({ amc: a.amc, ...s });
  const opts = amcs.map((a) => `<optgroup label="${esc(AMC_NAMES[a.amc])}">${allSchemes.filter((s) => s.amc === a.amc).map((s) => `<option>${esc(s.scheme)}</option>`).join("")}</optgroup>`).join("");
  $("#cmp-a").innerHTML = $("#cmp-b").innerHTML = opts;
  // default: same category, different AMC
  const first = allSchemes.find((s) => s.scheme === state.scheme) || allSchemes[0];
  const pair = allSchemes.find((s) => s.amc !== first.amc && s.category && first.category && s.category.toLowerCase().includes(first.category.split(" ").slice(-2).join(" ").toLowerCase())) || allSchemes[5];
  $("#cmp-a").value = first.scheme; $("#cmp-b").value = pair.scheme;
  ["#cmp-a", "#cmp-b", "#cmp-diff"].forEach((id) => $(id).addEventListener("change", runCompare));
  runCompare();
}
async function runCompare() {
  const a = $("#cmp-a").value, b = $("#cmp-b").value, out = $("#cmp-out");
  if (a === b) { out.innerHTML = '<p class="muted">Pick two different schemes.</p>'; return; }
  const c = await api(`/api/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`);
  const only = $("#cmp-diff").checked;
  const cell = (x, h) => x.missing || !x.value
    ? `<td class="miss" data-h="${esc(h)}">Not stated. See factsheet${x.source_url ? ` <a href="${esc(x.source_url)}" target="_blank" rel="noopener">↗</a>` : ""}</td>`
    : `<td data-h="${esc(h)}">${esc(x.value)}<small>${x.source_url ? `<a href="${esc(x.source_url)}" target="_blank" rel="noopener">${esc(x.source_type || "Source")}</a>` : ""}${x.date ? " · " + esc(x.date) : ""}</small></td>`;
  const rows = c.rows.filter((r) => !only || r.differs);
  out.innerHTML = `<table class="ctable"><thead><tr><th>Field</th><th>${esc(a)}</th><th>${esc(b)}</th></tr></thead><tbody>
    ${rows.map((r) => `<tr class="${r.differs ? "diff" : ""}"><td>${esc(r.label)}</td>${cell(r.a, a)}${cell(r.b, b)}</tr>`).join("") || '<tr><td colspan="3" class="muted">No differences in these fields.</td></tr>'}
    </tbody></table><p class="muted" style="font-size:13px">${esc(c.note || "")}</p>`;
}

/* ---------- statements ---------- */
let stReady = false;
async function initStatements() {
  if (stReady) return;
  stReady = true;
  const s = await api("/api/statements");
  $("#st-note").textContent = s.note || "";
  $("#st-out").innerHTML = s.guides.map((g) => `<div class="card">
      <h3>${esc(g.title)}</h3>
      <p>${esc(g.answer)}</p>
      ${g.steps && g.steps.length ? `<ol class="steps">${g.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>` : ""}
      <a class="pill" href="${esc(g.source_url)}" target="_blank" rel="noopener"><span>${esc(g.source_title)}</span> ↗</a>
    </div>`).join("");
}

/* ---------- sources drawer ---------- */
let srcReady = false;
async function openSources() {
  $("#drawer").classList.add("open"); $("#scrim").classList.add("open"); $("#drawer").setAttribute("aria-hidden", "false");
  if (srcReady) return;
  srcReady = true;
  const docs = await api("/api/sources");
  const by = {};
  docs.forEach((d) => (by[d.amc] = by[d.amc] || []).push(d));
  $("#sources").innerHTML = Object.entries(by).map(([amc, list]) => `<div class="src-amc">${esc(AMC_NAMES[amc] || amc)}</div>` +
    list.map((d) => `<div class="src"><a href="${esc(d.url)}" target="_blank" rel="noopener">${esc(d.scheme || "All schemes")} · ${esc(d.doc_type)}</a><span class="muted">${esc(d.date || "")}</span></div>`).join("")).join("");
}
function closeSources() { $("#drawer").classList.remove("open"); $("#scrim").classList.remove("open"); $("#drawer").setAttribute("aria-hidden", "true"); }
$("#open-sources").onclick = openSources;
$("#close-sources").onclick = closeSources;
$("#scrim").onclick = closeSources;
document.addEventListener("keydown", (e) => e.key === "Escape" && closeSources());

/* ---------- boot ---------- */
api("/api/meta").then((m) => ($("#independence").textContent = m.independence)).catch(() => {});
loadAmcs(); crumbs(); loadExamples();

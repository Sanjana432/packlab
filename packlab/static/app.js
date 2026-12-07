const byId = id => document.getElementById(id);
const status = byId("status");
const form = byId("plan");
const example = byId("example");
const manifest = byId("manifest");
const run = byId("run");
const tabs = Array.from(document.querySelectorAll("[data-side]"));
const format = value => value.toLocaleString();
let demos;
let report;
let selected = "best";
let request = 0;

function node(tag, label) {
  const item = document.createElement(tag);
  if (label) item.textContent = label;
  return item;
}

function meter(label, amount, limit, unit) {
  const row = node("label");
  const gauge = node("meter");
  gauge.max = limit;
  gauge.value = amount;
  row.append(node("span", label), node("span", format(amount) + " / " + format(limit) + " " + unit), gauge);
  return row;
}

function renderCartons() {
  for (const button of tabs) button.setAttribute("aria-pressed", String(button.dataset.side === selected));
  const cartons = report[selected].map((box, i) => {
    const article = node("article");
    article.className = "carton";
    const items = node("ul");
    items.append(...box.items.map(item => node("li", item)));
    article.append(node("h3", "Carton " + (i + 1)), items,
      meter("Weight", box.grams, report.capacity.grams, "g"), meter("Volume", box.ml, report.capacity.ml, "mL"));
    return article;
  });
  const plan = tabs.find(button => button.dataset.side === selected).querySelector("span").textContent;
  byId("active-plan").textContent = plan + " packing";
  byId("cartons").replaceChildren(...cartons);
}

async function compare(event) {
  event?.preventDefault();
  const current = ++request;
  run.disabled = true;
  byId("results").setAttribute("aria-busy", "true");
  status.textContent = "Comparing carton assignments…";
  status.dataset.error = "false";
  try {
    const response = await fetch("/api/pack", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({raw: manifest.value, grams: byId("grams").valueAsNumber, ml: byId("ml").valueAsNumber}),
    });
    const next = await response.json();
    if (current !== request) return;
    if (!response.ok) throw new Error(next.error || "Comparison failed.");
    report = next;
    for (const tab of tabs) tab.querySelector("strong").textContent = report[tab.dataset.side].length;
    const suffix = report.proven ? " The best result is proven minimal." : " The best result is a feasible plan. Minimality is unverified.";
    byId("explanation").textContent = "Capacity requires at least " + report.lower_bound + " cartons." + suffix +
      (report.states ? " Checked " + format(report.states) + " search states." : "");
    byId("results").hidden = false;
    renderCartons();
    status.textContent = "Packed " + report.items + " items.";
  } catch (error) {
    if (current !== request) return;
    status.dataset.error = "true";
    status.textContent = error.message;
  } finally {
    if (current === request) {
      run.disabled = false;
      byId("results").setAttribute("aria-busy", "false");
    }
  }
}

for (const tab of tabs) tab.addEventListener("click", () => { selected = tab.dataset.side; renderCartons(); });
form.addEventListener("submit", compare);
example.addEventListener("change", () => {
  if (!demos) return;
  manifest.value = demos[example.value];
  form.requestSubmit();
});
async function load() {
  run.disabled = true;
  try {
    const response = await fetch("/api/examples");
    if (!response.ok) throw new Error("Examples could not load.");
    demos = await response.json();
    manifest.value = demos[example.value];
    await compare();
  } catch (error) {
    status.dataset.error = "true";
    status.textContent = error.message;
    run.disabled = false;
  }
}
load();

const types = {
  evaluation_error: ["Could not evaluate", "risk", true],
  regression: ["New rejection", "risk", true],
  only_before: ["Missing after", "warn", true],
  only_after: ["Missing before", "warn", true],
  persistent_failure: ["Still rejected", "warn", true],
  improvement: ["Fixed", "good", false],
  unchanged_pass: ["Still accepted", "neutral", false],
};
const orderedTypes = Object.keys(types);
const states = {pass: ["Accepted", "good"], fail: ["Rejected", "risk"], error: ["Not evaluated", "warn"]};
const examples = {
  batch: ["Regression example", "Public test invoices · Batch comparison"],
  generator: ["Repair example", "Public test invoices · Generator repair"],
};
const $ = selector => document.querySelector(selector);
let activeReport, selected, filter = "all", requestId = 0;
const mobile = window.matchMedia("(max-width: 760px)");

function node(tag, content = "", className) {
  const part = document.createElement(tag);
  part.textContent = content;
  if (className) part.className = className;
  return part;
}

function status(message, error = false) {
  $("#status").textContent = message;
  $("#status").classList.toggle("error", error);
}

function classify(before, after) {
  if (!before) return "only_after";
  if (!after) return "only_before";
  if (before.status === "error" || after.status === "error") return "evaluation_error";
  if (before.status === "pass") return after.status === "fail" ? "regression" : "unchanged_pass";
  return after.status === "pass" ? "improvement" : "persistent_failure";
}

function checkReport(data) {
  if (data?.schema_version !== 1 || !Array.isArray(data.cases) || !data.cases.length ||
      typeof data.validator?.version !== "string" || typeof data.configuration?.version !== "string") {
    throw new Error("Choose a non-empty LocaleGuard XRechnung report.json.");
  }
  const ids = new Set();
  for (const invoice of data.cases) {
    if (typeof invoice?.id !== "string" || !invoice.id || ids.has(invoice.id) ||
        !Object.hasOwn(types, invoice.classification)) throw new Error("This report contains an invalid or duplicate invoice.");
    ids.add(invoice.id);
    for (const side of [invoice.before, invoice.after]) {
      if (side !== null && (!Object.hasOwn(states, side?.status) ||
          (side.findings !== undefined && !Array.isArray(side.findings)))) {
        throw new Error("This report contains an invalid validation result.");
      }
    }
    if ((!invoice.before && !invoice.after) || classify(invoice.before, invoice.after) !== invoice.classification) {
      throw new Error("An invoice outcome does not match its validation results.");
    }
  }
  return data;
}

function badge(text, tone) {
  const el = node("span", text, "badge");
  el.dataset.tone = tone;
  return el;
}

function renderVerdict(data) {
  const counts = Object.fromEntries(orderedTypes.map(key => [key, 0]));
  for (const invoice of data.cases) counts[invoice.classification]++;
  const regressions = counts.regression;
  const unmatched = counts.only_before + counts.only_after;
  const failed = counts.persistent_failure;
  const incomplete = data.cases.filter(c => c.before?.status === "error" || c.after?.status === "error").length;
  const messages = [];
  if (incomplete) messages.push(incomplete === 1 ? "1 invoice could not be fully evaluated" : incomplete + " invoices could not be fully evaluated");
  if (regressions) messages.push(regressions === 1 ? "1 invoice went from accepted to rejected" : regressions + " invoices went from accepted to rejected");
  if (unmatched) messages.push(unmatched === 1 ? "1 invoice has no matching version" : unmatched + " invoices have no matching version");
  if (failed) messages.push(failed === 1 ? "1 invoice is still rejected" : failed + " invoices are still rejected");
  const [title, tone, icon] = incomplete ? ["Evaluation incomplete", "warn", "!"] :
    regressions ? ["New rejections found", "risk", "!"] :
    unmatched ? ["Unmatched invoices to review", "warn", "!"] :
    failed ? ["Existing rejections remain", "warn", "!"] :
    ["No new rejections", "good", "✓"];
  $("#verdict").dataset.tone = tone;
  $("#verdict-icon").textContent = icon;
  $("#verdict-title").textContent = title;
  $("#verdict-summary").textContent = messages.length ? messages.join(" · ") + "." : "All invoices in this report were paired and are accepted after the change.";
  $("#metrics").replaceChildren(...[
    ["Invoices", data.cases.length], ["New rejections", regressions], ["Fixed", counts.improvement],
  ].map(([label, count]) => {
    const item = node("div");
    item.append(node("dt", label), node("dd", count));
    return item;
  }));
}

function sideCard(label, side) {
  const card = node("section", "", "side");
  card.append(node("h3", label, "side-label"), badge(...(side ? states[side.status] : ["No matching file", "neutral"])));
  if (typeof side?.reason === "string" && side.reason) card.append(node("p", side.reason));
  return card;
}

function findings(side) {
  return (side?.findings ?? []).filter(entry => entry && typeof entry === "object");
}

function findingCard(finding, side) {
  const card = node("div", "", "finding");
  const rule = node("div", "", "rule");
  const label = typeof finding.rule_id === "string" && finding.rule_id ? finding.rule_id : "Validator finding";
  const severity = typeof finding.severity === "string" && finding.severity ? " · " + finding.severity : "";
  rule.append(node("strong", label), node("span", side + severity, "case-status"));
  card.append(rule);
  const message = typeof finding.message === "string" ? finding.message : "";
  // This common public XRechnung rule has a short English label; retain KoSIT's wording.
  if (label === "BR-DE-15") {
    card.append(node("p", "Buyer reference (BT-10) is required."));
    if (message) {
      const original = node("details");
      original.append(node("summary", "Original validator message"), node("p", message));
      card.append(original);
    }
  } else if (message) {
    card.append(node("p", message));
  }
  if (typeof finding.xpath === "string" && finding.xpath) {
    const details = node("details");
    details.append(node("summary", "XML location (XPath)"), node("code", finding.xpath, "xpath"));
    card.append(details);
  } else {
    card.append(node("p", "No XML location reported."));
  }
  return card;
}

function renderEvidence(invoice) {
  const body = $("#evidence");
  const all = [["Before", findings(invoice.before)], ["After", findings(invoice.after)]];
  const preferred = invoice.classification === "improvement" ? "Before" : "After";
  const primary = [];
  const other = [];
  for (const [side, list] of all) for (const finding of list) {
    const blocking = ["error", "fatal"].includes(String(finding.severity).toLowerCase());
    (side === preferred && blocking ? primary : other).push(findingCard(finding, side));
  }
  body.replaceChildren();
  if (primary.length) {
    const heading = invoice.classification === "improvement" ? "Why it was rejected before" : "Why it was rejected after";
    body.append(node("h3", heading), ...primary);
  } else {
    const reasons = {
      regression: "The validator rejected the new version without reporting a specific error.",
      improvement: "The new version passed. No blocking rule was reported for the old version.",
      only_before: "Match this invoice to a file in the after batch before drawing a conclusion.",
      only_after: "Match this invoice to a file in the before batch before drawing a conclusion.",
      persistent_failure: "Both versions were rejected.",
      evaluation_error: "The comparison did not finish for this invoice.",
      unchanged_pass: "The validator accepted both versions.",
    };
    body.append(node("p", reasons[invoice.classification], "evidence-note"));
  }
  if (other.length) {
    const details = node("details", "", "extra");
    details.append(node("summary", primary.length ? "Other validator findings (" + other.length + ")" : "Validator findings (" + other.length + ")"), ...other);
    body.append(details);
  }
}

function showCase(invoice, focus = false) {
  selected = invoice?.id;
  $(".detail").hidden = !invoice;
  for (const button of $("#cases").children) button.setAttribute("aria-pressed", String(button.dataset.invoice === selected));
  if (!invoice) {
    $("#case-title").textContent = "";
    $("#transition").textContent = "";
    $("#sides").replaceChildren();
    $("#evidence").replaceChildren();
    return;
  }
  $("#case-title").textContent = invoice.id;
  const [label, tone] = types[invoice.classification];
  $("#transition").textContent = label;
  $("#transition").dataset.tone = tone;
  $("#sides").replaceChildren(sideCard("Before", invoice.before), sideCard("After", invoice.after));
  renderEvidence(invoice);
  if (focus && mobile.matches) {
    $("#case-title").focus({preventScroll: true});
    $(".detail").scrollIntoView({block: "start"});
  }
}

function needsReview(invoice) {
  return types[invoice.classification][2];
}

function renderQueue() {
  const matches = activeReport.cases.filter(invoice => filter === "all" || needsReview(invoice));
  $("#queue-count").textContent = matches.length + " of " + activeReport.cases.length;
  $("#empty").hidden = matches.length > 0;
  $("#cases").replaceChildren(...matches.map(invoice => {
    const [label, tone] = types[invoice.classification];
    const button = node("button", "", "case");
    button.type = "button";
    button.dataset.invoice = invoice.id;
    const labelBox = node("span");
    const detail = node("span", label, "case-status");
    detail.dataset.tone = tone;
    const chevron = node("span", "›", "case-chevron");
    chevron.setAttribute("aria-hidden", "true");
    labelBox.append(node("span", invoice.id, "case-name"), detail);
    button.append(labelBox, chevron);
    button.addEventListener("click", () => showCase(invoice, true));
    return button;
  }));
  for (const button of $("#filters").querySelectorAll("[data-filter]")) button.setAttribute("aria-pressed", String(button.dataset.filter === filter));
  showCase(matches.find(invoice => invoice.id === selected) ?? matches[0]);
}

function render(data, example, filename) {
  const checked = checkReport(data);
  const cases = [...checked.cases].sort((a, b) => orderedTypes.indexOf(a.classification) - orderedTypes.indexOf(b.classification));
  activeReport = {...checked, cases};
  selected = undefined;
  filter = "all";
  $("#source").textContent = example ? examples[example][1] : "From your device · " + filename;
  $("#engine").textContent = "KoSIT " + data.validator.version + " · XRechnung rules " + data.configuration.version;
  for (const button of document.querySelectorAll("[data-example]")) button.setAttribute("aria-pressed", String(button.dataset.example === example));
  renderVerdict(activeReport);
  renderQueue();
  $("#workspace").hidden = false;
  status("");
}

async function loadExample(name) {
  if (!Object.hasOwn(examples, name)) return;
  const current = ++requestId;
  status("Loading " + examples[name][0].toLowerCase() + "…");
  try {
    const response = await fetch("/evidence/" + name + ".json");
    if (!response.ok) throw new Error("The example report is unavailable. Try again or open a local report.");
    const data = await response.json();
    if (current === requestId) render(data, name);
  } catch (error) {
    if (current === requestId) status(error.message, true);
  }
}

for (const button of document.querySelectorAll("[data-example]")) button.addEventListener("click", () => loadExample(button.dataset.example));
for (const button of document.querySelectorAll("[data-filter]")) button.addEventListener("click", () => {
  filter = button.dataset.filter;
  renderQueue();
});
$("#open-report").addEventListener("click", () => $("#file").click());
$("#file").addEventListener("change", async event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  const current = ++requestId;
  status("Reading your report on this device…");
  try {
    if (file.size > 2 * 1024 * 1024) throw new Error("Choose a JSON report up to 2 MiB.");
    let data;
    try { data = JSON.parse(await file.text()); }
    catch { throw new Error("This file is not valid JSON. Choose the report.json from your local run."); }
    if (current === requestId) render(data, null, file.name);
  } catch (error) {
    if (current === requestId) status(error.message, true);
  }
});
function openWorkflow() {
  if (location.hash === "#workflow") $("#workflow").open = true;
}
window.addEventListener("hashchange", openWorkflow);
openWorkflow();
loadExample("batch");

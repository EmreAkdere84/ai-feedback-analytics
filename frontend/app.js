// Web page of the feedback analysis: send a CSV file to the API and show the answer.
// Everything that comes from the file is inserted with textContent, never as HTML.
"use strict";

const byId = (id) => document.getElementById(id);

const formatCount = new Intl.NumberFormat("de-DE");
const formatPercent = new Intl.NumberFormat("de-DE", { style: "percent", maximumFractionDigits: 1 });

// Below this confidence the model found the text almost neutral: worth a second look.
const UNSURE_BELOW = 0.6;

const dropZone = byId("drop-zone");
const fileInput = byId("file-input");
const chooseButton = byId("choose");
const sampleButton = byId("try-sample");

let busy = false;

// An error whose message is meant for the user.
class UserError extends Error {}

/* ---------- Talking to the server ---------- */

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new UserError("Server nicht erreichbar. Läuft das Backend noch?");
  }
  if (!response.ok) {
    throw new UserError(await errorMessage(response));
  }
  return response;
}

async function errorMessage(response) {
  try {
    const { detail } = await response.json();
    if (typeof detail === "string") {
      return detail;
    }
    // Status 422: a list that names the missing or wrong fields.
    if (Array.isArray(detail)) {
      const fields = detail.map((entry) => entry.loc?.at(-1)).join(", ");
      return `Der Server konnte die Anfrage nicht lesen (Feld: ${fields}). Bitte die Datei erneut auswählen.`;
    }
  } catch {
    // The answer was not JSON, for example after a crash.
  }
  return `Der Server hat einen Fehler gemeldet (HTTP ${response.status}).`;
}

/* ---------- One analysis from start to end ---------- */

// Shows one of: "empty", "loading", "error", "result".
function showState(state) {
  for (const name of ["empty", "loading", "error", "result"]) {
    byId(`state-${name}`).hidden = name !== state;
  }
}

function setBusy(value) {
  busy = value;
  chooseButton.disabled = value;
  sampleButton.disabled = value;
}

// "loadFile" returns the file, either at once or after downloading it.
async function analyze(loadFile, trigger) {
  if (busy) return;
  setBusy(true);
  showState("loading");
  byId("announcement").textContent = "";
  let failed = false;

  try {
    const file = await loadFile();
    const form = new FormData();
    form.append("file", file);
    const response = await request("/api/analyze", { method: "POST", body: form });
    const data = await response.json();
    render(data, file.name);
    showState("result");
    announce(data.statistics);
    byId("result-title").focus();
  } catch (error) {
    failed = true;
    if (!(error instanceof UserError)) console.error(error);
    showState("error");
    byId("error-text").textContent =
      error instanceof UserError ? error.message : "Bei der Analyse ist ein unerwarteter Fehler aufgetreten.";
  } finally {
    setBusy(false);
  }

  // Disabling the button took the keyboard focus away, so give it back.
  if (failed) trigger.focus();
}

/* ---------- Showing the result ---------- */

function render(data, fileName) {
  const stats = data.statistics;

  byId("file-name").textContent = `Datei: ${fileName}`;
  byId("download").href = data.download_url;

  byId("total").textContent = formatCount.format(stats.total);
  byId("positive").textContent = formatCount.format(stats.positive);
  byId("negative").textContent = formatCount.format(stats.negative);
  byId("confidence").textContent = formatPercent.format(stats.average_confidence);
  byId("skipped").textContent = formatCount.format(stats.skipped);

  drawChart(stats);
  fillTable(data.reviews);
}

// Ring chart made of two circles. pathLength="100" lets us calculate in percent.
function drawChart(stats) {
  const positiveShare = (100 * stats.positive) / stats.total;
  const negativeShare = 100 - positiveShare;
  // Small gap between the two parts, only if both exist.
  const gap = stats.positive && stats.negative ? 0.8 : 0;

  const draw = (id, share, start, title) => {
    const length = share > 0 ? Math.max(share - gap, 0.3) : 0;
    const circle = byId(id);
    circle.style.strokeDasharray = `${length} ${100 - length}`;
    circle.style.strokeDashoffset = String(-start);
    circle.querySelector("title").textContent = title;
  };

  const positiveText = `${formatCount.format(stats.positive)} (${formatPercent.format(positiveShare / 100)})`;
  const negativeText = `${formatCount.format(stats.negative)} (${formatPercent.format(negativeShare / 100)})`;

  draw("ring-positive", positiveShare, 0, `Positiv: ${positiveText}`);
  draw("ring-negative", negativeShare, positiveShare, `Negativ: ${negativeText}`);

  byId("chart-value").textContent = formatPercent.format(positiveShare / 100);
  byId("legend-positive").textContent = positiveText;
  byId("legend-negative").textContent = negativeText;
  byId("chart").setAttribute("aria-label", `Ringdiagramm: positiv ${positiveText}, negativ ${negativeText}`);
}

function fillTable(reviews) {
  // Build all rows first and add them in one step. This stays fast with 2,000 rows.
  const rows = document.createDocumentFragment();
  let unsure = 0;

  reviews.forEach((review, index) => {
    const positive = review.label === "positiv";

    const badge = document.createElement("span");
    badge.className = positive ? "badge positive" : "badge negative";
    badge.textContent = positive ? "Positiv" : "Negativ";

    const confidence = cell("confidence", formatPercent.format(review.confidence));
    if (review.confidence < UNSURE_BELOW) {
      unsure += 1;
      const mark = document.createElement("span");
      mark.className = "badge unsure";
      mark.textContent = "unsicher";
      confidence.append(" ", mark);
    }

    const row = document.createElement("tr");
    row.append(
      cell("number", formatCount.format(index + 1)),
      cell("text", review.text),
      cell("label", badge),
      confidence,
    );
    rows.append(row);
  });

  const note = byId("unsure-note");
  note.hidden = unsure === 0;
  note.textContent =
    (unsure === 1 ? "1 Bewertung ist" : `${formatCount.format(unsure)} Bewertungen sind`) +
    ` unsicher (unter ${formatPercent.format(UNSURE_BELOW)}). Bitte selbst prüfen.`;

  byId("rows").replaceChildren(rows);
  byId("table-frame").scrollTop = 0;
}

// "content" is an element or a string. append() inserts strings as plain text.
function cell(className, content) {
  const td = document.createElement("td");
  td.className = className;
  td.append(content);
  return td;
}

function announce(stats) {
  byId("announcement").textContent =
    `Analyse fertig: ${stats.total} Bewertungen, ${stats.positive} positiv, ${stats.negative} negativ.`;
}

/* ---------- Choosing a file ---------- */

chooseButton.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  // Reset, so choosing the same file again triggers "change" again.
  fileInput.value = "";
  if (file) analyze(() => file, chooseButton);
});

sampleButton.addEventListener("click", () => {
  analyze(async () => {
    const response = await request("/api/sample");
    return new File([await response.blob()], "beispiel_bewertungen.csv", { type: "text/csv" });
  }, sampleButton);
});

// Without this, a file dropped next to the drop zone would open in the browser.
window.addEventListener("dragover", (event) => {
  event.preventDefault();
  if (busy || !dropZone.contains(event.target)) event.dataTransfer.dropEffect = "none";
});
window.addEventListener("drop", (event) => event.preventDefault());

dropZone.addEventListener("dragover", () => {
  if (!busy) dropZone.classList.add("dragging");
});

dropZone.addEventListener("dragleave", (event) => {
  if (!dropZone.contains(event.relatedTarget)) dropZone.classList.remove("dragging");
});

dropZone.addEventListener("drop", (event) => {
  dropZone.classList.remove("dragging");
  const file = event.dataTransfer.files[0];
  if (file) analyze(() => file, chooseButton);
});

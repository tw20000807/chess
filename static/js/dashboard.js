const usernameInput = document.getElementById("username");
const syncBtn = document.getElementById("sync-btn");
const progressWrap = document.getElementById("progress-wrap");
const progressFill = document.getElementById("progress-fill");
const progressMsg = document.getElementById("progress-msg");

const savedUsername = localStorage.getItem("chessAnalyzerUsername");
if (savedUsername) usernameInput.value = savedUsername;

function currentUsername() {
  return usernameInput.value.trim().toLowerCase();
}

function showProgress(show) {
  progressWrap.classList.toggle("hidden", !show);
}

function setProgress(done, total, message) {
  const pct = total > 0 ? Math.round((100 * done) / total) : 0;
  progressFill.style.width = `${pct}%`;
  progressMsg.textContent = message || "";
}

function setLoadingText(elementId, message = "Loading…") {
  const el = document.getElementById(elementId);
  if (el) el.innerHTML = `<div class="notice loading">${message}</div>`;
}

async function pollStatus(statusUrl, { onTick, onDone } = {}) {
  let lastDone = -1;
  const poll = async () => {
    const res = await fetch(statusUrl);
    const status = await res.json();
    if (status.error) {
      setProgress(0, 0, status.error);
      setTimeout(() => showProgress(false), 4000);
      return;
    }
    setProgress(status.done, status.total, status.message);
    // Refresh charts as soon as new data lands, not just when the whole sync finishes.
    if (status.done !== lastDone) {
      lastDone = status.done;
      if (onTick) onTick(status);
    }
    if (status.running) {
      setTimeout(poll, 700);
    } else {
      showProgress(false);
      if (onDone) onDone(status);
    }
  };
  poll();
}

syncBtn.addEventListener("click", async () => {
  const username = currentUsername();
  if (!username) return;
  localStorage.setItem("chessAnalyzerUsername", username);

  syncBtn.disabled = true;
  showProgress(true);
  setProgress(0, 1, "Starting sync...");
  loadOpenings();

  await fetch(`/api/sync?username=${encodeURIComponent(username)}`, { method: "POST" });
  pollStatus(`/api/sync/status?username=${encodeURIComponent(username)}`, {
    onTick: () => loadOpenings(),
    onDone: () => {
      syncBtn.disabled = false;
      loadOpenings();
    },
  });
});

async function loadOpenings() {
  const username = currentUsername();
  if (!username) return;
  setLoadingText("openings-chart", "Loading openings…");
  setLoadingText("openings-table", "Loading openings…");
  const res = await fetch(`/api/openings?username=${encodeURIComponent(username)}`);
  const data = await res.json();
  const openings = data.openings || [];

  const top = openings.slice(0, 12);
  Plotly.newPlot(
    "openings-chart",
    [
      {
        x: top.map((o) => `${o.opening_name} (${o.color})`),
        y: top.map((o) => o.games),
        type: "bar",
        marker: { color: top.map((o) => (o.color === "white" ? "#e8e8e8" : "#3a3a3a")) },
      },
    ],
    { title: "Most played openings", margin: { b: 160 }, xaxis: { tickangle: -45 } },
    { responsive: true }
  );

  const table = document.getElementById("openings-table");
  table.innerHTML = renderTable(
    ["Opening", "Color", "Games", "Wins", "Draws", "Losses", "Win %"],
    openings.map((o) => [o.opening_name, o.color, o.games, o.wins, o.draws, o.losses, o.win_rate])
  );
}

function renderTable(headers, rows) {
  const thead = `<thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead>`;
  const tbody = `<tbody>${rows
    .map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`)
    .join("")}</tbody>`;
  return `<table>${thead}${tbody}</table>`;
}

if (savedUsername) loadOpenings();

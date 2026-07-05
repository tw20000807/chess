const PIECE_UNICODE = {
  p: { w: "♙", b: "♟" },
  n: { w: "♘", b: "♞" },
  b: { w: "♗", b: "♝" },
  r: { w: "♖", b: "♜" },
  q: { w: "♕", b: "♛" },
  k: { w: "♔", b: "♚" },
};

const boardEl = document.getElementById("chessboard");
const moveListEl = document.getElementById("board-move-list");
const colorFilterEl = document.getElementById("board-color-filter");

let chessGame = null;
let selectedSquare = null;
let legalTargets = [];

function squareId(fileIdx, rankIdx) {
  const files = "abcdefgh";
  return `${files[fileIdx]}${8 - rankIdx}`;
}

function renderBoard() {
  const boardState = chessGame.board();
  boardEl.innerHTML = "";
  for (let rankIdx = 0; rankIdx < 8; rankIdx++) {
    for (let fileIdx = 0; fileIdx < 8; fileIdx++) {
      const sq = squareId(fileIdx, rankIdx);
      const piece = boardState[rankIdx][fileIdx];
      const isLight = (fileIdx + rankIdx) % 2 === 0;

      const div = document.createElement("div");
      div.className = `square ${isLight ? "light" : "dark"}`;
      div.dataset.square = sq;

      if (piece) {
        div.textContent = PIECE_UNICODE[piece.type][piece.color];
        div.classList.add(piece.color === "w" ? "piece-white" : "piece-black");
      }
      if (sq === selectedSquare) div.classList.add("selected");
      if (legalTargets.includes(sq)) div.classList.add("legal-target");

      div.addEventListener("click", () => onSquareClick(sq));
      boardEl.appendChild(div);
    }
  }

  const history = chessGame.history();
  moveListEl.textContent = history.length ? history.join(" ") : "(start position)";
}

function onSquareClick(sq) {
  if (selectedSquare) {
    if (sq === selectedSquare) {
      selectedSquare = null;
      legalTargets = [];
      renderBoard();
      return;
    }
    if (legalTargets.includes(sq)) {
      chessGame.move({ from: selectedSquare, to: sq, promotion: "q" });
      selectedSquare = null;
      legalTargets = [];
      renderBoard();
      fetchOpeningExplorerStats();
      return;
    }
  }

  const moves = chessGame.moves({ square: sq, verbose: true });
  if (moves.length) {
    selectedSquare = sq;
    legalTargets = moves.map((m) => m.to);
  } else {
    selectedSquare = null;
    legalTargets = [];
  }
  renderBoard();
}

async function fetchOpeningExplorerStats() {
  const username = currentUsername();
  const statsEl = document.getElementById("opening-explorer-stats");
  if (!username) {
    statsEl.innerHTML = `<div class="notice">Enter a username and sync games first.</div>`;
    return;
  }

  setLoadingText("opening-explorer-stats", "Loading stats…");

  const moves = chessGame.history();
  const params = new URLSearchParams({ username, color: colorFilterEl.value });
  if (moves.length) params.set("moves", moves.join(","));

  const res = await fetch(`/api/opening_explorer?${params.toString()}`);
  const data = await res.json();
  renderOpeningExplorerStats(data);
}

function renderOpeningExplorerStats(data) {
  const el = document.getElementById("opening-explorer-stats");

  if (!data.matches) {
    el.innerHTML = `<div class="notice">You've never reached this position in your synced games.</div>`;
    return;
  }

  el.innerHTML = `
    <div class="summary-cards">
      <div class="summary-card"><div class="value">${data.matches}</div><div class="label">Games reaching this position</div></div>
      <div class="summary-card"><div class="value">${data.win_rate}%</div><div class="label">Win rate</div></div>
      <div class="summary-card"><div class="value">${data.wins} / ${data.draws} / ${data.losses}</div><div class="label">Win / Draw / Loss</div></div>
    </div>
    ${
      data.next_moves.length
        ? `<h3>What you played next</h3>` +
          renderTable(["Move", "Games", "Wins", "Draws", "Losses", "Win %"], data.next_moves.map((m) => [m.san, m.games, m.wins, m.draws, m.losses, m.win_rate]))
        : ""
    }
  `;
}

function initBoard() {
  if (typeof Chess === "undefined") {
    boardEl.innerHTML = `<div class="notice">
      Couldn't load the chess.js library the board depends on
      (static/js/vendor/chess.min.js). Check the browser console for the
      actual load error and reload the page.
    </div>`;
    return;
  }

  chessGame = new Chess();

  document.getElementById("board-reset-btn").addEventListener("click", () => {
    chessGame.reset();
    selectedSquare = null;
    legalTargets = [];
    renderBoard();
    fetchOpeningExplorerStats();
  });

  document.getElementById("board-undo-btn").addEventListener("click", () => {
    chessGame.undo();
    selectedSquare = null;
    legalTargets = [];
    renderBoard();
    fetchOpeningExplorerStats();
  });

  colorFilterEl.addEventListener("change", fetchOpeningExplorerStats);

  renderBoard();
  fetchOpeningExplorerStats();
}

initBoard();

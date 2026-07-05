import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = os.environ.get("CHESS_DB_PATH", str(DATA_DIR / "chess_data.sqlite3"))

CHESSCOM_CONTACT = os.environ.get("CHESSCOM_CONTACT", "contact@example.com")
CHESSCOM_USER_AGENT = f"chess-analyzer/0.1 (contact: {CHESSCOM_CONTACT})"
REQUEST_TIMEOUT_SECONDS = 15

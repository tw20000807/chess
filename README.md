# Chess.com Game Analyzer

Downloads a chess.com player's game history via the public chess.com API,
stores it locally in SQLite, and shows a local dashboard with:

- Favorite openings (most played, by color) with win/loss/draw rate per opening
- An interactive board where you can play out any line and see your
  historical win rate and most common continuations for that exact position

## Setup

```
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000, enter a chess.com username, and click **Sync games**.
Syncing is incremental — re-clicking Sync later only fetches new games.

Optionally set `CHESSCOM_CONTACT` (an email or URL) so the app identifies itself
properly to the chess.com API, e.g.:

```
set CHESSCOM_CONTACT=you@example.com
```

## Data

Everything is stored locally in `data/chess_data.sqlite3` (gitignored). Delete
this file to start over.

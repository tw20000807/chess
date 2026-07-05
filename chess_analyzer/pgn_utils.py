import io
import re

import chess
import chess.pgn

WIN_RESULTS = {"win"}
DRAW_RESULTS = {
    "agreed",
    "repetition",
    "stalemate",
    "insufficient",
    "50move",
    "timevsinsufficient",
}
LOSS_RESULTS = {"checkmated", "timeout", "resigned", "abandoned"}


def _outcome(result_code):
    if result_code in WIN_RESULTS:
        return "win"
    if result_code in DRAW_RESULTS:
        return "draw"
    if result_code in LOSS_RESULTS:
        return "loss"
    return "unknown"


def _opening_name_from_eco_url(eco_url):
    if not eco_url:
        return None
    slug = eco_url.rstrip("/").split("/")[-1]
    parts = slug.split("-")
    name_parts = []
    for part in parts:
        if re.match(r"^\d", part):
            break
        name_parts.append(part)
    # Trailing filler words like "with"/"and" only make sense followed by the
    # move list, which we just stopped short of (e.g. "...-with-1-d4-...").
    while name_parts and name_parts[-1].lower() in ("with", "and", "for"):
        name_parts.pop()
    return " ".join(name_parts) if name_parts else None


def parse_game(raw_game, username):
    """Convert a raw chess.com API game dict into a row for db.upsert_games.

    Returns None if the game can't be parsed (missing PGN, non-standard variant).
    """
    if raw_game.get("rules") and raw_game["rules"] != "chess":
        return None

    pgn_text = raw_game.get("pgn")
    if not pgn_text:
        return None

    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if game is None:
        return None

    white = raw_game.get("white", {})
    black = raw_game.get("black", {})
    username_lower = username.lower()

    if white.get("username", "").lower() == username_lower:
        color, player_side, opponent_side = "white", white, black
    elif black.get("username", "").lower() == username_lower:
        color, player_side, opponent_side = "black", black, white
    else:
        return None

    board = game.board()
    moves_san = []
    for move in game.mainline_moves():
        moves_san.append(board.san(move))
        board.push(move)

    headers = game.headers
    eco = headers.get("ECO", "")
    opening_name = _opening_name_from_eco_url(headers.get("ECOUrl", "")) or "Unknown"

    return {
        "url": raw_game["url"],
        "username": username_lower,
        "color": color,
        "opponent": opponent_side.get("username", ""),
        "result": _outcome(player_side.get("result", "")),
        "player_rating": player_side.get("rating"),
        "opponent_rating": opponent_side.get("rating"),
        "time_class": raw_game.get("time_class", ""),
        "time_control": raw_game.get("time_control", ""),
        "rated": int(bool(raw_game.get("rated"))),
        "end_time": raw_game.get("end_time", 0),
        "eco": eco,
        "opening_name": opening_name,
        "pgn": pgn_text,
        "moves_san": moves_san,
    }

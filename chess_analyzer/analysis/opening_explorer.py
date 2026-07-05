from collections import defaultdict


def compute_position_stats(games, move_prefix, color_filter="all"):
    """Stats for the user's games that reached the exact move sequence move_prefix.

    move_prefix is a list of SAN moves from move 1 (empty list = starting
    position, i.e. stats over the player's whole history).

    Returns:
        {
            matches, wins, losses, draws, win_rate,
            next_moves: [{san, games, wins, losses, draws, win_rate}, ...]
        }
    sorted by games played (descending).
    """
    prefix_len = len(move_prefix)
    if color_filter in ("white", "black"):
        games = [g for g in games if g["color"] == color_filter]

    matches = [g for g in games if g["moves_san"][:prefix_len] == move_prefix]

    wins = sum(1 for g in matches if g["result"] == "win")
    losses = sum(1 for g in matches if g["result"] == "loss")
    draws = sum(1 for g in matches if g["result"] == "draw")
    total = len(matches)

    next_buckets = defaultdict(lambda: {"wins": 0, "losses": 0, "draws": 0})
    for g in matches:
        if len(g["moves_san"]) <= prefix_len:
            continue
        san = g["moves_san"][prefix_len]
        b = next_buckets[san]
        if g["result"] == "win":
            b["wins"] += 1
        elif g["result"] == "loss":
            b["losses"] += 1
        elif g["result"] == "draw":
            b["draws"] += 1

    next_moves = []
    for san, b in next_buckets.items():
        n_total = b["wins"] + b["losses"] + b["draws"]
        next_moves.append(
            {
                "san": san,
                "games": n_total,
                "wins": b["wins"],
                "losses": b["losses"],
                "draws": b["draws"],
                "win_rate": round(100 * b["wins"] / n_total, 1) if n_total else 0.0,
            }
        )
    next_moves.sort(key=lambda m: m["games"], reverse=True)

    return {
        "matches": total,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": round(100 * wins / total, 1) if total else 0.0,
        "next_moves": next_moves,
    }

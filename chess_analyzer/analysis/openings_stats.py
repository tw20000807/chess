from collections import defaultdict


def compute_opening_stats(games):
    """Aggregate win/loss/draw counts per opening, split by color played.

    Returns a list of dicts sorted by games played (descending), each with:
    opening_name, eco, color, games, wins, losses, draws, win_rate
    """
    buckets = defaultdict(lambda: {"wins": 0, "losses": 0, "draws": 0, "eco": ""})

    for g in games:
        key = (g["opening_name"] or "Unknown", g["color"])
        bucket = buckets[key]
        bucket["eco"] = g["eco"] or bucket["eco"]
        if g["result"] == "win":
            bucket["wins"] += 1
        elif g["result"] == "loss":
            bucket["losses"] += 1
        elif g["result"] == "draw":
            bucket["draws"] += 1

    stats = []
    for (opening_name, color), b in buckets.items():
        total = b["wins"] + b["losses"] + b["draws"]
        stats.append(
            {
                "opening_name": opening_name,
                "color": color,
                "eco": b["eco"],
                "games": total,
                "wins": b["wins"],
                "losses": b["losses"],
                "draws": b["draws"],
                "win_rate": round(100 * b["wins"] / total, 1) if total else 0.0,
            }
        )

    stats.sort(key=lambda s: s["games"], reverse=True)
    return stats

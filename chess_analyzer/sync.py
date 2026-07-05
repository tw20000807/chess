import time

from chess_analyzer import api_client, db, pgn_utils


def sync_player(username, on_progress=None):
    """Incrementally fetch a chess.com player's games into the local DB.

    Historical (completed) months are fetched once and never refetched.
    The current month's archive is always refetched since it may gain
    new games between syncs.

    on_progress, if given, is called as on_progress(done, total, message).
    """
    username = username.lower()
    archives = api_client.list_archives(username)
    if not archives:
        if on_progress:
            on_progress(0, 0, "No games found for this player")
        return {"new_games": 0, "archives_fetched": 0}

    synced = db.get_synced_archives(username)
    current_month_archive = archives[-1]

    to_fetch = [a for a in archives if a not in synced or a == current_month_archive]
    total = len(to_fetch)
    games_processed = 0

    for i, archive_url in enumerate(to_fetch, start=1):
        if on_progress:
            on_progress(i - 1, total, f"Fetching {archive_url.split('/')[-2]}-{archive_url.split('/')[-1]}")

        raw_games = api_client.fetch_archive_games(archive_url)
        rows = []
        for raw_game in raw_games:
            row = pgn_utils.parse_game(raw_game, username)
            if row:
                rows.append(row)

        db.upsert_games(rows)
        games_processed += len(rows)
        db.mark_archive_synced(username, archive_url, int(time.time()))

    if on_progress:
        on_progress(total, total, "Done")

    return {"games_processed": games_processed, "archives_fetched": total}

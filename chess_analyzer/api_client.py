import requests

import config

BASE_URL = "https://api.chess.com/pub"


class ChessComError(Exception):
    pass


def _get(url):
    resp = requests.get(
        url,
        headers={"User-Agent": config.CHESSCOM_USER_AGENT},
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    )
    if resp.status_code == 404:
        raise ChessComError(f"Not found: {url}")
    resp.raise_for_status()
    return resp.json()


def list_archives(username):
    data = _get(f"{BASE_URL}/player/{username}/games/archives")
    return data.get("archives", [])


def fetch_archive_games(archive_url):
    data = _get(archive_url)
    return data.get("games", [])


def player_exists(username):
    try:
        _get(f"{BASE_URL}/player/{username}")
        return True
    except ChessComError:
        return False

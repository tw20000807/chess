import threading

from flask import Flask, jsonify, render_template, request

from chess_analyzer import api_client, db, sync
from chess_analyzer.analysis import opening_explorer, openings_stats

app = Flask(__name__)
db.init_db()

_status_lock = threading.Lock()
_sync_status = {}


def _make_progress_recorder(status_dict, username):
    def on_progress(done, total, message):
        with _status_lock:
            status_dict[username] = {
                "done": done,
                "total": total,
                "message": message,
                "running": total > 0 and done < total,
                "error": None,
            }

    return on_progress


def _set_error(status_dict, username, message):
    with _status_lock:
        status_dict[username] = {
            "done": 0,
            "total": 0,
            "message": message,
            "running": False,
            "error": message,
        }


def _get_status(status_dict, username):
    with _status_lock:
        return status_dict.get(
            username, {"done": 0, "total": 0, "message": "", "running": False, "error": None}
        )


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/sync", methods=["POST"])
def start_sync():
    username = request.args.get("username", "").strip().lower()
    if not username:
        return jsonify({"error": "username is required"}), 400

    status = _get_status(_sync_status, username)
    if status["running"]:
        return jsonify({"status": "already_running"})

    # Mark as running before the thread starts: sync_player's first network call
    # (listing archives) can take a moment, and until its on_progress callback
    # fires, _sync_status has no entry for this user. Without this, a poll that
    # lands in that gap sees the ambiguous default (running: False) and the
    # frontend wrongly concludes the sync already finished.
    with _status_lock:
        _sync_status[username] = {
            "done": 0,
            "total": 0,
            "message": "Starting sync...",
            "running": True,
            "error": None,
        }

    def run():
        try:
            on_progress = _make_progress_recorder(_sync_status, username)
            sync.sync_player(username, on_progress=on_progress)
        except api_client.ChessComError as e:
            _set_error(_sync_status, username, str(e))
        except Exception as e:  # keep the dashboard alive even on unexpected failures
            _set_error(_sync_status, username, f"Sync failed: {e}")

    threading.Thread(target=run, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/sync/status")
def sync_status():
    username = request.args.get("username", "").strip().lower()
    return jsonify(_get_status(_sync_status, username))


@app.route("/api/openings")
def openings():
    username = request.args.get("username", "").strip().lower()
    games = db.get_games(username)
    return jsonify(
        {
            "total_games": len(games),
            "openings": openings_stats.compute_opening_stats(games),
        }
    )


@app.route("/api/opening_explorer")
def opening_explorer_route():
    username = request.args.get("username", "").strip().lower()
    color_filter = request.args.get("color", "all").strip().lower()
    moves_param = request.args.get("moves", "").strip()
    move_prefix = [m for m in moves_param.split(",") if m] if moves_param else []

    games = db.get_games(username)
    return jsonify(opening_explorer.compute_position_stats(games, move_prefix, color_filter))


if __name__ == "__main__":
    app.run(debug=True)

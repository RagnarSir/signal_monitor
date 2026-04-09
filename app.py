import json
import os
import threading
import time

from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO

from classifier import classify
from signal_reader import (
    fetch_new_messages,
    fetch_recent_messages,
    get_encryption_key,
    get_signal_paths,
    open_signal_db,
)

app = Flask(__name__)
app.config["SECRET_KEY"] = "toc-signal-monitor"
socketio = SocketIO(app, cors_allowed_origins="*")

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

# Shared state
state = {
    "config": {},
    "conn": None,
    "last_rowid": 0,
    "history": [],  # last 200 classified messages
    "error": None,
}
state_lock = threading.Lock()


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def init_db():
    cfg = load_config()
    db_path, config_path = get_signal_paths()
    key = get_encryption_key(config_path)
    conn = open_signal_db(db_path, key)

    # Pre-load recent messages
    recent = fetch_recent_messages(conn, limit=200)
    classified = [classify(m, cfg) for m in recent]

    with state_lock:
        state["config"] = cfg
        state["conn"] = conn
        state["history"] = classified
        state["last_rowid"] = recent[-1]["rowid"] if recent else 0
        state["error"] = None


def poll_loop():
    """Background thread: poll Signal DB and emit new messages."""
    while True:
        try:
            with state_lock:
                conn = state["conn"]
                cfg = state["config"]
                last_rowid = state["last_rowid"]

            if conn is None:
                time.sleep(2)
                continue

            messages, new_last_rowid = fetch_new_messages(conn, last_rowid)
            for msg in messages:
                classified = classify(msg, cfg)
                with state_lock:
                    state["history"].append(classified)
                    if len(state["history"]) > 200:
                        state["history"] = state["history"][-200:]
                    state["last_rowid"] = new_last_rowid
                socketio.emit("new_message", classified)

            interval = cfg.get("poll_interval_seconds", 3)
        except Exception as e:
            with state_lock:
                state["error"] = str(e)
            socketio.emit("monitor_error", {"error": str(e)})
            interval = 5

        time.sleep(interval)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/messages")
def messages():
    with state_lock:
        history = list(state["history"])
        error = state["error"]
    return jsonify({"messages": history, "error": error})


@app.route("/config", methods=["GET"])
def get_config():
    with state_lock:
        cfg = dict(state["config"])
    return jsonify(cfg)


@app.route("/config", methods=["POST"])
def update_config():
    data = request.get_json(force=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400
    with state_lock:
        state["config"].update(data)
    # Persist to disk
    with state_lock:
        cfg = dict(state["config"])
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    return jsonify({"ok": True})


if __name__ == "__main__":
    print("Connecting to Signal database...")
    try:
        init_db()
        print("Signal database opened successfully.")
    except Exception as e:
        print(f"WARNING: Could not open Signal DB: {e}")
        with state_lock:
            state["config"] = load_config()
            state["error"] = str(e)

    t = threading.Thread(target=poll_loop, daemon=True)
    t.start()

    print("Starting SOF TOC Signal Monitor at http://localhost:5000")
    socketio.run(app, host="0.0.0.0", port=5000, debug=False)

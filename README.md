# SOF TOC Signal Monitor

Real-time web dashboard that reads Signal Desktop messages and automatically sorts them into **relevant** and **irrelevant** columns based on configurable keywords. Built for SOF Tactical Operations Centers monitoring Signal traffic in Danish and English.

---

## Requirements

- Windows 10 or 11
- [Signal Desktop](https://signal.org/download/) installed and logged in
- Python 3.10 or newer — [python.org/downloads](https://www.python.org/downloads/)

---

## Installation

### 1. Install Python

Download and run the installer from [python.org/downloads](https://www.python.org/downloads/).

During installation, check **"Add Python to PATH"** before clicking Install.

Verify it worked — open Command Prompt and run:
```
python --version
```

---

### 2. Download the Signal Monitor

Download or clone this repository, then open a Command Prompt in the `signal_monitor` folder:

```
cd path\to\signal_monitor
```

---

### 3. Install dependencies

```
pip install -r requirements.txt
```

This installs Flask (web server), Flask-SocketIO (live updates), and sqlcipher3-wheels (Signal database access).

---

### 4. Run the monitor

```
python app.py
```

You should see:
```
Connecting to Signal database...
Signal database opened successfully.
Starting SOF TOC Signal Monitor at http://localhost:5000
```

---

### 5. Open the dashboard

Open a browser and go to:
```
http://localhost:5000
```

The dashboard will load the last 200 messages and begin streaming new ones in real time.

---

## Configuring keywords

Open `config.json` to edit what counts as a relevant message:

```json
{
  "poll_interval_seconds": 3,
  "relevant_keywords": [
    "CASEVAC", "MEDEVAC", "SITREP", "TIC", "KONTAKT", "SÅRET", ...
  ],
  "urgency_prefixes": ["FLASH", "URGENT", "HASTER", "KRITISK"],
  "all_caps_threshold": 5
}
```

| Setting | Description |
|---|---|
| `relevant_keywords` | Any message containing one of these words is marked relevant (case-insensitive, Danish æøå supported) |
| `urgency_prefixes` | These words score higher — a single match flags the message as relevant immediately |
| `all_caps_threshold` | Messages with this many ALL-CAPS words or more are also flagged |
| `poll_interval_seconds` | How often the monitor checks for new Signal messages |

Changes take effect immediately — no restart needed.

---

## Troubleshooting

**"Cannot open Signal DB"**
Signal Desktop must be installed and have been opened at least once. The database is at:
```
C:\Users\<you>\AppData\Roaming\Signal\sql\db.sqlite
```

**"sqlcipher3 not found"**
Run `pip install sqlcipher3-wheels` again. If it fails, make sure you are using Python 3.10+ (64-bit).

**Dashboard shows no messages**
Make sure Signal Desktop has received at least one message. The monitor only shows messages from the local database — it does not connect to the internet.

**Port 5000 is already in use**
Edit the last line of `app.py` and change the port number:
```python
socketio.run(app, host="0.0.0.0", port=5001, debug=False)
```

---

## Demo (no Signal required)

To preview the dashboard without Signal Desktop, open `signal_monitor_demo.html` (in the root of the repository) directly in a browser. It streams simulated Danish/English messages so you can see the layout and classification in action.

---

## Notes

- The monitor reads from Signal's **local database only** — no messages leave your machine.
- Signal Desktop must remain installed. The monitor does not need Signal to be open or running.
- The web dashboard is accessible to any device on the same local network at `http://<machine-ip>:5000`.

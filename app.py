from flask import Flask, request, jsonify, render_template_string
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB_PATH = "server_data.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sightings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT,
            mac TEXT,
            frame_type TEXT,
            ssid TEXT,
            rssi INTEGER,
            is_randomized_mac INTEGER,
            received_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

@app.route("/api/sightings", methods=["POST"])
def receive_sightings():
    data = request.get_json(force=True)
    # Accept either one sighting (a dict) or a batch (a list of dicts)
    records = data if isinstance(data, list) else [data]

    conn = sqlite3.connect(DB_PATH)
    for r in records:
        conn.execute(
            "INSERT INTO sightings (device_id, mac, frame_type, ssid, rssi, is_randomized_mac) VALUES (?, ?, ?, ?, ?, ?)",
            (
                r.get("device_id", "unknown"),
                r.get("mac"),
                r.get("frame_type"),
                r.get("ssid"),
                r.get("rssi"),
                int(r.get("is_randomized_mac", 0)),
            )
        )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "received": len(records)}), 200

@app.route("/")
def dashboard():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT device_id, mac, frame_type, ssid, rssi, is_randomized_mac, received_at FROM sightings ORDER BY id DESC LIMIT 100"
    ).fetchall()
    summary = conn.execute(
        "SELECT frame_type, is_randomized_mac, COUNT(*) FROM sightings GROUP BY frame_type, is_randomized_mac"
    ).fetchall()
    total = conn.execute("SELECT COUNT(*) FROM sightings").fetchone()[0]
    conn.close()

    html = """
    <html>
    <head>
        <title>Wireless Presence Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 30px; background: #f5f5f5; }
            h1 { color: #222; }
            table { border-collapse: collapse; width: 100%; background: white; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; font-size: 13px; }
            th { background: #333; color: white; }
            .summary { background: white; padding: 15px; margin-bottom: 20px; border-radius: 6px; }
            .total { font-size: 22px; font-weight: bold; color: #1a73e8; }
        </style>
    </head>
    <body>
        <h1>Wireless Presence Dashboard</h1>
        <div class="summary">
            <div class="total">Total sightings: {{ total }}</div>
            <ul>
            {% for frame_type, randomized, count in summary %}
                <li>{{ frame_type }} — {{ 'randomized' if randomized else 'fixed/real' }} MAC — {{ count }}</li>
            {% endfor %}
            </ul>
        </div>
        <table>
            <tr><th>Device</th><th>MAC</th><th>Type</th><th>SSID</th><th>RSSI</th><th>Randomized?</th><th>Received</th></tr>
            {% for r in rows %}
            <tr>
                <td>{{ r[0] }}</td><td>{{ r[1] }}</td><td>{{ r[2] }}</td><td>{{ r[3] }}</td>
                <td>{{ r[4] }}</td><td>{{ 'Yes' if r[5] else 'No' }}</td><td>{{ r[6] }}</td>
            </tr>
            {% endfor %}
        </table>
    </body>
    </html>
    """
    return render_template_string(html, rows=rows, summary=summary, total=total)

if __name__ == "__main__":
    init_db()
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
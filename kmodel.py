from flask import Flask, request, jsonify, render_template_string, Response, redirect, url_for
from datetime import datetime
import csv
import io

app = Flask(__name__)

# Historique brut des événements
events = []

HTML_PAGE = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <title>Dashboard RFID - Suivi des lots</title>
    <meta http-equiv="refresh" content="5">
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: Arial, sans-serif;
            background: #eef2f7;
            margin: 0;
            padding: 0;
            color: #222;
        }
        .container {
            max-width: 1650px;
            margin: 30px auto;
            padding: 20px;
        }
        h1 {
            margin-bottom: 25px;
            color: #1f4e79;
            font-size: 42px;
            font-weight: 800;
        }
        .card {
            background: white;
            padding: 22px;
            border-radius: 18px;
            box-shadow: 0 4px 18px rgba(0,0,0,0.08);
            margin-bottom: 28px;
        }
        .top-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 18px;
            margin-bottom: 20px;
        }
        .stat-box {
            background: linear-gradient(135deg, #ffffff, #f7faff);
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 18px;
        }
        .stat-title {
            color: #5b6b7a;
            font-size: 14px;
            margin-bottom: 10px;
        }
        .stat-value {
            font-size: 26px;
            font-weight: bold;
            color: #1f2d3d;
        }
        .toolbar {
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            align-items: center;
            margin-bottom: 14px;
        }
        .toolbar form {
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            align-items: center;
        }
        .toolbar label {
            font-weight: 700;
            font-size: 16px;
        }
        .toolbar input[type="date"],
        .toolbar input[type="text"] {
            padding: 12px 14px;
            border: 1px solid #cfd8e3;
            border-radius: 14px;
            font-size: 15px;
            min-width: 200px;
            background: #fff;
        }
        .btn {
            display: inline-block;
            padding: 12px 16px;
            border-radius: 14px;
            border: none;
            text-decoration: none;
            font-weight: 700;
            font-size: 14px;
            cursor: pointer;
            transition: 0.2s ease;
        }
        .btn:hover {
            transform: translateY(-1px);
            opacity: 0.95;
        }
        .btn-primary { background: #1f4e79; color: white; }
        .btn-secondary { background: #6c757d; color: white; }
        .btn-success { background: #198754; color: white; }
        .btn-warning { background: #fd7e14; color: white; }
        .btn-danger { background: #dc3545; color: white; }

        .small { color: #666; font-size: 14px; margin-top: 10px; }

        .section-title {
            font-size: 24px;
            font-weight: 800;
            color: #1f4e79;
            margin: 0 0 16px 0;
        }

        .table-wrapper { overflow-x: auto; }

        table {
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 16px;
            overflow: hidden;
        }
        th, td {
            padding: 13px 10px;
            border-bottom: 1px solid #e6e6e6;
            text-align: center;
            font-size: 14px;
            white-space: nowrap;
        }
        th {
            background: #1f4e79;
            color: white;
            font-size: 14px;
        }
        tr:hover { background: #f8fbff; }

        .status-in { color: #198754; font-weight: bold; }
        .status-out { color: #dc3545; font-weight: bold; }
        .status-pause { color: #fd7e14; font-weight: bold; }
        .status-break { color: #6f42c1; font-weight: bold; }

        .empty {
            text-align: center;
            padding: 30px;
            color: #777;
            font-size: 16px;
        }

        .footer-note {
            margin-top: 12px;
            color: #666;
            font-size: 13px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Dashboard RFID - Suivi des lots</h1>

        <div class="card">
            <div class="toolbar">
                <form method="get" action="/">
                    <label for="date">Date :</label>
                    <input type="date" id="date" name="date" value="{{ selected_date }}">

                    <label for="lot_uid">RFID lot :</label>
                    <input type="text" id="lot_uid" name="lot_uid" value="{{ selected_lot_uid }}" placeholder="Ex: BB0C330B">

                    <button class="btn btn-primary" type="submit">Filtrer</button>
                    <a class="btn btn-secondary" href="/">Réinitialiser</a>
                    <a class="btn btn-success" href="/export/events{% if query_string %}?{{ query_string }}{% endif %}">Exporter événements</a>
                    <a class="btn btn-warning" href="/export/lots{% if query_string %}?{{ query_string }}{% endif %}">Exporter lots</a>
                    <a class="btn btn-success" href="/export/breaks{% if selected_date %}?date={{ selected_date }}{% endif %}">Exporter breaks</a>
                </form>

                <form method="post" action="/reset" onsubmit="return confirm('Voulez-vous vraiment supprimer tous les événements ?');">
                    <button class="btn btn-danger" type="submit">Vider les événements</button>
                </form>
            </div>

            <p class="small">
                Logique métier : le badge RFID représente le lot. Les pauses pendant IN/OUT appartiennent au lot.
                Les BREAK sont hors lot.
            </p>
        </div>

        <div class="top-grid">
            <div class="stat-box">
                <div class="stat-title">Nombre total d'événements</div>
                <div class="stat-value">{{ total_events }}</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Lots clôturés</div>
                <div class="stat-value">{{ total_closed_lots }}</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Temps travail total</div>
                <div class="stat-value">{{ total_work_sec }} s</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Temps pause lot total</div>
                <div class="stat-value">{{ total_pause_sec }} s</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Pause max sur un lot</div>
                <div class="stat-value">{{ max_pause_sec }} s</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Temps break total</div>
                <div class="stat-value">{{ total_break_sec }} s</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Nombre breaks</div>
                <div class="stat-value">{{ break_count }}</div>
            </div>

            <div class="stat-box">
                <div class="stat-title">Dernier état</div>
                <div class="stat-value">
                    {% if last_event == "IN" %}
                        <span class="status-in">IN</span>
                    {% elif last_event == "OUT" %}
                        <span class="status-out">OUT</span>
                    {% elif last_event in ["PAUSE_START", "PAUSE_END"] %}
                        <span class="status-pause">{{ last_event }}</span>
                    {% elif last_event in ["BREAK_START", "BREAK_END"] %}
                        <span class="status-break">{{ last_event }}</span>
                    {% else %}
                        -
                    {% endif %}
                </div>
            </div>
        </div>

        <div class="card">
            <h2 class="section-title">Résumé des lots</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Lot instance</th>
                            <th>RFID lot</th>
                            <th>Début</th>
                            <th>Fin</th>
                            <th>Durée nette travail (sec)</th>
                            <th>Nb pauses lot</th>
                            <th>Total pause lot (sec)</th>
                            <th>Pause max lot (sec)</th>
                            <th>Statut</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% if lots %}
                            {% for lot in lots %}
                            <tr>
                                <td>{{ loop.index }}</td>
                                <td>{{ lot.lot_instance_id }}</td>
                                <td>{{ lot.uid }}</td>
                                <td>{{ lot.start_datetime }}</td>
                                <td>{{ lot.end_datetime }}</td>
                                <td>{{ lot.duration_sec }}</td>
                                <td>{{ lot.pause_count }}</td>
                                <td>{{ lot.total_pause_sec }}</td>
                                <td>{{ lot.max_pause_sec }}</td>
                                <td>{{ lot.status }}</td>
                            </tr>
                            {% endfor %}
                        {% else %}
                            <tr><td colspan="10" class="empty">Aucun lot à afficher.</td></tr>
                        {% endif %}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="card">
            <h2 class="section-title">Résumé par RFID lot</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>RFID lot</th>
                            <th>Nb lots</th>
                            <th>Temps travail total (sec)</th>
                            <th>Temps pause total (sec)</th>
                            <th>Pause max observée (sec)</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% if uid_summary %}
                            {% for item in uid_summary %}
                            <tr>
                                <td>{{ loop.index }}</td>
                                <td>{{ item.uid }}</td>
                                <td>{{ item.nb_lots }}</td>
                                <td>{{ item.total_work_sec }}</td>
                                <td>{{ item.total_pause_sec }}</td>
                                <td>{{ item.max_pause_sec }}</td>
                            </tr>
                            {% endfor %}
                        {% else %}
                            <tr><td colspan="6" class="empty">Aucune synthèse à afficher.</td></tr>
                        {% endif %}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="card">
            <h2 class="section-title">Breaks hors lot</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Break instance</th>
                            <th>Début</th>
                            <th>Fin</th>
                            <th>Durée (sec)</th>
                            <th>Statut</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% if breaks %}
                            {% for item in breaks %}
                            <tr>
                                <td>{{ loop.index }}</td>
                                <td>{{ item.break_instance_id }}</td>
                                <td>{{ item.start_datetime }}</td>
                                <td>{{ item.end_datetime }}</td>
                                <td>{{ item.duration_sec }}</td>
                                <td>{{ item.status }}</td>
                            </tr>
                            {% endfor %}
                        {% else %}
                            <tr><td colspan="6" class="empty">Aucun break à afficher.</td></tr>
                        {% endif %}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="card">
            <h2 class="section-title">Journal des événements</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Heure serveur</th>
                            <th>Date</th>
                            <th>UID</th>
                            <th>Événement</th>
                            <th>Durée travail (sec)</th>
                            <th>Compteur lots</th>
                            <th>Nb pauses lot</th>
                            <th>Dernière pause lot (sec)</th>
                            <th>Total pause lot (sec)</th>
                            <th>Pause max lot (sec)</th>
                            <th>Nb breaks</th>
                            <th>Dernier break (sec)</th>
                            <th>Total breaks (sec)</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% if events %}
                            {% for e in events %}
                            <tr>
                                <td>{{ loop.index }}</td>
                                <td>{{ e.server_time }}</td>
                                <td>{{ e.server_date }}</td>
                                <td>{{ e.uid }}</td>
                                <td>
                                    {% if e.event == "IN" %}
                                        <span class="status-in">IN</span>
                                    {% elif e.event == "OUT" %}
                                        <span class="status-out">OUT</span>
                                    {% elif e.event in ["PAUSE_START", "PAUSE_END"] %}
                                        <span class="status-pause">{{ e.event }}</span>
                                    {% elif e.event in ["BREAK_START", "BREAK_END"] %}
                                        <span class="status-break">{{ e.event }}</span>
                                    {% else %}
                                        {{ e.event }}
                                    {% endif %}
                                </td>
                                <td>{{ e.duration_sec }}</td>
                                <td>{{ e.count_total }}</td>
                                <td>{{ e.pause_count }}</td>
                                <td>{{ e.pause_duration_sec }}</td>
                                <td>{{ e.total_pause_sec }}</td>
                                <td>{{ e.max_pause_sec }}</td>
                                <td>{{ e.repos_count }}</td>
                                <td>{{ e.repos_duration_sec }}</td>
                                <td>{{ e.total_repos_sec }}</td>
                            </tr>
                            {% endfor %}
                        {% else %}
                            <tr>
                                <td colspan="14" class="empty">Aucun événement à afficher.</td>
                            </tr>
                        {% endif %}
                    </tbody>
                </table>
            </div>

            <div class="footer-note">
                La page se rafraîchit automatiquement toutes les 5 secondes.
            </div>
        </div>
    </div>
</body>
</html>
"""

def safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def build_query_string(selected_date, selected_lot_uid):
    parts = []
    if selected_date:
        parts.append(f"date={selected_date}")
    if selected_lot_uid:
        parts.append(f"lot_uid={selected_lot_uid}")
    return "&".join(parts)

def get_filtered_events(selected_date=None, selected_lot_uid=None):
    filtered = events

    if selected_date:
        filtered = [e for e in filtered if e["server_date"] == selected_date]

    if selected_lot_uid:
        selected_lot_uid = selected_lot_uid.strip().upper()
        filtered = [
            e for e in filtered
            if e["uid"].upper() == selected_lot_uid
        ]

    return filtered

def reconstruct_lots(filtered_events):
    chronological = list(reversed(filtered_events))
    lots = []
    active_lot = None
    lot_counter = 0

    for e in chronological:
        ev = e["event"]
        uid = e["uid"]
        dt_str = f'{e["server_date"]} {e["server_time"]}'

        if ev == "IN":
            lot_counter += 1
            active_lot = {
                "lot_instance_id": lot_counter,
                "uid": uid,
                "start_datetime": dt_str,
                "end_datetime": "",
                "duration_sec": 0,
                "pause_count": 0,
                "total_pause_sec": 0,
                "max_pause_sec": 0,
                "status": "EN_COURS"
            }

        elif ev == "PAUSE_START":
            if active_lot and active_lot["uid"] == uid:
                active_lot["pause_count"] = max(active_lot["pause_count"], safe_int(e.get("pause_count", 0)))
                active_lot["total_pause_sec"] = max(active_lot["total_pause_sec"], safe_int(e.get("total_pause_sec", 0)))
                active_lot["max_pause_sec"] = max(active_lot["max_pause_sec"], safe_int(e.get("max_pause_sec", 0)))

        elif ev == "PAUSE_END":
            if active_lot and active_lot["uid"] == uid:
                active_lot["pause_count"] = max(active_lot["pause_count"], safe_int(e.get("pause_count", 0)))
                active_lot["total_pause_sec"] = max(active_lot["total_pause_sec"], safe_int(e.get("total_pause_sec", 0)))
                active_lot["max_pause_sec"] = max(active_lot["max_pause_sec"], safe_int(e.get("max_pause_sec", 0)))

        elif ev == "OUT":
            if active_lot and (uid == active_lot["uid"] or uid == "NO_UID"):
                active_lot["end_datetime"] = dt_str
                active_lot["duration_sec"] = safe_int(e.get("duration_sec", 0))
                active_lot["pause_count"] = max(active_lot["pause_count"], safe_int(e.get("pause_count", 0)))
                active_lot["total_pause_sec"] = max(active_lot["total_pause_sec"], safe_int(e.get("total_pause_sec", 0)))
                active_lot["max_pause_sec"] = max(active_lot["max_pause_sec"], safe_int(e.get("max_pause_sec", 0)))
                active_lot["status"] = "TERMINE"
                lots.append(active_lot)
                active_lot = None

    if active_lot:
        lots.append(active_lot)

    lots.reverse()
    return lots

def reconstruct_breaks(filtered_events):
    chronological = list(reversed(filtered_events))
    breaks = []
    active_break = None
    break_counter = 0

    for e in chronological:
        ev = e["event"]
        dt_str = f'{e["server_date"]} {e["server_time"]}'

        if ev == "BREAK_START":
            break_counter += 1
            active_break = {
                "break_instance_id": break_counter,
                "start_datetime": dt_str,
                "end_datetime": "",
                "duration_sec": 0,
                "status": "EN_COURS"
            }

        elif ev == "BREAK_END":
            if active_break:
                active_break["end_datetime"] = dt_str
                active_break["duration_sec"] = safe_int(e.get("repos_duration_sec", 0))
                active_break["status"] = "TERMINE"
                breaks.append(active_break)
                active_break = None

    if active_break:
        breaks.append(active_break)

    breaks.reverse()
    return breaks

def summarize_lots_by_uid(lots):
    summary = {}
    for lot in lots:
        uid = lot["uid"]
        if uid not in summary:
            summary[uid] = {
                "uid": uid,
                "nb_lots": 0,
                "total_work_sec": 0,
                "total_pause_sec": 0,
                "max_pause_sec": 0
            }

        if lot["status"] == "TERMINE":
            summary[uid]["nb_lots"] += 1
            summary[uid]["total_work_sec"] += safe_int(lot.get("duration_sec", 0))
            summary[uid]["total_pause_sec"] += safe_int(lot.get("total_pause_sec", 0))
            summary[uid]["max_pause_sec"] = max(summary[uid]["max_pause_sec"], safe_int(lot.get("max_pause_sec", 0)))

    return sorted(summary.values(), key=lambda x: (-x["nb_lots"], x["uid"]))

@app.route("/", methods=["GET"])
def dashboard():
    selected_date = request.args.get("date", "").strip()
    selected_lot_uid = request.args.get("lot_uid", "").strip().upper()

    # événements filtrés pour la partie LOT
    filtered_events = get_filtered_events(selected_date, selected_lot_uid)

    # événements filtrés seulement par date pour la partie BREAK
    break_events = get_filtered_events(selected_date, None)

    lots = reconstruct_lots(filtered_events)
    breaks = reconstruct_breaks(break_events)
    uid_summary = summarize_lots_by_uid(lots)

    last_event = filtered_events[0]["event"] if filtered_events else "-"

    total_closed_lots = sum(1 for x in lots if x["status"] == "TERMINE")
    total_work_sec = sum(safe_int(x["duration_sec"]) for x in lots if x["status"] == "TERMINE")
    total_pause_sec = sum(safe_int(x["total_pause_sec"]) for x in lots if x["status"] == "TERMINE")
    max_pause_sec = max([safe_int(x["max_pause_sec"]) for x in lots], default=0)
    total_break_sec = sum(safe_int(x["duration_sec"]) for x in breaks if x["status"] == "TERMINE")
    break_count = sum(1 for x in breaks if x["status"] == "TERMINE")

    query_string = build_query_string(selected_date, selected_lot_uid)

    return render_template_string(
        HTML_PAGE,
        events=filtered_events,
        lots=lots,
        breaks=breaks,
        uid_summary=uid_summary,
        total_events=len(filtered_events),
        total_closed_lots=total_closed_lots,
        total_work_sec=total_work_sec,
        total_pause_sec=total_pause_sec,
        max_pause_sec=max_pause_sec,
        total_break_sec=total_break_sec,
        break_count=break_count,
        last_event=last_event,
        selected_date=selected_date,
        selected_lot_uid=selected_lot_uid,
        query_string=query_string
    )

@app.route("/rfid", methods=["POST"])
def receive_rfid():
    data = request.get_json(force=True)
    now = datetime.now()

    event = {
        "server_time": now.strftime("%H:%M:%S"),
        "server_date": now.strftime("%Y-%m-%d"),
        "uid": str(data.get("uid", "")).strip().upper(),
        "event": str(data.get("event", "")).strip(),
        "duration_sec": safe_int(data.get("duration_sec", 0)),
        "count_total": safe_int(data.get("count_total", 0)),
        "pause_count": safe_int(data.get("pause_count", 0)),
        "pause_duration_sec": safe_int(data.get("pause_duration_sec", 0)),
        "total_pause_sec": safe_int(data.get("total_pause_sec", 0)),
        "max_pause_sec": safe_int(data.get("max_pause_sec", 0)),
        "repos_count": safe_int(data.get("repos_count", 0)),
        "repos_duration_sec": safe_int(data.get("repos_duration_sec", 0)),
        "total_repos_sec": safe_int(data.get("total_repos_sec", 0))
    }

    events.insert(0, event)

    if len(events) > 5000:
        events.pop()

    print("\\n===== EVENEMENT RECU =====")
    print("Heure serveur         :", event["server_time"])
    print("Date serveur          :", event["server_date"])
    print("UID                   :", event["uid"])
    print("Evenement             :", event["event"])
    print("Duree travail (sec)   :", event["duration_sec"])
    print("Compteur lots         :", event["count_total"])
    print("Nb pauses lot         :", event["pause_count"])
    print("Derniere pause lot    :", event["pause_duration_sec"])
    print("Total pause lot       :", event["total_pause_sec"])
    print("Pause max lot         :", event["max_pause_sec"])
    print("Nb breaks             :", event["repos_count"])
    print("Dernier break         :", event["repos_duration_sec"])
    print("Total breaks          :", event["total_repos_sec"])

    return jsonify({"status": "ok", "message": "donnees recues"}), 200

@app.route("/reset", methods=["POST"])
def reset_events():
    events.clear()
    return redirect(url_for("dashboard"))

@app.route("/api/events", methods=["GET"])
def api_events():
    selected_date = request.args.get("date", "").strip()
    selected_lot_uid = request.args.get("lot_uid", "").strip().upper()
    return jsonify(get_filtered_events(selected_date, selected_lot_uid))

@app.route("/api/lots", methods=["GET"])
def api_lots():
    selected_date = request.args.get("date", "").strip()
    selected_lot_uid = request.args.get("lot_uid", "").strip().upper()
    filtered_events = get_filtered_events(selected_date, selected_lot_uid)
    return jsonify(reconstruct_lots(filtered_events))

@app.route("/api/breaks", methods=["GET"])
def api_breaks():
    selected_date = request.args.get("date", "").strip()
    filtered_events = get_filtered_events(selected_date, None)
    return jsonify(reconstruct_breaks(filtered_events))

@app.route("/export/events", methods=["GET"])
def export_events():
    selected_date = request.args.get("date", "").strip()
    selected_lot_uid = request.args.get("lot_uid", "").strip().upper()
    filtered_events = get_filtered_events(selected_date, selected_lot_uid)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Heure serveur", "Date", "UID", "Evenement",
        "Duree travail (sec)", "Compteur lots",
        "Nb pauses lot", "Derniere pause lot (sec)", "Total pause lot (sec)", "Pause max lot (sec)",
        "Nb breaks", "Dernier break (sec)", "Total breaks (sec)"
    ])

    for e in filtered_events:
        writer.writerow([
            e["server_time"], e["server_date"], e["uid"], e["event"],
            e["duration_sec"], e["count_total"],
            e["pause_count"], e["pause_duration_sec"], e["total_pause_sec"], e["max_pause_sec"],
            e["repos_count"], e["repos_duration_sec"], e["total_repos_sec"]
        ])

    csv_data = output.getvalue()
    output.close()

    filename = f"rfid_events_{selected_date if selected_date else 'all'}_{selected_lot_uid if selected_lot_uid else 'all'}.csv"
    return Response(csv_data, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})

@app.route("/export/lots", methods=["GET"])
def export_lots():
    selected_date = request.args.get("date", "").strip()
    selected_lot_uid = request.args.get("lot_uid", "").strip().upper()
    filtered_events = get_filtered_events(selected_date, selected_lot_uid)
    lots = reconstruct_lots(filtered_events)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Lot instance", "RFID lot", "Debut", "Fin", "Duree nette travail (sec)",
        "Nb pauses lot", "Total pause lot (sec)", "Pause max lot (sec)", "Statut"
    ])

    for lot in lots:
        writer.writerow([
            lot["lot_instance_id"], lot["uid"], lot["start_datetime"], lot["end_datetime"],
            lot["duration_sec"], lot["pause_count"], lot["total_pause_sec"], lot["max_pause_sec"], lot["status"]
        ])

    csv_data = output.getvalue()
    output.close()

    filename = f"rfid_lots_{selected_date if selected_date else 'all'}_{selected_lot_uid if selected_lot_uid else 'all'}.csv"
    return Response(csv_data, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})

@app.route("/export/breaks", methods=["GET"])
def export_breaks():
    selected_date = request.args.get("date", "").strip()
    filtered_events = get_filtered_events(selected_date, None)
    breaks = reconstruct_breaks(filtered_events)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Break instance", "Debut", "Fin", "Duree (sec)", "Statut"])

    for item in breaks:
        writer.writerow([
            item["break_instance_id"], item["start_datetime"], item["end_datetime"], item["duration_sec"], item["status"]
        ])

    csv_data = output.getvalue()
    output.close()

    filename = f"rfid_breaks_{selected_date if selected_date else 'all'}.csv"
    return Response(csv_data, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
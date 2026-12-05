"""Exporteur Prometheus : rejoue les métriques simulées du cluster (data/scored.csv) à vitesse accélérée.

Chaque STEP secondes réelles, l'horloge simulée avance d'une minute. Prometheus interroge /metrics
et voit donc, pour chaque nœud, la dernière mesure simulée ainsi que le score et le drapeau de
l'Isolation Forest calculés par detect.py. Aucune dépendance : bibliothèque standard uniquement.

Variables d'environnement : CSV (chemin), STEP (secondes par minute simulée), START (minute de départ), PORT.
"""
import csv, os, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime, timezone

CSV = os.environ.get("CSV", "/data/scored.csv")
STEP = float(os.environ.get("STEP", "5"))
START = int(os.environ.get("START", "300"))      # 05:00 le premier jour : la première alerte arrive vers 05:44
PORT = int(os.environ.get("PORT", "9108"))
HOLD = 4                                          # un nœud reste « en alerte » 4 minutes après le dernier point signalé

GAUGES = [
    ("cpu", "cluster_node_cpu_percent", "CPU utilisé (%)"),
    ("mem", "cluster_node_memory_percent", "Mémoire utilisée (%)"),
    ("disk_io", "cluster_node_disk_io_mbps", "Débit disque (Mo/s)"),
    ("net", "cluster_node_network_mbps", "Trafic réseau (Mb/s)"),
    ("hdfs", "cluster_node_hdfs_percent", "Occupation HDFS (%)"),
    ("temp", "cluster_node_temperature_celsius", "Température (°C)"),
    ("gc", "cluster_node_gc_pause_ms", "Pause du ramasse-miettes (ms)"),
    ("if_score", "cluster_node_anomaly_score", "Score d'anomalie de l'Isolation Forest"),
]

# chargement : une liste par minute, une ligne par nœud
rows, order = {}, []
with open(CSV, newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["ts"] not in rows:
            rows[r["ts"]] = []; order.append(r["ts"])
        rows[r["ts"]].append(r)
T = len(order)
nodes = sorted({r["node"] for r in rows[order[0]]})
flag_hist = {n: [0] * T for n in nodes}
for i, ts in enumerate(order):
    for r in rows[ts]:
        flag_hist[r["node"]][i] = int(r["f_iforest"])
print(f"{T} minutes, {len(nodes)} noeuds ; 1 minute simulée toutes les {STEP:g} s ; départ à la minute {START}", flush=True)
t_start = time.time()


def minute_now():
    return (START + int((time.time() - t_start) / STEP)) % T


def render():
    i = minute_now(); ts = order[i]
    sim = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    out = ["# HELP cluster_sim_timestamp_seconds Heure simulée du rejeu (epoch)", "# TYPE cluster_sim_timestamp_seconds gauge",
           f"cluster_sim_timestamp_seconds {sim:.0f}",
           "# HELP cluster_sim_minute Minute courante du rejeu (0 à 4319)", "# TYPE cluster_sim_minute gauge", f"cluster_sim_minute {i}"]
    for col, name, helptxt in GAUGES:
        out += [f"# HELP {name} {helptxt}", f"# TYPE {name} gauge"]
        for r in rows[ts]:
            out.append(f'{name}{{node="{r["node"]}",role="{r["role"]}",rack="{r["rack"]}"}} {r[col]}')
    out += ["# HELP cluster_node_anomaly_flag 1 si l'Isolation Forest a signalé le nœud dans les dernières minutes", "# TYPE cluster_node_anomaly_flag gauge"]
    for r in rows[ts]:
        n = r["node"]; on = int(any(flag_hist[n][max(0, i - HOLD):i + 1]))
        out.append(f'cluster_node_anomaly_flag{{node="{n}",role="{r["role"]}",rack="{r["rack"]}"}} {on}')
    return "\n".join(out) + "\n"


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/metrics"):
            body = render().encode(); self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        else:
            body = b"Exporteur du cluster simule : voir /metrics\n"; self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a): pass


HTTPServer(("0.0.0.0", PORT), H).serve_forever()

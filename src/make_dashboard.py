"""Génère dashboard.html : tableau de bord autonome qui rejoue les métriques et les alertes du projet.
Entrées : data/scored.pkl (produit par detect.py) et data/alerts.csv (produit par export_alerts.py).
Usage : python make_dashboard.py   (depuis le dossier src)"""
import json, pandas as pd, numpy as np, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
df = pd.read_pickle(os.path.join(DATA, "scored.pkl")).sort_values(["node", "ts"]).reset_index(drop=True)
al = pd.read_csv(os.path.join(DATA, "alerts.csv"))
M = ["cpu", "mem", "disk_io", "net", "temp", "gc"]
nodes = sorted(df.node.unique())
T = df.ts.nunique()

series = {m: [[round(float(v), 1) for v in df[df.node == n][m].values] for n in nodes] for m in M}
med = {m: [round(float(v), 1) for v in df.groupby("ts")[m].median().values] for m in M}
flags = [[int(v) for v in df[df.node == n].f_iforest.values] for n in nodes]
truth = [[int(v) for v in df[df.node == n].is_anomaly.values] for n in nodes]
t0 = df.ts.min()
alerts = []
for r in al.itertuples():
    alerts.append(dict(node=r.node, s=int((pd.Timestamp(r.start) - t0).total_seconds() // 60), e=int((pd.Timestamp(r.end) - t0).total_seconds() // 60),
                       sev=r.severity, score=float(r.score_max), metric=r.main_metric, ok=bool(r.confirmed)))
roles = {n: df[df.node == n].role.iloc[0] for n in nodes}
racks = {n: df[df.node == n].rack.iloc[0] for n in nodes}
payload = dict(start=str(t0), T=T, nodes=nodes, roles=roles, racks=racks, series=series, med=med, flags=flags, truth=truth, alerts=alerts)

html = open(os.path.join(HERE, "dashboard_template.html"), encoding="utf-8").read().replace("/*DATA*/null", json.dumps(payload, separators=(",", ":")))
out = os.path.join(HERE, "..", "dashboard.html")
open(out, "w", encoding="utf-8").write(html)
print("dashboard.html :", round(len(html) / 1e6, 2), "Mo,", len(alerts), "alertes,", T, "minutes")

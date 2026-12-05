"""Boucle de monitoring : lit la dernière fenêtre dans MongoDB, calcule le score d'anomalie, écrit les alertes.
Pas d'état en mémoire : le modèle est entraîné au démarrage sur la première journée stockée."""
import time, sys, pandas as pd
from pymongo import MongoClient
from sklearn.ensemble import IsolationForest

M = ["cpu", "mem", "disk_io", "net", "temp", "gc"]
db = MongoClient(sys.argv[1] if len(sys.argv) > 1 else "mongodb://localhost:27017")["bigdata_monitoring"]

def fetch(t0, t1):
    cur = db.metrics_ts.find({"ts": {"$gte": t0, "$lt": t1}}, {"_id": 0})
    d = pd.json_normalize(list(cur)); d = d.rename(columns={"meta.node": "node"})
    med = d.groupby("ts")[M].transform("median")
    for c in M: d[c + "_dev"] = d[c] - med[c]
    return d

first = db.metrics_ts.find_one(sort=[("ts", 1)])["ts"]
train = fetch(first, first + pd.Timedelta(days=1))
feat = M + [c + "_dev" for c in M]
model = IsolationForest(n_estimators=200, contamination=0.04, random_state=7).fit(train[feat])

def scan(t0, t1):
    d = fetch(t0, t1)
    if d.empty: return 0
    d["flag"] = model.predict(d[feat]) == -1; d["score"] = -model.score_samples(d[feat])
    new = [{"node": r.node, "ts": r.ts, "score": round(float(r.score), 4), "severity": "warning", "status": "open", "source": "live"}
           for r in d[d.flag].itertuples()]
    if new: db.alerts_live.insert_many(new)
    return len(new)

if __name__ == "__main__":
    last_seen = first + pd.Timedelta(days=1)        # on ne surveille que ce qui suit la période d'apprentissage
    while True:
        newest = db.metrics_ts.find_one(sort=[("ts", -1)])["ts"]
        if newest > last_seen:
            n = scan(last_seen + pd.Timedelta(seconds=1), newest + pd.Timedelta(seconds=1))
            print(f"{last_seen} -> {newest} : {n} point(s) signalé(s)")
            last_seen = newest
        time.sleep(60)

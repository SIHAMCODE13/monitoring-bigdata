"""Chargement des données dans MongoDB (collection time series + incidents + alertes).
Usage : python load_mongo.py [mongodb://localhost:27017]"""
import sys, pandas as pd
from pymongo import MongoClient, ASCENDING

uri = sys.argv[1] if len(sys.argv) > 1 else "mongodb://localhost:27017"
db = MongoClient(uri)["bigdata_monitoring"]

# 1) collection time series : ts = champ temporel, meta = identifiant de la source
if "metrics_ts" in db.list_collection_names():
    db.metrics_ts.drop()
# Pas d'expiration pour le jeu de démonstration (données datées d'octobre 2026).
# En exploitation : ajouter expireAfterSeconds=60 * 60 * 24 * 30 pour une rétention de 30 jours.
db.create_collection("metrics_ts", timeseries={"timeField": "ts", "metaField": "meta", "granularity": "minutes"})
db.metrics_ts.create_index([("meta.node", ASCENDING), ("ts", ASCENDING)])

df = pd.read_csv("../data/metrics.csv", parse_dates=["ts"])
docs = [{"ts": r.ts.to_pydatetime(), "meta": {"node": r.node, "role": r.role, "rack": r.rack},
         "cpu": r.cpu, "mem": r.mem, "disk_io": r.disk_io, "net": r.net, "hdfs": r.hdfs, "temp": r.temp, "gc": r.gc}
        for r in df.itertuples()]
for i in range(0, len(docs), 5000):
    db.metrics_ts.insert_many(docs[i:i + 5000], ordered=False)
print("metrics_ts :", db.metrics_ts.count_documents({}))

# 2) incidents réels (vérité terrain, utilisés uniquement pour l'évaluation)
inc = pd.read_csv("../data/incidents.csv", parse_dates=["start", "end"]).drop(columns=["s", "e"])
db.incidents.drop(); db.incidents.insert_many(inc.to_dict("records"))

# 3) alertes produites par le modèle
al = pd.read_csv("../data/alerts.csv", parse_dates=["start", "end"])
db.alerts.drop(); db.alerts.insert_many(al.to_dict("records"))
db.alerts.create_index([("node", ASCENDING), ("start", ASCENDING)]); db.alerts.create_index([("severity", ASCENDING), ("status", ASCENDING)])
print("incidents :", db.incidents.count_documents({}), "| alerts :", db.alerts.count_documents({}))

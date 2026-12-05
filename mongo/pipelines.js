// Pipelines d'agrégation (mongosh, MongoDB >= 7.0)  —  mongosh bigdata_monitoring pipelines.js
db = db.getSiblingDB("bigdata_monitoring");

print("--- P1 : CPU et mémoire moyens par nœud et par heure");
printjson(db.metrics_ts.aggregate([
  { $group: { _id: { node: "$meta.node", h: { $dateTrunc: { date: "$ts", unit: "hour" } } },
              cpu: { $avg: "$cpu" }, mem: { $avg: "$mem" } } },
  { $sort: { "_id.h": 1, "_id.node": 1 } }, { $limit: 5 }
]).toArray());

print("--- P2 : percentiles 95 et 99 du CPU sur tout le cluster");
printjson(db.metrics_ts.aggregate([
  { $group: { _id: null, cpu_p: { $percentile: { input: "$cpu", p: [0.95, 0.99], method: "approximate" } } } }
]).toArray());

print("--- P3 : moyenne mobile du CPU sur 15 minutes, par nœud");
printjson(db.metrics_ts.aggregate([
  { $match: { "meta.node": "node-04" } },
  { $setWindowFields: { partitionBy: "$meta.node", sortBy: { ts: 1 },
      output: { cpu_ma15: { $avg: "$cpu", window: { range: [-14, 0], unit: "minute" } } } } },
  { $project: { _id: 0, ts: 1, cpu: 1, cpu_ma15: { $round: ["$cpu_ma15", 2] } } }, { $limit: 5 }
]).toArray());

print("--- P4 : écart d'un nœud à la moyenne du cluster au même instant (> 25 points de CPU)");
printjson(db.metrics_ts.aggregate([
  { $setWindowFields: { partitionBy: "$ts", output: { cluster_cpu: { $avg: "$cpu", window: { documents: ["unbounded", "unbounded"] } } } } },
  { $addFields: { dev_cpu: { $subtract: ["$cpu", "$cluster_cpu"] } } },
  { $match: { dev_cpu: { $gt: 25 } } },
  { $group: { _id: "$meta.node", minutes_en_ecart: { $sum: 1 } } },
  { $sort: { minutes_en_ecart: -1 } }, { $limit: 5 }
]).toArray());

print("--- P5 : nombre d'alertes par nœud et par sévérité");
printjson(db.alerts.aggregate([
  { $group: { _id: { node: "$node", severity: "$severity" }, n: { $sum: 1 } } },
  { $sort: { n: -1 } }, { $limit: 8 }
]).toArray());

print("--- P6 : part des alertes confirmées par un incident réel (précision au niveau alerte)");
printjson(db.alerts.aggregate([
  { $group: { _id: "$confirmed", n: { $sum: 1 } } }
]).toArray());

print("--- P7 : durée moyenne des incidents par type");
printjson(db.incidents.aggregate([
  { $group: { _id: "$type", n: { $sum: 1 }, duree_moy_min: { $avg: "$duration_min" } } },
  { $sort: { duree_moy_min: -1 } }
]).toArray());

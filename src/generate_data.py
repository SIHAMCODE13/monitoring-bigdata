"""Génération des métriques d'un cluster Hadoop/Spark simulé (10 noeuds, 3 jours, pas de 1 minute).
Des incidents étiquetés sont injectés afin de pouvoir évaluer les méthodes de détection."""
import numpy as np, pandas as pd, json, sys
rng = np.random.default_rng(2026)

N_NODES, DAYS, STEP = 10, 3, 1            # pas = 1 minute
T = DAYS * 24 * 60
start = pd.Timestamp("2026-10-05 00:00:00")
ts = pd.date_range(start, periods=T, freq="1min")
minutes = np.arange(T)
hod = (minutes % 1440) / 60.0

nodes = [f"node-{i:02d}" for i in range(1, N_NODES + 1)]
role = {n: ("master" if i == 0 else "worker") for i, n in enumerate(nodes)}
rack = {n: f"rack-{1 + i // 5}" for i, n in enumerate(nodes)}

def diurnal(h, peak=14, amp=1.0):
    return amp * (0.5 + 0.5 * np.cos((h - peak) / 24 * 2 * np.pi))

# rafales normales de jobs Spark/MapReduce (partagées par le cluster) : source de faux positifs
burst = np.zeros(T)
for s in rng.choice(np.arange(60, T - 60), 28, replace=False):
    d = int(rng.integers(8, 25)); burst[s:s + d] += rng.uniform(0.12, 0.28)

frames, events = [], []
for n in nodes:
    base_cpu = rng.uniform(28, 38) if role[n] == "worker" else rng.uniform(18, 24)
    base_mem = rng.uniform(48, 58)
    cpu = base_cpu + 14 * diurnal(hod) + 100 * burst * rng.uniform(0.6, 1.0) + rng.normal(0, 2.6, T)
    mem = base_mem + 6 * diurnal(hod, 15) + 8 * burst + rng.normal(0, 1.2, T)
    dio = 40 + 35 * diurnal(hod, 13) + 90 * burst + rng.normal(0, 6, T)
    net = 120 + 90 * diurnal(hod, 13) + 220 * burst + rng.normal(0, 14, T)
    hdfs = 52 + np.linspace(0, 1.6, T) + rng.normal(0, 0.05, T) + (3 if role[n] == "master" else 0)
    temp = 44 + 0.16 * cpu + rng.normal(0, 0.9, T)
    gc = np.clip(18 + 0.35 * (mem - 50) + rng.normal(0, 4, T), 2, None)
    label = np.zeros(T, dtype=bool); atype = np.array([""] * T, dtype=object)
    df = pd.DataFrame(dict(ts=ts, node=n, cpu=cpu, mem=mem, disk_io=dio, net=net, hdfs=hdfs, temp=temp, gc=gc))
    frames.append((n, df, label, atype))

kinds = ["cpu_spike", "memory_leak", "disk_saturation", "network_saturation", "overheat", "node_down"]
dur = {"cpu_spike": (15, 40), "memory_leak": (60, 120), "disk_saturation": (20, 50),
       "network_saturation": (15, 40), "overheat": (25, 60), "node_down": (10, 30)}
eid = 0
occupied = {n: np.zeros(T, bool) for n in nodes}
target_events = 54
while eid < target_events:
    n = nodes[int(rng.integers(0, N_NODES))]; k = kinds[eid % len(kinds)]
    d = int(rng.integers(*dur[k])); s = int(rng.integers(120, T - d - 60))
    if occupied[n][max(0, s - 90):s + d + 90].any(): continue
    occupied[n][s:s + d] = True
    idx = next(i for i, f in enumerate(frames) if f[0] == n); _, df, label, atype = frames[idx]
    sl = slice(s, s + d - 1); nsl = slice(s, s + d)
    if k == "cpu_spike":
        df.loc[sl, "cpu"] = np.clip(df.loc[sl, "cpu"].values + rng.uniform(24, 50) + rng.normal(0, 3, d), 0, 100)
        df.loc[sl, "temp"] += 9
    elif k == "memory_leak":
        df.loc[sl, "mem"] = np.clip(df.loc[sl, "mem"].values + np.linspace(0, rng.uniform(16, 38), d), 0, 99.5)
        df.loc[sl, "gc"] += np.linspace(0, rng.uniform(90, 260), d) + rng.normal(0, 15, d)
    elif k == "disk_saturation":
        df.loc[sl, "disk_io"] = df.loc[sl, "disk_io"].values + rng.uniform(70, 200) + rng.normal(0, 12, d)
        df.loc[sl, "cpu"] += 10
    elif k == "network_saturation":
        df.loc[sl, "net"] = df.loc[sl, "net"].values + rng.uniform(260, 650) + rng.normal(0, 40, d)
    elif k == "overheat":
        df.loc[sl, "temp"] = df.loc[sl, "temp"].values + np.linspace(5, rng.uniform(12, 26), d)
        df.loc[sl, "cpu"] += 6
    elif k == "node_down":
        for c in ["cpu", "disk_io", "net"]: df.loc[sl, c] = np.abs(rng.normal(0.6, 0.3, d))
        df.loc[sl, "gc"] = 0.0
        df.loc[sl, "temp"] = df.loc[sl, "temp"].values - 12
    label[nsl] = True; atype[nsl] = k
    events.append(dict(event_id=eid + 1, node=n, type=k, start=str(ts[s]), end=str(ts[s + d - 1]), duration_min=d, s=s, e=s + d - 1))
    eid += 1

# charges locales légitimes (rééquilibrage HDFS, job concentré sur un noeud) : non étiquetées
benign = 0
while benign < 36:
    n = nodes[int(rng.integers(0, N_NODES))]; d = int(rng.integers(10, 35)); s = int(rng.integers(60, T - d - 30))
    if occupied[n][max(0, s - 30):s + d + 30].any(): continue
    idx = next(i for i, f in enumerate(frames) if f[0] == n); df = frames[idx][1]; sl = slice(s, s + d - 1)
    if benign % 2 == 0:   # rééquilibrage
        df.loc[sl, "disk_io"] += rng.uniform(45, 85); df.loc[sl, "net"] += rng.uniform(120, 260); df.loc[sl, "cpu"] += rng.uniform(8, 16)
    else:                 # job localisé
        df.loc[sl, "cpu"] += rng.uniform(16, 30); df.loc[sl, "mem"] += rng.uniform(3, 7); df.loc[sl, "temp"] += 3
    benign += 1
out = []
for n, df, label, atype in frames:
    df["cpu"] = df["cpu"].clip(0, 100); df["mem"] = df["mem"].clip(0, 100); df["hdfs"] = df["hdfs"].clip(0, 100)
    df["disk_io"] = df["disk_io"].clip(0, None); df["net"] = df["net"].clip(0, None); df["temp"] = df["temp"].clip(15, None)
    df["is_anomaly"] = label; df["anomaly_type"] = atype
    df["role"] = role[n]; df["rack"] = rack[n]
    out.append(df)
data = pd.concat(out, ignore_index=True)
for c in ["cpu", "mem", "disk_io", "net", "hdfs", "temp", "gc"]: data[c] = data[c].round(2)
data.to_parquet("/home/claude/proj/data/metrics.parquet") if False else data.to_csv("/home/claude/proj/data/metrics.csv", index=False)
pd.DataFrame(events).to_csv("/home/claude/proj/data/incidents.csv", index=False)
print(len(data), "documents;", len(events), "incidents;", data.is_anomaly.mean().round(4), "part de points anormaux")
print(pd.DataFrame(events).type.value_counts().to_dict())

"""Détection d'anomalies et évaluation. Calibration sur le jour 1, test sur les jours 2 et 3."""
import numpy as np, pandas as pd, json
from sklearn.ensemble import IsolationForest

M = ["cpu", "mem", "disk_io", "net", "temp", "gc"]
df = pd.read_csv("/home/claude/proj/data/metrics.csv", parse_dates=["ts"]).sort_values(["node", "ts"]).reset_index(drop=True)
inc = pd.read_csv("/home/claude/proj/data/incidents.csv", parse_dates=["start", "end"])
day = (df.ts - df.ts.min()).dt.days
df["day"] = day

# --- caractéristiques : écart au reste du cluster (une rafale normale touche tous les noeuds) ---
med = df.groupby("ts")[M].transform("median")
for c in M: df[c + "_dev"] = df[c] - med[c]

# --- méthode 1 : seuils statiques ---
TH = dict(cpu=85, mem=85, disk_io=200, net=700, temp=75, gc=200)
df["f_static"] = np.logical_or.reduce([df[c] > v for c, v in TH.items()])

# --- méthode 2 : z-score glissant (fenêtre 120 min, valeurs passées uniquement) ---
def rolling_z(g, w=120):
    out = pd.DataFrame(index=g.index)
    for c in M:
        mu = g[c].shift(1).rolling(w, min_periods=30).mean(); sd = g[c].shift(1).rolling(w, min_periods=30).std()
        out[c] = ((g[c] - mu) / sd.clip(lower=1e-6)).abs()
    return out
Z = df.groupby("node", group_keys=False).apply(rolling_z)
df["zmax"] = Z.max(axis=1).fillna(0)

def persist(flag, k):
    """garde un point s'il appartient à une suite d'au moins k points signalés"""
    s = pd.Series(flag.values); grp = (s != s.shift()).cumsum()
    run = s.groupby(grp).transform("size")
    return ((s & (run >= k)).values)

def with_persist(frame, col, k):
    return frame.groupby("node", group_keys=False)[col].apply(lambda x: pd.Series(persist(x, k), index=x.index))

def prf(y, p):
    tp = int((y & p).sum()); fp = int((~y & p).sum()); fn = int((y & ~p).sum())
    pr = tp / (tp + fp) if tp + fp else 0.0; rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return pr, rc, f1

cal = df[df.day == 0]; test = df[df.day >= 1]

# calibration z-score
best = (0, None)
for thr in [3.5, 4, 5, 6, 8]:
    for k in [1, 3, 5]:
        f = df["zmax"] > thr; f = with_persist(df.assign(f=f), "f", k)
        s = prf(df.is_anomaly[df.day == 0].values, f[df.day == 0].values)[2]
        if s > best[0]: best = (s, (thr, k))
Z_THR, Z_K = best[1]; df["f_zscore"] = with_persist(df.assign(f=df["zmax"] > Z_THR), "f", Z_K)

# --- méthode 3 : Isolation Forest sur valeurs + écarts aux pairs ---
feat = M + [c + "_dev" for c in M]
best = (0, None)
for cont in [0.02, 0.04, 0.06]:
    for k in [1, 3, 5]:
        iso = IsolationForest(n_estimators=200, contamination=cont, random_state=7, n_jobs=-1).fit(df.loc[df.day == 0, feat])
        pred = iso.predict(df[feat]) == -1
        f = with_persist(df.assign(f=pred), "f", k)
        s = prf(df.is_anomaly[df.day == 0].values, f[df.day == 0].values)[2]
        if s > best[0]: best = (s, (cont, k, iso, pred))
cont, K_IF, iso, pred = best[1]
df["if_score"] = -iso.score_samples(df[feat])
df["f_iforest"] = with_persist(df.assign(f=pred), "f", K_IF)

# --- évaluation sur jours 2-3 ---
def episodes(flag_ser, gap=5):
    """regroupe les points signalés d'un noeud en alertes (fusion si écart <= gap min)"""
    idx = np.flatnonzero(flag_ser.values)
    if len(idx) == 0: return []
    eps = []; s = e = idx[0]
    for i in idx[1:]:
        if i - e <= gap + 1: e = i
        else: eps.append((s, e)); s = e = i
    eps.append((s, e)); return eps

def evaluate(col):
    t = df[df.day >= 1]; y = t.is_anomaly.values; p = t[col].values
    pr, rc, f1 = prf(y, p)
    det, delays, per_type = 0, [], {}
    ev_t = inc[inc.start >= df.ts.min() + pd.Timedelta(days=1)]
    for _, e in ev_t.iterrows():
        g = df[(df.node == e.node)]
        win = g[(g.ts >= e.start) & (g.ts <= e.end + pd.Timedelta(minutes=5)) & g[col]]
        ok = len(win) > 0; det += ok; per_type.setdefault(e.type, []).append(ok)
        if ok: delays.append((win.ts.min() - e.start).total_seconds() / 60)
    false_alerts = 0; n_alerts = 0
    for n, g in t.groupby("node"):
        g = g.reset_index(drop=True)
        for s, e in episodes(g[col]):
            n_alerts += 1
            if not g.is_anomaly.iloc[max(0, s - 5):e + 6].any(): false_alerts += 1
    return dict(precision=pr, recall=rc, f1=f1, events=len(ev_t), detected=int(det),
                event_recall=det / len(ev_t), mean_delay=float(np.mean(delays)) if delays else None,
                median_delay=float(np.median(delays)) if delays else None,
                alerts=n_alerts, false_alerts=false_alerts,
                by_type={k: float(np.mean(v)) for k, v in per_type.items()})

res = {m: evaluate(c) for m, c in [("Seuils statiques", "f_static"), ("Z-score glissant", "f_zscore"), ("Isolation Forest", "f_iforest")]}
res["params"] = dict(thresholds=TH, z_thr=Z_THR, z_k=Z_K, if_cont=cont, if_k=K_IF)
res["data"] = dict(rows=len(df), nodes=df.node.nunique(), events=len(inc), test_events=res["Seuils statiques"]["events"])
json.dump(res, open("/home/claude/proj/data/results.json", "w"), indent=1, default=float)
df.to_pickle("/home/claude/proj/data/scored.pkl")
for k, v in res.items():
    if k in ("params", "data"): print(k, v)
    else: print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items() if a != "by_type"}, {a: round(b, 2) for a, b in v["by_type"].items()})

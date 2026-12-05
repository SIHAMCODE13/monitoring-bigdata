"""Exporte les alertes (épisodes) produites par l'Isolation Forest sur les 3 jours, pour chargement dans MongoDB."""
import pandas as pd, numpy as np
df = pd.read_pickle("/home/claude/proj/data/scored.pkl").sort_values(["node", "ts"])
M = ["cpu", "mem", "disk_io", "net", "temp", "gc"]
rows = []
for n, g in df.groupby("node"):
    g = g.reset_index(drop=True); idx = np.flatnonzero(g.f_iforest.values)
    if len(idx) == 0: continue
    eps = []; s = e = idx[0]
    for i in idx[1:]:
        if i - e <= 6: e = i
        else: eps.append((s, e)); s = e = i
    eps.append((s, e))
    for s, e in eps:
        w = g.iloc[s:e + 1]
        dev = {c: float(w[c + "_dev"].abs().mean()) for c in M}
        top = max(dev, key=lambda k: dev[k] / (g[c + "_dev"].std() + 1e-9) if False else dev[k])
        sev = "critical" if (e - s + 1) >= 20 or w.if_score.max() > 0.62 else "warning"
        rows.append(dict(node=n, role=w.role.iloc[0], rack=w.rack.iloc[0], start=w.ts.iloc[0], end=w.ts.iloc[-1], points=len(w),
                         score_max=round(float(w.if_score.max()), 4), main_metric=top, severity=sev,
                         confirmed=bool(w.is_anomaly.any()), status="open"))
a = pd.DataFrame(rows).sort_values("start"); a.to_csv("/home/claude/proj/data/alerts.csv", index=False)
print(len(a), "alertes;", a.severity.value_counts().to_dict(), "confirmées:", int(a.confirmed.sum()))

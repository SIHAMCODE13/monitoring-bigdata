import numpy as np, pandas as pd, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

NAVY, TEAL, ORANGE, GRAY, YEL, RED = "#1F3A5F", "#2A9D8F", "#E76F51", "#8D99AE", "#E9C46A", "#C0392B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#555", "axes.labelcolor": "#333", "xtick.color": "#444", "ytick.color": "#444",
                     "axes.titleweight": "bold", "axes.titlesize": 11, "figure.dpi": 100, "savefig.dpi": 200})
F = "/home/claude/proj/figures/"
df = pd.read_pickle("/home/claude/proj/data/scored.pkl"); inc = pd.read_csv("/home/claude/proj/data/incidents.csv", parse_dates=["start", "end"])
res = json.load(open("/home/claude/proj/data/results.json"))
df["ts"] = pd.to_datetime(df.ts)
LAB = {"cpu_spike": "Pic CPU", "memory_leak": "Fuite mémoire", "disk_saturation": "Saturation disque",
       "network_saturation": "Saturation réseau", "overheat": "Surchauffe", "node_down": "Nœud arrêté"}

# 1 architecture
fig, ax = plt.subplots(figsize=(10, 4.6)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 46)
def box(x, y, w, h, t, c, tc="white", fs=9.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=c, ec="none"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold", linespacing=1.35)
def arr(x1, y1, x2, y2): ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, color="#555", lw=1.4))
box(0.5, 15, 19, 16, "Cluster Hadoop\n/ Spark\n10 nœuds\n(agents)", GRAY)
box(24, 15, 15, 16, "Collecte &\nnormalisation\n(Python)", TEAL)
box(45, 15, 20, 16, "MongoDB\ncollection time series\nmetrics_ts", NAVY)
box(71, 26, 26, 14, "Pipelines d'agrégation\nmoyennes, percentiles,\nfenêtres glissantes", TEAL)
box(71, 6, 26, 14, "Détection d'anomalies\nIsolation Forest\n+ écarts aux pairs", ORANGE)
box(45, 36, 20, 8, "alerts (incidents)", NAVY, fs=9)
for a in [(18.5, 23, 23.5, 23), (39.5, 23, 44.5, 23), (65.5, 27, 70.5, 32), (65.5, 19, 70.5, 13), (55, 31.5, 55, 35.5)]: arr(*a)
arr(70.5, 10, 65.5, 20.5) if False else None
ax.text(50, 3, "Flux : mesure toutes les minutes → stockage → analyse → alertes stockées et consultables", ha="center", fontsize=9, color="#444", style="italic")
fig.tight_layout(); fig.savefig(F + "fig1_architecture.png", bbox_inches="tight"); plt.close()

# 2 heatmap CPU nœud x heure
h = df.assign(h=df.ts.dt.floor("h")).groupby(["node", "h"]).cpu.mean().unstack()
fig, ax = plt.subplots(figsize=(10, 3.8)); im = ax.imshow(h.values, aspect="auto", cmap="YlOrRd", vmin=15, vmax=75)
ax.set_yticks(range(len(h.index))); ax.set_yticklabels(h.index); ax.set_xticks(np.arange(0, 72, 6)); ax.set_xticklabels([f"J{1+i//24} {i%24:02d}h" for i in range(0, 72, 6)], fontsize=8)
cb = fig.colorbar(im, ax=ax, pad=0.015); cb.set_label("CPU moyen (%)"); ax.spines[:].set_visible(False)
ax.set_title("Charge CPU moyenne par nœud et par heure"); fig.tight_layout(); fig.savefig(F + "fig2_heatmap_cpu.png"); plt.close()

# choix d'exemples dans les jours de test
test_inc = inc[inc.start >= df.ts.min() + pd.Timedelta(days=1)]
def ex(kind): return test_inc[test_inc.type == kind].sort_values("duration_min", ascending=False).iloc[0]
def shade(ax, g, color=RED):
    on = g.is_anomaly.values; ts = g.ts.values; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j + 1]: j += 1
            ax.axvspan(ts[i], ts[j], color=color, alpha=0.13, lw=0); i = j
        i += 1
def tl(kind, cols, fname, title, pad=150):
    e = ex(kind); g = df[df.node == e.node]; g = g[(g.ts >= e.start - pd.Timedelta(minutes=pad)) & (g.ts <= e.end + pd.Timedelta(minutes=pad))]
    fig, axs = plt.subplots(len(cols), 1, figsize=(10, 2.0 * len(cols) + 0.9), sharex=True)
    axs = np.atleast_1d(axs)
    for a, (c, lab, colr) in zip(axs, cols):
        shade(a, g); a.plot(g.ts, g[c], color=colr, lw=1.3)
        fl = g[g.f_iforest]; a.scatter(fl.ts, fl[c], s=9, color=NAVY, zorder=3, label="Point signalé (Isolation Forest)")
        a.set_ylabel(lab, fontsize=9)
    axs[0].legend(loc="upper left", fontsize=8, frameon=False)
    axs[0].set_title(f"{title} — {e.node}"); axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); axs[-1].set_xlabel("Heure (zone ombrée = incident réel)")
    fig.tight_layout(); fig.savefig(F + fname); plt.close(); return e
e1 = tl("memory_leak", [("mem", "Mémoire (%)", TEAL), ("gc", "Pause GC (ms)", ORANGE)], "fig3_memory_leak.png", "Fuite mémoire détectée", 180)
e2 = tl("network_saturation", [("net", "Réseau (Mb/s)", TEAL), ("cpu", "CPU (%)", ORANGE)], "fig4_network.png", "Saturation réseau", 120)

# 5 cpu spike vs pairs
e = ex("cpu_spike"); g = df[(df.node == e.node)]; g = g[(g.ts >= e.start - pd.Timedelta(minutes=150)) & (g.ts <= e.end + pd.Timedelta(minutes=150))]
med = df.groupby("ts").cpu.median().reindex(g.ts)
fig, ax = plt.subplots(figsize=(10, 3.2)); shade(ax, g)
ax.plot(g.ts, med.values, color=GRAY, lw=1.4, label="Médiane du cluster"); ax.plot(g.ts, g.cpu, color=TEAL, lw=1.4, label=e.node)
fl = g[g.f_iforest]; ax.scatter(fl.ts, fl.cpu, s=10, color=NAVY, zorder=3, label="Point signalé")
ax.set_ylabel("CPU (%)"); ax.legend(frameon=False, fontsize=8, loc="upper left"); ax.set_title("Pic CPU : écart du nœud par rapport aux autres nœuds")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); fig.tight_layout(); fig.savefig(F + "fig5_cpu_peers.png"); plt.close()

# 6 comparaison méthodes
ms = ["Seuils statiques", "Z-score glissant", "Isolation Forest"]; cols = [GRAY, YEL, NAVY]
fig, ax = plt.subplots(figsize=(8.2, 3.7)); x = np.arange(3); w = 0.26
for i, (k, lab) in enumerate([("precision", "Précision"), ("recall", "Rappel"), ("f1", "F1")]):
    v = [res[m][k] for m in ms]; b = ax.bar(x + (i - 1) * w, v, w, color=[GRAY, TEAL, NAVY][i], label=lab)
    for r, val in zip(b, v): ax.text(r.get_x() + r.get_width() / 2, val + 0.015, f"{val:.2f}", ha="center", fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(ms); ax.set_ylim(0, 1.25); ax.set_ylabel("Score (niveau point)"); ax.legend(frameon=False, ncol=3, loc="upper center")
ax.set_title("Comparaison des méthodes (jours 2 et 3)"); fig.tight_layout(); fig.savefig(F + "fig6_methodes.png"); plt.close()

# 7 alertes
fig, ax = plt.subplots(figsize=(8.2, 3.5)); tot = [res[m]["alerts"] for m in ms]; fa = [res[m]["false_alerts"] for m in ms]
ax.bar(x - 0.18, tot, 0.36, color=NAVY, label="Alertes émises"); ax.bar(x + 0.18, fa, 0.36, color=ORANGE, label="Fausses alertes")
for i in range(3): ax.text(i - 0.18, tot[i] + 4, tot[i], ha="center", fontsize=9); ax.text(i + 0.18, fa[i] + 4, fa[i], ha="center", fontsize=9)
ax.set_xticks(x); ax.set_xticklabels(ms); ax.set_ylabel("Nombre d'alertes"); ax.legend(frameon=False); ax.set_title("Volume d'alertes sur 2 jours")
fig.tight_layout(); fig.savefig(F + "fig7_alertes.png"); plt.close()

# 8 rappel par type
types = list(LAB); M2 = np.array([[res[m]["by_type"].get(t, np.nan) for t in types] for m in ms])
fig, ax = plt.subplots(figsize=(9, 2.9)); im = ax.imshow(M2, cmap="Blues", vmin=0, vmax=1, aspect="auto")
ax.set_xticks(range(6)); ax.set_xticklabels([LAB[t] for t in types], fontsize=8.5); ax.set_yticks(range(3)); ax.set_yticklabels(ms)
for i in range(3):
    for j in range(6): ax.text(j, i, f"{M2[i,j]*100:.0f} %", ha="center", va="center", color="white" if M2[i, j] > 0.55 else "#222", fontsize=9)
ax.spines[:].set_visible(False); ax.set_title("Taux de détection par type d'incident"); fig.tight_layout(); fig.savefig(F + "fig8_types.png"); plt.close()

# 9 incidents par nœud
c = inc.groupby(["node", "type"]).size().unstack(fill_value=0)[types]
fig, ax = plt.subplots(figsize=(9, 3.3)); bot = np.zeros(len(c)); pal = [ORANGE, TEAL, NAVY, YEL, RED, GRAY]
for t, col in zip(types, pal): ax.bar(c.index, c[t], bottom=bot, color=col, label=LAB[t]); bot += c[t].values
ax.set_ylabel("Incidents injectés"); ax.set_ylim(0, 10.5); ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center"); ax.tick_params(axis="x", labelsize=8)
ax.set_title("Répartition des incidents par nœud et par type"); fig.tight_layout(); fig.savefig(F + "fig9_incidents.png"); plt.close()

# agrégations équivalentes aux pipelines Mongo
agg = {}
hr = df.assign(h=df.ts.dt.floor("h")).groupby("h").agg(cpu=("cpu", "mean"), mem=("mem", "mean"), net=("net", "mean"))
agg["cluster_peak_hour"] = str(hr.cpu.idxmax()); agg["cluster_peak_cpu"] = float(hr.cpu.max()); agg["cluster_min_cpu"] = float(hr.cpu.min())
agg["p95_cpu"] = float(df.cpu.quantile(.95)); agg["p99_cpu"] = float(df.cpu.quantile(.99))
agg["flag_by_node"] = df[df.day >= 1].groupby("node").f_iforest.sum().sort_values(ascending=False).head(5).to_dict()
agg["inc_by_node_top"] = inc.node.value_counts().head(3).to_dict()
agg["avg_cpu_all"] = float(df.cpu.mean()); agg["avg_mem_all"] = float(df.mem.mean())
agg["mean_dur"] = inc.groupby("type").duration_min.mean().round(1).to_dict()
agg["examples"] = {"mem_leak": [e1.node, str(e1.start), int(e1.duration_min)], "net": [e2.node, str(e2.start), int(e2.duration_min)], "cpu": [e.node, str(e.start), int(e.duration_min)]}
json.dump(agg, open("/home/claude/proj/data/agg.json", "w"), indent=1)
print(json.dumps(agg, indent=1))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image
NAVY, TEAL, ORANGE, GRAY = "#1F3A5F", "#2A9D8F", "#E76F51", "#8D99AE"
plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.dpi": 200})
fig, ax = plt.subplots(figsize=(10, 3.9)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 39)
def box(x, y, w, h, t, c, fs=9.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=c, ec="none"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", color="white", fontsize=fs, fontweight="bold", linespacing=1.35)
def arr(x1, y1, x2, y2): ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, color="#555", lw=1.4))
box(0.5, 14, 19, 14, "data/scored.csv\nmesures simulées\n+ score Isolation Forest", GRAY)
box(25, 14, 18, 14, "Exporteur\nPython, /metrics\n1 min simulée / 5 s", TEAL)
box(49, 14, 20, 14, "Prometheus\ncollecte toutes\nles 5 secondes", NAVY)
box(75, 14, 24, 14, "Grafana\ntableau de bord\n(11 panneaux)", ORANGE)
box(49, 0.5, 20, 8, "Règles d'alerte", NAVY, fs=9)
for a in [(19.9, 21, 24.5, 21), (43.4, 21, 48.5, 21), (69.4, 21, 74.5, 21), (59, 13.5, 59, 9.6)]: arr(*a)
ax.text(71, 4.5, "6 seuils fixes et 1 règle Isolation Forest", ha="left", va="center", fontsize=8.8, color="#444", style="italic")
ax.text(50, 36.5, "Déploiement : trois conteneurs lancés par Docker Compose", ha="center", fontsize=9.5, color="#444", style="italic")
fig.tight_layout(); fig.savefig("/home/claude/proj/figures/fig10_supervision.png", bbox_inches="tight"); plt.close()
im = Image.open("/home/claude/proj/figures/fig10_supervision.png").convert("RGB"); im.save("/home/claude/proj/figures/fig10_supervision.png"); print(im.size)

# Pile Prometheus + Grafana

Cette pile ajoute au projet une vraie chaîne de supervision : un exporteur expose les métriques,
Prometheus les collecte toutes les 5 secondes et évalue des règles d'alerte, Grafana les affiche.

    exporter (rejeu de data/scored.csv)  ->  Prometheus (:9090)  ->  Grafana (:3000)

Les mesures sont toujours **simulées** : l'exporteur rejoue `data/scored.csv`, qui contient les mêmes
3 jours de métriques que la collection `metrics_ts` de MongoDB, avec en plus le score et le drapeau de
l'Isolation Forest calculés par `detect.py`. Une minute simulée s'écoule toutes les 5 secondes réelles.
Dans cette version, l'exporteur lit le fichier CSV et non MongoDB ; MongoDB reste le lieu de stockage
et d'analyse (pipelines, alertes), Prometheus et Grafana servent à la supervision en direct.

## Lancer

Docker Desktop doit être démarré. Depuis ce dossier :

    docker compose up -d

- Prometheus : http://localhost:9090 (menu Status > Targets : la cible `cluster-simule` doit être UP ; menu Alerts : les règles)
- Grafana : http://localhost:3000 (identifiant `admin`, mot de passe `admin` ; vous pouvez ignorer la demande de changement).
  Le tableau de bord « Monitoring du cluster » s'ouvre directement.

Le rejeu démarre à 05:00 du premier jour. Il faut attendre quelques minutes réelles avant de voir les premières
alertes ; les premiers nœuds en alerte apparaissent vers la minute simulée 340 à 480.

Arrêter : `docker compose down`.

## Les règles d'alerte (`prometheus/rules.yml`)

- `detector=static` : six seuils fixes, les mêmes que la méthode 1 de `detect.py` (CPU 85 %, mémoire 85 %,
  disque 200 Mo/s, réseau 700 Mb/s, température 75 °C, pause GC 200 ms).
- `detector=iforest` : alerte quand l'Isolation Forest a signalé le nœud dans les 4 dernières minutes simulées.

Le tableau de bord affiche côte à côte le nombre de nœuds signalés par chaque approche, ce qui illustre
la comparaison du rapport : les seuils fixes ratent des incidents que l'Isolation Forest voit.

## Fichiers

- `exporter/exporter.py` : exporteur Prometheus (bibliothèque standard Python uniquement)
- `prometheus/prometheus.yml`, `prometheus/rules.yml` : collecte et règles
- `grafana/provisioning/` : source de données et chargement automatique du tableau de bord
- `grafana/dashboards/cluster.json` : le tableau de bord (11 panneaux)

## En cas de problème

- Port déjà utilisé (3000, 9090 ou 9108) : fermez le programme concerné ou changez le port à gauche de `:` dans `docker-compose.yml`.
- Cible `cluster-simule` DOWN : regardez `docker compose logs exporter` ; le fichier `../data/scored.csv` doit exister.
- Grafana vide : attendez 10 à 15 secondes puis réglez la période sur « Last 15 minutes ».

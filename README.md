# Monitoring intelligent d'un cluster Big Data

Projet du module Big Data (MongoDB), ENSA Fès, 2026-2027.

## Contenu
- `src/` : génération des données simulées, détection d'anomalies, évaluation, figures
- `mongo/` : chargement dans MongoDB (time series), pipelines d'agrégation, service de monitoring
- `data/` : métriques, incidents étiquetés, alertes, résultats
- `figures/` : graphiques utilisés dans le rapport
- `monitoring/` : pile Prometheus + Grafana (Docker Compose, exporteur, règles d'alerte, tableau de bord)
- `dashboard.html` : tableau de bord autonome qui rejoue les données (sans Docker), généré par `src/make_dashboard.py`
- `captures/` : captures d'écran du rapport

## Exécution
    docker run -d --name mongo7 -p 27017:27017 mongo:8
    pip install pandas numpy scikit-learn matplotlib pymongo
    cd src && python generate_data.py && python detect.py && python export_alerts.py && python figures.py
    cd ../mongo && python load_mongo.py mongodb://localhost:27017 && mongosh pipelines.js


## Supervision (Prometheus et Grafana)
    cd monitoring && docker compose up -d
Prometheus : http://localhost:9090, Grafana : http://localhost:3000 (admin / admin). L'exporteur rejoue `data/scored.csv`.

Les scripts s'exécutent depuis leur propre dossier. Cibles : Python 3.10+, MongoDB 7.0.

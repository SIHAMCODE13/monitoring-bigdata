 
# 🔍 Monitoring intelligent d’un cluster Big Data Hadoop / Spark

### Détection intelligente des anomalies, analyse des performances et supervision d'un environnement distribué

<p align="center">
  <strong>Python · Hadoop · Apache Spark · MongoDB · Machine Learning · Prometheus · Grafana · Docker</strong>
</p>

## 📌 Présentation du projet

Ce projet consiste à concevoir une solution de **monitoring intelligent d'un cluster Big Data inspiré des environnements Hadoop et Apache Spark**, afin de détecter automatiquement les comportements anormaux des nœuds à partir de leurs métriques de performance.

Dans un environnement distribué, Hadoop et Spark permettent de traiter des volumes importants de données en répartissant les calculs sur plusieurs machines. Cette architecture nécessite une surveillance continue des ressources utilisées par les différents nœuds : processeur, mémoire, disque, réseau et température.

Les méthodes classiques basées uniquement sur des seuils fixes peuvent générer de fausses alertes ou ne pas détecter certains comportements inhabituels.

Pour répondre à cette problématique, nous avons développé une solution combinant des méthodes statistiques, du Machine Learning, le stockage temporel avec MongoDB et la supervision avec Prometheus et Grafana.

Le projet repose sur un cluster simulé de **10 nœuds : 1 Master et 9 Workers**, observé sur une période de trois jours.

## 🎯 Objectifs

- Simuler un environnement de cluster distribué inspiré de Hadoop et Apache Spark.
- Générer et analyser les métriques de performance des différents nœuds.
- Simuler plusieurs types d'incidents pour tester la détection.
- Détecter les anomalies avec des méthodes statistiques et du Machine Learning.
- Comparer le comportement de chaque nœud à celui du cluster.
- Stocker les métriques, incidents et alertes dans MongoDB.
- Exploiter les données avec des pipelines d'agrégation.
- Superviser les performances avec Prometheus et Grafana.

## 🏗️ Architecture globale

Le projet est organisé autour de deux chaînes complémentaires : une chaîne d'analyse et de stockage, et une chaîne de supervision.

```mermaid
flowchart TD
    A["Cluster Big Data simulé<br/>Hadoop / Spark<br/>1 Master + 9 Workers"]
    A --> B["Génération des métriques<br/>et simulation des incidents"]
    B --> C["Moteur de détection Python"]
    C --> D["Seuils statiques"]
    C --> E["Rolling Z-Score"]
    C --> F["Isolation Forest"]
    D --> G["Scores et résultats"]
    E --> G
    F --> G
    G --> H["Export des alertes"]
    H --> I["MongoDB<br/>Métriques, incidents, alertes"]
    I --> J["Pipelines d'agrégation"]
    G --> K["Exporter Python"]
    K --> L["Prometheus"]
    L --> M["Grafana"]
```

## 🧠 1. Moteur de détection des anomalies

Le moteur de détection repose sur trois méthodes complémentaires.

### 1.1 Seuils statiques

Cette méthode compare les valeurs des métriques à des limites prédéfinies.

Exemple : lorsqu'une utilisation CPU dépasse un seuil défini, une anomalie potentielle est signalée.

Formule générale :

\[
A(X)=
\begin{cases}
1 & \text{si } X > S\\
0 & \text{sinon}
\end{cases}
\]

Avec :
- \(X\) : valeur observée.
- \(S\) : seuil prédéfini.
- \(A(X)=1\) : anomalie détectée.

**Limite :** les seuils fixes ne prennent pas toujours en compte le comportement habituel de chaque nœud.

### 1.2 Écart par rapport à la médiane du cluster

Cette méthode compare une métrique d'un nœud avec la médiane des autres nœuds au même instant.

La médiane du cluster est calculée par :

\[
M_t = \operatorname{Médiane}(X_{1,t},X_{2,t},\ldots,X_{n,t})
\]

L'écart d'un nœud par rapport à cette médiane est :

\[
D_{i,t}=X_{i,t}-M_t
\]

Avec :
- \(X_{i,t}\) : valeur de la métrique du nœud \(i\) à l'instant \(t\).
- \(M_t\) : médiane de cette métrique pour le cluster au même instant.
- \(D_{i,t}\) : écart du nœud par rapport au comportement collectif.

Cette comparaison permet d'identifier un nœud qui présente un comportement inhabituel par rapport aux autres, même si sa valeur reste acceptable selon un seuil classique.

### 1.3 Rolling Z-Score

Le Rolling Z-Score compare la valeur actuelle d'une métrique à l'historique récent du même nœud.

Sa formule est :

\[
\boxed{Z_t=\frac{X_t-\mu_t}{\sigma_t}}
\]

Avec :
- \(X_t\) : valeur actuelle.
- \(\mu_t\) : moyenne des valeurs précédentes dans la fenêtre glissante.
- \(\sigma_t\) : écart-type de ces valeurs.
- \(Z_t\) : score indiquant à quel point la valeur actuelle s'écarte de son comportement habituel.

Un Z-Score fortement positif ou négatif peut indiquer une anomalie.

**Différence importante :** le Z-Score compare un nœud à son propre historique, tandis que l'écart à la médiane compare ce nœud aux autres nœuds du cluster au même instant.

### 1.4 Isolation Forest

Isolation Forest est un algorithme de Machine Learning non supervisé qui détecte les observations atypiques.

Il construit des arbres de décision aléatoires pour isoler les observations. Les points anormaux sont généralement isolés avec moins de divisions que les points habituels.

Le score d'anomalie repose notamment sur la longueur moyenne du chemin d'isolation :

\[
\boxed{s(x,n)=2^{-\frac{E(h(x))}{c(n)}}}
\]

Avec :
- \(x\) : observation analysée.
- \(h(x)\) : longueur du chemin nécessaire pour isoler cette observation.
- \(E(h(x))\) : longueur moyenne des chemins dans les arbres.
- \(c(n)\) : longueur moyenne de référence pour un échantillon de taille \(n\).

Interprétation :
- Un score proche de 1 indique une observation potentiellement anormale.
- Un score proche de 0,5 correspond généralement à une observation normale.
- Un score inférieur à 0,5 indique généralement une observation normale.

Le modèle exploite 12 caractéristiques :
- Six métriques originales : CPU, mémoire, disque I/O, réseau, température et Garbage Collection.
- Six caractéristiques représentant les écarts par rapport à la médiane du cluster.

**Configuration principale :**
- 200 arbres.
- Entraînement et calibration sur le premier jour.
- Évaluation sur les deuxième et troisième jours.

Les étiquettes des incidents ne sont pas utilisées comme cibles directes pour construire les arbres, mais interviennent dans la calibration de certains paramètres et dans l'évaluation des performances.

### 1.5 Comparaison des méthodes

| Méthode | Principe |
|---|---|
| Seuils statiques | Comparaison avec une limite prédéfinie |
| Écart à la médiane | Comparaison avec les autres nœuds |
| Rolling Z-Score | Comparaison avec l'historique du même nœud |
| Isolation Forest | Détection de comportements atypiques multivariés |

## 🗄️ 2. Stockage et analyse avec MongoDB

MongoDB permet de stocker les métriques temporelles, les incidents et les alertes.

**Base de données :** `bigdata_monitoring`

| Collection | Description |
|---|---|
| `metrics_ts` | Métriques temporelles des nœuds |
| `incidents` | Incidents injectés dans la simulation |
| `alerts` | Alertes générées par le système |

La collection `metrics_ts` utilise une **Time Series Collection**, optimisée pour le stockage et l'analyse des séries temporelles.

### Pipelines d'agrégation

Sept pipelines MongoDB ont été développés :

1. Calcul des moyennes des métriques par nœud et par heure.
2. Calcul des percentiles du CPU.
3. Calcul des moyennes glissantes.
4. Analyse des écarts entre les nœuds.
5. Comptage des alertes par nœud et par niveau de gravité.
6. Calcul du taux de confirmation des alertes.
7. Analyse de la durée des incidents par type.

## 📊 3. Supervision avec Prometheus et Grafana

Une chaîne complémentaire permet de visualiser les métriques et les alertes.

**Fonctionnement :**

1. L'Exporter Python lit les données pré-calculées du fichier `scored.csv`.
2. Il expose les métriques au format Prometheus sur le port `9108`.
3. Prometheus collecte régulièrement ces métriques.
4. Grafana utilise Prometheus comme source de données pour afficher les tableaux de bord.

La simulation accélère le temps : **5 secondes réelles correspondent à 1 minute simulée**.

**Accès aux services en local :**

| Service | Adresse |
|---|---|
| Exporter | `http://localhost:9108/metrics` |
| Prometheus | `http://localhost:9090` |
| Grafana | `http://localhost:3000` |

*Remarque : dans la configuration par défaut, Prometheus collecte les métriques exposées par l'Exporter à partir de `scored.csv`. Il ne lit pas directement les données MongoDB.*

## 📁 4. Structure du projet

```text
projet_monitoring_bigdata/
│
├── data/
│   ├── metrics.csv
│   ├── incidents.csv
│   ├── scored.csv
│   ├── scored.pkl
│   ├── results.json
│   └── alerts.csv
│
├── src/
│   ├── generate_data.py
│   ├── detect.py
│   └── export_alerts.py
│
├── mongo/
│   ├── load_mongo.py
│   └── pipelines.js
│
├── monitoring/
│   ├── exporter/
│   │   └── exporter.py
│   └── docker-compose.yml
│
└── README.md
```

## ⚙️ 5. Technologies utilisées

| Domaine | Technologies |
|---|---|
| Écosystème Big Data | Hadoop, Apache Spark |
| Langage | Python |
| Machine Learning | Scikit-learn, Isolation Forest |
| Analyse de données | Pandas, NumPy |
| Base de données | MongoDB |
| Analyse des données | MongoDB Aggregation Pipeline |
| Supervision | Prometheus |
| Visualisation | Grafana |
| Conteneurisation | Docker, Docker Compose |
| Formats de données | CSV, JSON, BSON |

## 🚀 6. Déroulement général

1. Simulation d'un cluster Big Data inspiré de Hadoop et Spark.
2. Génération des métriques et des incidents.
3. Préparation et analyse des données.
4. Application des méthodes de détection.
5. Calcul des scores et génération des résultats.
6. Export des alertes.
7. Chargement des données dans MongoDB.
8. Exécution des pipelines d'agrégation.
9. Lancement de la supervision avec Prometheus et Grafana.

## 📈 7. Apports du projet

- Mise en pratique des concepts d'un environnement distribué Hadoop / Spark.
- Exploitation des séries temporelles avec MongoDB.
- Détection d'anomalies par des méthodes statistiques et du Machine Learning.
- Analyse comparative du comportement des nœuds.
- Conception de pipelines d'agrégation.
- Intégration d'une chaîne de supervision avec Prometheus et Grafana.
- Automatisation de l'environnement avec Docker Compose.



## 👩‍💻 Auteure

**Siham Talbi **

École Nationale des Sciences Appliquées de Fès (ENSA Fès)

Projet réalisé dans le cadre du module Big Data.

---

<p align="center">
  <strong>Hadoop · Apache Spark · MongoDB · Machine Learning · Intelligent Monitoring</strong>
</p>

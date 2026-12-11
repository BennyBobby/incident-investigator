# incident-investigator

Un système qui détecte des anomalies dans un flux d'événements e-commerce et les fait enquêter par une équipe d'agents IA.


## Architecture

```
producer → Kafka (orders, payments, clicks) → consumer → Postgres (schéma raw)
        → dbt (staging, marts, métriques par minute) → detector → Kafka (alerts)
        → agents (orchestrateur, triage, enquêteurs données et infra, rédacteur, critique) → rapport
```

| Dossier | Rôle |
|---|---|
| `producer/` | Simulateur d'événements avec injection de pannes (pic d'échecs, schema drift, retard) |
| `consumer/` | Lit Kafka et écrit dans Postgres |
| `dbt/` | Staging, marts, métriques, tests et docs |
| `detector/` | Détecte les anomalies et publie dans le topic `alerts` |
| `agents/` | Équipe d'agents LangGraph, traces Langfuse |
| `eval/` | Pannes connues et mesure de la bonne cause trouvée |
| `infra/` | Terraform et Kubernetes (kind en local, GKE ensuite, Kafka via Strimzi) |

## Prérequis

- [uv](https://docs.astral.sh/uv/)
- Docker avec Docker Compose

## Démarrage

```bash
cp .env.example .env     # puis adapter les valeurs
uv sync                  # installe les dépendances Python
docker compose up -d     # Kafka, topics (orders, payments, clicks, alerts), Postgres
```

Pour arrêter : `docker compose down` (ajouter `-v` supprime aussi les données).

## Utilisation

### Simulateur d'événements

Envoie des commandes, paiements et clics dans Kafka. Exemple avec une panne de paiements de 5 s à 15 s :

```bash
uv run python -m producer.main --rate 5 --duration 20 --fault payment_failures:5:10
```

Pannes disponibles : `payment_failures`, `schema_drift`, `late_events` (format `type:début_s:durée_s`). L'option `--fault` peut être répétée.

### Consumer

Recopie les messages Kafka dans Postgres (schéma `raw`, une table par topic) :

```bash
uv run --env-file .env python -m consumer.main
```

Le consumer tourne en continu (arrêt avec `Ctrl+C`). Il peut être relancé sans créer de doublons.

### Détecteur

Lit les métriques par minute (`analytics.metrics_*`), applique des règles à seuils fixes et publie
une alerte JSON dans le topic `alerts` :

```bash
uv run --env-file .env python -m detector.main --interval 10   # --once : un seul cycle
```

Les métriques sont des tables : elles ne bougent que si dbt tourne. En local, relancez-le en boucle :

```bash
while true; do uv run --env-file .env dbt run --select marts; sleep 20; done
```

| Règle | Se déclenche si | Panne détectée |
|---|---|---|
| `payment_failure_rate_high` | taux d'échec > 15 % (`warning`) ou > 30 % (`critical`), sur au moins 10 paiements | `payment_failures` |
| `payment_schema_drift` | au moins un paiement au format `amount_cents` | `schema_drift` |
| `ingestion_lag_high` | retard d'ingestion max > 120 s (`warning`) ou > 600 s (`critical`) | `late_events`, consumer à l'arrêt |
| `order_volume_drop` | commandes < 30 % de la médiane des 10 minutes précédentes (référence d'au moins 5 par minute) | chute de trafic |

Seules les minutes terminées sont évaluées. Une alerte n'est publiée qu'à l'ouverture d'un incident :
elle n'est pas répétée tant que la règle reste déclenchée. Les seuils sont dans `detector/rules.py`.

Pour lire les alertes publiées :

```bash
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server kafka:19092 --topic alerts --from-beginning
```

## Développement

```bash
uv run pytest                                  # tests unitaires
uv run --env-file .env pytest -m integration   # tests nécessitant Postgres (docker compose up -d)
uv run ruff check .                            # lint
uv run ruff format .                           # format
```

### Transformations dbt

Construit les couches `staging` (vues `analytics.stg_*`, données `raw` nettoyées et typées)
et `marts` (tables `analytics.metrics_*`, métriques par minute) :

```bash
uv run --env-file .env dbt run     # construit les modèles
uv run --env-file .env dbt test    # vérifie la qualité des données
uv run --env-file .env dbt build   # run + test, dans l'ordre des dépendances
```

Le projet dbt est dans `dbt/`, la connexion lit les variables du `.env`.

#### Métriques par minute

Chaque métrique contient une ligne par minute, y compris les minutes sans événement
(compteurs à 0, taux et retards à `NULL`), pour qu'une chute de trafic reste visible.

| Modèle | Contenu | Panne qu'il révèle |
|---|---|---|
| `metrics_orders_per_minute` | commandes et chiffre d'affaires | chute ou pic de volume |
| `metrics_payments_per_minute` | paiements, échecs, taux d'échec, paiements en schema drift | pic d'échecs, schema drift |
| `metrics_ingestion_lag_per_minute` | retard moyen et maximal entre `event_time` et `ingested_at` (par minute d'ingestion) | événements en retard, consumer à l'arrêt |

#### Documentation

```bash
uv run --env-file .env dbt docs generate
uv run --env-file .env dbt docs serve --port 8080   # http://localhost:8080
```

Le site contient les descriptions des colonnes, les tests et le graphe de dépendances.
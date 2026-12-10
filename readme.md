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

## Développement

```bash
uv run pytest                                  # tests unitaires
uv run --env-file .env pytest -m integration   # tests nécessitant Postgres (docker compose up -d)
uv run ruff check .                            # lint
uv run ruff format .                           # format
```

### Transformations dbt

Construit les vues de la couche staging (`analytics.stg_*`) à partir des tables `raw` :

```bash
uv run --env-file .env dbt run     # construit les modèles
uv run --env-file .env dbt test    # vérifie la qualité des données
```

Le projet dbt est dans `dbt/`, la connexion lit les variables du `.env`.
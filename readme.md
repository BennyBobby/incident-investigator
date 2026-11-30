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

## Développement

```bash
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
```

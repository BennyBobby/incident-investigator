CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.orders (
    kafka_partition integer     NOT NULL,
    kafka_offset    bigint      NOT NULL,
    payload         jsonb       NOT NULL,
    ingested_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (kafka_partition, kafka_offset)
);

CREATE TABLE IF NOT EXISTS raw.payments (
    kafka_partition integer     NOT NULL,
    kafka_offset    bigint      NOT NULL,
    payload         jsonb       NOT NULL,
    ingested_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (kafka_partition, kafka_offset)
);

CREATE TABLE IF NOT EXISTS raw.clicks (
    kafka_partition integer     NOT NULL,
    kafka_offset    bigint      NOT NULL,
    payload         jsonb       NOT NULL,
    ingested_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (kafka_partition, kafka_offset)
);
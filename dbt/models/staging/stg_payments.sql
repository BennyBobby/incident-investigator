with source as (

    select * from {{ source('raw', 'payments') }}

),

renamed as (

    select
        payload->>'payment_id'                              as payment_id,
        payload->>'order_id'                                as order_id,
        payload->>'status'                                  as status,
        coalesce(
            (payload->>'amount')::numeric,
            (payload->>'amount_cents')::numeric / 100
        )::numeric(10, 2)                                   as amount,
        (payload->>'amount_cents') is not null              as has_schema_drift,
        (payload->>'event_time')::timestamptz               as event_time,
        kafka_partition,
        kafka_offset,
        ingested_at
    from source

)

select * from renamed
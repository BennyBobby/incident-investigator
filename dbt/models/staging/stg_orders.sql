with source as (

    select * from {{ source('raw', 'orders') }}

),

renamed as (

    select
        payload->>'order_id'                   as order_id,
        payload->>'user_id'                    as user_id,
        (payload->>'amount')::numeric(10, 2)   as amount,
        (payload->>'event_time')::timestamptz  as event_time,
        kafka_partition,
        kafka_off set,
        ingested_at
    from source

)

select * from renamed
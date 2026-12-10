with source as (

    select * from {{ source('raw', 'clicks') }}

),

renamed as (

    select
        payload->>'click_id'                   as click_id,
        payload->>'user_id'                    as user_id,
        payload->>'page'                       as page,
        (payload->>'event_time')::timestamptz  as event_time,
        kafka_partition,
        kafka_offset,
        ingested_at
    from source

)

select * from renamed
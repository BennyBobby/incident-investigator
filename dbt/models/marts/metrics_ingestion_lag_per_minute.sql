with events as (

    select event_time, ingested_at from {{ ref('stg_orders') }}
    union all
    select event_time, ingested_at from {{ ref('stg_payments') }}
    union all
    select event_time, ingested_at from {{ ref('stg_clicks') }}

),

lags as (

    select
        date_trunc('minute', ingested_at)                    as minute,
        extract(epoch from (ingested_at - event_time))       as lag_seconds
    from events

),

per_minute as (

    select
        minute,
        count(*)                       as event_count,
        round(avg(lag_seconds)::numeric, 2) as avg_lag_seconds,
        round(max(lag_seconds)::numeric, 2) as max_lag_seconds
    from lags
    group by 1

),

bounds as (

    select
        min(minute) as first_minute,
        max(minute) as last_minute
    from per_minute

),

minutes as (

    select generate_series(
        first_minute,
        greatest(last_minute, date_trunc('minute', now())),
        interval '1 minute'
    ) as minute
    from bounds

)

select
    minutes.minute,
    coalesce(per_minute.event_count, 0) as event_count,
    per_minute.avg_lag_seconds,
    per_minute.max_lag_seconds
from minutes
left join per_minute using (minute)
order by minutes.minute 
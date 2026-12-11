with payments as (

    select
        date_trunc('minute', event_time)                   as minute,
        count(*)                                           as payment_count,
        count(*) filter (where status = 'failed')          as failed_count,
        count(*) filter (where has_schema_drift)           as schema_drift_count
    from {{ ref('stg_payments') }}
    group by 1

),

bounds as (

    select
        min(minute) as first_minute,
        max(minute) as last_minute
    from payments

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
    coalesce(payments.payment_count, 0)       as payment_count,
    coalesce(payments.failed_count, 0)        as failed_count,
    coalesce(payments.schema_drift_count, 0)  as schema_drift_count,
    round(
        coalesce(payments.failed_count, 0)::numeric
        / nullif(payments.payment_count, 0),
        4
    )                                         as failure_rate
from minutes
left join payments using (minute)
order by minutes.minute
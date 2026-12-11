with orders as (

    select
        date_trunc('minute', event_time) as minute,
        count(*)                         as order_count,
        sum(amount)                      as revenue
    from {{ ref('stg_orders') }}
    group by 1

),

bounds as (

    select
        min(minute) as first_minute,
        max(minute) as last_minute
    from orders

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
    coalesce(orders.order_count, 0) as order_count,
    coalesce(orders.revenue, 0)     as revenue
from minutes
left join orders using (minute)
order by minutes.minute 
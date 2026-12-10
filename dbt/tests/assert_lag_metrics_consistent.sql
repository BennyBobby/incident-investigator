select *
from {{ ref('metrics_ingestion_lag_per_minute') }}
where avg_lag_seconds > max_lag_seconds
   or (event_count = 0 and avg_lag_seconds is not null)
   or (event_count > 0 and avg_lag_seconds is null)
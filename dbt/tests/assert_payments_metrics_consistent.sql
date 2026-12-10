-- Renvoie les minutes incohérentes : le test échoue s'il y a au moins une ligne.
select *
from {{ ref('metrics_payments_per_minute') }}
where failed_count > payment_count
   or schema_drift_count > payment_count
   or failure_rate < 0
   or failure_rate > 1
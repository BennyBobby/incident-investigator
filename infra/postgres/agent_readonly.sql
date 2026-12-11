-- Rôle en lecture seule pour les agents. Idempotent : peut être relancé sans danger.
-- Variables psql attendues : agent (nom du rôle), pw (mot de passe), db (base).

SELECT format('CREATE ROLE %I LOGIN', :'agent')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'agent')
\gexec

ALTER ROLE :"agent" PASSWORD :'pw';
ALTER ROLE :"agent" SET default_transaction_read_only = on;
ALTER ROLE :"agent" SET statement_timeout = '5s';

GRANT CONNECT ON DATABASE :"db" TO :"agent";
GRANT USAGE ON SCHEMA raw, analytics TO :"agent";
GRANT SELECT ON ALL TABLES IN SCHEMA raw, analytics TO :"agent";
ALTER DEFAULT PRIVILEGES IN SCHEMA raw, analytics GRANT SELECT ON TABLES TO :"agent";  
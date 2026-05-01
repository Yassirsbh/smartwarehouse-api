-- Crea database di test se non esiste
SELECT 'CREATE DATABASE smartwarehouse_test OWNER smartwh'
WHERE NOT EXISTS (
    SELECT FROM pg_database WHERE datname = 'smartwarehouse_test'
)\gexec

-- ============================================================
-- Row-Level Security PostgreSQL — AtelierPro
-- ============================================================
-- OPTIONNEL : l'isolation applicative (TenantManager + middleware)
-- est opérationnelle et testée. Ce script ajoute une 2e ligne de défense.
--
-- PRÉREQUIS :
--   1. Le rôle atelierpro_user doit être OWNER des tables.
--   2. Le middleware doit exécuter SET LOCAL app.tenant_id = '<uuid>'
--      au début de chaque requête (modification à faire manuellement).
--
-- EXÉCUTION : psql -U atelierpro_user -d atelierpro_prod -f rls_postgresql.sql
-- ============================================================

-- Tableaux concernés (à étendre si de nouveaux modèles tenant-aware apparaissent)
DO $$
DECLARE
    tbl text;
    tables text[] := ARRAY[
        'clients_client',
        'measurements_garmenttype',
        'measurements_measurement',
        'orders_order',
        'orders_orderitem',
        'payments_payment',
        'payments_expense',
        'production_productionstage',
        'production_productionprogress',
        'employees_employee',
        'inventory_supplier',
        'inventory_stockitem',
        'inventory_stockmovement',
        'notifications_notification'
    ];
BEGIN
    FOREACH tbl IN ARRAY tables LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY;', tbl);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY;', tbl);
        EXECUTE format(
            'DROP POLICY IF EXISTS tenant_isolation ON %I;', tbl
        );
        EXECUTE format(
            'CREATE POLICY tenant_isolation ON %I '
            'USING (tenant_id = NULLIF(current_setting(''app.tenant_id'', true), '''')::uuid);',
            tbl
        );
        RAISE NOTICE 'RLS activée sur %', tbl;
    END LOOP;
END $$;

-- Pour désactiver :
-- ALTER TABLE <table> DISABLE ROW LEVEL SECURITY;
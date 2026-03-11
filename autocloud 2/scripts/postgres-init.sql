-- Platform database initialization
-- Row-Level Security policies enforce tenant isolation

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Enable RLS on tenant-scoped tables (enforced after Alembic creates tables)
-- ALTER TABLE landing_zones ENABLE ROW LEVEL SECURITY;
-- CREATE POLICY tenant_isolation ON landing_zones
--   USING (tenant_id = current_setting('app.current_tenant_id')::uuid);

-- AutoCloud Database Initialization
-- Creates extensions and seeds the default admin account

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Seed data is inserted after Alembic/SQLAlchemy creates tables.
-- We use a DO block so it runs safely after table creation.

CREATE OR REPLACE FUNCTION seed_default_data() RETURNS void AS $$
DECLARE
  v_tenant_id UUID;
  v_user_id   UUID;
  v_role_id   UUID;
BEGIN
  -- Only seed if tenants table is empty
  IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name='tenants') THEN
    IF NOT EXISTS (SELECT 1 FROM tenants WHERE slug = 'default') THEN

      -- Create default tenant
      INSERT INTO tenants (id, name, slug, plan, status, compliance_frameworks, metadata, created_at, updated_at)
      VALUES (
        uuid_generate_v4(), 'AutoCloud Demo', 'default', 'enterprise', 'active',
        ARRAY['CIS_AWS_1.5','NIST_800_53','SOC2'],
        '{}', NOW(), NOW()
      ) RETURNING id INTO v_tenant_id;

      -- Create platform_admin role
      INSERT INTO roles (id, tenant_id, name, description, permissions, is_system_role, created_at, updated_at)
      VALUES (
        uuid_generate_v4(), v_tenant_id, 'platform_admin',
        'Platform Administrator — full access',
        '["lz:create","lz:read","lz:delete","compliance:read","ipam:read","ipam:write"]'::jsonb,
        true, NOW(), NOW()
      ) RETURNING id INTO v_role_id;

      -- Create default admin user
      -- Password: Admin@AutoCloud123! (bcrypt hash)
      INSERT INTO users (
        id, tenant_id, email, hashed_password, full_name, status,
        mfa_enabled, failed_login_count, created_at, updated_at
      ) VALUES (
        uuid_generate_v4(), v_tenant_id,
        'admin@autocloud.local',
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/SFM/0EG',
        'AutoCloud Admin', 'active',
        false, 0, NOW(), NOW()
      ) RETURNING id INTO v_user_id;

      -- Assign platform_admin role
      INSERT INTO user_roles (id, user_id, role_id, created_at, updated_at)
      VALUES (uuid_generate_v4(), v_user_id, v_role_id, NOW(), NOW());

    END IF;
  END IF;
END;
$$ LANGUAGE plpgsql;

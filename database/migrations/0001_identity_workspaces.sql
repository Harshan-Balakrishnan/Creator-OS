BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS app;
CREATE TABLE app.users (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 email TEXT NOT NULL UNIQUE,
 display_name TEXT,
 password_hash TEXT,
 status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','pending_deletion')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE app.organisations (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name TEXT NOT NULL CHECK (length(trim(name)) > 0),
 organisation_type TEXT NOT NULL CHECK (organisation_type IN ('individual','business','agency')),
 created_by UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE app.workspaces (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 organisation_id UUID NOT NULL REFERENCES app.organisations(id) ON DELETE RESTRICT,
 name TEXT NOT NULL CHECK (length(trim(name)) > 0),
 workspace_type TEXT NOT NULL CHECK (workspace_type IN ('creator','brand','client')),
 default_language TEXT NOT NULL DEFAULT 'en',
 timezone TEXT NOT NULL DEFAULT 'UTC',
 status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','deletion_pending')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (id, organisation_id)
);
CREATE TABLE app.workspace_memberships (
 workspace_id UUID NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
 user_id UUID NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
 role TEXT NOT NULL CHECK (role IN ('owner','admin','editor','approver','viewer')),
 status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('invited','active','suspended','removed')),
 joined_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 PRIMARY KEY (workspace_id,user_id)
);
CREATE INDEX workspaces_org_idx ON app.workspaces(organisation_id);
CREATE INDEX memberships_user_idx ON app.workspace_memberships(user_id,status);
COMMIT;
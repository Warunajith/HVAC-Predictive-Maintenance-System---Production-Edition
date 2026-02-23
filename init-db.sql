-- Database Initialization Script for HVAC Predictive Maintenance System

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create index for faster text searches
CREATE INDEX IF NOT EXISTS idx_trgm_username ON users USING gin (username gin_trgm_ops);

-- Create function to update timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Note: Tables will be created by SQLAlchemy on application startup
-- This script is for database-level configurations only

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE hvac_maintenance TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;

-- Set timezone
SET timezone = 'UTC';

-- Create btree index for faster timestamp queries (will be used once tables exist)
-- These will run when tables are created by SQLAlchemy

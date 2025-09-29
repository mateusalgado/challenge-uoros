-- SDTI database initialization script
-- Creates tables to store unified data

-- Required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Unified transactions table
CREATE TABLE IF NOT EXISTS unified_transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255),
    source_system VARCHAR(100) NOT NULL,
    date TIMESTAMP NOT NULL,
    amount DECIMAL(15,2) NOT NULL,
    description TEXT,
    type VARCHAR(100),
    category VARCHAR(100),
    customer_name VARCHAR(255),
    customer_code VARCHAR(100),
    customer_id VARCHAR(100),
    status VARCHAR(50) DEFAULT 'active',
    is_reconciled BOOLEAN DEFAULT FALSE,
    is_exported BOOLEAN DEFAULT FALSE,
    reference VARCHAR(255),
    notes TEXT,
    tags TEXT[],
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_created_at TIMESTAMP
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_unified_transactions_source_system ON unified_transactions(source_system);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_date ON unified_transactions(date);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_amount ON unified_transactions(amount);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_type ON unified_transactions(type);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_customer_code ON unified_transactions(customer_code);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_status ON unified_transactions(status);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_reconciled ON unified_transactions(is_reconciled);
CREATE INDEX IF NOT EXISTS idx_unified_transactions_metadata ON unified_transactions USING GIN(metadata);

-- Unified customers table
CREATE TABLE IF NOT EXISTS unified_customers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255),
    source_system VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(100) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    address TEXT,
    city VARCHAR(100),
    postal_code VARCHAR(20),
    country VARCHAR(100),
    tax_id VARCHAR(100),
    vat_number VARCHAR(100),
    status VARCHAR(50) DEFAULT 'active',
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Customer indexes
CREATE INDEX IF NOT EXISTS idx_unified_customers_source_system ON unified_customers(source_system);
CREATE INDEX IF NOT EXISTS idx_unified_customers_code ON unified_customers(code);
CREATE INDEX IF NOT EXISTS idx_unified_customers_name ON unified_customers(name);
CREATE INDEX IF NOT EXISTS idx_unified_customers_status ON unified_customers(status);

-- Unified products table
CREATE TABLE IF NOT EXISTS unified_products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255),
    source_system VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(100),
    unit_price DECIMAL(15,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'EUR',
    status VARCHAR(50) DEFAULT 'active',
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product indexes
CREATE INDEX IF NOT EXISTS idx_unified_products_source_system ON unified_products(source_system);
CREATE INDEX IF NOT EXISTS idx_unified_products_code ON unified_products(code);
CREATE INDEX IF NOT EXISTS idx_unified_products_name ON unified_products(name);
CREATE INDEX IF NOT EXISTS idx_unified_products_category ON unified_products(category);

-- Audit logs table
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    entity_id VARCHAR(255) NOT NULL,
    source_system VARCHAR(100) NOT NULL,
    old_values JSONB,
    new_values JSONB,
    user_id VARCHAR(100),
    session_id VARCHAR(100),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Audit log indexes
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_entity_type ON audit_logs(entity_type);
CREATE INDEX IF NOT EXISTS idx_audit_logs_entity_id ON audit_logs(entity_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_source_system ON audit_logs(source_system);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at);

-- System events table
CREATE TABLE IF NOT EXISTS system_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type VARCHAR(100) NOT NULL,
    event_data JSONB NOT NULL,
    source_system VARCHAR(100),
    user_id VARCHAR(100),
    session_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Event indexes
CREATE INDEX IF NOT EXISTS idx_system_events_type ON system_events(event_type);
CREATE INDEX IF NOT EXISTS idx_system_events_source_system ON system_events(source_system);
CREATE INDEX IF NOT EXISTS idx_system_events_created_at ON system_events(created_at);

-- System metrics table
CREATE TABLE IF NOT EXISTS system_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(15,4) NOT NULL,
    metric_unit VARCHAR(50),
    source_system VARCHAR(100),
    tags JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Metric indexes
CREATE INDEX IF NOT EXISTS idx_system_metrics_name ON system_metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_system_metrics_source_system ON system_metrics(source_system);
CREATE INDEX IF NOT EXISTS idx_system_metrics_created_at ON system_metrics(created_at);

-- System configuration table
CREATE TABLE IF NOT EXISTS system_config (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    config_key VARCHAR(255) UNIQUE NOT NULL,
    config_value JSONB NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Configuration indexes
CREATE INDEX IF NOT EXISTS idx_system_config_key ON system_config(config_key);
CREATE INDEX IF NOT EXISTS idx_system_config_active ON system_config(is_active);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers to update updated_at
CREATE TRIGGER update_unified_transactions_updated_at 
    BEFORE UPDATE ON unified_transactions 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_unified_customers_updated_at 
    BEFORE UPDATE ON unified_customers 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_unified_products_updated_at 
    BEFORE UPDATE ON unified_products 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_system_config_updated_at 
    BEFORE UPDATE ON system_config 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert default configurations
INSERT INTO system_config (config_key, config_value, description) VALUES
('trr_threshold', '0.15', 'Threshold for Tax Risk Ratio'),
('sync_interval_minutes', '60', 'Synchronization interval in minutes'),
('max_retry_attempts', '3', 'Maximum number of reconnection attempts'),
('log_retention_days', '30', 'Log retention days'),
('backup_enabled', 'true', 'Enable automatic backups')
ON CONFLICT (config_key) DO NOTHING;

-- Create application user
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'sdti_app') THEN
        CREATE ROLE sdti_app WITH LOGIN PASSWORD 'sdti_app_password';
    END IF;
END
$$;

-- Grant permissions
GRANT CONNECT ON DATABASE sdti TO sdti_app;
GRANT USAGE ON SCHEMA public TO sdti_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO sdti_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO sdti_app;

-- Grant permissions for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO sdti_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO sdti_app;

-- Table comments
COMMENT ON TABLE unified_transactions IS 'Unified transactions from all integrated systems';
COMMENT ON TABLE unified_customers IS 'Unified customers from all integrated systems';
COMMENT ON TABLE unified_products IS 'Unified products from all integrated systems';
COMMENT ON TABLE audit_logs IS 'Audit logs for change tracking';
COMMENT ON TABLE system_events IS 'System events for monitoring';
COMMENT ON TABLE system_metrics IS 'System metrics for analysis';
COMMENT ON TABLE system_config IS 'System configurations';

-- ==============================================================================
-- OPTIONAL TEMPLATE: PostgreSQL Table Creation, Primary Keys, Indexes, Timestamps
-- Modify table names, column names, and constraints for your hackathon domain.
-- ==============================================================================

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,                          -- Auto-increment primary key
    email VARCHAR(255) NOT NULL UNIQUE,             -- Modify: domain identifier
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'member',     -- e.g. 'admin' | 'member'
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),  -- Creation timestamp
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()   -- Update timestamp
);

-- Replace 'items' with your main domain entity (e.g., tickets, claims, documents)
CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL DEFAULT 'general',
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    score NUMERIC(5, 2) DEFAULT 0.00,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,     -- Flexible metadata storage
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for fast filtering and sorting
CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
CREATE INDEX IF NOT EXISTS idx_items_owner_id ON items(owner_id);

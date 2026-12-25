-- ==============================================================================
-- OPTIONAL TEMPLATE: PostgreSQL Relationship Patterns (1:1, 1:N, M:N)
-- Modify entity names to match your problem statement.
-- ==============================================================================

-- 1. ONE-TO-ONE (1:1)
-- Example: Each user has at most one profile (UNIQUE foreign key)
CREATE TABLE IF NOT EXISTS user_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT DEFAULT '',
    preferences JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. ONE-TO-MANY (1:N)
-- Example: One item can have many analysis logs or comments
CREATE TABLE IF NOT EXISTS item_events (
    id SERIAL PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    event_type VARCHAR(80) NOT NULL,
    details TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. MANY-TO-MANY (M:N)
-- Example: Items can have multiple tags, and tags can belong to multiple items
CREATE TABLE IF NOT EXISTS tags (
    id SERIAL PRIMARY KEY,
    name VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS item_tags (
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (item_id, tag_id)                -- Composite primary key prevents duplicates
);

-- ==============================================================================
-- OPTIONAL TEMPLATE: Fictional Sample Data (PostgreSQL)
-- Run after create_table.sql and relationships.sql.
-- ==============================================================================

INSERT INTO users (email, full_name, role) VALUES
    ('alex.rivera@example.test', 'Alex Rivera', 'admin'),
    ('sam.patel@example.test', 'Sam Patel', 'member')
ON CONFLICT (email) DO NOTHING;

INSERT INTO user_profiles (user_id, bio) VALUES
    (1, 'Team lead for hackathon rapid prototyping.'),
    (2, 'Backend and AI evaluation engineer.')
ON CONFLICT (user_id) DO NOTHING;

INSERT INTO items (owner_id, title, category, status, score, payload) VALUES
    (1, 'Baseline Pipeline Check', 'ai_ops', 'active', 95.00, '{"priority": "high"}'),
    (2, 'Document Chunking Benchmark', 'rag', 'completed', 88.50, '{"chunk_size": 500}'),
    (1, 'Guardrail Verification Run', 'safety', 'pending', 91.00, '{"strict": true}');

INSERT INTO tags (name) VALUES
    ('urgent'),
    ('verified'),
    ('prototype')
ON CONFLICT (name) DO NOTHING;

INSERT INTO item_tags (item_id, tag_id) VALUES
    (1, 2),
    (2, 2),
    (3, 1)
ON CONFLICT DO NOTHING;

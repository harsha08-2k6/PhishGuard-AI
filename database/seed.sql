-- ==============================================================================
-- TCS AI Hackathon Starter Kit - Sample Seed Data
-- ==============================================================================

INSERT INTO projects (name, description) VALUES
    ('Default Workspace', 'Generic starter workspace for hackathon prototyping'),
    ('AI Evaluation Sandbox', 'Workspace for testing prompts, RAG, and reliability checks');

INSERT INTO records (title, category, status, content, metadata_json, project_id) VALUES
    ('Sample Knowledge Entry', 'knowledge', 'active', 'Reusable starter record demonstrating CRUD and database persistence.', '{"source": "seed", "priority": "high"}', 1),
    ('Prompt Template Baseline', 'ai_config', 'active', 'System prompt template with strict JSON output formatting instructions.', '{"temperature": 0.2}', 1),
    ('RAG Verification Note', 'evaluation', 'draft', 'Always ground generated claims against retrieved evidence chunks.', '{"dimension": "groundedness"}', 2);

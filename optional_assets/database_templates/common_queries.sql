-- ==============================================================================
-- OPTIONAL TEMPLATE: Common PostgreSQL CRUD, JOIN, and Aggregate Queries
-- ==============================================================================

-- 1. INSERT with RETURNING (PostgreSQL returns the newly created row)
INSERT INTO items (owner_id, title, category, status, score)
VALUES (1, 'Sample Task', 'operations', 'active', 92.50)
RETURNING id, title, created_at;

-- 2. SELECT with filtering, ordering, and pagination
SELECT id, title, category, status, score, created_at
FROM items
WHERE status = 'active'
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;

-- 3. UPDATE with timestamp refresh
UPDATE items
SET status = 'completed',
    updated_at = NOW()
WHERE id = 1
RETURNING id, status, updated_at;

-- 4. DELETE
DELETE FROM items
WHERE id = 1;

-- 5. INNER / LEFT JOIN across 1:N relationship
SELECT
    i.id AS item_id,
    i.title,
    i.status,
    u.full_name AS owner_name,
    u.email AS owner_email
FROM items i
LEFT JOIN users u ON i.owner_id = u.id
ORDER BY i.id DESC;

-- 6. MANY-TO-MANY JOIN
SELECT
    i.title,
    STRING_AGG(t.name, ', ') AS tag_list
FROM items i
LEFT JOIN item_tags it ON i.id = it.item_id
LEFT JOIN tags t ON it.tag_id = t.id
GROUP BY i.id, i.title;

-- 7. GROUP BY and Aggregate Functions (COUNT, AVG, MAX)
SELECT
    category,
    COUNT(*) AS total_items,
    ROUND(AVG(score), 2) AS avg_score,
    MAX(score) AS top_score
FROM items
GROUP BY category
HAVING COUNT(*) >= 1
ORDER BY total_items DESC;

# Database Templates (PostgreSQL)

Optional PostgreSQL SQL snippets for rapid schema design during a hackathon.

## Files
- `create_table.sql` — Tables with `SERIAL` primary keys, `TIMESTAMPTZ`, `JSONB`, and indexes.
- `relationships.sql` — 1:1, 1:N, and M:N join-table examples.
- `common_queries.sql` — `INSERT ... RETURNING`, `SELECT`, `UPDATE`, `DELETE`, `JOIN`, and `GROUP BY` aggregates.
- `sample_data.sql` — Fictional seed rows using `ON CONFLICT DO NOTHING`.

## How to Use
Run against a PostgreSQL database with `psql`:
```bat
psql -U postgres -d hackathon_db -f optional_assets/database_templates/create_table.sql
psql -U postgres -d hackathon_db -f optional_assets/database_templates/relationships.sql
psql -U postgres -d hackathon_db -f optional_assets/database_templates/sample_data.sql
```
*(The main starter kit uses SQLAlchemy models in `backend/app/models/record.py` and does not depend on these files.)*

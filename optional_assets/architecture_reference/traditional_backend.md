# Traditional Backend Architecture

For deterministic business logic, CRUD operations, authentication, and exact calculations.

## When to Use
- Rules are explicit, exact, and deterministic (data storage, filtering, aggregations, payments, permissions).

## When NOT to Use
- Interpreting ambiguous natural language or unstructured documents.

## Advantages
- 100% predictable, fast, inexpensive, and trivial to unit test.

## Limitations
- Cannot generalize to unstructured text or fuzzy semantic matching.

## Basic Architecture Diagram
```text
[React UI] -> [FastAPI Router] -> [Service / Business Logic] -> [SQLAlchemy] -> [PostgreSQL / SQLite]
```

## Example Problem
Managing records, user workspaces, dashboards, and status tracking.

## Implementation Complexity
**Low** (Already implemented in `backend/app/`).

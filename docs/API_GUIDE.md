# API Guide

All endpoints return a unified JSON response envelope (`ApiResponse`):

```json
{
  "success": true,
  "message": "OK",
  "data": {},
  "error": null
}
```

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

---

## Endpoints

### 1. Health Check
`GET /api/health`

Verifies API availability and database connectivity.

### 2. Demo Endpoints
- `GET /api/v1/demo` — Returns active environment, database type, and LLM provider.
- `POST /api/v1/demo` — Executes a generic test (`mode`: `echo` | `llm` | `rag_check`).

Example request body:
```json
{
  "prompt": "Summarize readiness",
  "mode": "llm",
  "temperature": 0.2
}
```

### 3. Generic Records CRUD
- `GET /api/v1/records?skip=0&limit=50&category=&status=` — List records.
- `POST /api/v1/records` — Create a new record.
- `PUT /api/v1/records/{id}` — Update an existing record.
- `DELETE /api/v1/records/{id}` — Delete a record.

Example `POST /api/v1/records` body:
```json
{
  "title": "Sample Entry",
  "category": "general",
  "status": "active",
  "content": "Generic payload text",
  "metadata_json": "{}"
}
```

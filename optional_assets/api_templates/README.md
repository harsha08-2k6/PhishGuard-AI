# API Templates (Optional)

Reusable React / Axios snippets for common frontend API patterns.

## Relation to Main Application
The main application **already includes** working API files:
- `frontend/src/services/apiClient.js`
- `frontend/src/services/demoService.js`
- `frontend/src/services/recordsService.js`
- `frontend/src/hooks/useApi.js`

These templates in `optional_assets/api_templates/` are **not imported** by the main app. Copy only what you need during the hackathon:
- `axios_client.js` — Custom Axios factory with auth header injection and timeout handling.
- `api_crud_examples.js` — Generic GET/POST/PUT/DELETE template with `AbortSignal` support.
- `file_upload.js` — Multipart `FormData` upload with progress callback.
- `error_handling.js` — HTTP status error normalizer (`404`, `422`, `500`, timeout) and loading wrapper.

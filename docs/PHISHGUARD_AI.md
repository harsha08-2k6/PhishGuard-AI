# PhishGuard AI — Organisational Phishing Investigation & Threat Intelligence Platform

## 1. Platform Overview
PhishGuard AI moves beyond single-email scoring into **organisation-wide phishing investigation and cross-email attack correlation**:
1. **Employee Portal:** Employees submit suspicious emails (fields or `.eml` files) and view their investigation reports and active organisational alerts.
2. **Hybrid Investigation Engine:** Combines `email_parser`, `semantic_analyzer` (Gemini or deterministic fallback), `identity_analyzer`, `url_analyzer`, `graph_analyzer` (NetworkX), optional `ml_classifier` (disabled when no dataset exists), `evidence_correlator`, and `explanation_service`.
3. **Cross-Email Attack Correlation:** Extracts domain/URL/lookalike indicators across reports, groups related `PHISHING`/`SUSPICIOUS` emails into **Attack Campaigns**, and auto-generates **Security Alerts**.
4. **Security Administrator SOC Dashboard:** Live SQLite metrics, Recharts visualizations, filterable reports, campaign workflow (`NEW` → `UNDER_INVESTIGATION` → `CONFIRMED` / `FALSE_POSITIVE` / `RESOLVED`), threat intelligence indicators, and organisational alert publishing.

## 2. SQLite Database Schema (7 Tables)
Implemented in `backend/app/models/org_models.py`:
- `users`
- `email_reports` (retains `body_preview` by default; `RETAIN_FULL_EMAIL_BODY=false`)
- `analysis_results`
- `extracted_indicators`
- `campaigns`
- `campaign_reports`
- `security_alerts`

## 3. API Endpoints (`/api/v1/...`)
- **Reporting:** `POST /reports`, `POST /reports/eml`, `GET /reports`, `GET /reports/{report_id}`, `POST /reports/{report_id}/reanalyze`
- **Detection:** `POST /analyze-email`, `GET /analysis/{report_id}`
- **Campaigns:** `GET /campaigns`, `GET /campaigns/{campaign_id}`, `PATCH /campaigns/{campaign_id}/status`
- **Dashboard:** `GET /dashboard/summary`, `GET /dashboard/trends`, `GET /dashboard/top-indicators`
- **Alerts:** `GET /alerts`, `POST /alerts`, `PATCH /alerts/{alert_id}/status`
- **System & Users:** `GET /health`, `GET /users`

## 4. Synthetic Demo Walkthrough (Emails A, B, C)
1. Start backend (`uvicorn app.main:app --reload`) and frontend (`npm run dev`).
2. In **Employee** role (`http://localhost:5173`), click **Load Email A (Fake Invoice)** and submit.
3. Switch demo user to **Employee B**, click **Load Email B (Shared Domain Verify)** and submit.
4. Observe the **Cross-Email Campaign Correlation Detected** banner (`portal.meridian-pay-verify.com`).
5. Switch role to **Security Admin** in the top navbar → inspect **Security Overview** charts, open **Attack Campaigns**, update status to `CONFIRMED`, and review **Security Alerts**.
6. Switch back to **Employee**, click **Load Email C (Legitimate Urgent)** and submit — verify urgent wording alone does not trigger `PHISHING` or join a campaign.

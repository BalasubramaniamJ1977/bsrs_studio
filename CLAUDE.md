# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**BRSR Studio** is a multi-tenant SaaS platform for India's SEBI-mandated BRSR (Business Responsibility and Sustainability Reporting) — an ESG disclosure framework for listed companies. It covers the 9 NGRBC Principles across three regulatory sections (A, B, C).

## Running the App

```powershell
# Install dependencies (no requirements.txt — install manually)
python -m pip install fastapi uvicorn openpyxl pydantic

# Start the server (initialises DB and seeds demo data on startup)
python app.py
# Serves at http://localhost:8000  (frontend served at /)

# Override DB path
$env:BRSR_DB = "custom.db"; python app.py
```

The FastAPI interactive docs are at `http://localhost:8000/docs`.

**Demo credentials** seeded on every fresh start:
| Email | Password | Role | Company | Reporting Year |
|---|---|---|---|---|
| `admin@brsrdemo.com` | `admin123` | company_admin | Bharat Green Industries (Manufacturing) | FY 2025-26 |
| `sysadmin@brsr.studio` | `sysadmin123` | system_admin | BRSR Studio Platform | — |
| `esg@ril.com` | `ril123` | company_admin | Reliance Industries Limited (Oil & Chemicals) | FY 2024-25 |
| `esg@kirloskarpneumatic.com` | `kpcl123` | company_admin | Kirloskar Pneumatic Co. Ltd (Industrial Mfg) | FY 2023-24 |

> RIL and KPCL data is sourced directly from their published BRSR reports (Deloitte-assured for RIL).

## Architecture

### File layout

```
app.py          — Entire FastAPI backend (~2600 lines)
index.html      — Entire React 18 frontend (~2900 lines, CDN React + Babel)
brsr_studio.db  — SQLite database (auto-created on first run)
working/        — Snapshot/backup copies of app.py and index.html
```

Everything runs in two files. There is no build step, no package.json, and no npm. The frontend uses React 18 UMD dev build and `@babel/standalone` loaded from CDN; JSX is transpiled in the browser at runtime.

### Backend (app.py)

**Framework**: FastAPI + SQLite (via `sqlite3`). Database path is controlled by `BRSR_DB` env var (default `brsr_studio.db`).

**Startup**: `@app.on_event("startup")` calls `init_db()` then `seed_mock_data()` — both are idempotent and safe to re-run.

**Authentication**: In-memory dict `_tokens: dict` stores UUID tokens with expiry. Tokens are **lost on server restart**. SHA-256 password hashing (not bcrypt — intentional for demo).

**Multi-tenancy**: Every table has `tenant_id`. All BRSR data routes extract `tenant_id` from the token and scope every query to it. The `system_admin` role can impersonate any tenant via `POST /api/auth/switch-tenant/{tenant_id}`, which issues a scoped token.

**Helper functions**:
- `_get_year(db, tenant_id, override)` — resolves the active reporting year from the `tenants` table; accepts an optional `?year=` override
- `_get_years(db, tenant_id)` — collects all years with data across key tables
- `_update_table(db, table, data, pk_col, pk_val)` — generic UPDATE that validates columns via `PRAGMA table_info` before executing
- `_insert_table(db, table, data)` — generic INSERT with the same column validation

**Auto-calculations**: Several PUT endpoints compute derived values server-side before persisting:
- `PUT /api/section-c/p6/emissions` — calculates Scope 1 (fuel combustion), Scope 2 (grid electricity using India CEA grid factor 0.716 kgCO2e/kWh), and Total GHG
- `PUT /api/section-c/p6/energy` — sums renewable/non-renewable totals, calculates `renewable_pct`
- `PUT /api/section-c/p6/water` — sums `total_withdrawn`, calculates `recycled_pct`
- `PUT /api/section-c/p6/waste` — sums `total_waste`, calculates `recycling_rate`

### Database Schema

Key tables (all include `tenant_id` + `reporting_year` composite unique constraints):

| Table | Purpose |
|---|---|
| `tenants` | Companies; `reporting_year` = active/default year |
| `users` | Roles: `system_admin`, `company_admin`, `bu_contributor`, `reviewer`, `auditor` |
| `section_a_general` | Company identity, listing info |
| `section_a_employees` | Headcount (current/previous year, permanent/temp/differently-abled) |
| `section_b_policies` | Policy disclosures per principle (1–9) |
| `section_b_governance` | Director statement, sustainability committee |
| `p1_ethics` | Principle 1: Ethics & Transparency |
| `p3_wellbeing` | Principle 3: Employee Wellbeing & OHS |
| `p6_emissions` | P6 GHG (Scope 1 & 2), with auto-calculated totals |
| `p6_energy` | P6 energy mix (renewable/non-renewable), with auto-calculated totals |
| `p6_water` | P6 water withdrawal, consumption, recycling |
| `p6_waste` | P6 hazardous, non-hazardous, e-waste |
| `p9_customer` | Principle 9: Customer Responsibility |
| `materiality_topics` | 5×5 likelihood/impact matrix topics |
| `workflow_states` | Section approval states: `DRAFT → SUBMITTED → UNDER_REVIEW → APPROVED → LOCKED` |
| `audit_trail` | Immutable event log for all data changes |
| `emission_factors` | Seeded with CEA India FY24, DEFRA 2024, IPCC AR6 factors |
| `brsr_responses` | Universal key-value answer store (supplemental to typed tables) |

### Frontend (index.html)

React 18 SPA with no build tooling. All styling uses inline CSS variables (dark theme). Key React concepts:

- **`YearContext`** — global context tracking `selectedYear`, `activeYear`, and `years[]`; all section components read `selectedYear` and pass `?year=` to API calls
- **`useToast()`** — shared toast notification hook
- **`apiFn` vs `adminApi`** — the App root provides two API wrappers; `adminApi` always uses the base token (never impersonation scoped token)
- Page routing is state-based (`setPage`) with no router library

**Section tabs pattern**: Every BRSR data entry page uses `SectionTabs` which provides two tabs: "Manual Entry" (the form) and "Upload Excel" (`UploadPanel`). Both are available on all data entry pages.

### Excel Upload/Download

- `GET /api/templates/{section}` — generates a formatted `.xlsx` template using `openpyxl`
- `POST /api/upload/{section}` — parses uploaded `.xlsx`, returns a preview (does not commit)
- `POST /api/upload/{section}/confirm` — re-parses and commits data

Templates are defined in `EXCEL_TEMPLATES` dict (section key → column definitions with field name, label, type, example). Valid `section` keys match the `SECTION_API_MAP` keys: `section_a_general`, `section_a_employees`, `p6_emissions`, `p6_energy`, `p6_water`, `p6_waste`, `p3_wellbeing`, `p1_ethics`, `p9_customer`, `section_b_governance`, `section_b_policies`, `materiality`.

### Multi-Year Support

Companies can manage multiple reporting years. Year data is isolated by `reporting_year` column. Key APIs:
- `GET /api/years` — all years with data + active year
- `POST /api/years/{year}/activate` — change active year
- `POST /api/years/{year}/copy-from/{source_year}` — copy structural data (Section A, B) to seed a new year; environmental data is NOT copied

## BRSR Domain Context

BRSR has three sections:
- **Section A** — General Disclosures (company identity, employee breakdown)
- **Section B** — Management & Process Disclosures (policies and governance for all 9 principles)
- **Section C** — Principle-wise Performance disclosures (P1–P9 of NGRBC)

Only P1 (Ethics), P3 (Wellbeing), P6 (Environment — emissions/energy/water/waste), and P9 (Customer) have dedicated tables. P2, P4, P5, P7, P8 are tracked only via `workflow_states` (their data goes into `brsr_responses` or will be added in future phases).

Indicator types: **essential** (mandatory for all listed companies) vs **leadership** (voluntary best-practice).

Requirements :
Read revised requirements from BRSR_Studio_FSD_v2_3_Final (1).docx
use html proto created using google ai studio in folder brsr-studio
refer to reports in BRSR202425 -relaince.pdf which is preffered format  and additional report Kirloskar pneumatic - BRSR report.pdf
Now make changes to python and UI to cater to the requirements and create report formats
Allow employee and worker aggregates to be uploaded through excel abd create excel templates
Amend dashboard to show Environment, Social and Governance as separate with ability for user to determine which metrics to track
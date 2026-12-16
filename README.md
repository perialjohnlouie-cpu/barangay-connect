# Barangay Connect (Django Full-Stack Application)

A full-stack web application designed for barangay management, resident complaint tracking, announcement distribution, and transparent record publication.

## Features

- **Resident Portal:** Submitting complaints, uploading photos, and tracking complaint status via custom tracking codes.
- **Official Portal:** Dashboard for barangay officials to assign complaints, update statuses, publish announcements, and view a complaints map.
- **SMS Verification (OTP):** Custom cascading OTP dispatch utility utilizing various SMS providers for verification codes.
- **Email Notifications:** Automatic alerts sent to officials and residents on status updates via SMTP.
- **Financial Module:** Barangay budget allocation, income and expense ledger, project budget monitoring, and generated financial reports (with CSV export).
- **SK Module:** The same machinery for the Sangguniang Kabataan fund — SK budget allocation, projects and activities, project status, expenses per project, and accomplishment reports.
- **Budget Transparency Portal:** Public, login-free pages showing residents where the barangay and SK budget goes and the status of every approved project.
- **Map Visualizations:** Leaflet + OpenStreetMap to display complaints and pinpoint location coordinates (no API key required).
- **Database:** Supabase PostgreSQL for main storage, with a local SQLite development fallback.
- **Storage:** Supabase Storage (S3-compatible bucket) for managing and rendering complaint attachments/images.

---

## Technical Stack

- **Backend/Frontend:** Django 5.x & Django templates
- **Database:** PostgreSQL (Supabase) / SQLite3
- **Task Management / APIs:** Django REST Framework (DRF)
- **CSS Framework:** Tailwind CSS (loaded via CDN/static assets)

---

## Finance & SK Modules

Both funds are tracked by one app (`finance`) with a `fund` discriminator, so
budget monitoring, expense tracking and the public pages behave identically for
each. `barangay` is the Financial Module; `sk` is the SK Module.

### Officials (login required)

| Page | URL |
|---|---|
| Fund dashboard | `/finance/barangay/` · `/finance/sk/` |
| Budget allocation | `/finance/<fund>/budget/` |
| Income & expenses | `/finance/<fund>/entries/` |
| Projects & budget monitoring | `/finance/<fund>/projects/` |
| Financial report (+ CSV) | `/finance/<fund>/report/` |
| Accomplishment reports | `/finance/<fund>/accomplishments/` |
| Fiscal years | `/finance/years/` |

### Residents (no login)

| Page | URL |
|---|---|
| Both funds side by side | `/budget/` |
| Budget allocation & itemised expenditures | `/budget/<fund>/` |
| Approved projects and their status | `/budget/<fund>/projects/` |
| One project in detail | `/budget/project/<id>/` |
| Accomplishment reports | `/budget/<fund>/reports/` |

### Publishing model

Nothing reaches the public pages until an official publishes it. Budget lines,
projects and accomplishment reports are **unpublished by default** (`is_published`
/ `is_public`); individual ledger entries default to public so expenditure stays
transparent, and can be marked internal one by one. Public totals are computed
from published records only, so the resident-facing figures always reconcile with
the itemised list beneath them.

### Data model

- `FiscalYear` — everything financial is filed under one; exactly one is active.
- `BudgetAllocation` — one line of the approved annual budget.
- `Transaction` — a receipt or disbursement; expenses may be charged to a budget
  line and/or a project, which is what drives utilization and per-project spend.
- `Project` — a barangay project or SK project/activity, with its own budget,
  status, physical progress and an auto-assigned code (`BRGY-2026-0001`, `SK-2026-0001`).
- `AccomplishmentReport` — narrative report per period or per project.

### Demo data

```powershell
python seed_finance_data.py
```

Idempotent — safe to re-run. Creates FY2026 with budget lines, projects, a ledger
and reports for both funds, including a few deliberately unpublished records so the
publishing model is visible.

---

## Local Setup

### 1. Prerequisites
- Python 3.10+ installed.

### 2. Environment Variables (`.env`)
Create a `.env` file at the root of the project with the following configuration:
```ini
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration (Leave empty to default to local SQLite)
DB_HOST=aws-1-ap-northeast-2.pooler.supabase.com
DB_PORT=6543
DB_NAME=postgres
DB_USER=postgres.gkphvhsqhelitciufyba
DB_PASSWORD=your-database-password

# Supabase API (For Storage bucket integrations)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-role-key
SUPABASE_STORAGE_BUCKET=complaint-images

# Email (SMTP Configuration)
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

```

### 3. Installation & Run
1. **Activate the virtual environment**:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run database migrations**:
   ```powershell
   python manage.py migrate
   ```
4. **Seed base data (Optional)**:
   ```powershell
   python seed_data.py
   ```
5. **Start the development server**:
   ```powershell
   python manage.py runserver
   ```
   Open `http://localhost:8000` in your browser.

---

## Testing

To run the automated tests:
```powershell
python manage.py test
```

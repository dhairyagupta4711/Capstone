# Health360 Enterprise Clinical Portal (React + FastAPI + Streamlit Analytics)

A full-stack, role-based healthcare portal supporting **Doctor**, **Nurse**, and **Patient** personas with automated Snowflake data ingestion and background **dbt Core** ELT transformations—**100% self-contained with zero AWS or Azure dependency**.

---

## 1. System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Next-Gen React Web Portal                       │
│  • Role-Based Access Control (Doctor, Nurse, Patient) with JWT Auth    │
│  • Auto-Generated Credentials Engine                                   │
│  • Single Patient Record Entry Form (Accepts NULLs for Pending Fields) │
│  • Drag-and-Drop Bulk CSV Ingestion                                    │
├───────────────────────────────────┬────────────────────────────────────┤
│   FastAPI Application Backend     │   Streamlit Clinical Analytics     │
│   (Port 8000)                     │   (Port 8501)                      │
│   ├── /api/auth/login             │   <iframe                          │
│   ├── /api/patients (CRUD)        │     src="http://localhost:8501     │
│   ├── /api/upload-csv             │          ?role=patient             │
│   └── /api/pipeline/status        │          &patient_id=PAT_00001"    │
│                 │                 │   />                               │
└─────────────────┼─────────────────┴────────────────────────────────────┘
                  │
                  ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      Snowflake Data Warehouse                          │
│  • RAW tables (`RAW_PATIENTS`, `RAW_LAB_RESULTS`, etc.)                │
│  • Local `dbt build --profiles-dir .` executed in background           │
│  • MARTS Star Schema updated & rendered live in Streamlit              │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Pre-Seeded Demo Login Credentials

The portal is pre-configured with three role-based accounts for instant demonstration:

| Role | Username | Password | Access Scope & Capabilities |
| :--- | :--- | :--- | :--- |
| **👨‍⚕️ Doctor** | `dr.smith` | `Doctor@Health360` | Full CRUD on all patients, partial data entry, CSV upload, dbt rebuild |
| **👩‍⚕️ Nurse** | `nurse.sarah` | `Nurse@Health360` | Full CRUD on all patients, partial data entry, CSV upload, dbt rebuild |
| **👤 Patient** | `pat.john` | `Patient@Health360` | **Row-Level Security (RLS)**: Can **only** see Patient `PAT_00001` records |

*Note: Doctors and nurses can also click **"Auto-Generate Credentials"** when creating a new patient to generate an instant alphanumeric password.*

---

## 3. Key Functional Highlights

### A. Partial Record Ingestion (NULL Values Allowed)
- Clinical staff can register a patient with only baseline demographics.
- Any fields not yet available (such as pending lab results, unconfirmed diagnoses, or follow-up dates) are sent as `NULL`.
- Snowflake DDLs and dbt staging layers (`stg_patients`, `stg_lab_results`) are fully compatible with nullable columns.

### B. Automatic Local dbt Build Trigger
- After every single-patient entry or bulk CSV upload, the FastAPI backend dispatches:
  ```bash
  dbt build --profiles-dir .
  ```
  in an asynchronous worker thread inside `dbt_health360/`.
- The UI displays a live status badge (*Idle → Transforming... → Ready (Marts Live)*) and real-time execution logs.

### C. Embedded Streamlit Data Visualization
- Streamlit runs on `http://localhost:8501` and is embedded inside the portal via an iframe.
- Query parameters (`?role=patient&patient_id=PAT_00001`) automatically filter the Streamlit dashboard down to that specific patient's longitudinal profile.

---

## 4. How to Run the Full Application

### Step 1: Start the FastAPI Backend
```bash
cd web_portal/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
*API Swagger Documentation will be live at `http://localhost:8000/docs`.*

### Step 2: Start the React Frontend
```bash
cd web_portal/frontend
npm run dev
```
*Portal UI will be live at `http://localhost:3000`.*

### Step 3: Start Streamlit Analytics
```bash
streamlit run streamlit_dashboard/app.py --server.port 8501
```
*Embedded inside the React Portal or accessible directly at `http://localhost:8501`.*

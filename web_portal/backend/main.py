"""
Health360 Enterprise Web Portal Backend API
FastAPI Service with Multi-Role Auth, Snowflake Ingestion & Automatic dbt Build Trigger.
"""

import os
import io
import pandas as pd
from typing import Optional, Dict, Any, List
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

from auth import (
    load_users, save_users, hash_password, verify_password,
    create_access_token, get_current_user, require_roles, generate_secure_password
)
from snowflake_db import (
    fetch_patients, fetch_patient_deep_dive,
    insert_single_patient, update_patient_record, ingest_csv_dataframe
)
from dbt_runner import get_pipeline_status, trigger_dbt_build_async

app = FastAPI(
    title="Health360 Clinical Portal API",
    description="Enterprise API supporting Doctor, Nurse, and Patient portals with automatic dbt transformations.",
    version="2.0.0"
)

# Enable CORS for frontend local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------------------------------------------------------
# PYDANTIC SCHEMAS
# -----------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    full_name: str
    email: Optional[str] = None
    doctor_id: Optional[str] = None
    patient_id: Optional[str] = None
    department: Optional[str] = None


class PatientCreateRequest(BaseModel):
    patient_id: Optional[str] = None
    first_name: str
    last_name: str
    date_of_birth: Optional[str] = "1980-01-01"
    gender: Optional[str] = "Other"
    contact_number: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = "Springfield"
    postal_code: Optional[str] = None
    blood_group: Optional[str] = None
    auto_generate_auth: Optional[bool] = True


class PatientUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    contact_number: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    blood_group: Optional[str] = None


class GenerateCredentialsRequest(BaseModel):
    patient_id: str
    username: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None


# -----------------------------------------------------------------------------
# AUTHENTICATION ENDPOINTS
# -----------------------------------------------------------------------------

@app.post("/api/auth/login", response_model=LoginResponse)
def login(req: LoginRequest):
    users = load_users()
    user = users.get(req.username.lower())
    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    token = create_access_token(data={"sub": user["username"], "role": user["role"]})
    return LoginResponse(
        access_token=token,
        role=user["role"],
        username=user["username"],
        full_name=user["full_name"],
        email=user.get("email"),
        doctor_id=user.get("doctor_id"),
        patient_id=user.get("patient_id"),
        department=user.get("department")
    )


@app.get("/api/auth/me")
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    # Omit hashed password from response
    safe_user = {k: v for k, v in current_user.items() if k != "hashed_password"}
    return safe_user


@app.post("/api/auth/generate-patient-credentials")
def generate_patient_credentials(
    req: GenerateCredentialsRequest,
    current_user: Dict[str, Any] = Depends(require_roles(["doctor", "nurse"]))
):
    """Generates an auto-generated login and secure password for a patient."""
    users = load_users()
    uname = req.username or f"pat.{req.patient_id.lower().replace('_', '')}"
    raw_pwd = generate_secure_password(10)

    users[uname.lower()] = {
        "username": uname.lower(),
        "full_name": req.full_name or f"Patient {req.patient_id}",
        "email": req.email or f"{uname}@health360.org",
        "role": "patient",
        "doctor_id": None,
        "patient_id": req.patient_id,
        "department": None,
        "hashed_password": hash_password(raw_pwd),
        "created_at": pd.Timestamp.now().isoformat()
    }
    save_users(users)

    return {
        "status": "success",
        "message": f"Credentials generated for Patient {req.patient_id}",
        "patient_id": req.patient_id,
        "username": uname.lower(),
        "generated_password": raw_pwd
    }


# -----------------------------------------------------------------------------
# PATIENTS & CLINICAL DIRECTORY
# -----------------------------------------------------------------------------

@app.get("/api/patients")
def list_patients(
    search: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    role = current_user.get("role")
    patient_id = current_user.get("patient_id")

    # Row-Level Security: Patient role only sees their own record
    patients = fetch_patients(role=role, patient_id=patient_id, search=search)
    return {"total": len(patients), "patients": patients}


@app.get("/api/patients/{patient_id}")
def get_patient_details(
    patient_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    role = current_user.get("role")
    user_pat_id = current_user.get("patient_id")

    # If patient, verify they are only querying their own record
    if role == "patient" and user_pat_id != patient_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: patients may only view their own medical profile."
        )

    data = fetch_patient_deep_dive(patient_id)
    if not data.get("profile"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found."
        )
    return data


@app.post("/api/patients")
def create_patient(
    req: PatientCreateRequest,
    current_user: Dict[str, Any] = Depends(require_roles(["doctor", "nurse"]))
):
    """
    Creates a new patient with partial or nullable fields.
    Writes to Snowflake RAW and automatically triggers background `dbt build`.
    """
    patient_id = insert_single_patient(req.dict())

    # Auto-generate patient login credentials if requested
    auto_creds = None
    if req.auto_generate_auth:
        uname = f"pat.{patient_id.lower().replace('_', '')}"
        raw_pwd = generate_secure_password(10)
        users = load_users()
        users[uname] = {
            "username": uname,
            "full_name": f"{req.first_name} {req.last_name}",
            "email": req.email or f"{uname}@health360.org",
            "role": "patient",
            "doctor_id": None,
            "patient_id": patient_id,
            "department": None,
            "hashed_password": hash_password(raw_pwd),
            "created_at": pd.Timestamp.now().isoformat()
        }
        save_users(users)
        auto_creds = {"username": uname, "generated_password": raw_pwd}

    # Asynchronously trigger dbt build
    dbt_triggered = trigger_dbt_build_async(trigger_source=f"create_patient_{patient_id}")

    return {
        "status": "success",
        "message": f"Patient {patient_id} created successfully and ingestion recorded.",
        "patient_id": patient_id,
        "dbt_build_triggered": dbt_triggered,
        "credentials": auto_creds
    }


@app.put("/api/patients/{patient_id}")
def update_patient(
    patient_id: str,
    req: PatientUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_roles(["doctor", "nurse"]))
):
    """Updates patient record, saves to Snowflake RAW, and triggers dbt build."""
    success = update_patient_record(patient_id, req.dict())
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update patient record.")

    dbt_triggered = trigger_dbt_build_async(trigger_source=f"update_patient_{patient_id}")
    return {
        "status": "success",
        "message": f"Patient {patient_id} updated.",
        "dbt_build_triggered": dbt_triggered
    }


# -----------------------------------------------------------------------------
# CSV BATCH INGESTION & PIPELINE TRIGGER
# -----------------------------------------------------------------------------

@app.post("/api/upload-csv")
async def upload_csv_file(
    table_type: str = Form(..., description="Target dataset: patients, appointments, lab_results, prescriptions, doctors"),
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(require_roles(["doctor", "nurse"]))
):
    """
    Ingests an uploaded CSV into Snowflake RAW and triggers dbt build automatically.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid CSV format: {str(e)}")

    rows_inserted = ingest_csv_dataframe(table_type, df)
    dbt_triggered = trigger_dbt_build_async(trigger_source=f"csv_upload_{table_type}_{file.filename}")

    return {
        "status": "success",
        "filename": file.filename,
        "table_type": table_type,
        "rows_ingested": rows_inserted,
        "dbt_build_triggered": dbt_triggered,
        "message": f"Successfully ingested {rows_inserted} rows into RAW_{table_type.upper()}. dbt build triggered in background."
    }


@app.get("/api/pipeline/status")
def get_dbt_pipeline_status():
    """Returns the live status, execution duration, and logs of the dbt pipeline."""
    return get_pipeline_status()


@app.post("/api/pipeline/trigger-dbt")
def trigger_dbt_manually(current_user: Dict[str, Any] = Depends(require_roles(["doctor", "nurse"]))):
    """Manually triggers a full dbt build refresh."""
    triggered = trigger_dbt_build_async(trigger_source=f"manual_by_{current_user.get('username')}")
    return {
        "triggered": triggered,
        "message": "dbt build started in background" if triggered else "dbt build is already running"
    }

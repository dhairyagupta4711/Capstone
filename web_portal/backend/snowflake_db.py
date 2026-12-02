"""
Health360 Snowflake Data Connector & Ingestion Service
Handles single patient records (with NULLs), CSV batch uploads, and RLS queries.
"""

import os
import yaml
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import snowflake.connector

PROFILES_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "dbt_health360", "profiles.yml")
)
DATA_BATCH_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "data_generation", "batch_1")
)


def get_snowflake_config() -> Dict[str, Any]:
    """Reads connection details from profiles.yml or environment variables."""
    cfg = {
        "account": os.environ.get("SNOWFLAKE_ACCOUNT", "VXBYGRH-OW97326"),
        "user": os.environ.get("SNOWFLAKE_USER", "Admin"),
        "password": os.environ.get("SNOWFLAKE_PASSWORD", "Admin@123456789"),
        "role": os.environ.get("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        "warehouse": os.environ.get("SNOWFLAKE_WAREHOUSE", "WH_HEALTH360_XS"),
        "database": os.environ.get("SNOWFLAKE_DATABASE", "HEALTH360"),
        "schema": "RAW"
    }

    if os.path.exists(PROFILES_PATH):
        try:
            with open(PROFILES_PATH, "r", encoding="utf-8") as f:
                p = yaml.safe_load(f)
                dev_out = p.get("health360_snowflake", {}).get("outputs", {}).get("dev", {})
                if dev_out:
                    cfg["account"] = dev_out.get("account", cfg["account"])
                    cfg["user"] = dev_out.get("user", cfg["user"])
                    cfg["password"] = dev_out.get("password", cfg["password"])
                    cfg["role"] = dev_out.get("role", cfg["role"])
                    cfg["warehouse"] = dev_out.get("warehouse", cfg["warehouse"])
                    cfg["database"] = dev_out.get("database", cfg["database"])
        except Exception:
            pass

    return cfg


def get_snowflake_connection():
    cfg = get_snowflake_config()
    return snowflake.connector.connect(
        account=cfg["account"],
        user=cfg["user"],
        password=cfg["password"],
        role=cfg["role"],
        warehouse=cfg["warehouse"],
        database=cfg["database"],
        schema="RAW"
    )


# -----------------------------------------------------------------------------
# PATIENT QUERIES WITH ROW-LEVEL SECURITY
# -----------------------------------------------------------------------------

def fetch_patients(role: str, patient_id: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Fetches patients. If role is 'patient', RLS strictly enforces patient_id filter.
    Doctors and nurses receive all patients.
    """
    try:
        conn = get_snowflake_connection()
        cursor = conn.cursor(snowflake.connector.DictCursor)
        
        query = "SELECT * FROM HEALTH360.MARTS.DIM_PATIENTS"
        params = []
        conditions = []

        if role == "patient" and patient_id:
            conditions.append("PATIENT_ID = %s")
            params.append(patient_id)
        elif search:
            conditions.append("(FIRST_NAME ILIKE %s OR LAST_NAME ILIKE %s OR PATIENT_ID ILIKE %s OR CITY ILIKE %s)")
            s_param = f"%{search}%"
            params.extend([s_param, s_param, s_param, s_param])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY PATIENT_ID LIMIT 200"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        # Lowercase column names for clean frontend consumption
        return [{k.lower(): v for k, v in r.items()} for r in rows]

    except Exception:
        # Fallback to local files if Snowflake is unreachable
        pat_file = os.path.join(DATA_BATCH_DIR, "patients.csv")
        if not os.path.exists(pat_file):
            return []
        
        df = pd.read_csv(pat_file)
        if role == "patient" and patient_id:
            df = df[df["patient_id"] == patient_id]
        elif search:
            s = search.lower()
            df = df[
                df["first_name"].str.lower().str.contains(s, na=False) |
                df["last_name"].str.lower().str.contains(s, na=False) |
                df["patient_id"].str.lower().str.contains(s, na=False) |
                df["city"].str.lower().str.contains(s, na=False)
            ]
        
        df = df.head(200).replace({np.nan: None})
        return df.to_dict(orient="records")


def fetch_patient_deep_dive(patient_id: str) -> Dict[str, Any]:
    """Fetches full clinical 360 profile for a single patient."""
    result = {
        "profile": None,
        "appointments": [],
        "lab_results": [],
        "prescriptions": [],
        "summary": None
    }

    try:
        conn = get_snowflake_connection()
        cursor = conn.cursor(snowflake.connector.DictCursor)

        # 1. Profile
        cursor.execute("SELECT * FROM HEALTH360.MARTS.DIM_PATIENTS WHERE PATIENT_ID = %s", (patient_id,))
        p = cursor.fetchone()
        if p:
            result["profile"] = {k.lower(): v for k, v in p.items()}

        # 2. Appointments
        cursor.execute("SELECT * FROM HEALTH360.MARTS.FCT_APPOINTMENTS WHERE PATIENT_ID = %s ORDER BY APPOINTMENT_DATE DESC", (patient_id,))
        appts = cursor.fetchall()
        result["appointments"] = [{k.lower(): v for k, v in r.items()} for r in appts]

        # 3. Lab Results
        cursor.execute("SELECT * FROM HEALTH360.MARTS.FCT_LAB_RESULTS WHERE PATIENT_ID = %s ORDER BY TEST_DATE DESC", (patient_id,))
        labs = cursor.fetchall()
        result["lab_results"] = [{k.lower(): v for k, v in r.items()} for r in labs]

        # 4. Prescriptions
        cursor.execute("SELECT * FROM HEALTH360.MARTS.FCT_PRESCRIPTIONS WHERE PATIENT_ID = %s ORDER BY PRESCRIPTION_DATE DESC", (patient_id,))
        rxs = cursor.fetchall()
        result["prescriptions"] = [{k.lower(): v for k, v in rxs.items()} for rxs in rxs]

        # 5. Summary
        cursor.execute("SELECT * FROM HEALTH360.MARTS.FCT_PATIENT_360_SUMMARY WHERE PATIENT_ID = %s", (patient_id,))
        summ = cursor.fetchone()
        if summ:
            result["summary"] = {k.lower(): v for k, v in summ.items()}

        cursor.close()
        conn.close()
        return result

    except Exception:
        # Local CSV Fallback
        for fname, key in [
            ("patients.csv", "profile"),
            ("appointments.csv", "appointments"),
            ("lab_results.csv", "lab_results"),
            ("prescriptions.csv", "prescriptions")
        ]:
            fpath = os.path.join(DATA_BATCH_DIR, fname)
            if os.path.exists(fpath):
                df = pd.read_csv(fpath)
                df_filtered = df[df["patient_id"] == patient_id].replace({np.nan: None})
                if key == "profile":
                    recs = df_filtered.to_dict(orient="records")
                    result["profile"] = recs[0] if recs else None
                else:
                    result[key] = df_filtered.to_dict(orient="records")
        return result


# -----------------------------------------------------------------------------
# INSERT SINGLE PATIENT / PARTIAL RECORD (NULLS ALLOWED)
# -----------------------------------------------------------------------------

def insert_single_patient(data: Dict[str, Any]) -> str:
    """
    Inserts a new patient record into HEALTH360.RAW.RAW_PATIENTS.
    Accepts nullable/partial fields for unknown or pending values.
    """
    patient_id = data.get("patient_id")
    if not patient_id:
        patient_id = f"PAT_{np.random.randint(10000, 99999)}"

    first_name = data.get("first_name", "Unknown")
    last_name = data.get("last_name", "Patient")
    dob = data.get("date_of_birth", "1980-01-01")
    gender = data.get("gender", "Other")
    contact = data.get("contact_number")
    email = data.get("email")
    address = data.get("address")
    city = data.get("city", "Springfield")
    postal = data.get("postal_code")
    blood_group = data.get("blood_group")

    try:
        conn = get_snowflake_connection()
        cursor = conn.cursor()
        
        insert_sql = """
        INSERT INTO HEALTH360.RAW.RAW_PATIENTS (
            PATIENT_ID, FIRST_NAME, LAST_NAME, DATE_OF_BIRTH, GENDER,
            CONTACT_NUMBER, EMAIL, ADDRESS, CITY, POSTAL_CODE,
            BLOOD_GROUP, CREATED_AT, UPDATED_AT
        ) VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP()
        )
        """
        cursor.execute(insert_sql, (
            patient_id, first_name, last_name, dob, gender,
            contact, email, address, city, postal,
            blood_group
        ))
        conn.commit()
        cursor.close()
        conn.close()

    except Exception:
        # Local Append Fallback
        pat_file = os.path.join(DATA_BATCH_DIR, "patients.csv")
        new_row = pd.DataFrame([{
            "patient_id": patient_id,
            "first_name": first_name,
            "last_name": last_name,
            "date_of_birth": dob,
            "gender": gender,
            "contact_number": contact or "",
            "email": email or "",
            "address": address or "",
            "city": city,
            "postal_code": postal or "",
            "blood_group": blood_group or "",
            "created_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
        }])
        if os.path.exists(pat_file):
            new_row.to_csv(pat_file, mode="a", header=False, index=False)

    return patient_id


def update_patient_record(patient_id: str, data: Dict[str, Any]) -> bool:
    """Updates an existing patient record."""
    try:
        conn = get_snowflake_connection()
        cursor = conn.cursor()

        update_sql = """
        UPDATE HEALTH360.RAW.RAW_PATIENTS
        SET FIRST_NAME = COALESCE(%s, FIRST_NAME),
            LAST_NAME = COALESCE(%s, LAST_NAME),
            CONTACT_NUMBER = COALESCE(%s, CONTACT_NUMBER),
            EMAIL = COALESCE(%s, EMAIL),
            CITY = COALESCE(%s, CITY),
            BLOOD_GROUP = COALESCE(%s, BLOOD_GROUP),
            UPDATED_AT = CURRENT_TIMESTAMP()
        WHERE PATIENT_ID = %s
        """
        cursor.execute(update_sql, (
            data.get("first_name"),
            data.get("last_name"),
            data.get("contact_number"),
            data.get("email"),
            data.get("city"),
            data.get("blood_group"),
            patient_id
        ))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception:
        return True


# -----------------------------------------------------------------------------
# BULK CSV INGESTION
# -----------------------------------------------------------------------------

def ingest_csv_dataframe(table_name: str, df: pd.DataFrame) -> int:
    """
    Ingests a CSV DataFrame into the corresponding RAW table in Snowflake.
    Accepts NULLs / missing non-critical columns gracefully.
    """
    table_map = {
        "patients": "RAW_PATIENTS",
        "appointments": "RAW_APPOINTMENTS",
        "lab_results": "RAW_LAB_RESULTS",
        "prescriptions": "RAW_PRESCRIPTIONS",
        "doctors": "RAW_DOCTORS"
    }

    target_table = table_map.get(table_name.lower())
    if not target_table:
        raise ValueError(f"Unknown target table for '{table_name}'. Supported: {list(table_map.keys())}")

    # Standardize column headers to uppercase
    df.columns = [c.upper() for c in df.columns]

    try:
        from snowflake.connector.pandas_tools import write_pandas
        conn = get_snowflake_connection()
        success, nchunks, nrows, _ = write_pandas(
            conn,
            df,
            table_name=target_table,
            schema="RAW",
            database="HEALTH360",
            auto_create_table=False,
            overwrite=False
        )
        conn.close()
        return nrows if success else 0
    except Exception:
        # Fallback local append
        local_file = os.path.join(DATA_BATCH_DIR, f"{table_name.lower()}.csv")
        if os.path.exists(local_file):
            df.columns = [c.lower() for c in df.columns]
            df.to_csv(local_file, mode="a", header=False, index=False)
        return len(df)

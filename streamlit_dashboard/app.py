
import os
import pandas as pd
import numpy as np
import streamlit as st

# Configure Page Settings
st.set_page_config(
    page_title="Health360 | Healthcare Data Analytics",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for polished clinical enterprise theme
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        border-left: 5px solid #2563EB;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }
    .badge-high {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .badge-med {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .badge-low {
        background-color: #DCFCE7;
        color: #166534;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# DATA LOADING (Snowflake Snowpark or Local CSV Fallback)
@st.cache_data(ttl=600)
def load_data():
    is_snowflake = False
    try:
        from snowflake.snowpark.context import get_active_session
        session = get_active_session()
        is_snowflake = True
        
        df_patients = session.table("HEALTH360.MARTS.DIM_PATIENTS").to_pandas()
        df_doctors = session.table("HEALTH360.MARTS.DIM_DOCTORS").to_pandas()
        df_appts = session.table("HEALTH360.MARTS.FCT_APPOINTMENTS").to_pandas()
        df_labs = session.table("HEALTH360.MARTS.FCT_LAB_RESULTS").to_pandas()
        df_rx = session.table("HEALTH360.MARTS.FCT_PRESCRIPTIONS").to_pandas()
        df_summary = session.table("HEALTH360.MARTS.FCT_PATIENT_360_SUMMARY").to_pandas()
    except Exception:
        # Fallback to local CSV files generated in data_generation/batch_1
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_generation", "batch_1"))
        
        def _read(name, key):
            # Read everything as text (like Snowflake RAW), then clean like dbt staging
            df = pd.read_csv(os.path.join(base_dir, name), dtype=str, keep_default_na=False, on_bad_lines='skip')
            for c in df.columns:
                df[c] = df[c].str.strip().replace("", np.nan)
            return df.dropna(subset=[key]).drop_duplicates(subset=[key], keep="last").reset_index(drop=True)

        def _dt(series, fmt):
            return pd.to_datetime(series, format=fmt, errors="coerce")

        df_patients_raw = _read("patients.csv", "patient_id")
        df_doctors_raw = _read("doctors.csv", "doctor_id")
        df_appts_raw = _read("appointments.csv", "appointment_id")
        df_labs_raw = _read("lab_results.csv", "lab_result_id")
        df_rx_raw = _read("prescriptions.csv", "prescription_id")

        for c in ["specialty", "department"]:
            df_doctors_raw[c] = df_doctors_raw[c].str.title()

        # Appointments: standardize status, parse dates
        df_appts = df_appts_raw.copy()
        df_appts["appointment_date"] = _dt(df_appts["appointment_date"], "%Y-%m-%d %H:%M:%S")
        df_appts["visit_type"] = df_appts["visit_type"].str.title()
        _st = df_appts["status"].str.lower().str.strip()
        df_appts["status"] = np.select(
            [_st.isin(["completed", "complete"]), _st.isin(["no-show", "noshow", "no show"]), _st.isin(["cancelled", "canceled", "cancel"])],
            ["Completed", "No-show", "Cancelled"], default="Unknown")
        df_appts["is_completed"] = (df_appts["status"] == "Completed").astype(int)
        df_appts["is_no_show"] = (df_appts["status"] == "No-show").astype(int)
        df_appts["is_cancelled"] = (df_appts["status"] == "Cancelled").astype(int)

        # Labs: numeric coercion, unknown when value or range is missing
        df_labs = df_labs_raw.copy()
        df_labs["test_date"] = _dt(df_labs["test_date"], "%Y-%m-%d %H:%M:%S")
        for c in ["result_value", "normal_range_min", "normal_range_max"]:
            df_labs[c] = pd.to_numeric(df_labs[c], errors="coerce")
        _unk = df_labs[["result_value", "normal_range_min", "normal_range_max"]].isna().any(axis=1)
        _low = df_labs["result_value"] < df_labs["normal_range_min"]
        _high = df_labs["result_value"] > df_labs["normal_range_max"]
        df_labs["normality_flag"] = np.where(_unk, "UNKNOWN", np.where(_low, "LOW", np.where(_high, "HIGH", "NORMAL")))
        df_labs["is_abnormal"] = df_labs["normality_flag"].isin(["LOW", "HIGH"]).astype(int)
        _crit = (df_labs["result_value"] > df_labs["normal_range_max"] * 1.5) | (df_labs["result_value"] < df_labs["normal_range_min"] * 0.6)
        _mod = (df_labs["result_value"] > df_labs["normal_range_max"] * 1.2) | (df_labs["result_value"] < df_labs["normal_range_min"] * 0.8)
        df_labs["severity_level"] = np.where(_unk, "UNKNOWN", np.where(df_labs["normality_flag"] == "NORMAL", "NORMAL",
                                    np.where(_crit, "CRITICAL", np.where(_mod, "MODERATE", "MILD"))))

        # Prescriptions
        df_rx = df_rx_raw.copy()
        df_rx["prescription_date"] = _dt(df_rx["prescription_date"], "%Y-%m-%d")
        df_rx["duration_in_days"] = pd.to_numeric(df_rx["duration_in_days"], errors="coerce").fillna(30)

        # Doctor Aggs
        doc_stats = df_appts.groupby("doctor_id").agg(
            lifetime_appointments=("appointment_id", "count"),
            lifetime_completed_appointments=("is_completed", "sum"),
            lifetime_no_show_appointments=("is_no_show", "sum"),
            lifetime_cancelled_appointments=("is_cancelled", "sum"),
            lifetime_unique_patients=("patient_id", "nunique")
        ).reset_index()
        doc_stats["completion_rate_pct"] = (doc_stats["lifetime_completed_appointments"] * 100.0 / doc_stats["lifetime_appointments"]).round(2)
        doc_stats["no_show_rate_pct"] = (doc_stats["lifetime_no_show_appointments"] * 100.0 / doc_stats["lifetime_appointments"]).round(2)
        doc_stats["cancellation_rate_pct"] = (doc_stats["lifetime_cancelled_appointments"] * 100.0 / doc_stats["lifetime_appointments"]).round(2)
        df_doctors = pd.merge(df_doctors_raw, doc_stats, on="doctor_id", how="left")
        _num = [c for c in doc_stats.columns if c != "doctor_id"]
        df_doctors[_num] = df_doctors[_num].fillna(0)
        
        # Patient Aggs
        pat_appts = df_appts.groupby("patient_id").agg(
            total_appointments=("appointment_id", "count"),
            total_completed_visits=("is_completed", "sum"),
            total_no_shows=("is_no_show", "sum"),
            last_visit_date=("appointment_date", "max")
        ).reset_index()
        pat_labs = df_labs.groupby("patient_id").agg(
            total_abnormal_labs=("is_abnormal", "sum"),
            critical_labs_count=("severity_level", lambda x: (x == "CRITICAL").sum())
        ).reset_index()
        pat_rx = df_rx.groupby("patient_id").agg(
            unique_medications_count=("medication", "nunique")
        ).reset_index()
        
        df_patients = df_patients_raw.copy()
        df_patients["date_of_birth"] = _dt(df_patients["date_of_birth"], "%Y-%m-%d")
        df_patients["registration_date"] = _dt(df_patients["registration_date"], "%Y-%m-%d")
        df_patients["age"] = (pd.Timestamp.today() - df_patients["date_of_birth"]).dt.days // 365
        df_patients.loc[(df_patients["age"] < 0) | (df_patients["age"] > 120), "age"] = np.nan
        _g = df_patients["gender"].str.lower().str.strip()
        df_patients["gender"] = np.select([_g.isin(["m", "male"]), _g.isin(["f", "female"])], ["Male", "Female"], default="Other")
        df_patients["city"] = df_patients["city"].str.title()
        df_patients["insurance_provider"] = df_patients["insurance_provider"].fillna("Self-Pay / None")
        df_patients = pd.merge(df_patients, pat_appts, on="patient_id", how="left")
        df_patients = pd.merge(df_patients, pat_labs, on="patient_id", how="left")
        df_patients = pd.merge(df_patients, pat_rx, on="patient_id", how="left")
        _agg = ["total_appointments", "total_completed_visits", "total_no_shows", "total_abnormal_labs", "critical_labs_count", "unique_medications_count"]
        df_patients[_agg] = df_patients[_agg].fillna(0)

        df_patients["days_since_last_visit"] = (pd.Timestamp.today() - df_patients["last_visit_date"]).dt.days.fillna(999)
        
        # Risk score calculation
        df_patients["risk_score"] = (
            (df_patients["age"] >= 65).astype(int) * 2 +
            (df_patients["total_no_shows"] >= 2).astype(int) * 2 +
            df_patients["total_abnormal_labs"] * 1 +
            df_patients["critical_labs_count"] * 2 +
            (df_patients["unique_medications_count"] >= 3).astype(int) * 2
        )
        df_patients["risk_level"] = np.where(df_patients["risk_score"] >= 6, "HIGH",
                                    np.where(df_patients["risk_score"] >= 3, "MEDIUM", "LOW"))
        df_summary = df_patients.copy()

    # Universal column normalization (lowercase and name aliasing)
    for df in [df_patients, df_doctors, df_appts, df_labs, df_rx, df_summary]:
        df.columns = [str(c).lower() for c in df.columns]

    if "patient_name" in df_patients.columns and "name" not in df_patients.columns:
        df_patients["name"] = df_patients["patient_name"]
    if "name" in df_patients.columns and "patient_name" not in df_patients.columns:
        df_patients["patient_name"] = df_patients["name"]

    if "doctor_name" in df_doctors.columns and "name" not in df_doctors.columns:
        df_doctors["name"] = df_doctors["doctor_name"]
    if "name" in df_doctors.columns and "doctor_name" not in df_doctors.columns:
        df_doctors["doctor_name"] = df_doctors["name"]

    if "appointment_date" in df_appts.columns:
        df_appts["appointment_date"] = pd.to_datetime(df_appts["appointment_date"], errors="coerce")

    if "test_date" in df_labs.columns:
        df_labs["test_date"] = pd.to_datetime(df_labs["test_date"], errors="coerce")

    return df_patients, df_doctors, df_appts, df_labs, df_rx, df_summary, is_snowflake

# Load master datasets
df_patients, df_doctors, df_appts, df_labs, df_rx, df_summary, is_snowflake = load_data()

# SIDEBAR NAVIGATION & REACTIVE GLOBAL FILTERS
st.sidebar.image("https://img.icons8.com/fluency/96/hospital-3.png", width=70)
st.sidebar.title("Health360 Analytics")
st.sidebar.caption(f"Environment: {'Snowflake Snowpark' if is_snowflake else 'Local Engine (DuckDB/CSV)'}")

# Query Parameter Extraction for Role-Based Context & Embedding
qp_role = st.query_params.get("role", "doctor").lower()
qp_patient_id = st.query_params.get("patient_id", "").strip()

nav_options = [
    "📊 Executive KPI Overview",
    "👤 Patient 360 View",
    "🚨 High-Risk Patient Alerts",
    "👨‍⚕️ Doctor Performance",
    "🧪 Lab Analytics & Monitoring",
    "💡 SME Business Use Cases"
]

if qp_role == "patient" and qp_patient_id:
    nav_options = ["👤 Patient 360 View"]
    st.sidebar.success(f"🔐 Authenticated Patient: **{qp_patient_id}**")

nav_page = st.sidebar.radio(
    "Navigation Menu",
    nav_options,
    index=0
)

st.sidebar.markdown("---")
st.sidebar.subheader("🔍 Interactive Global Filters")

# Filter 1: Clinical Department
dept_opts = sorted(df_doctors["department"].dropna().unique())
selected_dept = st.sidebar.multiselect(
    "Department",
    options=dept_opts,
    default=dept_opts,
    help="Filter by hospital medical departments"
)

# Filter 2: Patient Residential City
city_opts = sorted(df_patients["city"].dropna().unique())
selected_city = st.sidebar.multiselect(
    "Patient City",
    options=city_opts,
    default=city_opts,
    help="Filter by patient demographic location"
)

# Filter 3: Clinical Risk Level
risk_opts = ["HIGH", "MEDIUM", "LOW"]
selected_risk = st.sidebar.multiselect(
    "Risk Level",
    options=risk_opts,
    default=risk_opts,
    help="Filter by patient composite clinical risk tier"
)

# Filter 4: Date Range
min_appt_date = df_appts["appointment_date"].min().date() if "appointment_date" in df_appts.columns else None
max_appt_date = df_appts["appointment_date"].max().date() if "appointment_date" in df_appts.columns else None

if min_appt_date and max_appt_date:
    selected_date_range = st.sidebar.date_input(
        "Appointment Date Range",
        value=(min_appt_date, max_appt_date),
        min_value=min_appt_date,
        max_value=max_appt_date
    )
else:
    selected_date_range = None

# Filter 5: Lab Test Type
test_opts = sorted(df_labs["test_type"].dropna().unique()) if "test_type" in df_labs.columns else []
selected_test_types = st.sidebar.multiselect(
    "Diagnostic Test Type",
    options=test_opts,
    default=test_opts,
    help="Filter laboratory diagnostic biomarker tests"
)

# DYNAMIC FILTERING CASCADE
active_depts = selected_dept if selected_dept else dept_opts
active_cities = selected_city if selected_city else city_opts
active_risks = selected_risk if selected_risk else risk_opts
active_tests = selected_test_types if selected_test_types else test_opts

# 1. Filter Patients
f_patients = df_patients[
    (df_patients["city"].isin(active_cities)) & 
    (df_patients["risk_level"].isin(active_risks))
]

# 2. Filter Doctors
f_doctors = df_doctors[
    df_doctors["department"].isin(active_depts)
]

# 3. Filter Appointments (cross-filtering by patient IDs, doctor IDs, and Date Range)
p_ids = set(f_patients["patient_id"])
d_ids = set(f_doctors["doctor_id"])

f_appts = df_appts[
    df_appts["patient_id"].isin(p_ids) & 
    df_appts["doctor_id"].isin(d_ids)
]

if selected_date_range and isinstance(selected_date_range, tuple) and len(selected_date_range) == 2:
    start_dt = pd.to_datetime(selected_date_range[0])
    end_dt = pd.to_datetime(selected_date_range[1]) + pd.Timedelta(days=1)
    f_appts = f_appts[
        (f_appts["appointment_date"] >= start_dt) & 
        (f_appts["appointment_date"] <= end_dt)
    ]

# 4. Filter Labs
f_labs = df_labs[
    df_labs["patient_id"].isin(p_ids) & 
    df_labs["test_type"].isin(active_tests)
]

# 5. Filter Prescriptions
f_rx = df_rx[
    df_rx["patient_id"].isin(p_ids) & 
    df_rx["doctor_id"].isin(d_ids)
]

# Display filter summary in sidebar
st.sidebar.info(f"📊 Active Cohort: **{len(f_patients):,}** Patients | **{len(f_doctors):,}** Doctors | **{len(f_appts):,}** Visits | **{len(f_labs):,}** Labs")

# PAGE 1: EXECUTIVE KPI OVERVIEW
if nav_page == "📊 Executive KPI Overview":
    st.markdown('<div class="main-header">Health360 Enterprise Executive Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Unified clinical, operational, and financial intelligence with reactive cross-dimensional filtering.</div>', unsafe_allow_html=True)
    
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Filtered Patients", f"{len(f_patients):,}", f"{len(f_patients)/max(len(df_patients), 1)*100:.0f}% of total")
    with col2:
        st.metric("Active Providers", f"{len(f_doctors):,}", f"{f_doctors['department'].nunique()} Depts")
    with col3:
        completed_count = (f_appts["status"] == "Completed").sum() if "status" in f_appts.columns else f_appts.get("is_completed", pd.Series([0])).sum()
        completed_rate = (completed_count / max(len(f_appts), 1)) * 100
        st.metric("Visit Completion Rate", f"{completed_rate:.1f}%", f"{completed_count:,} Encounters")
    with col4:
        high_risk_count = (f_patients["risk_level"] == "HIGH").sum()
        st.metric("High-Risk Patients", f"{high_risk_count:,}", "Requires Triage")
    with col5:
        abnormal_count = f_labs["is_abnormal"].sum() if "is_abnormal" in f_labs.columns else (f_labs.get("normality_flag") != "NORMAL").sum()
        abnormal_rate = (abnormal_count / max(len(f_labs), 1)) * 100
        st.metric("Abnormal Lab Rate", f"{abnormal_rate:.1f}%", f"{abnormal_count:,} Alerts")
        
    st.markdown("---")
    
    col_left, col_right = st.columns([1, 1])
    with col_left:
        st.subheader("Appointment Status Breakdown")
        if "status" in f_appts.columns and not f_appts.empty:
            status_counts = f_appts["status"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            st.bar_chart(status_counts.set_index("Status"))
        else:
            st.info("No appointment encounters match current filters.")
        
    with col_right:
        st.subheader("Patient Risk Tier Distribution")
        if not f_patients.empty:
            risk_counts = f_patients["risk_level"].value_counts().reset_index()
            risk_counts.columns = ["Risk Level", "Patients"]
            st.bar_chart(risk_counts.set_index("Risk Level"))
        else:
            st.info("No patients match current filters.")

    st.markdown("---")
    st.subheader("Filtered Outpatient Encounters Feed")
    appt_cols = [c for c in ["appointment_id", "patient_id", "doctor_id", "appointment_date", "visit_type", "status"] if c in f_appts.columns]
    st.dataframe(f_appts.head(15)[appt_cols], use_container_width=True)

# PAGE 2: PATIENT 360 VIEW
elif nav_page == "👤 Patient 360 View":
    st.markdown('<div class="main-header">Patient 360 Longitudinal Profile</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Holistic 360-degree patient view integrating demographics, visit timelines, lab trends, and active regimens.</div>', unsafe_allow_html=True)
    
    patient_pool = f_patients if not f_patients.empty else df_patients
    
    if patient_pool.empty:
        st.warning("No patients match your current filter selections. Please broaden your city or risk tier filters in the sidebar.")
    else:
        pat_list = list(patient_pool["patient_id"].values)
        if qp_role == "patient" and qp_patient_id and qp_patient_id in list(df_patients["patient_id"].values):
            pat_options = [qp_patient_id]
            default_idx = 0
        else:
            pat_options = pat_list
            default_idx = pat_options.index(qp_patient_id) if (qp_patient_id in pat_options) else 0

        pat_selector = st.selectbox(
            "Select Patient ID to Inspect:" if qp_role != "patient" else "Viewing Medical Record for Patient ID:",
            options=pat_options,
            index=default_idx
        )
        
        pat_match = df_patients[df_patients["patient_id"] == pat_selector]
        if not pat_match.empty:
            pat_info = pat_match.iloc[0]
            
            p_col1, p_col2, p_col3, p_col4 = st.columns(4)
            with p_col1:
                p_name = pat_info.get("name", pat_info.get("patient_name", "N/A"))
                st.markdown(f"**Name:** {p_name}")
                st.markdown(f"**Age / Gender:** {pat_info.get('age', 'N/A')} yrs | {pat_info.get('gender', 'N/A')}")
            with p_col2:
                st.markdown(f"**City:** {pat_info.get('city', 'N/A')}")
                st.markdown(f"**Insurance:** {pat_info.get('insurance_provider', 'N/A')}")
            with p_col3:
                r_level = str(pat_info.get('risk_level', 'LOW'))
                r_score = pat_info.get('risk_score', pat_info.get('total_risk_score', 0))
                risk_badge = f"<span class='badge-{r_level.lower()}'>{r_level} RISK (Score: {r_score})</span>"
                st.markdown(f"**Clinical Risk:** {risk_badge}", unsafe_allow_html=True)
                st.markdown(f"**Days Since Last Visit:** {int(pat_info.get('days_since_last_visit', 0))} days")
            with p_col4:
                st.markdown(f"**Completed Visits:** {int(pat_info.get('total_completed_visits', 0))}")
                st.markdown(f"**No-Shows:** {int(pat_info.get('total_no_shows', 0))}")
                
            st.markdown("---")
            
            tab1, tab2, tab3 = st.tabs(["🧪 Lab Trends & Biomarkers", "💊 Active Prescriptions", "📅 Visit History Timeline"])
            
            with tab1:
                st.subheader("Longitudinal Laboratory Biomarkers")
                pat_labs = df_labs[df_labs["patient_id"] == pat_selector]
                if not pat_labs.empty:
                    if "test_date" in pat_labs.columns:
                        pat_labs = pat_labs.sort_values("test_date")
                    l_cols = [c for c in ["lab_result_id", "test_type", "result_value", "unit", "normal_range_min", "normal_range_max", "normality_flag", "severity_level", "test_date"] if c in pat_labs.columns]
                    st.dataframe(pat_labs[l_cols], use_container_width=True)
                    
                    if "test_type" in pat_labs.columns and "result_value" in pat_labs.columns:
                        selected_test = st.selectbox("Select Test for Trend Analysis", options=pat_labs["test_type"].unique())
                        test_subset = pat_labs[pat_labs["test_type"] == selected_test]
                        if "test_date" in test_subset.columns:
                            st.line_chart(test_subset.set_index("test_date")["result_value"])
                else:
                    st.info("No laboratory records found for this patient.")
                    
            with tab2:
                st.subheader("Prescribed Pharmacological Orders")
                pat_rx = df_rx[df_rx["patient_id"] == pat_selector]
                if not pat_rx.empty:
                    rx_cols = [c for c in ["prescription_id", "medication", "dosage", "duration_in_days", "prescription_date"] if c in pat_rx.columns]
                    st.dataframe(pat_rx[rx_cols], use_container_width=True)
                else:
                    st.info("No active prescriptions on file.")
                    
            with tab3:
                st.subheader("Appointment History Timeline")
                pat_appts = df_appts[df_appts["patient_id"] == pat_selector]
                if not pat_appts.empty:
                    if "appointment_date" in pat_appts.columns:
                        pat_appts = pat_appts.sort_values("appointment_date", ascending=False)
                    ap_cols = [c for c in ["appointment_id", "doctor_id", "appointment_date", "visit_type", "status"] if c in pat_appts.columns]
                    st.dataframe(pat_appts[ap_cols], use_container_width=True)
                else:
                    st.info("No appointment encounters found for this patient.")

# PAGE 3: HIGH-RISK PATIENT ALERTS
elif nav_page == "🚨 High-Risk Patient Alerts":
    st.markdown('<div class="main-header">High-Risk Patient Triage & Clinical Alerts</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Automated rule-based risk classification dynamically reflecting active department & demographic filters.</div>', unsafe_allow_html=True)
    
    score_col = "risk_score" if "risk_score" in f_patients.columns else "total_risk_score"
    high_risk_pats = f_patients[f_patients["risk_level"] == "HIGH"]
    if score_col in high_risk_pats.columns:
        high_risk_pats = high_risk_pats.sort_values(score_col, ascending=False)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("High-Risk Filtered Cohort", len(high_risk_pats))
    with col2:
        overdue_pats = (high_risk_pats["days_since_last_visit"] > 90).sum() if "days_since_last_visit" in high_risk_pats.columns else 0
        st.metric("Overdue Follow-ups (>90 days)", overdue_pats, "Requires Immediate Outreach")
    with col3:
        crit_labs = (high_risk_pats["critical_labs_count"] > 0).sum() if "critical_labs_count" in high_risk_pats.columns else 0
        st.metric("Critical Biomarker Alerts", crit_labs, "Urgent Review")
        
    st.markdown("---")
    st.subheader("Priority Clinical Triage Queue")
    
    desired_cols = [
        "patient_id", "name", "age", "gender", "city", "insurance_provider",
        score_col, "risk_level", "total_no_shows", "total_abnormal_labs",
        "critical_labs_count", "days_since_last_visit"
    ]
    avail_cols = [c for c in desired_cols if c in high_risk_pats.columns]
    st.dataframe(high_risk_pats[avail_cols], use_container_width=True)

# PAGE 4: DOCTOR PERFORMANCE
elif nav_page == "👨‍⚕️ Doctor Performance":
    st.markdown('<div class="main-header">Doctor & Specialty Performance Analytics</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Operational KPIs monitoring completion rate, no-show rate, and cancellation volume across filtered departments.</div>', unsafe_allow_html=True)
    
    d_col1, d_col2, d_col3, d_col4 = st.columns(4)
    with d_col1:
        avg_comp = f_doctors["completion_rate_pct"].mean() if "completion_rate_pct" in f_doctors.columns and not f_doctors.empty else 0.0
        st.metric("Avg Department Completion", f"{avg_comp:.1f}%")
    with d_col2:
        avg_noshow = f_doctors["no_show_rate_pct"].mean() if "no_show_rate_pct" in f_doctors.columns and not f_doctors.empty else 0.0
        st.metric("Avg No-Show Rate", f"{avg_noshow:.1f}%")
    with d_col3:
        avg_cancel = f_doctors["cancellation_rate_pct"].mean() if "cancellation_rate_pct" in f_doctors.columns and not f_doctors.empty else 0.0
        st.metric("Avg Cancellation Rate", f"{avg_cancel:.1f}%")
    with d_col4:
        total_encounters = f_doctors["lifetime_appointments"].sum() if "lifetime_appointments" in f_doctors.columns and not f_doctors.empty else len(f_appts)
        st.metric("Total Encounters", f"{int(total_encounters):,}")
        
    st.markdown("---")
    st.subheader("Filtered Provider Performance Scorecard")
    
    doc_cols = [c for c in [
        "doctor_id", "name", "department", "specialty", 
        "lifetime_appointments", "lifetime_completed_appointments", 
        "completion_rate_pct", "no_show_rate_pct", "cancellation_rate_pct"
    ] if c in f_doctors.columns]
    
    sort_col = "lifetime_appointments" if "lifetime_appointments" in f_doctors.columns else doc_cols[0]
    st.dataframe(f_doctors[doc_cols].sort_values(sort_col, ascending=False), use_container_width=True)

# PAGE 5: LAB ANALYTICS & MONITORING
elif nav_page == "🧪 Lab Analytics & Monitoring":
    st.markdown('<div class="main-header">Laboratory Surveillance & Test Severity Trends</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Diagnostic test distribution, abnormal rate trends, and clinical outlier detection across filtered tests and cohorts.</div>', unsafe_allow_html=True)
    
    l_col1, l_col2, l_col3 = st.columns(3)
    with l_col1:
        st.metric("Filtered Tests Conducted", f"{len(f_labs):,}")
    with l_col2:
        crit_count = (f_labs["severity_level"] == "CRITICAL").sum() if "severity_level" in f_labs.columns else 0
        st.metric("Critical Results", f"{crit_count:,}", f"{(crit_count/max(len(f_labs), 1)*100):.1f}% of active")
    with l_col3:
        mod_count = (f_labs["severity_level"] == "MODERATE").sum() if "severity_level" in f_labs.columns else 0
        st.metric("Moderate Deviations", f"{mod_count:,}")
        
    st.markdown("---")
    st.subheader("Test Volume & Abnormal Ratio by Test Type")
    
    if "test_type" in f_labs.columns and not f_labs.empty:
        if "is_abnormal" not in f_labs.columns:
            f_labs["is_abnormal"] = (f_labs["normality_flag"] != "NORMAL").astype(int)
            
        lab_summary = f_labs.groupby("test_type").agg(
            Total_Tests=("lab_result_id", "count"),
            Abnormal_Tests=("is_abnormal", "sum")
        ).reset_index()
        lab_summary["Abnormal_Rate_Pct"] = (lab_summary["Abnormal_Tests"] * 100.0 / lab_summary["Total_Tests"]).round(2)
        
        st.dataframe(lab_summary.sort_values("Abnormal_Rate_Pct", ascending=False), use_container_width=True)
        st.bar_chart(lab_summary.set_index("test_type")["Abnormal_Rate_Pct"])
    else:
        st.info("No laboratory tests match the active filters.")

# PAGE 6: SME BUSINESS USE CASES
elif nav_page == "💡 SME Business Use Cases":
    st.markdown('<div class="main-header">SME Business Value & Healthcare Organization Impact</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Industry-grade use cases delivering measurable clinical outcome improvements and financial recovery.</div>', unsafe_allow_html=True)
    
    b_tab1, b_tab2, b_tab3 = st.tabs([
        "💰 Clinic Revenue Leakage & Overbooking", 
        "🩺 Chronic Care Gap Intervention", 
        "💊 Geriatric Polypharmacy Protection"
    ])
    
    with b_tab1:
        st.subheader("Revenue Leakage from Patient No-Shows & Late Cancellations")
        st.markdown("""
        **Business Challenge:** Clinics lose substantial consultation revenue when patients fail to attend booked appointment slots.
        By modeling department-specific consult fees ($250 for specialty, $150 for general), we estimate lost revenue and generate automated slot overbooking recommendations.
        """)
        
        rev_loss = f_doctors.copy()
        rev_loss["rate"] = np.where(rev_loss["department"].isin(['Cardiology', 'Neurology', 'Oncology', 'Orthopedics']), 250.0, 150.0)
        no_show_col = rev_loss["lifetime_no_show_appointments"] if "lifetime_no_show_appointments" in rev_loss.columns else 0
        cancel_col = rev_loss["lifetime_cancelled_appointments"] if "lifetime_cancelled_appointments" in rev_loss.columns else 0
        
        rev_loss["no_show_loss"] = no_show_col * rev_loss["rate"]
        rev_loss["cancel_loss"] = cancel_col * (rev_loss["rate"] * 0.5)
        rev_loss["total_loss"] = rev_loss["no_show_loss"] + rev_loss["cancel_loss"]
        
        tot_loss = rev_loss["total_loss"].sum()
        st.metric("Total Estimated Clinic Revenue Leakage", f"${tot_loss:,.2f}", "Recoverable with Smart Overbooking")
        
        if not rev_loss.empty:
            dept_loss = rev_loss.groupby("department")["total_loss"].sum().reset_index()
            st.bar_chart(dept_loss.set_index("department"))
            
            r_cols = [c for c in ["doctor_id", "name", "department", "lifetime_appointments", "no_show_rate_pct", "total_loss"] if c in rev_loss.columns]
            st.dataframe(rev_loss[r_cols].sort_values("total_loss", ascending=False), use_container_width=True)
        
    with b_tab2:
        st.subheader("Proactive Chronic Care Gap Identification")
        st.markdown("""
        **Clinical Value:** Uncontrolled diabetic or hypertensive patients overdue for follow-up (>90 days) face high emergency hospitalization risks.
        Health360 automatically triages these patients for targeted nurse outreach and remote patient monitoring.
        """)
        
        days_col = "days_since_last_visit" if "days_since_last_visit" in f_patients.columns else None
        if days_col:
            care_gaps = f_patients[f_patients[days_col] > 90].copy()
            st.metric("Overdue Chronic Patients Identified", len(care_gaps))
            cg_cols = [c for c in ["patient_id", "name", "age", "city", "insurance_provider", "risk_level", "days_since_last_visit", "total_abnormal_labs"] if c in care_gaps.columns]
            st.dataframe(care_gaps[cg_cols], use_container_width=True)
        
    with b_tab3:
        st.subheader("Geriatric Polypharmacy & Drug Interaction Safeguards")
        st.markdown("""
        **Pharmacovigilance Value:** Elderly patients (age 60+) taking 3 or more concurrent medications are flagged for mandatory clinical pharmacist medication reconciliation.
        """)
        
        med_cnt_col = "unique_medications_count" if "unique_medications_count" in f_patients.columns else None
        if med_cnt_col and "age" in f_patients.columns:
            poly_pats = f_patients[(f_patients["age"] >= 60) & (f_patients[med_cnt_col] >= 3)]
            st.metric("Elderly Patients at Polypharmacy Risk", len(poly_pats))
            poly_cols = [c for c in ["patient_id", "name", "age", med_cnt_col, "risk_level", "city"] if c in poly_pats.columns]
            st.dataframe(poly_pats[poly_cols], use_container_width=True)

# Footer
st.markdown("---")
st.caption("Health360 Platform | Built with Snowflake, dbt Core, AWS S3 & Streamlit | Enterprise Healthcare Analytics Capstone")

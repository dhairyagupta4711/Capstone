"""
Health360 Synthetic Data Generator
Generates realistic, de-identified healthcare data for Batch 1 (Initial Load) and Batch 2 (Incremental / CDC Refresh).
Produces: Patients, Doctors, Appointments, Lab Results, Prescriptions.
"""

import os
import random
import csv
import argparse
from datetime import datetime, timedelta

# Set seeds for reproducibility
random.seed(42)
# Separate generator for defect injection so the clean data is identical with or without defects
defect_rng = random.Random(7)

# Batch size (number of Batch 1 patients). Everything else scales from this.
# Override: python generate_synthetic_data.py --patients 50000
N_PATIENTS = 10000
INJECT_DEFECTS = True        # nulls, bad formats, variants, duplicates (all cleanable by dbt staging)
INJECT_HARD_DEFECTS = False  # orphan keys, negative durations, inverted ranges (make dbt tests FAIL)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BATCH_1_DIR = os.path.join(BASE_DIR, "batch_1")
BATCH_2_DIR = os.path.join(BASE_DIR, "batch_2")

os.makedirs(BATCH_1_DIR, exist_ok=True)
os.makedirs(BATCH_2_DIR, exist_ok=True)

# Reference data
FIRST_NAMES_M = ["Aarav", "Rohan", "Vikram", "Kabir", "Aditya", "Siddharth", "Rahul", "Amit", "Karan", "Arjun", 
                 "James", "Michael", "David", "John", "Robert", "William", "Richard", "Joseph", "Thomas", "Charles"]
FIRST_NAMES_F = ["Priya", "Ananya", "Sneha", "Pooja", "Isha", "Rhea", "Kavya", "Deepika", "Shreya", "Neha",
                 "Mary", "Patricia", "Jennifer", "Linda", "Elizabeth", "Barbara", "Susan", "Jessica", "Sarah", "Karen"]
LAST_NAMES = ["Sharma", "Verma", "Patel", "Gupta", "Mehta", "Iyer", "Nair", "Reddy", "Singh", "Chopra",
              "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]

CITIES = ["Mumbai", "Bengaluru", "Delhi", "Hyderabad", "Chennai", "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Chandigarh"]
INSURANCE_PROVIDERS = ["Star Health", "HDFC ERGO", "Care Health", "ICICI Lombard", "Max Bupa", "Bajaj Allianz", "Tata AIG", "Self-Pay / None"]

DEPARTMENTS_SPECIALTIES = {
    "Cardiology": ["Interventional Cardiology", "Electrophysiology", "Heart Failure Specialist"],
    "Endocrinology": ["Diabetology", "Thyroid Specialist", "Metabolic Disorders"],
    "General Medicine": ["Internal Medicine", "Family Practice", "Primary Care"],
    "Neurology": ["Clinical Neurology", "Stroke Specialist", "Epileptology"],
    "Orthopedics": ["Joint Replacement", "Spine Surgery", "Sports Medicine"],
    "Pediatrics": ["General Pediatrics", "Pediatric Cardiology", "Neonatology"],
    "Nephrology": ["Renal Care", "Dialysis Specialist", "Transplant Nephrology"],
    "Pulmonology": ["Respiratory Medicine", "Sleep Medicine", "Critical Care Pulmonology"],
    "Oncology": ["Medical Oncology", "Surgical Oncology", "Hematology-Oncology"],
    "Dermatology": ["Clinical Dermatology", "Dermatopathology", "Pediatric Dermatology"]
}

VISIT_TYPES = ["Consultation", "Follow-up", "Routine Checkup", "Emergency", "Specialist Review"]

LAB_TEST_DEFINITIONS = {
    "HbA1c": {"unit": "%", "min_norm": 4.0, "max_norm": 5.6, "low_range": (3.2, 3.9), "high_range": (5.7, 12.5)},
    "Fasting Blood Glucose": {"unit": "mg/dL", "min_norm": 70.0, "max_norm": 99.0, "low_range": (45.0, 69.0), "high_range": (100.0, 320.0)},
    "Total Cholesterol": {"unit": "mg/dL", "min_norm": 125.0, "max_norm": 200.0, "low_range": (90.0, 124.0), "high_range": (201.0, 380.0)},
    "Serum Creatinine": {"unit": "mg/dL", "min_norm": 0.6, "max_norm": 1.2, "low_range": (0.3, 0.5), "high_range": (1.3, 5.5)},
    "Hemoglobin": {"unit": "g/dL", "min_norm": 12.0, "max_norm": 17.5, "low_range": (6.5, 11.9), "high_range": (17.6, 21.0)},
    "Blood Pressure Systolic": {"unit": "mmHg", "min_norm": 90.0, "max_norm": 120.0, "low_range": (70.0, 89.0), "high_range": (121.0, 210.0)},
    "ALT / SGPT": {"unit": "U/L", "min_norm": 7.0, "max_norm": 56.0, "low_range": (3.0, 6.0), "high_range": (57.0, 240.0)},
    "TSH": {"unit": "uIU/mL", "min_norm": 0.4, "max_norm": 4.0, "low_range": (0.05, 0.39), "high_range": (4.1, 18.0)}
}

MEDICATIONS = [
    {"name": "Metformin", "dosages": ["500mg", "850mg", "1000mg"], "dept": "Endocrinology"},
    {"name": "Atorvastatin", "dosages": ["10mg", "20mg", "40mg", "80mg"], "dept": "Cardiology"},
    {"name": "Lisinopril", "dosages": ["5mg", "10mg", "20mg"], "dept": "Cardiology"},
    {"name": "Amlodipine", "dosages": ["2.5mg", "5mg", "10mg"], "dept": "Cardiology"},
    {"name": "Levothyroxine", "dosages": ["25mcg", "50mcg", "100mcg"], "dept": "Endocrinology"},
    {"name": "Omeprazole", "dosages": ["20mg", "40mg"], "dept": "General Medicine"},
    {"name": "Amoxicillin", "dosages": ["250mg", "500mg"], "dept": "General Medicine"},
    {"name": "Gabapentin", "dosages": ["100mg", "300mg", "600mg"], "dept": "Neurology"},
    {"name": "Losartan", "dosages": ["25mg", "50mg", "100mg"], "dept": "Cardiology"},
    {"name": "Metoprolol", "dosages": ["25mg", "50mg", "100mg"], "dept": "Cardiology"},
    {"name": "Albuterol Inhaler", "dosages": ["90mcg/actuation", "180mcg"], "dept": "Pulmonology"},
    {"name": "Hydrochlorothiazide", "dosages": ["12.5mg", "25mg"], "dept": "Cardiology"},
    {"name": "Ibuprofen", "dosages": ["400mg", "600mg", "800mg"], "dept": "Orthopedics"},
    {"name": "Montelukast", "dosages": ["5mg", "10mg"], "dept": "Pulmonology"},
    {"name": "Insulin Glargine", "dosages": ["100 units/mL (10 units)", "100 units/mL (20 units)"], "dept": "Endocrinology"}
]

def random_date(start_date, end_date):
    delta = end_date - start_date
    int_delta = (delta.days * 24 * 60 * 60) + delta.seconds
    random_second = random.randrange(int_delta)
    return start_date + timedelta(seconds=random_second)

# -------------------------------------------------------------
# DEFECT INJECTION (simulates dirty real-world source data)
# -------------------------------------------------------------
def _pick(rules, value):
    """rules = [(probability, fn), ...]. At most one rule fires per value."""
    r = defect_rng.random()
    acc = 0.0
    for prob, fn in rules:
        acc += prob
        if r < acc:
            return fn(value)
    return value


def inject_defects(rows, column_rules, dup_rate=0.01, hard_fn=None):
    """Returns a new list of rows with defects. Primary keys are never corrupted,
    so staging can still dedupe and join."""
    if not INJECT_DEFECTS:
        return rows
    out = []
    for row in rows:
        row = dict(row)
        for col, rules in column_rules.items():
            row[col] = _pick(rules, row[col])
        if INJECT_HARD_DEFECTS and hard_fn:
            hard_fn(row)
        out.append(row)
        if defect_rng.random() < dup_rate:
            out.append(dict(row))  # exact duplicate row (staging keeps one per id)
    return out


NULL = lambda v: ""
BAD_DATES = ["unknown", "31/02/1990", "1990-13-45", "N/A", "0000-00-00", "tbd"]
BAD_NUMS = ["N/A", "pending", "abc", "--", "ND"]
bad_date = lambda v: defect_rng.choice(BAD_DATES)
bad_num = lambda v: defect_rng.choice(BAD_NUMS)
messy_case = lambda v: defect_rng.choice([str(v).upper(), str(v).lower(), "  " + str(v) + "  ", str(v) + " "])
GENDER_VARIANTS = {"Male": ["M", "male", "MALE", "m", " Male "],
                   "Female": ["F", "female", "FEMALE", "f", " Female "],
                   "Other": ["other", "O", "Non-binary", "unknown"]}
gender_variant = lambda v: defect_rng.choice(GENDER_VARIANTS.get(v, [v]))
STATUS_VARIANTS = {"Completed": ["completed", "COMPLETED", "Complete", " Completed "],
                   "No-show": ["no-show", "No Show", "noshow", "NO-SHOW"],
                   "Cancelled": ["cancelled", "Canceled", "CANCELLED", "cancel"]}
status_variant = lambda v: defect_rng.choice(STATUS_VARIANTS.get(v, [v]))


def wrong_date_fmt(v):
    v = str(v)
    try:
        return datetime.strptime(v[:10], "%Y-%m-%d").strftime("%d/%m/%Y") + v[10:]
    except ValueError:
        return v


def to_float_outlier(v):
    try:
        return round(float(v) * defect_rng.choice([5, 10, 0.1]), 2)
    except (TypeError, ValueError):
        return v


# Hard defects: these deliberately violate dbt tests / referential integrity
def _hard_patient(r):
    if defect_rng.random() < 0.003:
        r["date_of_birth"] = "2090-01-01"   # future DOB -> negative age


def _hard_appt(r):
    if defect_rng.random() < 0.005:
        r["doctor_id"] = ""                  # Completed visit with no doctor (fails singular test)
    if defect_rng.random() < 0.004:
        r["patient_id"] = "PAT_99999"        # orphan foreign key
    if defect_rng.random() < 0.003:
        r["status"] = "Rescheduled"          # not in accepted_values


def _hard_lab(r):
    if defect_rng.random() < 0.003:
        r["normal_range_min"], r["normal_range_max"] = r["normal_range_max"], r["normal_range_min"]


def _hard_rx(r):
    if defect_rng.random() < 0.004:
        r["duration_in_days"] = defect_rng.choice([0, -7, -30])


PATIENT_RULES = {
    "name": [(0.010, NULL), (0.020, messy_case)],
    "date_of_birth": [(0.015, NULL), (0.010, bad_date), (0.010, wrong_date_fmt)],
    "gender": [(0.020, NULL), (0.050, gender_variant)],
    "city": [(0.020, NULL), (0.030, messy_case)],
    "insurance_provider": [(0.050, NULL), (0.010, messy_case)],
    "registration_date": [(0.010, NULL), (0.010, bad_date)],
}
DOCTOR_RULES = {
    "specialty": [(0.100, messy_case)],
    "department": [(0.100, messy_case)],
}
APPT_RULES = {
    "appointment_date": [(0.010, NULL), (0.010, bad_date), (0.010, wrong_date_fmt)],
    "visit_type": [(0.015, NULL), (0.030, messy_case)],
    "status": [(0.080, status_variant)],
}
LAB_RULES = {
    "result_value": [(0.020, NULL), (0.010, bad_num), (0.005, to_float_outlier)],
    "unit": [(0.020, NULL)],
    "normal_range_min": [(0.010, NULL)],
    "normal_range_max": [(0.010, NULL)],
    "test_date": [(0.010, NULL), (0.010, bad_date)],
}
RX_RULES = {
    "dosage": [(0.020, NULL)],
    "medication": [(0.015, NULL), (0.020, lambda v: "  " + str(v) + " ")],
    "duration_in_days": [(0.030, NULL), (0.010, bad_num)],
    "prescription_date": [(0.010, NULL), (0.010, bad_date)],
}


def generate_datasets():
    print("Generating Health360 Data: Batch 1 & Batch 2...")
    
    # -------------------------------------------------------------
    # 1. DOCTORS (50 doctors)
    # -------------------------------------------------------------
    doctors = []
    doc_id = 1
    for dept, specs in DEPARTMENTS_SPECIALTIES.items():
        # 5 doctors per department
        for i in range(5):
            gender = random.choice(["M", "F"])
            first = random.choice(FIRST_NAMES_M if gender == "M" else FIRST_NAMES_F)
            last = random.choice(LAST_NAMES)
            specialty = random.choice(specs)
            doctors.append({
                "doctor_id": f"DOC_{doc_id:04d}",
                "name": f"Dr. {first} {last}",
                "specialty": specialty,
                "department": dept
            })
            doc_id += 1

    # -------------------------------------------------------------
    # 2. PATIENTS (Batch 1: N_PATIENTS patients, default 10,000)
    # -------------------------------------------------------------
    patients_b1 = []
    high_risk_patient_ids = set() # ~10% high risk patients
    
    start_reg = datetime(2023, 1, 1)
    end_reg = datetime(2024, 6, 30)
    
    for p_id in range(1, N_PATIENTS + 1):
        pid_str = f"PAT_{p_id:05d}"
        gender = random.choice(["Male", "Female", "Other"])
        if gender == "Male":
            first = random.choice(FIRST_NAMES_M)
        elif gender == "Female":
            first = random.choice(FIRST_NAMES_F)
        else:
            first = random.choice(FIRST_NAMES_M + FIRST_NAMES_F)
        last = random.choice(LAST_NAMES)
        
        # Age distribution: 18 - 85 years
        # Slight bias towards older cohort for realistic healthcare chronic burden
        age_weight = random.random()
        if age_weight < 0.25: # Young adult 18-35
            dob = datetime.now() - timedelta(days=random.randint(18*365, 35*365))
        elif age_weight < 0.65: # Middle age 36-60
            dob = datetime.now() - timedelta(days=random.randint(36*365, 60*365))
        else: # Senior 61-88
            dob = datetime.now() - timedelta(days=random.randint(61*365, 88*365))
            if random.random() < 0.35:
                high_risk_patient_ids.add(pid_str)
                
        city = random.choice(CITIES)
        insurance = random.choice(INSURANCE_PROVIDERS)
        reg_date = random_date(start_reg, end_reg).strftime("%Y-%m-%d")
        
        patients_b1.append({
            "patient_id": pid_str,
            "name": f"{first} {last}",
            "date_of_birth": dob.strftime("%Y-%m-%d"),
            "gender": gender,
            "city": city,
            "insurance_provider": insurance,
            "registration_date": reg_date
        })

    # -------------------------------------------------------------
    # 3. APPOINTMENTS (Batch 1: ~4,500 appointments)
    # -------------------------------------------------------------
    appointments_b1 = []
    lab_results_b1 = []
    prescriptions_b1 = []
    
    appt_counter = 1
    lab_counter = 1
    rx_counter = 1
    
    start_appt = datetime(2023, 7, 1)
    end_appt = datetime(2024, 10, 31)
    
    for pat in patients_b1:
        pid = pat["patient_id"]
        is_high_risk = pid in high_risk_patient_ids
        
        # High risk patients have 5 to 10 visits; normal have 1 to 4 visits
        num_visits = random.randint(5, 9) if is_high_risk else random.randint(1, 4)
        
        pat_reg_dt = datetime.strptime(pat["registration_date"], "%Y-%m-%d")
        earliest_visit = max(start_appt, pat_reg_dt)
        
        for v in range(num_visits):
            appt_id = f"APT_{appt_counter:06d}"
            appt_counter += 1
            
            doc = random.choice(doctors)
            visit_date = random_date(earliest_visit, end_appt)
            visit_type = random.choice(VISIT_TYPES)
            
            # Status distribution: ~80% Completed, ~12% No-show, ~8% Cancelled
            status_rand = random.random()
            if is_high_risk and random.random() < 0.20:
                # High risk has slightly higher no-show probability
                status = "No-show"
            elif status_rand < 0.80:
                status = "Completed"
            elif status_rand < 0.92:
                status = "No-show"
            else:
                status = "Cancelled"
                
            appointments_b1.append({
                "appointment_id": appt_id,
                "patient_id": pid,
                "doctor_id": doc["doctor_id"],
                "appointment_date": visit_date.strftime("%Y-%m-%d %H:%M:%S"),
                "visit_type": visit_type,
                "status": status
            })
            
            # If completed, generate Lab Results & Prescriptions
            if status == "Completed":
                # Labs: 1 to 3 labs per completed visit
                num_labs = random.randint(2, 4) if is_high_risk else (random.randint(1, 2) if random.random() < 0.7 else 0)
                chosen_tests = random.sample(list(LAB_TEST_DEFINITIONS.keys()), k=min(num_labs, len(LAB_TEST_DEFINITIONS)))
                
                for test_name in chosen_tests:
                    test_def = LAB_TEST_DEFINITIONS[test_name]
                    min_norm = test_def["min_norm"]
                    max_norm = test_def["max_norm"]
                    
                    # High risk patients have 55% chance of abnormal results; normal has ~15%
                    is_abnormal = random.random() < 0.55 if is_high_risk else random.random() < 0.15
                    
                    if not is_abnormal:
                        val = round(random.uniform(min_norm, max_norm), 2)
                    else:
                        # Decide low or high
                        if random.random() < 0.75: # mostly high for lipid, glucose, BP, creatinine
                            val = round(random.uniform(test_def["high_range"][0], test_def["high_range"][1]), 2)
                        else:
                            val = round(random.uniform(test_def["low_range"][0], test_def["low_range"][1]), 2)
                            
                    lab_results_b1.append({
                        "lab_result_id": f"LAB_{lab_counter:07d}",
                        "patient_id": pid,
                        "appointment_id": appt_id,
                        "test_type": test_name,
                        "result_value": val,
                        "unit": test_def["unit"],
                        "normal_range_min": min_norm,
                        "normal_range_max": max_norm,
                        "test_date": (visit_date + timedelta(hours=random.randint(1, 24))).strftime("%Y-%m-%d %H:%M:%S")
                    })
                    lab_counter += 1
                
                # Prescriptions: 1 to 3 prescriptions
                num_rx = random.randint(2, 4) if is_high_risk else (random.randint(1, 2) if random.random() < 0.65 else 0)
                chosen_meds = random.sample(MEDICATIONS, k=min(num_rx, len(MEDICATIONS)))
                
                for med in chosen_meds:
                    dosage = random.choice(med["dosages"])
                    duration = random.choice([7, 14, 30, 60, 90])
                    prescriptions_b1.append({
                        "prescription_id": f"RX_{rx_counter:07d}",
                        "patient_id": pid,
                        "doctor_id": doc["doctor_id"],
                        "appointment_id": appt_id,
                        "medication": med["name"],
                        "dosage": dosage,
                        "duration_in_days": duration,
                        "prescription_date": visit_date.strftime("%Y-%m-%d")
                    })
                    rx_counter += 1

    # -------------------------------------------------------------
    # WRITE BATCH 1 FILES
    # -------------------------------------------------------------
    def write_csv(filepath, rows, fieldnames, rules=None, hard_fn=None):
        if rules:
            rows = inject_defects(rows, rules, hard_fn=hard_fn)
        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
            
    write_csv(os.path.join(BATCH_1_DIR, "patients.csv"), patients_b1, ["patient_id", "name", "date_of_birth", "gender", "city", "insurance_provider", "registration_date"], rules=PATIENT_RULES, hard_fn=_hard_patient)
    write_csv(os.path.join(BATCH_1_DIR, "doctors.csv"), doctors, ["doctor_id", "name", "specialty", "department"], rules=DOCTOR_RULES)
    write_csv(os.path.join(BATCH_1_DIR, "appointments.csv"), appointments_b1, ["appointment_id", "patient_id", "doctor_id", "appointment_date", "visit_type", "status"], rules=APPT_RULES, hard_fn=_hard_appt)
    write_csv(os.path.join(BATCH_1_DIR, "lab_results.csv"), lab_results_b1, ["lab_result_id", "patient_id", "appointment_id", "test_type", "result_value", "unit", "normal_range_min", "normal_range_max", "test_date"], rules=LAB_RULES, hard_fn=_hard_lab)
    write_csv(os.path.join(BATCH_1_DIR, "prescriptions.csv"), prescriptions_b1, ["prescription_id", "patient_id", "doctor_id", "appointment_id", "medication", "dosage", "duration_in_days", "prescription_date"], rules=RX_RULES, hard_fn=_hard_rx)

    print(f"Batch 1 generated successfully in {BATCH_1_DIR}")
    print(f" - Patients: {len(patients_b1)}")
    print(f" - Doctors: {len(doctors)}")
    print(f" - Appointments: {len(appointments_b1)}")
    print(f" - Lab Results: {len(lab_results_b1)}")
    print(f" - Prescriptions: {len(prescriptions_b1)}")

    # -------------------------------------------------------------
    # 4. BATCH 2 (CDC Updates & Incremental New Data for Refresh Simulation)
    # -------------------------------------------------------------
    # In Batch 2:
    # - 150 new patients registered between 2024-11-01 and 2024-12-31
    # - 35 updated patients from Batch 1 (changed city or insurance provider) -> for dbt SCD Type 2 snapshot test!
    # - 5 updated doctors from Batch 1 (department / specialty transfer) -> for dbt SCD Type 2 snapshot test!
    # - 650 new appointments in Nov-Dec 2024
    # - 1,500 new lab results
    # - 800 new prescriptions
    
    patients_b2 = []
    # 1. Updated existing patients
    n_updated = max(1, int(N_PATIENTS * 0.035))
    updated_patients_sample = random.sample(patients_b1, n_updated)
    for p in updated_patients_sample:
        p_copy = dict(p)
        if random.random() < 0.5:
            p_copy["city"] = random.choice([c for c in CITIES if c != p["city"]])
        else:
            p_copy["insurance_provider"] = random.choice([i for i in INSURANCE_PROVIDERS if i != p["insurance_provider"]])
        patients_b2.append(p_copy)
        
    # 2. Brand new patients in Batch 2
    n_new_b2 = int(N_PATIENTS * 0.15)
    for p_id in range(N_PATIENTS + 1, N_PATIENTS + 1 + n_new_b2):
        pid_str = f"PAT_{p_id:05d}"
        gender = random.choice(["Male", "Female", "Other"])
        first = random.choice(FIRST_NAMES_M if gender == "Male" else FIRST_NAMES_F)
        last = random.choice(LAST_NAMES)
        dob = datetime.now() - timedelta(days=random.randint(18*365, 80*365))
        city = random.choice(CITIES)
        insurance = random.choice(INSURANCE_PROVIDERS)
        reg_date = random_date(datetime(2024, 11, 1), datetime(2024, 12, 15)).strftime("%Y-%m-%d")
        patients_b2.append({
            "patient_id": pid_str,
            "name": f"{first} {last}",
            "date_of_birth": dob.strftime("%Y-%m-%d"),
            "gender": gender,
            "city": city,
            "insurance_provider": insurance,
            "registration_date": reg_date
        })

    # Updated Doctors in Batch 2
    doctors_b2 = []
    updated_doc_sample = random.sample(doctors, 5)
    for d in updated_doc_sample:
        d_copy = dict(d)
        new_dept = random.choice([dept for dept in DEPARTMENTS_SPECIALTIES.keys() if dept != d["department"]])
        d_copy["department"] = new_dept
        d_copy["specialty"] = random.choice(DEPARTMENTS_SPECIALTIES[new_dept])
        doctors_b2.append(d_copy)

    # Incremental Appointments for Nov-Dec 2024
    appointments_b2 = []
    lab_results_b2 = []
    prescriptions_b2 = []
    
    start_b2_appt = datetime(2024, 11, 1)
    end_b2_appt = datetime(2024, 12, 31)
    
    all_active_pids = [p["patient_id"] for p in patients_b1[:int(N_PATIENTS * 0.3)]] + [p["patient_id"] for p in patients_b2[n_updated:]]
    
    for pid in all_active_pids:
        if random.random() < 0.70: # 70% get an appointment in Batch 2
            appt_id = f"APT_{appt_counter:06d}"
            appt_counter += 1
            
            doc = random.choice(doctors)
            visit_date = random_date(start_b2_appt, end_b2_appt)
            visit_type = random.choice(VISIT_TYPES)
            
            status_rand = random.random()
            if status_rand < 0.82:
                status = "Completed"
            elif status_rand < 0.92:
                status = "No-show"
            else:
                status = "Cancelled"
                
            appointments_b2.append({
                "appointment_id": appt_id,
                "patient_id": pid,
                "doctor_id": doc["doctor_id"],
                "appointment_date": visit_date.strftime("%Y-%m-%d %H:%M:%S"),
                "visit_type": visit_type,
                "status": status
            })
            
            if status == "Completed":
                num_labs = random.randint(1, 3)
                chosen_tests = random.sample(list(LAB_TEST_DEFINITIONS.keys()), k=num_labs)
                for test_name in chosen_tests:
                    test_def = LAB_TEST_DEFINITIONS[test_name]
                    is_abnormal = random.random() < 0.25
                    if not is_abnormal:
                        val = round(random.uniform(test_def["min_norm"], test_def["max_norm"]), 2)
                    else:
                        val = round(random.uniform(test_def["high_range"][0], test_def["high_range"][1]), 2)
                        
                    lab_results_b2.append({
                        "lab_result_id": f"LAB_{lab_counter:07d}",
                        "patient_id": pid,
                        "appointment_id": appt_id,
                        "test_type": test_name,
                        "result_value": val,
                        "unit": test_def["unit"],
                        "normal_range_min": test_def["min_norm"],
                        "normal_range_max": test_def["max_norm"],
                        "test_date": (visit_date + timedelta(hours=random.randint(1, 24))).strftime("%Y-%m-%d %H:%M:%S")
                    })
                    lab_counter += 1
                    
                num_rx = random.randint(1, 3)
                chosen_meds = random.sample(MEDICATIONS, k=num_rx)
                for med in chosen_meds:
                    prescriptions_b2.append({
                        "prescription_id": f"RX_{rx_counter:07d}",
                        "patient_id": pid,
                        "doctor_id": doc["doctor_id"],
                        "appointment_id": appt_id,
                        "medication": med["name"],
                        "dosage": random.choice(med["dosages"]),
                        "duration_in_days": random.choice([14, 30, 60, 90]),
                        "prescription_date": visit_date.strftime("%Y-%m-%d")
                    })
                    rx_counter += 1

    write_csv(os.path.join(BATCH_2_DIR, "patients.csv"), patients_b2, ["patient_id", "name", "date_of_birth", "gender", "city", "insurance_provider", "registration_date"], rules=PATIENT_RULES, hard_fn=_hard_patient)
    write_csv(os.path.join(BATCH_2_DIR, "doctors.csv"), doctors_b2, ["doctor_id", "name", "specialty", "department"], rules=DOCTOR_RULES)
    write_csv(os.path.join(BATCH_2_DIR, "appointments.csv"), appointments_b2, ["appointment_id", "patient_id", "doctor_id", "appointment_date", "visit_type", "status"], rules=APPT_RULES, hard_fn=_hard_appt)
    write_csv(os.path.join(BATCH_2_DIR, "lab_results.csv"), lab_results_b2, ["lab_result_id", "patient_id", "appointment_id", "test_type", "result_value", "unit", "normal_range_min", "normal_range_max", "test_date"], rules=LAB_RULES, hard_fn=_hard_lab)
    write_csv(os.path.join(BATCH_2_DIR, "prescriptions.csv"), prescriptions_b2, ["prescription_id", "patient_id", "doctor_id", "appointment_id", "medication", "dosage", "duration_in_days", "prescription_date"], rules=RX_RULES, hard_fn=_hard_rx)

    print(f"Batch 2 generated successfully in {BATCH_2_DIR}")
    print(f" - Patients (new & updated CDC): {len(patients_b2)}")
    print(f" - Doctors (transfers): {len(doctors_b2)}")
    print(f" - Appointments: {len(appointments_b2)}")
    print(f" - Lab Results: {len(lab_results_b2)}")
    print(f" - Prescriptions: {len(prescriptions_b2)}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate Health360 synthetic batches")
    ap.add_argument("--patients", type=int, default=N_PATIENTS, help="Batch 1 patient count (default 10000)")
    ap.add_argument("--clean", action="store_true", help="Do not inject any data defects")
    ap.add_argument("--hard", action="store_true", help="Also inject defects that make dbt tests fail")
    a = ap.parse_args()
    N_PATIENTS = a.patients
    INJECT_DEFECTS = not a.clean
    INJECT_HARD_DEFECTS = a.hard and not a.clean
    generate_datasets()

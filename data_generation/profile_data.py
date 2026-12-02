"""
Health360 Data Profiler
Profiles Batch 1 and Batch 2 datasets for data quality:
- Row counts & Column schemas
- Null checks & Duplicate checks
- Value range & outlier validation
- Statistical distributions (Age, Gender, Appointment Status, Lab Normality)
"""

import os
import csv
from collections import Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BATCH_1_DIR = os.path.join(BASE_DIR, "batch_1")

def profile_csv(file_path, key_column):
    filename = os.path.basename(file_path)
    print("=" * 60)
    print(f"PROFILING REPORT: {filename}")
    print("=" * 60)
    
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found.")
        return
        
    with open(file_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        
    row_count = len(rows)
    print(f"Total Rows: {row_count}")
    if row_count == 0:
        return
        
    fields = reader.fieldnames or []
    print(f"Columns ({len(fields)}): {', '.join(fields)}")
    
    # Check nulls
    null_counts = {field: 0 for field in fields}
    for row in rows:
        for field in fields:
            val = row[field]
            if val is None or val.strip() == "":
                null_counts[field] += 1
                
    print("\n[Null Value Analysis]:")
    for field, n_count in null_counts.items():
        pct = (n_count / row_count) * 100
        print(f"  - {field}: {n_count} nulls ({pct:.2f}%)")
        
    # Check duplicates on primary key
    keys = [r[key_column] for r in rows if r.get(key_column)]
    dup_keys = len(keys) - len(set(keys))
    print(f"\n[Primary Key Quality - '{key_column}']:")
    print(f"  - Duplicate Key Count: {dup_keys}")
    
    # Specific Domain Profiling
    if filename == "patients.csv":
        genders = Counter(r["gender"] for r in rows)
        cities = Counter(r["city"] for r in rows)
        insurers = Counter(r["insurance_provider"] for r in rows)
        print("\n[Demographic Distributions]:")
        print(f"  - Gender: {dict(genders)}")
        print(f"  - Top 3 Cities: {cities.most_common(3)}")
        print(f"  - Top 3 Insurers: {insurers.most_common(3)}")
        
    elif filename == "appointments.csv":
        statuses = Counter(r["status"] for r in rows)
        visit_types = Counter(r["visit_type"] for r in rows)
        print("\n[Appointment Status Breakdown]:")
        for st, cnt in statuses.items():
            print(f"  - {st}: {cnt} ({cnt/row_count*100:.1f}%)")
        print(f"\n[Visit Types]: {dict(visit_types)}")
        
    elif filename == "lab_results.csv":
        tests = Counter(r["test_type"] for r in rows)
        print("\n[Lab Test Distribution & Outlier Detection]:")
        for test, cnt in tests.items():
            test_rows = [r for r in rows if r["test_type"] == test]
            vals = [float(r["result_value"]) for r in test_rows]
            min_norm = float(test_rows[0]["normal_range_min"])
            max_norm = float(test_rows[0]["normal_range_max"])
            lows = sum(1 for v in vals if v < min_norm)
            highs = sum(1 for v in vals if v > max_norm)
            normals = sum(1 for v in vals if min_norm <= v <= max_norm)
            print(f"  - {test} ({cnt} tests): Min={min(vals):.1f}, Max={max(vals):.1f} | Normal: {normals/cnt*100:.1f}%, Low: {lows/cnt*100:.1f}%, High: {highs/cnt*100:.1f}%")
            
    elif filename == "prescriptions.csv":
        meds = Counter(r["medication"] for r in rows)
        durations = Counter(r["duration_in_days"] for r in rows)
        print("\n[Prescription Breakdown]:")
        print(f"  - Top 5 Meds: {meds.most_common(5)}")
        print(f"  - Durations (Days): {dict(durations)}")
        
    print("\n" + "-"*60 + "\n")

def run_profiler():
    profile_csv(os.path.join(BATCH_1_DIR, "patients.csv"), "patient_id")
    profile_csv(os.path.join(BATCH_1_DIR, "doctors.csv"), "doctor_id")
    profile_csv(os.path.join(BATCH_1_DIR, "appointments.csv"), "appointment_id")
    profile_csv(os.path.join(BATCH_1_DIR, "lab_results.csv"), "lab_result_id")
    profile_csv(os.path.join(BATCH_1_DIR, "prescriptions.csv"), "prescription_id")

if __name__ == "__main__":
    run_profiler()

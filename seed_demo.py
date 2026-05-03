"""
Seed demo data into CareGuard.
Idempotent — skips patients whose name already exists.
Run with: python seed_demo.py
"""
import requests
import sys

BASE = "http://localhost:8000"

PATIENTS = [
    {"name": "Priya Sharma",    "age": 68, "diagnosis_code": "E11", "length_of_stay": 7,  "prior_admissions": 3, "hba1c": 9.2, "medication_count": 12, "num_diagnoses": 5, "num_procedures": 2, "insulin_flag": 1, "discharge_to_home": 0},
    {"name": "Rajesh Kumar",    "age": 72, "diagnosis_code": "I50", "length_of_stay": 10, "prior_admissions": 4, "hba1c": 8.8, "medication_count": 15, "num_diagnoses": 6, "num_procedures": 3, "insulin_flag": 1, "discharge_to_home": 0},
    {"name": "Anita Desai",     "age": 55, "diagnosis_code": "J44", "length_of_stay": 5,  "prior_admissions": 2, "hba1c": 7.8, "medication_count": 9,  "num_diagnoses": 4, "num_procedures": 1, "insulin_flag": 0, "discharge_to_home": 1},
    {"name": "Mohammed Salim",  "age": 61, "diagnosis_code": "N18", "length_of_stay": 8,  "prior_admissions": 2, "hba1c": 7.2, "medication_count": 11, "num_diagnoses": 5, "num_procedures": 2, "insulin_flag": 1, "discharge_to_home": 0},
    {"name": "Lakshmi Nair",    "age": 48, "diagnosis_code": "E11", "length_of_stay": 4,  "prior_admissions": 1, "hba1c": 7.5, "medication_count": 7,  "num_diagnoses": 3, "num_procedures": 1, "insulin_flag": 0, "discharge_to_home": 1},
    {"name": "Vikram Mehta",    "age": 35, "diagnosis_code": "S72", "length_of_stay": 3,  "prior_admissions": 0, "hba1c": 5.8, "medication_count": 4,  "num_diagnoses": 2, "num_procedures": 2, "insulin_flag": 0, "discharge_to_home": 1},
    {"name": "Sunita Patel",    "age": 77, "diagnosis_code": "I21", "length_of_stay": 12, "prior_admissions": 5, "hba1c": 9.5, "medication_count": 18, "num_diagnoses": 7, "num_procedures": 4, "insulin_flag": 1, "discharge_to_home": 0},
    {"name": "Arjun Singh",     "age": 42, "diagnosis_code": "K57", "length_of_stay": 3,  "prior_admissions": 0, "hba1c": 6.2, "medication_count": 5,  "num_diagnoses": 2, "num_procedures": 1, "insulin_flag": 0, "discharge_to_home": 1},
    {"name": "Meena Krishnan",  "age": 65, "diagnosis_code": "E14", "length_of_stay": 6,  "prior_admissions": 2, "hba1c": 8.1, "medication_count": 10, "num_diagnoses": 4, "num_procedures": 2, "insulin_flag": 1, "discharge_to_home": 1},
    {"name": "Deepak Rao",      "age": 58, "diagnosis_code": "C34", "length_of_stay": 9,  "prior_admissions": 3, "hba1c": 7.0, "medication_count": 13, "num_diagnoses": 5, "num_procedures": 3, "insulin_flag": 0, "discharge_to_home": 0},
]

OUTCOMES = {
    "Priya Sharma": "Y",
    "Vikram Mehta": "N",
    "Arjun Singh":  "N",
}


def get_existing_names():
    try:
        r = requests.get(f"{BASE}/patients", timeout=10)
        r.raise_for_status()
        return {p["name"] for p in r.json().get("patients", [])}
    except Exception as e:
        print(f"ERROR: Cannot reach backend at {BASE} — {e}")
        sys.exit(1)


def seed():
    print(f"\nConnecting to {BASE}...")
    existing = get_existing_names()
    print(f"Found {len(existing)} existing patient(s). Skipping duplicates.\n")

    seeded = []
    for p in PATIENTS:
        if p["name"] in existing:
            print(f"  SKIP  {p['name']} (already exists)")
            continue
        try:
            r = requests.post(f"{BASE}/patients", json=p, timeout=30)
            r.raise_for_status()
            data = r.json()["patient"]
            seeded.append(data)
            print(f"  OK    {p['name']} → ID {data['id']}  [{data['risk_level']} {data['risk_probability']:.0%}]")
        except Exception as e:
            print(f"  FAIL  {p['name']} — {e}")

    if seeded:
        print(f"\nSetting outcomes for {len(OUTCOMES)} patients...")
        all_patients_r = requests.get(f"{BASE}/patients", timeout=10)
        all_patients = {p["name"]: p["id"] for p in all_patients_r.json().get("patients", [])}

        for name, outcome in OUTCOMES.items():
            pid = all_patients.get(name)
            if pid is None:
                print(f"  SKIP  {name} (not found)")
                continue
            try:
                r = requests.post(f"{BASE}/patients/{pid}/outcome", json={"outcome": outcome}, timeout=10)
                r.raise_for_status()
                print(f"  SET   {name} → outcome={outcome}")
            except Exception as e:
                print(f"  FAIL  {name} outcome — {e}")

    print("\n" + "=" * 62)
    print(f"  {'Name':<20} {'Risk':<8} {'Prob':>6}  {'ID':>4}")
    print("-" * 62)
    all_r = requests.get(f"{BASE}/patients", timeout=10)
    for p in sorted(all_r.json().get("patients", []), key=lambda x: x["risk_probability"], reverse=True):
        print(f"  {p['name']:<20} {p['risk_level']:<8} {p['risk_probability']:>5.0%}  {p['id']:>4}")
    print("=" * 62 + "\n")


if __name__ == "__main__":
    seed()

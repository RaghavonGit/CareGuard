"""
Run with:  python -m model.test_cases
Tests all 3 risk levels against the trained model and prints results.
"""
import sys
from model.predict import predict

CASES = [
    {
        "label": "HIGH RISK — Elderly diabetic, frequent readmitter",
        "patient": {
            "prior_admissions": 6,
            "diagnosis_code":   "E11",   # Diabetes mellitus type 2
            "length_of_stay":   14,
            "age":              82,
            "hba1c":            9.5,
            "medication_count": 21,
            "num_diagnoses":    8,
            "num_procedures":   4,
            "insulin_flag":     1,
            "discharge_to_home": 0,
        },
        "expected": "High",
    },
    {
        "label": "MEDIUM RISK — Middle-aged diabetic, moderate indicators",
        "patient": {
            "prior_admissions": 2,
            "diagnosis_code":   "250",   # Diabetes mellitus (ICD-9)
            "length_of_stay":   6,
            "age":              58,
            "hba1c":            7.8,
            "medication_count": 11,
            "num_diagnoses":    4,
            "num_procedures":   2,
            "insulin_flag":     0,
            "discharge_to_home": 1,
        },
        "expected": "Medium",
    },
    {
        "label": "LOW RISK — Young patient, clean history",
        "patient": {
            "prior_admissions": 0,
            "diagnosis_code":   "414",   # Coronary artery disease, stable
            "length_of_stay":   2,
            "age":              34,
            "hba1c":            5.8,
            "medication_count": 3,
            "num_diagnoses":    2,
            "num_procedures":   1,
            "insulin_flag":     0,
            "discharge_to_home": 1,
        },
        "expected": "Low",
    },
]

SEP = "=" * 60


def run():
    print(f"\n{SEP}")
    print("  CareGuard — Risk Prediction Test Cases")
    print(f"{SEP}\n")

    passed = 0
    for i, case in enumerate(CASES, 1):
        result  = predict(case["patient"])
        prob    = result["risk_probability"]
        level   = result["risk_level"]
        factors = result["shap_factors"]
        ok      = level == case["expected"]
        passed += ok

        status = "PASS ✓" if ok else f"UNEXPECTED (expected {case['expected']})"

        print(f"Case {i}: {case['label']}")
        print(f"  Input   : {case['patient']}")
        print(f"  Result  : {prob:.1%} → {level} Risk   [{status}]")
        print(f"  Top factors:")
        for f in factors:
            bar = "▲" if f["direction"] == "increases" else "▼"
            print(f"    {bar} {f['display_name']:28s} val={f['value']:.1f}  SHAP={f['shap_value']:+.4f}")
        print()

    print(f"{SEP}")
    print(f"  Results: {passed}/{len(CASES)} matched expected risk level")
    if passed < len(CASES):
        print("  Note: unexpected levels mean the model calibrated")
        print("  differently — check the actual probabilities above.")
    print(f"{SEP}\n")


if __name__ == "__main__":
    run()

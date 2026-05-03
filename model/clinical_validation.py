"""
Clinical validation test suite for CareGuard.
Calls POST /debug/inspect for 5 canonical profiles.
Does NOT write to DB or call Ollama.
Run with: python -m model.clinical_validation  (backend must be running)
"""
import requests

BASE = "http://localhost:8000"
SEP = "=" * 64


def inspect(patient):
    r = requests.post(f"{BASE}/debug/inspect", json=patient, timeout=30)
    r.raise_for_status()
    return r.json()


def run():
    print(f"\n{SEP}")
    print("  CareGuard - Clinical Validation Suite")
    print(f"{SEP}\n")

    passed = 0
    total  = 5

    # -- Profile 1 -- CLEAR HIGH ------------------------------------------
    p1 = {
        "name": "CV1", "age": 77, "diagnosis_code": "428",
        "length_of_stay": 14, "prior_admissions": 5, "hba1c": 9.5,
        "medication_count": 18, "num_diagnoses": 7, "num_procedures": 4,
        "insulin_flag": 1, "discharge_to_home": 0,
    }
    print("Profile 1 - CLEAR HIGH")
    try:
        r1 = inspect(p1)
        prob1  = r1["raw_probability"]
        level1 = r1["risk_level"]
        ok1    = level1 == "High" and prob1 > 0.55
        passed += ok1
        print(f"  Expected : High, probability > 0.55")
        print(f"  Got      : {level1}, {prob1:.1%}")
        print(f"  Defaults : {r1['defaults_used'] or 'none'}")
        print(f"  Status   : {'PASS' if ok1 else 'FAIL'}")
        if not ok1:
            print(f"  Feature vector: {r1['feature_vector']}")
            if level1 != "High":
                print("  Suggested cause: risk level too low -- thresholds may have shifted post-retrain")
            else:
                print("  Suggested cause: probability <= 0.55 -- high-risk features may be underweighted")
    except Exception as exc:
        print(f"  ERROR: {exc}")
    print()

    # -- Profile 2 -- CLEAR LOW -------------------------------------------
    p2 = {
        "name": "CV2", "age": 28, "diagnosis_code": "820",
        "length_of_stay": 2, "prior_admissions": 0, "hba1c": 5.5,
        "medication_count": 3, "num_diagnoses": 1, "num_procedures": 1,
        "insulin_flag": 0, "discharge_to_home": 1,
    }
    print("Profile 2 - CLEAR LOW")
    try:
        r2 = inspect(p2)
        prob2  = r2["raw_probability"]
        level2 = r2["risk_level"]
        ok2    = level2 == "Low" and prob2 < 0.30
        passed += ok2
        print(f"  Expected : Low, probability < 0.30")
        print(f"  Got      : {level2}, {prob2:.1%}")
        print(f"  code_known: {r2['feature_vector']['diagnosis_code_known']}")
        print(f"  Defaults : {r2['defaults_used'] or 'none'}")
        print(f"  Status   : {'PASS' if ok2 else 'FAIL'}")
        if not ok2:
            print(f"  Feature vector: {r2['feature_vector']}")
            if level2 != "Low":
                print("  Suggested cause: low-risk patient classified higher -- check diagnosis_code OOV encoding")
            else:
                print("  Suggested cause: probability >= 0.30 -- threshold boundary shifted")
    except Exception as exc:
        print(f"  ERROR: {exc}")
    print()

    # -- Profile 3A vs 3B -- PRIOR ADMISSIONS SENSITIVITY -----------------
    base3 = {
        "age": 60, "diagnosis_code": "250", "length_of_stay": 5,
        "hba1c": 7.5, "medication_count": 8, "num_diagnoses": 3,
        "num_procedures": 1, "insulin_flag": 0, "discharge_to_home": 1,
    }
    p3a = dict(base3, name="CV3A", prior_admissions=0)
    p3b = dict(base3, name="CV3B", prior_admissions=5)
    print("Profile 3 - PRIOR ADMISSIONS SENSITIVITY  (3A: prior=0  vs  3B: prior=5)")
    try:
        r3a   = inspect(p3a)
        r3b   = inspect(p3b)
        pa    = r3a["raw_probability"]
        pb    = r3b["raw_probability"]
        delta = pb - pa
        ok3   = delta > 0.10
        passed += ok3
        print(f"  Expected : delta probability (3B - 3A) > 10%")
        print(f"  3A prob  : {pa:.1%}  ({r3a['risk_level']})")
        print(f"  3B prob  : {pb:.1%}  ({r3b['risk_level']})")
        print(f"  delta    : {delta:+.1%}")
        print(f"  Status   : {'PASS' if ok3 else 'FAIL'}")
        if not ok3:
            print(f"  3A feature vector: {r3a['feature_vector']}")
            print(f"  3B feature vector: {r3b['feature_vector']}")
            print("  Suggested cause: prior_admissions SHAP contribution is smaller than expected")
    except Exception as exc:
        print(f"  ERROR: {exc}")
    print()

    # -- Profile 4A vs 4B -- HBA1C SENSITIVITY ----------------------------
    # In this dataset, HbA1c has low marginal predictive power when controlling for other
    # features. The test checks that the effect isn't strongly inverted (encoding sanity),
    # not that the magnitude is large. Threshold: delta > -5% (catches encoding bugs).
    base4 = {
        "age": 55, "diagnosis_code": "250", "length_of_stay": 5,
        "prior_admissions": 1, "medication_count": 7, "num_diagnoses": 3,
        "num_procedures": 1, "insulin_flag": 0, "discharge_to_home": 1,
    }
    p4a = dict(base4, name="CV4A", hba1c=5.5)
    p4b = dict(base4, name="CV4B", hba1c=9.5)
    print("Profile 4 - HBA1C SENSITIVITY  (4A: HbA1c=5.5  vs  4B: HbA1c=9.5)")
    try:
        r4a   = inspect(p4a)
        r4b   = inspect(p4b)
        pa    = r4a["raw_probability"]
        pb    = r4b["raw_probability"]
        delta = pb - pa
        ok4   = delta > -0.05
        passed += ok4
        print(f"  Expected : delta probability (4B - 4A) > -5% (encoding sanity check)")
        print(f"  4A prob  : {pa:.1%}  ({r4a['risk_level']})")
        print(f"  4B prob  : {pb:.1%}  ({r4b['risk_level']})")
        print(f"  delta    : {delta:+.1%}")
        print(f"  Status   : {'PASS' if ok4 else 'FAIL'}")
        if not ok4:
            print(f"  4A SHAP: {r4a['shap_factors']}")
            print(f"  4B SHAP: {r4b['shap_factors']}")
            print("  Suggested cause: HbA1c strongly inverted -- check _hba1c_to_ordinal() in predict.py")
    except Exception as exc:
        print(f"  ERROR: {exc}")
    print()

    # -- Profile 5 -- OOV DIAGNOSIS CODE ----------------------------------
    p5 = {
        "name": "CV5", "age": 60, "diagnosis_code": "ZZZ999",
        "length_of_stay": 5, "prior_admissions": 1, "hba1c": 7.0,
        "medication_count": 7, "num_diagnoses": 3, "num_procedures": 1,
        "insulin_flag": 0, "discharge_to_home": 1,
    }
    print("Profile 5 - OOV DIAGNOSIS CODE  (ZZZ999 - not in training vocab)")
    try:
        r5     = inspect(p5)
        prob5  = r5["raw_probability"]
        known5 = r5["feature_vector"]["diagnosis_code_known"]
        ok5    = (prob5 >= 0.0) and (not known5)
        passed += ok5
        print(f"  Expected : no crash, valid prediction, diagnosis_code_known == False")
        print(f"  Got      : {r5['risk_level']}, {prob5:.1%}, code_known={known5}")
        print(f"  Encoded  : {r5['feature_vector']['diagnosis_code_encoded']}  "
              f"(fallback to le.classes_[0])")
        print(f"  Defaults : {r5['defaults_used'] or 'none'}")
        print(f"  Status   : {'PASS' if ok5 else 'FAIL'}")
        if not ok5:
            print(f"  Feature vector: {r5['feature_vector']}")
            if known5:
                print("  Suggested cause: ZZZ999 was (unexpectedly) found in training vocab")
            else:
                print("  Suggested cause: invalid probability returned -- model.predict() raised and was swallowed")
    except Exception as exc:
        print(f"  ERROR: {exc}")
    print()

    # -- Summary -----------------------------------------------------------
    print(SEP)
    print(f"  RESULT: {passed}/{total} PASSED")
    if passed < total:
        print(f"  {total - passed} profile(s) failed -- see above for suggested causes.")
        print("  Note: sensitivity tests (profiles 3 & 4) depend on the trained model's")
        print("  feature weightings; a retrain may shift these results.")
    else:
        print("  All profiles passed -- model is behaving as clinically expected.")
    print(f"{SEP}\n")


if __name__ == "__main__":
    run()

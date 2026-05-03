from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status

from backend.database.db import (
    get_all_patients,
    get_patient,
    save_patient,
    update_outcome,
)
from backend.models.patient import (
    OutcomeUpdate,
    PatientInput,
    PatientRecord,
    PredictionResponse,
)
from llm.ollama_client import generate_care_plan
from model.predict import predict

router = APIRouter()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _build_features(patient):
    return {
        "prior_admissions":  patient.prior_admissions,
        "diagnosis_code":    patient.diagnosis_code,
        "length_of_stay":    patient.length_of_stay,
        "age":               patient.age,
        "hba1c":             patient.hba1c,
        "medication_count":  patient.medication_count,
        "num_diagnoses":     patient.num_diagnoses,
        "num_procedures":    patient.num_procedures,
        "insulin_flag":      patient.insulin_flag,
        "discharge_to_home": patient.discharge_to_home,
    }


@router.post("/predict", response_model=PredictionResponse)
def predict_endpoint(patient: PatientInput):
    features = _build_features(patient)

    try:
        result = predict(features)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Models not found. Run `python -m model.train` first.",
        )

    care_plan = generate_care_plan(features, result["risk_level"], result["shap_factors"],
                                   name=patient.name, probability=result["risk_probability"])

    patient_id = save_patient(
        name=patient.name,
        age=patient.age,
        input_features=features,
        risk_probability=result["risk_probability"],
        risk_level=result["risk_level"],
        shap_factors=result["shap_factors"],
        care_plan=care_plan,
    )

    return PredictionResponse(
        patient_id=patient_id,
        risk_probability=result["risk_probability"],
        risk_level=result["risk_level"],
        shap_factors=result["shap_factors"],
        care_plan=care_plan,
        timestamp=_now(),
    )


@router.get("/patients")
def list_patients():
    patients = get_all_patients()
    return {"patients": patients, "count": len(patients), "timestamp": _now()}


@router.post("/patients")
def create_patient(patient: PatientInput):
    features = _build_features(patient)

    try:
        result = predict(features)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Models not found. Run `python -m model.train` first.",
        )

    care_plan = generate_care_plan(features, result["risk_level"], result["shap_factors"],
                                   name=patient.name, probability=result["risk_probability"])

    patient_id = save_patient(
        name=patient.name,
        age=patient.age,
        input_features=features,
        risk_probability=result["risk_probability"],
        risk_level=result["risk_level"],
        shap_factors=result["shap_factors"],
        care_plan=care_plan,
    )

    record = get_patient(patient_id)
    return {"patient": record, "timestamp": _now()}


@router.post("/patients/{patient_id}/outcome")
def record_outcome(patient_id: int, body: OutcomeUpdate):
    success = update_outcome(patient_id, body.outcome)
    if not success:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    return {"patient_id": patient_id, "outcome": body.outcome, "timestamp": _now()}


# ──────────────────────────────────────────────────────────────
# /debug/inspect  — pipeline inspection (dev / validation only)
# ──────────────────────────────────────────────────────────────

@router.post("/debug/inspect")
def debug_inspect(patient: PatientInput):
    import os
    import time
    import xgboost as xgb
    import model.predict as _predict
    from model.shap_explain import get_shap_top3

    print("WARNING: /debug/inspect called - remove before production deployment")

    try:
        _predict._load_models()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Models not trained: {exc}",
        )

    features = _build_features(patient)

    # Detect which optional fields were defaulted (not present in request body)
    optional_fields = ["num_diagnoses", "num_procedures", "insulin_flag", "discharge_to_home"]
    defaults_used = [f for f in optional_fields if f not in patient.model_fields_set]

    # Encode diagnosis code and check vocabulary membership
    raw_code  = str(patient.diagnosis_code)[:3]
    known_set = set(_predict._le.classes_)
    code_known = raw_code in known_set
    fallback   = raw_code if code_known else _predict._le.classes_[0]
    encoded    = int(_predict._le.transform([fallback])[0])

    # Build DataFrame and run stacked prediction
    df   = _predict._patient_to_df(features)
    prob = float(_predict._stack.predict_proba(df)[0][1])
    level = _predict.classify_risk(prob)

    # All-feature SHAP values via XGBoost native pred_contribs
    booster  = (_predict._xgb_model.get_booster()
                if hasattr(_predict._xgb_model, "get_booster")
                else _predict._xgb_model)
    dmatrix  = xgb.DMatrix(df)
    contribs = booster.predict(dmatrix, pred_contribs=True)
    sv       = contribs[0][:-1]           # drop bias term
    shap_sum = float(sum(sv))

    shap_factors = get_shap_top3(_predict._xgb_model, df)

    # Model artifact metadata
    saved_dir  = os.path.join(os.path.dirname(__file__), "..", "..", "model", "saved")
    model_path = os.path.join(saved_dir, "stack_model.pkl")
    age_days   = round((time.time() - os.path.getmtime(model_path)) / 86400, 1)

    return {
        "raw_input": patient.model_dump(),
        "feature_vector": {
            "prior_admissions":        features["prior_admissions"],
            "diagnosis_code_raw":      patient.diagnosis_code,
            "diagnosis_code_encoded":  encoded,
            "diagnosis_code_known":    code_known,
            "length_of_stay":          features["length_of_stay"],
            "age":                     features["age"],
            "hba1c":                   features["hba1c"],
            "medication_count":        features["medication_count"],
            "num_diagnoses":           features["num_diagnoses"],
            "num_procedures":          features["num_procedures"],
            "insulin_flag":            features["insulin_flag"],
            "discharge_to_home":       features["discharge_to_home"],
        },
        "defaults_used":  defaults_used,
        "feature_order":  _predict._feature_cols,
        "raw_probability": round(prob, 6),
        "risk_level":      level,
        "shap_factors":    shap_factors,
        "shap_sum":        round(shap_sum, 6),
        "model_info": {
            "model_file_age_days":     age_days,
            "feature_cols_count":      len(_predict._feature_cols),
            "label_encoder_classes":   len(_predict._le.classes_),
        },
    }


# ──────────────────────────────────────────────────────────────
# /health/full  — comprehensive system status
# ──────────────────────────────────────────────────────────────

@router.get("/health/full")
def health_full():
    import os
    import time
    import requests as _requests
    from collections import Counter
    import model.predict as _predict
    from backend.database.db import _get_conn, RETRAIN_THRESHOLD

    warnings_list = []

    # ── Model ────────────────────────────────────────────────
    saved_dir = os.path.join(os.path.dirname(__file__), "..", "..", "model", "saved")
    artifacts = {
        "stack_model.pkl":   os.path.exists(os.path.join(saved_dir, "stack_model.pkl")),
        "label_encoder.pkl": os.path.exists(os.path.join(saved_dir, "label_encoder.pkl")),
        "feature_cols.pkl":  os.path.exists(os.path.join(saved_dir, "feature_cols.pkl")),
    }

    model_status   = "ok"
    model_age_days = 0
    feature_count  = 0
    stale          = False
    test_pred      = {"status": "ok", "probability": None, "latency_ms": 0, "error": None}

    try:
        model_path     = os.path.join(saved_dir, "stack_model.pkl")
        model_age_days = int((time.time() - os.path.getmtime(model_path)) / 86400)
        stale          = model_age_days > 90

        _predict._load_models()
        feature_count = len(_predict._feature_cols)

        canary = {
            "prior_admissions": 2, "diagnosis_code": "250", "length_of_stay": 6,
            "age": 65, "hba1c": 8.0, "medication_count": 10,
            "num_diagnoses": 4, "num_procedures": 2, "insulin_flag": 1, "discharge_to_home": 0,
        }
        t0 = time.time()
        pred_result              = _predict.predict(canary)
        test_pred["latency_ms"]  = int((time.time() - t0) * 1000)
        test_pred["probability"] = pred_result["risk_probability"]
    except Exception as exc:
        model_status         = "error"
        test_pred["status"]  = "error"
        test_pred["error"]   = str(exc)

    if stale:
        warnings_list.append(
            f"Model artifacts are {model_age_days} days old — consider retraining"
        )
    if test_pred["latency_ms"] > 2000:
        warnings_list.append(
            f"Model inference is slow ({test_pred['latency_ms']}ms) — check system load"
        )
    if model_status == "ok" and feature_count != 10:
        warnings_list.append(
            f"CRITICAL: Model expects {feature_count} features but pipeline uses 10"
        )

    # ── Ollama ───────────────────────────────────────────────
    ollama_status       = "unreachable"
    ollama_model_loaded = False
    ollama_latency      = 0

    try:
        import ollama as _ollama_sdk
        ollama_importable = True
    except Exception:
        ollama_importable = False

    try:
        t0   = time.time()
        resp = _requests.get("http://localhost:11434/api/tags", timeout=3)
        ollama_latency = int((time.time() - t0) * 1000)
        if resp.status_code == 200:
            ollama_status = "reachable"
            models_list   = resp.json().get("models", [])
            ollama_model_loaded = any(
                "llama3.2:3b" in m.get("name", "") for m in models_list
            )
    except Exception:
        ollama_latency = 3000

    fallback_active = ollama_status == "unreachable"
    if fallback_active:
        warnings_list.append(
            "Ollama is offline — all care plans using rule-based fallback"
        )
    if not ollama_importable:
        warnings_list.append(
            "ollama Python package not installed in runtime env — "
            "care plan generation will fail. Run: python -m pip install ollama"
        )

    # ── Database ─────────────────────────────────────────────
    db_status              = "ok"
    total_patients         = 0
    patients_with_outcomes = 0
    high_count = medium_count = low_count = 0
    fallback_count = 0
    v1_plans_excluded = 0
    care_plans     = []
    llm_plans      = []

    try:
        with _get_conn() as conn:
            rows = conn.execute(
                "SELECT risk_level, outcome, care_plan, prompt_version FROM patients"
            ).fetchall()
        total_patients         = len(rows)
        patients_with_outcomes = sum(1 for r in rows if r["outcome"] is not None)
        high_count   = sum(1 for r in rows if r["risk_level"] == "High")
        medium_count = sum(1 for r in rows if r["risk_level"] == "Medium")
        low_count    = sum(1 for r in rows if r["risk_level"] == "Low")
        care_plans   = [r["care_plan"] for r in rows if r["care_plan"]]
        v1_plans_excluded = sum(
            1 for r in rows
            if r["care_plan"] and (r["prompt_version"] or "v1") != "v2"
        )
        fallback_count = sum(
            1 for p in care_plans
            if "[fallback" in p.lower() or "rule-based" in p.lower()
        )
        llm_plans = [
            r["care_plan"] for r in rows
            if r["care_plan"]
            and (r["prompt_version"] or "v1") == "v2"
            and "[fallback" not in r["care_plan"].lower()
            and "rule-based" not in r["care_plan"].lower()
        ]
    except Exception as exc:
        db_status = "error"
        v1_plans_excluded = 0

    outcomes_until_retrain = max(0, RETRAIN_THRESHOLD - patients_with_outcomes)
    if outcomes_until_retrain == 0:
        warnings_list.append("Retrain threshold reached — run python -m model.train")

    # ── Duplicate / quality analysis (LLM plans only) ───────
    total_plans  = len(care_plans)
    llm_count    = len(llm_plans)
    dup_count    = 0
    unique_count = 0

    if llm_count:
        prefixes       = [" ".join(p.split())[:60].lower() for p in llm_plans]
        prefix_counter = Counter(prefixes)
        unique_count   = len(prefix_counter)
        dup_count      = sum(c - 1 for c in prefix_counter.values() if c > 2)

    plan_lengths = [len(p) for p in care_plans]
    fallback_rate = (fallback_count / total_plans * 100) if total_plans else 0.0
    dup_rate      = (dup_count      / llm_count  * 100) if llm_count  else 0.0
    avg_length    = (sum(plan_lengths) / total_plans)   if total_plans else 0.0
    short_count   = sum(1 for l in plan_lengths if l < 80)

    if fallback_rate > 20:
        warnings_list.append(
            f"{fallback_rate:.0f}% of care plans are rule-based fallbacks — check Ollama stability"
        )
    if dup_rate > 15:
        warnings_list.append(
            f"{dup_rate:.0f}% of LLM-generated care plans appear duplicated — LLM may be stuck in a loop"
        )
    if short_count > 0:
        warnings_list.append(
            f"{short_count} care plans are suspiciously short (under 80 chars)"
        )

    # ── Overall status ───────────────────────────────────────
    is_critical = (
        model_status == "error"
        or test_pred["status"] == "error"
        or (model_status == "ok" and feature_count != 10)
    )
    overall = "critical" if is_critical else ("degraded" if warnings_list else "healthy")

    return {
        "timestamp":      _now(),
        "overall_status": overall,
        "model": {
            "status":           model_status,
            "artifacts_present": artifacts,
            "model_age_days":   model_age_days,
            "stale":            stale,
            "feature_count":    feature_count,
            "test_prediction":  test_pred,
        },
        "ollama": {
            "status":         ollama_status,
            "model_loaded":   ollama_model_loaded,
            "model_name":     "llama3.2:3b",
            "latency_ms":     ollama_latency,
            "fallback_active": fallback_active,
            "sdk_importable": ollama_importable,
        },
        "database": {
            "status":                  db_status,
            "path":                    "backend/careguard.db",
            "total_patients":          total_patients,
            "patients_with_outcomes":  patients_with_outcomes,
            "high_risk_count":         high_count,
            "medium_risk_count":       medium_count,
            "low_risk_count":          low_count,
            "ollama_fallback_count":   fallback_count,
            "duplicate_care_plan_count": dup_count,
            "retrain_threshold":       RETRAIN_THRESHOLD,
            "outcomes_until_retrain":  outcomes_until_retrain,
        },
        "care_plan_quality": {
            "total_plans":              total_plans,
            "llm_plans":                llm_count,
            "unique_plans":             unique_count,
            "duplicate_plans":          dup_count,
            "duplication_rate_pct":     round(dup_rate, 1),
            "fallback_rate_pct":        round(fallback_rate, 1),
            "avg_plan_length_chars":    round(avg_length, 1),
            "shortest_plan_chars":      min(plan_lengths) if plan_lengths else 0,
            "longest_plan_chars":       max(plan_lengths) if plan_lengths else 0,
            "suspiciously_short_plans": short_count,
            "analysis_scope":           "v2_plans_only",
            "v1_plans_excluded":        v1_plans_excluded,
        },
        "warnings": warnings_list,
    }

import os
import numpy as np
import pandas as pd
import joblib

from model.shap_explain import get_shap_top3

SAVED_DIR = os.path.join(os.path.dirname(__file__), 'saved')

_stack = None
_le = None
_feature_cols = None
_xgb_model = None


def _load_models():
    global _stack, _le, _feature_cols, _xgb_model
    if _stack is None:
        _stack = joblib.load(os.path.join(SAVED_DIR, 'stack_model.pkl'))
        _le    = joblib.load(os.path.join(SAVED_DIR, 'label_encoder.pkl'))
        _feature_cols = joblib.load(os.path.join(SAVED_DIR, 'feature_cols.pkl'))
        _xgb_model = _stack.named_estimators_['xgb']


def _encode_diagnosis(code):
    raw = str(code)[:3]
    known = set(_le.classes_)
    if raw not in known:
        raw = _le.classes_[0]
    return int(_le.transform([raw])[0])


def _hba1c_to_ordinal(val):
    # Mirrors training A1C_MAP: 0=not tested, 1=Normal(<6.5), 2=>7(6.5-8.0), 3=>8(>8.0)
    v = float(val)
    if v == 0.0:
        return 0
    elif v <= 6.5:
        return 1
    elif v <= 8.0:
        return 2
    else:
        return 3


def _patient_to_df(patient):
    row = {
        'prior_admissions':  float(patient['prior_admissions']),
        'diagnosis_code':    float(_encode_diagnosis(patient['diagnosis_code'])),
        'length_of_stay':    float(patient['length_of_stay']),
        'age':               float(patient['age']),
        'hba1c':             float(_hba1c_to_ordinal(patient['hba1c'])),
        'medication_count':  float(patient['medication_count']),
        'num_diagnoses':     float(patient.get('num_diagnoses', 3)),
        'num_procedures':    float(patient.get('num_procedures', 1)),
        'insulin_flag':      float(patient.get('insulin_flag', 0)),
        'discharge_to_home': float(patient.get('discharge_to_home', 1)),
    }
    return pd.DataFrame([row], columns=_feature_cols)


def classify_risk(prob):
    if prob > 0.45:
        return 'High'
    if prob > 0.25:
        return 'Medium'
    return 'Low'


def predict(patient):
    _load_models()

    df = _patient_to_df(patient)
    prob = float(_stack.predict_proba(df)[0][1])
    level = classify_risk(prob)
    shap_factors = get_shap_top3(_xgb_model, df)

    return {
        'risk_probability': round(prob, 4),
        'risk_level': level,
        'shap_factors': shap_factors,
    }


if __name__ == '__main__':
    sample = {
        'prior_admissions': 3,
        'diagnosis_code': 'E11',
        'length_of_stay': 7,
        'age': 65,
        'hba1c': 8.5,
        'medication_count': 12,
        'num_diagnoses': 4,
        'num_procedures': 2,
        'insulin_flag': 1,
        'discharge_to_home': 0,
    }
    result = predict(sample)
    print(f"Risk Probability : {result['risk_probability']:.2%}")
    print(f"Risk Level       : {result['risk_level']}")
    print("Top SHAP Factors:")
    for f in result['shap_factors']:
        print(f"  {f['display_name']:30s}  SHAP={f['shap_value']:+.4f}  ({f['direction']} risk)")

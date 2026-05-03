import pandas as pd
import xgboost as xgb

FEATURE_DISPLAY_NAMES = {
    'prior_admissions':  'Prior Admissions',
    'diagnosis_code':    'Diagnosis Code',
    'length_of_stay':    'Length of Stay (days)',
    'age':               'Age',
    'hba1c':             'HbA1c Level',
    'medication_count':  'Medication Count',
    'num_diagnoses':     'Number of Diagnoses',
    'num_procedures':    'Procedures Performed',
    'insulin_flag':      'Insulin Adjusted',
    'discharge_to_home': 'Discharged to Home',
}


def get_shap_top3(xgb_model, input_df):
    """
    Return top-3 SHAP contributions for a single-row DataFrame.

    Uses XGBoost's native pred_contribs instead of the shap Python library.
    shap.TreeExplainer has a known crash with XGBoost >= 2.0 because the
    base_score is stored as '[1.116E-1]' (array notation) and shap tries
    float() on it.  XGBoost's own implementation has no such issue.
    """
    booster = xgb_model.get_booster() if hasattr(xgb_model, 'get_booster') else xgb_model
    dmatrix = xgb.DMatrix(input_df)

    contribs = booster.predict(dmatrix, pred_contribs=True)
    sv = contribs[0][:-1]

    feature_names = input_df.columns.tolist()

    contributions = [
        {
            'feature':      name,
            'display_name': FEATURE_DISPLAY_NAMES.get(name, name),
            'value':        float(input_df[name].iloc[0]),
            'shap_value':   float(sv[i]),
            'direction':    'increases' if sv[i] > 0 else 'decreases',
        }
        for i, name in enumerate(feature_names)
    ]

    contributions.sort(key=lambda x: abs(x['shap_value']), reverse=True)
    return contributions[:3]

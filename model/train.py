import os
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
from xgboost import XGBClassifier

DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'diabetic_data.csv')
SAVED_DIR = os.path.join(os.path.dirname(__file__), 'saved')

AGE_MAP = {
    '[0-10)': 5,  '[10-20)': 15, '[20-30)': 25, '[30-40)': 35,
    '[40-50)': 45, '[50-60)': 55, '[60-70)': 65, '[70-80)': 75,
    '[80-90)': 85, '[90-100)': 95,
}

# Ordinal encoding: 0=not tested, 1=normal, 2=>7, 3=>8
# Avoids extrapolation at inference time — every API value bins into one of these 4 levels.
A1C_MAP = {'>8': 3, '>7': 2, 'Norm': 1, 'None': 0}

FEATURE_COLS = [
    'prior_admissions', 'diagnosis_code', 'length_of_stay',
    'age', 'hba1c', 'medication_count',
    'num_diagnoses', 'num_procedures', 'insulin_flag', 'discharge_to_home',
]


def preprocess(df, le=None, fit_le=True):
    df = df.copy()
    df.replace('?', np.nan, inplace=True)

    df['target'] = (df['readmitted'] == '<30').astype(int)

    df['age'] = df['age'].map(AGE_MAP)
    df['hba1c'] = df['A1Cresult'].map(A1C_MAP)

    df['prior_admissions'] = pd.to_numeric(df['number_inpatient'], errors='coerce').fillna(0)
    df['length_of_stay'] = pd.to_numeric(df['time_in_hospital'], errors='coerce').fillna(0)
    df['medication_count'] = pd.to_numeric(df['num_medications'], errors='coerce').fillna(0)

    df['diagnosis_code'] = df['diag_1'].astype(str).str[:3]

    df['num_diagnoses'] = pd.to_numeric(df['number_diagnoses'], errors='coerce').fillna(0)
    df['num_procedures'] = pd.to_numeric(df['num_procedures'], errors='coerce').fillna(0)
    df['insulin_flag'] = (df['insulin'].isin(['Up', 'Down', 'Steady'])).astype(int)
    df['discharge_to_home'] = (df['discharge_disposition_id'] == 1).astype(int)

    df['age'] = df['age'].fillna(df['age'].median())
    df['hba1c'] = df['hba1c'].fillna(0)

    if le is None:
        le = LabelEncoder()

    if fit_le:
        df['diagnosis_code'] = le.fit_transform(df['diagnosis_code'].astype(str))
    else:
        known = set(le.classes_)
        df['diagnosis_code'] = df['diagnosis_code'].apply(
            lambda x: x if x in known else le.classes_[0]
        )
        df['diagnosis_code'] = le.transform(df['diagnosis_code'].astype(str))

    X = df[FEATURE_COLS].astype(float)
    y = df['target']
    return X, y, le


def build_model():
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=12, random_state=42, n_jobs=-1,
        class_weight='balanced',
    )
    xgb = XGBClassifier(
        n_estimators=200, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        eval_metric='logloss', random_state=42, n_jobs=-1,
        base_score=0.5, scale_pos_weight=8,
    )
    meta = LogisticRegression(max_iter=1000, C=1.0, random_state=42, class_weight='balanced')
    return StackingClassifier(
        estimators=[('rf', rf), ('xgb', xgb)],
        final_estimator=meta,
        cv=5,
        n_jobs=-1,
        passthrough=False,
    )


def main():
    os.makedirs(SAVED_DIR, exist_ok=True)

    print("Loading data...")
    df = pd.read_csv(DATA_PATH)
    print(f"  Rows: {len(df):,}  |  Target distribution:\n{df['readmitted'].value_counts()}\n")

    X, y, le = preprocess(df)
    print(f"  Class balance — readmitted <30: {y.mean():.2%}\n")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("Training stacked ensemble (RF + XGBoost -> LogReg) -- this takes ~2-5 min...")
    stack = build_model()
    stack.fit(X_train, y_train)

    y_pred = stack.predict(X_test)
    y_prob = stack.predict_proba(X_test)[:, 1]

    print("\n=== Evaluation ===")
    print(f"Accuracy : {accuracy_score(y_test, y_pred):.4f}")
    print(f"AUC-ROC  : {roc_auc_score(y_test, y_prob):.4f}")
    print(classification_report(y_test, y_pred, target_names=['Not Readmitted', 'Readmitted <30d']))

    joblib.dump(stack, os.path.join(SAVED_DIR, 'stack_model.pkl'))
    joblib.dump(le,    os.path.join(SAVED_DIR, 'label_encoder.pkl'))
    joblib.dump(FEATURE_COLS, os.path.join(SAVED_DIR, 'feature_cols.pkl'))

    print(f"\nModels saved to {SAVED_DIR}/")

    from model.evaluate import validate_feature_direction
    print("\n=== Feature Direction Checks ===")
    # hba1c is ordinal: 1=Normal, 3=>8; tests directional correctness
    validate_feature_direction(stack, X_test, list(X_test.columns),
        "HbA1c (ordinal 1-3)", FEATURE_COLS.index("hba1c"), high_val=3, low_val=1)
    validate_feature_direction(stack, X_test, list(X_test.columns),
        "Prior Admissions", FEATURE_COLS.index("prior_admissions"), high_val=5, low_val=0)
    # Selection bias: longer stays compress the readmission window → empirically "decrease" is correct
    validate_feature_direction(stack, X_test, list(X_test.columns),
        "Length of Stay", FEATURE_COLS.index("length_of_stay"), high_val=14, low_val=2,
        expected_direction="decrease")


if __name__ == '__main__':
    main()

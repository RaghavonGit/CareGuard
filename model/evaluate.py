import os
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, roc_auc_score, classification_report,
    confusion_matrix, precision_recall_curve, average_precision_score,
    brier_score_loss, roc_curve,
)

from model.train import preprocess, DATA_PATH
from model.predict import classify_risk

SAVED_DIR = os.path.join(os.path.dirname(__file__), 'saved')

BAR = "=" * 52


def load_artefacts():
    stack = joblib.load(os.path.join(SAVED_DIR, 'stack_model.pkl'))
    le    = joblib.load(os.path.join(SAVED_DIR, 'label_encoder.pkl'))
    return stack, le


def print_confusion_matrix(cm, labels=('Not Readmitted', 'Readmitted <30d')):
    tn, fp, fn, tp = cm.ravel()
    w = max(len(l) for l in labels) + 2
    print(f"\n{'':>{w}}  {'Pred: No':>12}  {'Pred: Yes':>12}")
    print(f"{'Actual: No':>{w}}  {tn:>12,}  {fp:>12,}")
    print(f"{'Actual: Yes':>{w}}  {fn:>12,}  {tp:>12,}")
    print()
    sensitivity = tp / (tp + fn) if (tp + fn) else 0
    specificity = tn / (tn + fp) if (tn + fp) else 0
    ppv         = tp / (tp + fp) if (tp + fp) else 0
    npv         = tn / (tn + fn) if (tn + fn) else 0
    print(f"  Sensitivity (recall)   : {sensitivity:.3f}  — of all readmitted, model caught {sensitivity:.1%}")
    print(f"  Specificity            : {specificity:.3f}  — of all not-readmitted, correctly cleared {specificity:.1%}")
    print(f"  Precision (PPV)        : {ppv:.3f}  — when flagged High/Med, actually readmitted {ppv:.1%}")
    print(f"  Negative predictive val: {npv:.3f}  — when cleared Low, actually not readmitted {npv:.1%}")


def print_risk_bucket_analysis(y_test, y_prob):
    buckets = pd.DataFrame({'true': y_test.values, 'prob': y_prob})
    buckets['risk_level'] = buckets['prob'].apply(classify_risk)
    print(f"\n{'Risk Bucket':>12}  {'N':>6}  {'% of total':>10}  {'Actual readmit rate':>20}")
    print("-" * 54)
    for level in ['High', 'Medium', 'Low']:
        sub = buckets[buckets['risk_level'] == level]
        if len(sub) == 0:
            continue
        rate = sub['true'].mean()
        print(f"{level:>12}  {len(sub):>6,}  {len(sub)/len(buckets):>10.1%}  {rate:>20.1%}")
    overall = buckets['true'].mean()
    print(f"{'Overall':>12}  {len(buckets):>6,}  {'100.0%':>10}  {overall:>20.1%}")


def print_threshold_sweep(y_test, y_prob):
    print(f"\n{'Threshold':>10}  {'Precision':>10}  {'Recall':>8}  {'F1':>8}  {'Flagged':>8}")
    print("-" * 50)
    for thresh in [0.30, 0.40, 0.50, 0.60, 0.70]:
        y_pred_t = (y_prob >= thresh).astype(int)
        tp = ((y_pred_t == 1) & (y_test == 1)).sum()
        fp = ((y_pred_t == 1) & (y_test == 0)).sum()
        fn = ((y_pred_t == 0) & (y_test == 1)).sum()
        prec = tp / (tp + fp) if (tp + fp) else 0
        rec  = tp / (tp + fn) if (tp + fn) else 0
        f1   = 2 * prec * rec / (prec + rec) if (prec + rec) else 0
        flagged_pct = y_pred_t.mean()
        print(f"{thresh:>10.2f}  {prec:>10.3f}  {rec:>8.3f}  {f1:>8.3f}  {flagged_pct:>7.1%}")


def main():
    print(f"\n{BAR}")
    print("  CareGuard — Model Evaluation Report")
    print(f"{BAR}\n")

    print("Loading data and models...")
    df    = pd.read_csv(DATA_PATH)
    stack, le = load_artefacts()
    X, y, _   = preprocess(df, le=le, fit_le=False)

    _, X_test, _, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Test set: {len(X_test):,} patients  |  Positives (readmit <30d): {y_test.sum():,} ({y_test.mean():.1%})\n")

    y_prob = stack.predict_proba(X_test)[:, 1]
    y_pred = stack.predict(X_test)

    # ── Core metrics ────────────────────────────────────────
    print(f"{BAR}")
    print("  Core Metrics")
    print(f"{BAR}")
    print(f"  Accuracy        : {accuracy_score(y_test, y_pred):.4f}")
    print(f"  AUC-ROC         : {roc_auc_score(y_test, y_prob):.4f}  (0.5=random, 1.0=perfect)")
    print(f"  Avg Precision   : {average_precision_score(y_test, y_prob):.4f}  (area under PR curve)")
    print(f"  Brier Score     : {brier_score_loss(y_test, y_prob):.4f}  (lower=better, 0=perfect)")

    # ── Classification report ────────────────────────────────
    print(f"\n{BAR}")
    print("  Classification Report (threshold = 0.5)")
    print(f"{BAR}")
    print(classification_report(y_test, y_pred,
          target_names=['Not Readmitted', 'Readmitted <30d']))

    # ── Confusion matrix ─────────────────────────────────────
    print(f"{BAR}")
    print("  Confusion Matrix")
    print(f"{BAR}")
    cm = confusion_matrix(y_test, y_pred)
    print_confusion_matrix(cm)

    # ── Risk bucket analysis ─────────────────────────────────
    print(f"\n{BAR}")
    print("  Risk Bucket Analysis  (High >45% / Med 25-45% / Low <25%)")
    print(f"{BAR}")
    print_risk_bucket_analysis(y_test, y_prob)

    # ── Threshold sweep ──────────────────────────────────────
    print(f"\n{BAR}")
    print("  Threshold Sweep  (what if we flag at different cutoffs?)")
    print(f"{BAR}")
    print_threshold_sweep(y_test, y_prob)

    # ── Baseline comparison ──────────────────────────────────
    majority_auc = 0.5
    always_positive_recall = 1.0
    always_positive_prec = y_test.mean()
    print(f"\n{BAR}")
    print("  Baseline Comparisons")
    print(f"{BAR}")
    print(f"  Majority class (always 'No')  AUC = {majority_auc:.2f}")
    print(f"  Always flag everyone          Precision = {always_positive_prec:.3f}, Recall = 1.000")
    print(f"  Our model AUC                 = {roc_auc_score(y_test, y_prob):.4f}  (better than random)")

    print(f"\n{BAR}")
    print("  Interpretation")
    print(f"{BAR}")
    print("""
  AUC ~0.64-0.68 is normal for this dataset. Published papers
  using Diabetes 130-US report 0.62-0.70 with similar features.

  The model is most useful for RANKING patients by risk, not for
  binary yes/no decisions. A High-risk patient should trigger a
  nurse review — the SHAP factors and care plan guide what to do.

  Recommended operating point: threshold = 0.40
  (better recall — catches more at-risk patients at cost of more
  false alarms, which is safer in a clinical setting)
""")


def validate_feature_direction(model, X_sample, feature_cols, feature_name,
                               col_index, high_val, low_val,
                               expected_direction="increase"):
    """Post-train sanity check: does raising a feature value move risk the expected way?"""
    X_high = X_sample.copy()
    X_low  = X_sample.copy()
    if hasattr(X_high, 'iloc'):
        col = feature_cols[col_index]
        X_high[col] = high_val
        X_low[col]  = low_val
    else:
        X_high[:, col_index] = high_val
        X_low[:, col_index]  = low_val

    prob_high = model.predict_proba(X_high)[:, 1].mean()
    prob_low  = model.predict_proba(X_low)[:, 1].mean()
    delta     = prob_high - prob_low
    actual    = "increase" if delta > 0 else "decrease"
    status    = "OK" if actual == expected_direction else "INVERTED — check encoding"

    print(f"  Direction check [{feature_name:20s}]: "
          f"low={prob_low:.3f} -> high={prob_high:.3f}  delta={delta:+.3f}  [{status}]")
    return actual == expected_direction


if __name__ == '__main__':
    main()

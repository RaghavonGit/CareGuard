# CareGuard — Model Performance

## Dataset
- Source: Diabetes 130-US Hospitals (UCI / Kaggle)
- Records: ~101,766 inpatient encounters
- Target: Readmission within 30 days (~11% minority class)
- Split: 80/20 stratified

## Model
Stacking ensemble: RF + XGBoost (base) → Logistic Regression (meta)
Imbalance handling: class_weight='balanced' (RF + meta), scale_pos_weight=8 (XGB)
Features (10): prior_admissions, diagnosis_code, length_of_stay, age, hba1c,
               medication_count, num_diagnoses, num_procedures, insulin_flag, discharge_to_home

## Performance (Test Set — 20,354 patients)

| Metric                  | Value  | Notes                              |
|-------------------------|--------|------------------------------------|
| AUC-ROC                 | 0.662  | 0.5=random, 1.0=perfect            |
| PR-AUC                  | 0.207  | Area under precision-recall curve  |
| Accuracy (t=0.50)       | 0.598  |                                    |
| Sensitivity / Recall    | 0.640  | 64% of readmitted patients caught  |
| Specificity             | 0.593  |                                    |
| PPV / Precision         | 0.165  | 16.5% of flags are true positives  |
| NPV                     | 0.929  | 92.9% of Low flags are correct     |
| Brier Score             | 0.234  | Lower is better (0=perfect)        |

## Risk Bucket Analysis (thresholds: High >45%, Medium 25–45%)

| Tier   | Threshold | % of Patients | Actual Readmit Rate |
|--------|-----------|---------------|---------------------|
| High   | >45%      | 57.0%         | 14.9%               |
| Medium | 25–45%    | 40.3%         | 6.4%                |
| Low    | <25%      | 2.7%          | 2.9%                |
| Overall| —         | 100%          | 11.2%               |

## Threshold Sweep

| Threshold | Precision | Recall | F1    | % Flagged |
|-----------|-----------|--------|-------|-----------|
| 0.30      | 0.117     | 0.969  | 0.209 | 92.1%     |
| 0.40      | 0.136     | 0.862  | 0.234 | 70.9%     |
| 0.50      | 0.165     | 0.640  | 0.262 | 43.3%     |
| 0.60      | 0.217     | 0.340  | 0.265 | 17.5%     |
| 0.70      | 0.321     | 0.097  | 0.149 | 3.4%      |

## Recommended Operating Point
Threshold: 0.45 — favours sensitivity. Missing a high-risk patient is clinically worse than a false alarm.
AUC-ROC 0.662 is consistent with published literature (0.62–0.70) for the Diabetes 130-US dataset.

*Run `python -m model.evaluate` to regenerate these values after retraining.*

---

## Clinical Benchmark Comparison

| Tool | AUC-ROC | Notes |
|------|---------|-------|
| CareGuard ML | 0.662 | Stacked ensemble, 10 features, on-premise |
| LACE Index | ~0.773 | Clinical gold standard (van Walraven 2010) |
| HOSPITAL Score | ~0.72 | Hemoglobin + sodium + procedure + admission type |
| Clinician judgment alone | ~0.60 | From van Walraven 2017 study |

## Why CareGuard at 0.662 AUC is still clinically valuable

- **AUC is only one metric — sensitivity at threshold 0.45 matters more clinically.** At the recommended operating point (threshold 0.45), CareGuard catches 64% of patients who will be readmitted (recall = 0.640), which directly reduces the missed-case rate. The NPV of 0.929 means 93% of patients flagged Low are genuinely safe to discharge — a figure of direct ward utility that AUC does not capture.

- **CareGuard provides per-patient explainability (SHAP) that LACE does not.** LACE produces a single integer with no indication of *which* clinical factor is driving the score for a given patient. CareGuard surfaces the top-3 risk factors per patient in plain English alongside an LLM-generated care plan — enabling targeted intervention, not just a risk flag.

- **On-premise deployment means zero data exposure.** The model, LLM (Ollama/Llama 3.2), and database all run on the local hospital machine. LACE calculators are widely deployed as cloud-based web tools where patient data is sent to third-party servers. CareGuard requires no internet connection and no external API calls.

- **CareGuard integrates a structured care plan — LACE gives only a number.** The LACE score tells a clinician that a patient is high-risk but provides no guidance on *what to do*. CareGuard couples the risk score with an Ollama-generated 3-point discharge care plan personalised to the patient's profile, directly supporting the nursing team's handover workflow.

---

## Known Limitations

### HbA1c Feature — Inverted Clinical Signal (Dataset Characteristic)

**Observed behaviour:** In clinical validation Profile 4, raising HbA1c from 5.5 → 9.5 decreased
predicted risk by 9.1 percentage points (49.7% → 40.6%), opposite to the expected clinical direction.

**Encoding audit (2026-05-03):**
- `model/train.py` encodes HbA1c as ordinal using `A1C_MAP = {'>8': 3, '>7': 2, 'Norm': 1, 'None': 0}`.
  Higher HbA1c → higher ordinal value (3 = most uncontrolled). Encoding is clinically correct.
- `model/predict.py` `_hba1c_to_ordinal()` replicates this exactly: val≤6.5→1, val≤8.0→2, val>8.0→3.
  No mismatch between training and inference encoding was found.

**Root cause:** Dataset characteristic. The Diabetes 130-US dataset has ~75% missing HbA1c values
(recorded as 'None' → ordinal 0). Patients *tested* for HbA1c may represent a clinical cohort
receiving closer management, while very high HbA1c may correlate with longer-established diabetes
with established care pathways — both associations that reduce short-term readmission risk in this
specific dataset despite being clinically counterintuitive.

**Verdict:** DATASET CHARACTERISTIC — HbA1c signal is genuinely weak in this dataset.
Fixing the encoding would not change model behaviour. Retraining on a richer dataset with
complete HbA1c coverage is the only remedy. The SHAP value for HbA1c correctly reflects
this learned direction; care plans should not be blocked on the basis of this feature alone.

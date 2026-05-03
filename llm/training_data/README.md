# CareGuard Fine-Tuning Dataset

## Purpose

Training data for fine-tuning `llama3.2:3b` into `careguard-v1` — a specialised
discharge care-plan model for diabetic inpatients in Indian hospitals.

## Generation

All 150 examples are **synthetically generated** by `generate_dataset.py` using
Python stdlib only (no API calls, no external data). Every patient name, age,
diagnosis, and clinical value is fabricated. No real patient data is included.

## Privacy

**Do not push `*.jsonl` files to any public GitHub repository.**
These files are excluded from version control via `.gitignore`.
If you need to share training data, use a private repository or encrypted storage.

## Files

| File | Purpose |
|------|---------|
| `generate_dataset.py` | Generates `care_plans.jsonl` (150 examples) |
| `validate_dataset.py` | Standalone quality report — reads `care_plans.jsonl` |
| `care_plans.jsonl` | Generated output — gitignored |

## Format

Each line in `care_plans.jsonl` is a JSON object:
```json
{
  "prompt": "You are a clinical decision support assistant...",
  "response": "• Bullet 1\n• Bullet 2\n• Bullet 3\n• Bullet 4",
  "metadata": {
    "group": "A1",
    "risk_level": "High",
    "diagnosis_code": "428.0",
    "hba1c": 9.5,
    "shap_driver_1": "prior_admissions"
  }
}
```

## Running

```bash
# Generate
python -m llm.training_data.generate_dataset

# Validate
python -m llm.training_data.validate_dataset
```

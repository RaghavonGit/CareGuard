# CareGuard — Project Progress

## Project Overview
On-premise hospital readmission prevention system. ML stacked ensemble + Ollama LLM + FastAPI + React.

---

## Session 1 — Initial Build
**Date:** 2026-04-xx
**Status:** Complete

### What was built
- Stacked ensemble: RF + XGBoost → LogisticRegression (sklearn StackingClassifier, cv=5)
- 6-feature model: prior_admissions, diagnosis_code (LabelEncoded ICD prefix), length_of_stay, age, hba1c, medication_count
- XGBoost native SHAP (pred_contribs) — avoids shap library crash with XGB 2.x
- FastAPI backend: /predict, /patients, /patients/{id}/outcome, /health
- SQLite WAL-mode storage with retrain trigger at 500 outcomes
- React 18 + Vite + Tailwind + Framer Motion frontend
- Recharts: donut chart (risk distribution), horizontal bar chart (SHAP)
- Ollama llama3.1:8b care plan generation with fallback

### Errors fixed
- **Python 3.13 wheel incompatibility** — scikit-learn/xgboost had no 3.13 wheels; switched to `>=` version pins
- **uv venv missing pip** — uv creates envs without pip; bootstrapped with `ensurepip`
- **uv pip/uv add failures** — custom wrapper blocked legacy interface; switched entirely to conda
- **PowerShell activation error** — user ran `cgenv\Scripts\Activate.ps1` without `.\`; conda solves this
- **Ollama bind error on port 11434** — "only one usage of socket" means Ollama already running as service; not an error

---

## Session 2 — Upgrade 1 (upgrade1.md)
**Date:** 2026-05-01
**Status:** Complete

### ML Improvements (Tasks 1A/1B/1C)
- **Class imbalance fix**: added `class_weight='balanced'` (RF) and `scale_pos_weight=8` (XGB)
- **4 new features**: num_diagnoses (from number_diagnoses), num_procedures, insulin_flag (insulin adjusted), discharge_to_home (disposition_id==1)
- **Feature count**: 6 → 10 features
- **Risk thresholds updated**: High >0.45, Medium >0.25, Low <0.25 (was High >0.60, Medium ≥0.30)
- **PatientInput**: 4 optional fields with sensible defaults (num_diagnoses=3, num_procedures=1, insulin_flag=0, discharge_to_home=1)
- **Python 3.10 compat**: removed all `X | Y` union syntax, replaced with no-annotation style (functions are self-documenting)
- **shap_explain.py**: updated FEATURE_DISPLAY_NAMES for all 10 features
- **routes/patient.py**: extracted `_build_features()` helper, passes all 10 fields through

### Seed Data (Task 2)
- Created `seed_demo.py` — idempotent seeder (checks existing names before posting)
- 10 demo patients (Indian names, varied risk profiles)
- Auto-sets outcomes: Priya Sharma=Y, Vikram Mehta=N, Arjun Singh=N
- Prints final risk table on completion

### Frontend — VerdictCard (Task 3)
- Created `frontend/src/utils/explanations.js` — `getConfidenceLabel()` and `generateExplanation()` for all 10 features
- Added `VerdictCard` component to PatientCard.jsx — placed between gauge and SHAP chart
- Left-border coloured by risk level, header "Why HIGH/MEDIUM/LOW Risk?", confidence badge, primary driver callout, 3 plain-English bullets
- Framer Motion fade-in (delay 0.4s)

### Frontend — Alert Nurse (Task 6)
- Added `AlertNurse` button to PatientCard.jsx — High risk patients only
- 3 states: idle (amber outline) → loading (1.2s spinner) → confirmed (green "Alert Sent")
- Session-local state, no backend call

### Frontend — Search & Filter (Task 4)
- Added search input + 4 filter chips (All/High/Medium/Low) to Dashboard.jsx
- Combined name search + risk level filter, "Showing X of Y" count line
- Empty state: "No patients match your search" with magnifier icon
- All client-side, no API changes

### Frontend — Outcome Column (Task 7)
- Replaced inline outcome pill on patient name with dedicated Outcome column
- ↩ Readmitted (red), ✓ Discharged safely (green), — Pending (grey)
- Removed old outcome-pill from name cell to reduce clutter

### Frontend — Auth Gate (Task 5)
- Added `LoginPage` component to App.jsx
- sessionStorage-backed auth (key: cg_auth)
- Credentials: careguard / ward2024
- Glassmorphism card, shake animation on wrong credentials (Framer Motion keyframe)
- Sign Out button in navbar (ghost style)

### Documentation (Task 8)
- Rewrote README.md: badges, problem statement, architecture ASCII diagram, tech stack table, setup commands, full project tree
- Created METRICS.md with placeholder table (populate with `python -m model.evaluate`)

---

## Pending / Future Work
- [ ] Fill METRICS.md placeholders after model retrain + evaluate run
- [ ] Add pagination to patient list (beyond 50+ patients)
- [ ] Export patient report as PDF
- [ ] Multi-user auth (database-backed, not sessionStorage)
- [ ] Real nurse alert (email/webhook integration)

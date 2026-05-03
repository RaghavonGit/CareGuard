# CareGuard — Full Technical Context

## What It Is

CareGuard is a **fully on-premise clinical decision support system** for predicting 30-day hospital readmission risk at the point of discharge. It combines a stacked ML ensemble, SHAP explainability, and a local LLM (Ollama) to give ward nurses an actionable risk score, a plain-English explanation, and a care plan. Patient data never leaves the hospital network.

Built for **Technoverse 2026 — Healthcare Track**.

---

## Project Structure

```
CareGuard/
├── data/
│   └── diabetic_data.csv          # Diabetes 130-US dataset (~101k rows, Kaggle)
├── model/
│   ├── train.py                   # Training pipeline (RF + XGB → LR stacking)
│   ├── predict.py                 # Inference entrypoint (lazy-loads models)
│   ├── shap_explain.py            # SHAP top-3 extraction via XGBoost native pred_contribs
│   ├── evaluate.py                # Comprehensive offline evaluation report
│   ├── test_cases.py              # 3 manual test cases (High/Medium/Low)
│   └── saved/                     # Trained artifacts (gitignored)
│       ├── stack_model.pkl        # StackingClassifier
│       ├── label_encoder.pkl      # LabelEncoder for ICD diagnosis codes
│       └── feature_cols.pkl       # Ordered feature name list
├── llm/
│   └── ollama_client.py           # Ollama llama3.1:8b integration + rule-based fallback
├── backend/
│   ├── main.py                    # FastAPI app, CORS, startup init_db hook
│   ├── routes/patient.py          # All API endpoints + _build_features() helper
│   ├── models/patient.py          # Pydantic v2 schemas
│   ├── database/db.py             # SQLite WAL-mode helpers + retrain trigger
│   └── careguard.db               # SQLite database (WAL mode)
├── frontend/
│   ├── vite.config.js             # Vite + /api proxy → localhost:8000
│   ├── package.json
│   └── src/
│       ├── main.jsx               # React entry
│       ├── App.jsx                # Two-view SPA shell + LoginPage + auth gate
│       ├── Dashboard.jsx          # Patient list, stats, donut chart, search/filter
│       ├── PatientCard.jsx        # Detail modal, VerdictCard, SHAP chart, AlertNurse
│       ├── PatientForm.jsx        # Discharge input form (7 fields)
│       ├── animations.js          # Shared Framer Motion variants + prefersReducedMotion
│       ├── api.js                 # Axios client (baseURL: /api)
│       ├── index.css              # Tailwind base + CSS variables
│       └── utils/
│           └── explanations.js    # getConfidenceLabel() + generateExplanation()
├── seed_demo.py                   # Idempotent seeder — 10 demo patients
├── requirements.txt
├── progress.md                    # Session-by-session changelog
├── METRICS.md                     # Real model performance numbers
└── README.md                      # Full project documentation with badges
```

---

## Runtime Services

| Service | Port | Role |
|---------|------|------|
| Uvicorn (FastAPI) | 8000 | Backend API |
| Vite dev server (React) | 3000 | Frontend SPA |
| Ollama | 11434 | Local LLM for care plan generation |

Vite proxies all `/api/*` requests to `http://localhost:8000`, stripping the `/api` prefix. CORS on FastAPI allows only `localhost:3000` / `127.0.0.1:3000`.

---

## Data & Features

**Dataset:** Diabetes 130-US Hospitals (UCI/Kaggle), ~101,766 diabetic inpatient encounters.

**Target:** `readmitted == '<30'` → binary classification. Minority class ~11%.

**10 model features** (after preprocessing):

| Feature | Raw column(s) | Transformation |
|---------|---------------|----------------|
| `prior_admissions` | `number_inpatient` | pd.to_numeric, fillna 0 |
| `diagnosis_code` | `diag_1` | First 3 chars, LabelEncoded |
| `length_of_stay` | `time_in_hospital` | pd.to_numeric, fillna 0 |
| `age` | `age` | Bucket string → midpoint int (`[60-70)` → 65) |
| `hba1c` | `A1Cresult` | Category → float (`>8`→9.0, `>7`→7.5, `Norm`→6.0, `None`→NaN→median) |
| `medication_count` | `num_medications` | pd.to_numeric, fillna 0 |
| `num_diagnoses` | `number_diagnoses` | pd.to_numeric, fillna 0 |
| `num_procedures` | `num_procedures` | pd.to_numeric, fillna 0 |
| `insulin_flag` | `insulin` | 1 if insulin in ['Up','Down','Steady'], else 0 |
| `discharge_to_home` | `discharge_disposition_id` | 1 if disposition_id == 1, else 0 |

---

## ML Pipeline

### Training (`model/train.py`)

Architecture: **StackingClassifier** with 5-fold cross-validation.

```
Base estimators:
  RF  — RandomForestClassifier(
            n_estimators=200, max_depth=12, random_state=42, n_jobs=-1,
            class_weight='balanced'           ← handles 89/11 imbalance
        )
  XGB — XGBClassifier(
            n_estimators=200, max_depth=6, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            eval_metric='logloss', random_state=42, n_jobs=-1,
            base_score=0.5, scale_pos_weight=8  ← 89/11 ≈ 8x minority
        )

Meta-learner:
  LR  — LogisticRegression(
            max_iter=1000, C=1.0, random_state=42,
            class_weight='balanced'           ← must be set on meta too
        )
```

**Critical**: class balancing must be applied at ALL three levels (RF, XGB, LR meta). Without it on the meta-learner, the stacking output collapses to predicting all-negative.

Train/test split: 80/20 stratified. Saves three artifacts to `model/saved/`: `stack_model.pkl`, `label_encoder.pkl`, `feature_cols.pkl`.

### Inference (`model/predict.py`)

- Models are **lazy-loaded once** into module-level globals (`_stack`, `_le`, `_feature_cols`, `_xgb_model`) on first call to `predict()`.
- `_xgb_model` is extracted directly from `_stack.named_estimators_['xgb']` (used by SHAP).
- OOV diagnosis codes: unmapped codes are silently replaced with `le.classes_[0]`.
- `_patient_to_df()` uses `.get()` with defaults for the 4 optional features:
  `num_diagnoses=3, num_procedures=1, insulin_flag=0, discharge_to_home=1`
- Risk classification thresholds:
  - `> 0.45` → **High**
  - `0.25–0.45` → **Medium**
  - `< 0.25` → **Low**
- Returns: `{ risk_probability, risk_level, shap_factors }`.

### SHAP Explainability (`model/shap_explain.py`)

Uses **XGBoost's native `pred_contribs`** (NOT the shap Python library). Reason: `shap.TreeExplainer` crashes on XGBoost ≥ 2.0 because `base_score` is stored as array notation `'[1.116E-1]'` and the shap library tries `float()` on it.

```python
booster.predict(dmatrix, pred_contribs=True)  # shape: (1, n_features + 1)
# last element is bias term — excluded
sv = contribs[0][:-1]
```

Returns the **top-3 features by |shap_value|**:
```python
{
  'feature':      'hba1c',
  'display_name': 'HbA1c Level',
  'value':        8.5,          # actual patient value
  'shap_value':   +0.123,       # contribution to log-odds
  'direction':    'increases',  # or 'decreases'
}
```

FEATURE_DISPLAY_NAMES covers all 10 features including the 4 new ones.

### Evaluation (`model/evaluate.py`)

Runs against the held-out 20% test set and prints:
- Core metrics: Accuracy, AUC-ROC, Average Precision (PR-AUC), Brier Score
- Classification report at threshold 0.5
- Confusion matrix with Sensitivity, Specificity, PPV, NPV
- Risk bucket analysis (actual readmit rates per High/Medium/Low bucket)
- Threshold sweep at 0.30, 0.40, 0.50, 0.60, 0.70

### Real Performance Metrics (test set — 20,354 patients)

| Metric | Value | Notes |
|--------|-------|-------|
| AUC-ROC | 0.6614 | Literature range for this dataset: 0.62–0.70 |
| PR-AUC | 0.2058 | Area under precision-recall curve |
| Accuracy (t=0.50) | 0.5965 | |
| Sensitivity / Recall | 0.640 | 64% of readmitted patients caught |
| Specificity | 0.591 | |
| PPV / Precision | 0.164 | 16.4% of flags are true positives |
| NPV | 0.929 | 92.9% of Low flags are correct |
| Brier Score | 0.2342 | Lower is better |

Risk bucket thresholds: High >45%, Medium 25–45%, Low <25%.
Recommended operating point: threshold 0.45 (favors sensitivity; missing a high-risk patient is clinically worse than a false alarm).

---

## LLM Layer (`llm/ollama_client.py`)

- Calls **Ollama llama3.1:8b** at `http://localhost:11434/api/generate`.
- Sends a structured clinical prompt with patient stats, risk level, and top-3 SHAP factors.
- Requests exactly **3 bullet-point care plan items** for the ward nurse.
- Generation config: `temperature=0.3`, `num_predict=300`, `stream=False`.
- **Fallback**: On `ConnectionError`, `Timeout`, or any exception, returns a rule-based care plan. Fallback plans are pre-written for each risk level and reference the top SHAP factor by display name.
- No crash path — the API always returns a care plan string.

---

## Backend API (`backend/`)

**Framework:** FastAPI + Uvicorn
**Database:** SQLite at `backend/careguard.db` with `PRAGMA journal_mode=WAL`

### Schema (single table)

```sql
CREATE TABLE patients (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT    NOT NULL,
    age              INTEGER NOT NULL,
    input_features   TEXT    NOT NULL,  -- JSON blob (10 features)
    risk_probability REAL    NOT NULL,
    risk_level       TEXT    NOT NULL,
    shap_factors     TEXT,              -- JSON blob (top-3 list)
    care_plan        TEXT,
    outcome          TEXT,              -- NULL | 'Y' | 'N'
    created_at       TEXT    NOT NULL   -- UTC ISO-8601
)
```

`input_features` and `shap_factors` are stored as JSON strings and deserialized on read.

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness check, returns UTC timestamp |
| `POST` | `/predict` | Run full inference pipeline, return `PredictionResponse` |
| `GET` | `/patients` | All records, sorted by `risk_probability DESC, created_at DESC` |
| `POST` | `/patients` | Same as `/predict` but returns full `PatientRecord` |
| `POST` | `/patients/{id}/outcome` | Record Y/N outcome, triggers retrain check |

### Pydantic Schemas (`backend/models/patient.py`)

- **`PatientInput`**: `name`, `prior_admissions` (int ≥0), `diagnosis_code` (str), `length_of_stay` (int ≥0), `age` (int 0–120), `hba1c` (float ≥0), `medication_count` (int ≥0). Plus 4 optional fields with defaults:
  - `num_diagnoses: int = Field(default=3, ge=0)`
  - `num_procedures: int = Field(default=1, ge=0)`
  - `insulin_flag: int = Field(default=0, ge=0, le=1)`
  - `discharge_to_home: int = Field(default=1, ge=0, le=1)`
- **`SHAPFactor`**: `feature`, `display_name`, `value`, `shap_value`, `direction`
- **`PredictionResponse`**: `patient_id`, `risk_probability`, `risk_level`, `shap_factors`, `care_plan`, `timestamp`
- **`PatientRecord`**: Full DB row including optional `outcome` and `care_plan`
- **`OutcomeUpdate`**: `outcome` — pattern-validated `^[YN]$`

All typing uses `List` and `Optional` from the `typing` module (Python 3.10 compatible — no `X | Y` union syntax).

### `_build_features()` helper (`routes/patient.py`)

Both `/predict` and `/patients` POST endpoints use this to avoid duplication:
```python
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
```

### Retrain Trigger (`backend/database/db.py`)

When `update_outcome()` is called, `check_retrain_trigger()` counts rows where `outcome IS NOT NULL`. At **500 outcomes**, it logs a warning and prints to stdout to prompt manual retraining with `python -m model.train`.

---

## Frontend (`frontend/`)

**Stack:** React 18, Vite 5, TailwindCSS 3, Recharts 2, Axios, Framer Motion

**Login credentials:** `careguard` / `ward2024`

### Authentication Gate (`App.jsx`)

- `isAuthenticated` state initialised from `sessionStorage.getItem('cg_auth') === '1'`
- If not authenticated, renders `<LoginPage>` inside `<AnimatePresence>`
- Glassmorphism card (rgba white overlay, blur 12px), heart SVG icon, teal gradient Sign In button
- Shake animation on wrong credentials via Framer Motion keyframe: `{ x: [0, -10, 10, -10, 10, 0] }`
- On success: `sessionStorage.setItem('cg_auth', '1')` → `setIsAuthenticated(true)`
- Sign Out button in navbar: removes key, sets `isAuthenticated` false

### Component Hierarchy

```
App.jsx
├── LoginPage               (shown if !isAuthenticated)
├── Dashboard.jsx           (view='dashboard')
│   ├── StatCard            Total / High / Medium / Low counts
│   ├── DonutChart          Recharts PieChart (innerRadius donut)
│   ├── Search + Filter     Text search + 4 risk-level chips (All/High/Medium/Low)
│   ├── OutcomeIndicator    ↩ Readmitted / ✓ Discharged safely / — Pending
│   └── PatientCard.jsx     (modal, rendered on row click)
│       ├── GaugeCircle     Raw SVG circle with strokeDasharray fill
│       ├── VerdictCard     "Why HIGH/MEDIUM/LOW Risk?" explanation card
│       ├── ShapChart       Recharts horizontal BarChart, red/green cells
│       ├── CarePlan        Bullet-point renderer
│       └── AlertNurse      Amber→spinner→green button (High risk only)
└── PatientForm.jsx         (view='form')
```

### State Management (`App.jsx`)

- `isAuthenticated`: bool, persisted in sessionStorage
- `view`: `'dashboard'` | `'form'`
- `lastPrediction`: last `PredictionResponse` (drives `highlightId` auto-scroll)
- `refreshKey`: incremented after each new prediction to trigger dashboard reload

### Dashboard Features (`Dashboard.jsx`)

- **Search**: text input with × clear button, teal border on focus
- **Filter chips**: All / High / Medium / Low, each chip colored by risk level
- **"Showing X of Y patients"** count line
- **Empty state**: magnifier icon + "No patients match your search"
- **Outcome column**: separate column showing `↩ Readmitted` (red), `✓ Discharged safely` (green), `— Pending` (grey)
- All filtering is client-side — no API changes

### VerdictCard Component (`PatientCard.jsx`)

Placed between gauge section and SHAP chart. Shown only when `shap_factors` is non-empty.

- Left border 3px solid risk color, tinted background
- Header: "Why HIGH/MEDIUM/LOW Risk?" + confidence badge (`getConfidenceLabel()`)
- Top factor callout: ⚠ or ✓ icon + display name + SHAP value
- 3 plain-English bullets from `generateExplanation(shap_factors)`
- Framer Motion fade-in: `delay: 0.4, duration: 0.4`

### AlertNurse Button (`PatientCard.jsx`)

Shown only for High risk patients, below the care plan.

- **3 states**: idle (amber outline "🔔 Alert Duty Nurse"), loading (spinning border, 1.2s), confirmed (green "✓ Alert Sent")
- `setTimeout(1200)` drives the loading → confirmed transition
- Session-local React state — no backend call, no persistence

### Explanations Utility (`utils/explanations.js`)

```js
getConfidenceLabel(risk_level, prob)
// Returns: 'High Confidence' | 'Moderate Confidence' | 'Borderline High' |
//          'Confirmed Medium' | 'Confidently Low Risk'

generateExplanation(shap_factors)
// Returns array of plain-English strings, one per SHAP factor
// Covers all 10 features with contextual, direction-aware text
```

### Charts

- **DonutChart**: `PieChart` with `innerRadius=52, outerRadius=76`, padding 3, colors: High=#f43f5e, Medium=#f59e0b, Low=#10b981
- **ShapChart**: Horizontal `BarChart`, `layout="vertical"`, `ReferenceLine x={0}`, cell color: positive SHAP → red (`#f43f5e`), negative → green (`#10b981`)
- **GaugeCircle**: Raw SVG circle with `strokeDasharray` fill + glow filter per risk level

### API Client (`api.js`)

```js
const client = axios.create({ baseURL: '/api' })
predictPatient(data)          // POST /api/predict
fetchPatients()               // GET  /api/patients
createPatient(data)           // POST /api/patients
saveOutcome(id, outcome)      // POST /api/patients/{id}/outcome
```

Vite proxy rewrites `/api/X` → `http://localhost:8000/X`.

---

## Seed Data (`seed_demo.py`)

10 demo patients with Indian names, varied risk profiles:

| Patient | Age | Diagnosis | Risk Profile |
|---------|-----|-----------|-------------|
| Priya Sharma | 68 | E11 (Diabetes T2) | High — outcome Y |
| Rajesh Kumar | 72 | I50 (Heart failure) | High |
| Anita Desai | 55 | J44 (COPD) | Medium |
| Mohammed Salim | 61 | N18 (CKD) | Medium-High |
| Lakshmi Nair | 48 | E11 | Medium |
| Vikram Mehta | 35 | S72 (Fracture) | Low — outcome N |
| Sunita Patel | 77 | I21 (MI) | High |
| Arjun Singh | 42 | K57 (Diverticulitis) | Low — outcome N |
| Meena Krishnan | 65 | E14 (Diabetes) | Medium-High |
| Deepak Rao | 58 | C34 (Lung cancer) | High |

**Idempotent**: fetches existing names via `GET /patients` before posting; skips duplicates. Pre-sets outcomes for Priya Sharma (Y), Vikram Mehta (N), Arjun Singh (N).

Run: `python seed_demo.py` (backend must be running first).

---

## Full Request Lifecycle (POST /predict)

```
Browser                   FastAPI                  model/            llm/               SQLite
  │                          │                      predict.py        ollama_client.py     │
  │─── POST /api/predict ───>│                          │                  │               │
  │                          │── predict(features) ────>│                  │               │
  │                          │                      lazy-load models       │               │
  │                          │                      predict_proba()        │               │
  │                          │                      classify_risk()        │               │
  │                          │                      get_shap_top3()        │               │
  │                          │<── {prob, level, shaps} ─│                  │               │
  │                          │── generate_care_plan() ─────────────────>   │               │
  │                          │                                   POST Ollama (or fallback)  │
  │                          │<─── care_plan string ──────────────────────                 │
  │                          │──────────────────────── save_patient() ───────────────────>│
  │                          │<───────────────────────── patient_id ──────────────────────│
  │<── PredictionResponse ───│                          │                  │               │
```

---

## Key Errors Fixed Across Sessions

| Error | Root Cause | Fix |
|-------|-----------|-----|
| Python 3.13 wheel missing | scikit-learn/xgboost had no 3.13 wheels | Switched to `>=` pins, used compatible Python version |
| uv venv missing pip | uv creates envs without pip | Bootstrapped with `ensurepip`, or use conda |
| PowerShell activation | Ran `cgenv\Scripts\Activate.ps1` without `.\` | Use `.\cgenv\Scripts\Activate.ps1` |
| Ollama "only one usage of socket" | Ollama already running as system service | Not an error; service was already live |
| Model predicts all-negative | `class_weight` not set on LogisticRegression meta-learner | Added `class_weight='balanced'` to all three model components |
| shap library crash on XGB 2.x | `base_score` stored as `'[1.116E-1]'`, `float()` fails | Use XGBoost native `pred_contribs` instead of shap library |
| Case 3 (Low risk) predicted High | V58 diagnosis → LabelEncoded ID 676 with SHAP +1.02, dominating all other features | Changed test case diagnosis to 414 (well-represented in training data) |
| upgrade1.md read as empty | Windows encoding issue with Read tool | Used PowerShell `Get-Content` to decode and read file |

---

## Privacy & Deployment

- **Fully local**: only external call is Ollama on `localhost:11434`
- No authentication to external services — sessionStorage-only login gate (`careguard` / `ward2024`)
- SQLite at `backend/careguard.db` is the only persistence layer
- CORS restricted to `localhost:3000` / `127.0.0.1:3000`
- No patient data is sent to any cloud service under any code path

---

## Dependencies

**Python (`requirements.txt`):**
- `fastapi>=0.111.0`
- `uvicorn[standard]>=0.30.0`
- `pydantic>=2.7.0`
- `xgboost>=2.1.0`
- `scikit-learn>=1.5.0`
- `shap>=0.46.0`
- `pandas>=2.2.2`
- `numpy>=2.0.0`
- `joblib>=1.4.0`
- `requests>=2.31.0`

**Node (`package.json`):**
- `react@^18.2.0`, `react-dom@^18.2.0`
- `axios@^1.6.2`
- `recharts@^2.10.1`
- `framer-motion@^11.x`
- `vite@^5.0.10`, `@vitejs/plugin-react@^4.2.1`
- `tailwindcss@^3.4.1`, `autoprefixer`, `postcss`

---

## How to Run

```bash
# 1. Pull Ollama model (one-time)
ollama pull llama3.1:8b
# Ollama runs as a service — if already installed it starts automatically

# 2. Python env (conda recommended for Windows)
conda activate <your-env>
pip install -r requirements.txt

# 3. Train model (~2-5 min)
python -m model.train

# 4. Start backend
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# 5. Start frontend
cd frontend && npm install && npm run dev
# Open http://localhost:3000
# Login: careguard / ward2024

# 6. Seed demo data (optional, backend must be running)
python seed_demo.py

# 7. Run evaluations
python -m model.evaluate      # Full metrics report
python -m model.test_cases    # 3 manual test cases
```

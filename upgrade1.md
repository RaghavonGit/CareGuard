You are improving CareGuard — a fully on-premise hospital readmission prevention system. Execute all tasks below in order. Do not stop between tasks.

The existing stack: FastAPI backend (port 8000), React + Tailwind + Framer Motion frontend (port 3000, Vite), XGBoost + Random Forest stacked ensemble, Ollama llama3.1:8b, SQLite. Python version: 3.10.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 1 — ML IMPROVEMENTS (model/ and backend/)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 1A — Rewrite model/train.py

Keep all existing logic. Make these changes:

### Class imbalance fix
- RandomForestClassifier: add `class_weight='balanced'`
- XGBClassifier: add `scale_pos_weight=8`

### Add 4 new features (columns already exist in diabetic_data.csv)
```python
df['num_diagnoses'] = pd.to_numeric(df['number_diagnoses'], errors='coerce').fillna(0)
df['num_procedures'] = pd.to_numeric(df['num_procedures'], errors='coerce').fillna(0)
df['insulin_flag'] = (df['insulin'].isin(['Up', 'Down', 'Steady'])).astype(int)
df['discharge_to_home'] = (df['discharge_disposition_id'] == 1).astype(int)
```

Update feature_cols to all 10 features. Save updated feature_cols.pkl. Retrain and save all artifacts.

### Python 3.10 compatibility notes
- Use `Union[X, Y]` instead of `X | Y` for type hints
- Use `Optional[X]` instead of `X | None`
- Do not use `match` statements — use if/elif chains
- All type annotations must be 3.10-compatible (no 3.11+ syntax)

## 1B — Update model/predict.py

Add feature engineering for the 4 new fields with these defaults when missing:
- num_diagnoses: 3
- num_procedures: 1
- insulin_flag: 0
- discharge_to_home: 1

Update risk thresholds:
- High: prob > 0.45
- Medium: prob > 0.25
- Low: < 0.25

Apply Python 3.10 compatibility rules above throughout.

## 1C — Update backend/models/patient.py

Add 4 optional fields to PatientInput:
```python
num_diagnoses: int = Field(default=3, ge=0)
num_procedures: int = Field(default=1, ge=0)
insulin_flag: int = Field(default=0, ge=0, le=1)
discharge_to_home: int = Field(default=1, ge=0, le=1)
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 2 — SEED DEMO DATA (seed_demo.py)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Create seed_demo.py in the project root. It POSTs to http://localhost:8000/patients for each patient then updates outcomes. Make it idempotent — skip if a patient with the same name already exists (check GET /patients first).

Patients:
1.  Priya Sharma, 68, E11, stay=7, prior=3, hba1c=9.2, meds=12, diagnoses=5, procedures=2, insulin=1, discharge_home=0
2.  Rajesh Kumar, 72, I50, stay=10, prior=4, hba1c=8.8, meds=15, diagnoses=6, procedures=3, insulin=1, discharge_home=0
3.  Anita Desai, 55, J44, stay=5, prior=2, hba1c=7.8, meds=9, diagnoses=4, procedures=1, insulin=0, discharge_home=1
4.  Mohammed Salim, 61, N18, stay=8, prior=2, hba1c=7.2, meds=11, diagnoses=5, procedures=2, insulin=1, discharge_home=0
5.  Lakshmi Nair, 48, E11, stay=4, prior=1, hba1c=7.5, meds=7, diagnoses=3, procedures=1, insulin=0, discharge_home=1
6.  Vikram Mehta, 35, S72, stay=3, prior=0, hba1c=5.8, meds=4, diagnoses=2, procedures=2, insulin=0, discharge_home=1
7.  Sunita Patel, 77, I21, stay=12, prior=5, hba1c=9.5, meds=18, diagnoses=7, procedures=4, insulin=1, discharge_home=0
8.  Arjun Singh, 42, K57, stay=3, prior=0, hba1c=6.2, meds=5, diagnoses=2, procedures=1, insulin=0, discharge_home=1
9.  Meena Krishnan, 65, E14, stay=6, prior=2, hba1c=8.1, meds=10, diagnoses=4, procedures=2, insulin=1, discharge_home=1
10. Deepak Rao, 58, C34, stay=9, prior=3, hba1c=7.0, meds=13, diagnoses=5, procedures=3, insulin=0, discharge_home=0

After seeding, set outcomes:
- Priya Sharma → Y
- Vikram Mehta → N
- Arjun Singh → N

Print a final table: Name | Risk Level | Probability | ID

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 3 — SHAP EXPLANATION CARD (frontend)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 3A — Create src/utils/explanations.js

```js
export function getConfidenceLabel(risk_level, prob) {
  if (risk_level === 'High') return prob > 0.70 ? 'High Confidence' : 'Moderate Confidence'
  if (risk_level === 'Medium') return prob > 0.45 ? 'Borderline High' : 'Confirmed Medium'
  return 'Confidently Low Risk'
}

const explanations = {
  prior_admissions: (v, dir) =>
    `Prior admissions: ${v} previous hospital stay(s) — repeated admissions ${dir === 'increases' ? 'strongly signal ongoing clinical instability' : 'are not a significant concern here'}`,
  hba1c: (v, dir) =>
    `HbA1c level: a reading of ${v} indicates ${v > 8 ? 'poorly controlled' : 'moderately controlled'} blood sugar, which ${dir === 'increases' ? 'raises' : 'reduces'} metabolic risk`,
  length_of_stay: (v, dir) =>
    `Length of stay: a ${v}-day admission ${dir === 'increases' ? 'suggests a complex condition requiring extended care' : 'indicates a straightforward recovery trajectory'}`,
  medication_count: (v, dir) =>
    `Medications: ${v} drugs at discharge ${dir === 'increases' ? 'reflects high clinical complexity and polypharmacy risk' : 'suggests a simpler, more stable treatment plan'}`,
  age: (v, dir) =>
    `Patient age: at ${v} years, age ${dir === 'increases' ? 'increases physiological vulnerability to complications' : 'is not a primary risk driver in this case'}`,
  diagnosis_code: (v, dir) =>
    `Primary diagnosis (${v}): this condition ${dir === 'increases' ? 'is historically associated with higher readmission rates' : 'carries a relatively lower readmission burden'}`,
  num_diagnoses: (v, dir) =>
    `Concurrent diagnoses: ${v} active diagnoses ${dir === 'increases' ? 'indicates significant clinical complexity' : 'suggests a focused, manageable condition'}`,
  num_procedures: (v, dir) =>
    `Procedures performed: ${v} procedure(s) ${dir === 'increases' ? 'reflects the intensity of intervention required' : 'suggests a less invasive clinical course'}`,
  insulin_flag: (v, dir) =>
    `Insulin management: insulin was ${v === 1 ? 'adjusted during this admission' : 'not changed'} — ${dir === 'increases' ? 'mid-stay changes can destabilise glycaemic control at home' : 'stable insulin regimen reduces transition risk'}`,
  discharge_to_home: (v, dir) =>
    `Discharge destination: patient ${v === 1 ? 'discharged home' : 'discharged to a care facility'} — ${dir === 'increases' ? 'home discharge demands strong self-management capability' : 'facility care provides additional clinical oversight'}`,
}

export function generateExplanation(shap_factors) {
  return shap_factors.map(f => {
    const fn = explanations[f.feature]
    return fn ? fn(f.value, f.direction) : `${f.display_name}: contributes ${f.direction === 'increases' ? 'positively' : 'negatively'} to readmission risk`
  })
}
```

## 3B — Add VerdictCard component inside PatientCard.jsx

Place it BETWEEN the risk gauge and the SHAP bar chart.

### Layout
- Card background: High=`rgba(239,68,68,0.08)`, Medium=`rgba(245,158,11,0.08)`, Low=`rgba(16,185,129,0.08)`
- Left border: 3px solid matching risk colour (red/amber/emerald)
- Padding: 16px, border-radius: 12px

### Header row (two items, space-between)
Left: "Why [HIGH / MEDIUM / LOW] Risk?" — bold, risk-coloured text
Right: confidence label — small pill badge, same colour family, muted background

### Top factor callout line
[⚠ or ✓ or ℹ icon] Primary driver: [display_name] ([value]) — this [increases/decreases] readmission risk
Icon: ⚠ for increases, ✓ for decreases. Styled as a highlighted line, slightly larger text, risk colour.

### Bullet list
3 bullets from generateExplanation(shap_factors). Each bullet:
- Small filled circle in risk colour
- Plain-English sentence from explanations.js
- Font size: 0.875rem, color: #94a3b8 (secondary text)
- Line spacing: 10px gap between bullets

### Animation
Entire VerdictCard fades in with `initial={{ opacity: 0, y: 8 }}` → `animate={{ opacity: 1, y: 0 }}`, `transition={{ delay: 1.4, duration: 0.4 }}` using Framer Motion.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 4 — SEARCH & FILTER (Dashboard.jsx)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Add a search + filter bar between the alert banner and the patient list. All filtering is client-side on the patients array — no API changes.

### Search input
- Dark fill input: `background: rgba(255,255,255,0.06)`, teal border on focus
- Placeholder: "Search patient name..."
- Clear (×) button appears when text present
- Filters patients by name, case-insensitive

### Filter chips — 4 pill buttons
All | High Risk | Medium Risk | Low Risk
- Active: filled background (red/amber/emerald/teal respectively), white text
- Inactive: transparent background, coloured border and text
- 8px gap between chips

### Combined behaviour
Both search and chip filter apply simultaneously. Show: "Showing X of Y patients" count line in secondary text below the filter row. Empty state: centred message "No patients match your search" with a subtle icon.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 5 — AUTHENTICATION GATE (App.jsx)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Add a login screen that conditionally renders before the app. Pure frontend state — no backend changes.

### Credentials (hardcoded)
Username: careguard | Password: ward2024

### Login page design
- Full-screen dark navy background matching app theme
- Centered glassmorphism card (max-width: 400px)
- Top: heartbeat SVG icon + "CareGuard" title + tagline "Predicts risk. Enables care."
- Two inputs: Username, Password — same dark input style as PatientForm
- "Sign In" button: full width, teal gradient, Framer Motion scale on hover/press
- Wrong credentials: card shake animation (`keyframes: x: [0, -10, 10, -10, 10, 0]`, duration 0.4s) + red error text below button: "Invalid credentials — please try again"
- Correct credentials: login card fades out, dashboard fades in

### State management in App.jsx
```js
const [isAuthenticated, setIsAuthenticated] = useState(
  sessionStorage.getItem('cg_auth') === '1'
)
```
On login success: `sessionStorage.setItem('cg_auth', '1')`, setIsAuthenticated(true)
On sign out: `sessionStorage.removeItem('cg_auth')`, setIsAuthenticated(false)

Add "Sign Out" button to navbar — top right, small ghost button style.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 6 — ALERT NURSE STUB (PatientCard.jsx)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For High risk patients only, add an "🔔 Alert Duty Nurse" button below the care plan section.

### States (local React state, no persistence, no API call)
- Default: amber/orange outlined button, full width, "🔔 Alert Duty Nurse"
- Loading (1.2s after click): spinner + "Sending alert..."
- Confirmed: green background, "✓ Alert Sent" — stays confirmed for the session

### Behaviour
Use setTimeout(1200) to transition loading → confirmed. Button is disabled in loading and confirmed states.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 7 — OUTCOME INDICATORS (Dashboard.jsx)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Add an outcome column to the patient list table. Data already comes from GET /api/patients.

- outcome = 'Y': red ↑ icon + "Readmitted" in red
- outcome = 'N': green ✓ + "Discharged safely" in green
- outcome = null: grey — + "Pending" in muted grey

Display-only — no interaction needed on this column.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 8 — README AND METRICS FILES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 8A — Rewrite README.md

Structure:
1. Title + shields.io badges (Python 3.10+, React 18, FastAPI, XGBoost, MIT)
2. One-line pitch
3. The Problem — 2 short paragraphs (₹8,500 crore readmission burden, gap at discharge)
4. What CareGuard Does — 4 bullets
5. Architecture — ASCII pipeline diagram: Input Form → ML Ensemble → Risk Score → SHAP → Rule Engine → Ollama LLM → Dashboard → Feedback Loop
6. Tech Stack table: Layer | Technology | Purpose
7. Model Performance — table with [run evaluate.py] placeholders
8. Key Features — 6 bullets with emoji
9. Setup & Running — exact commands (Ollama pull, venv, pip install, train, uvicorn, npm dev)
10. Project Structure — full directory tree
11. Privacy & Deployment — 3 bullets
12. Disclaimer — "Advisory tool only. Clinical decisions remain with the treating physician."
13. Footer: "Built for Technoverse 2026 — Healthcare Track"

## 8B — Create METRICS.md in project root

```markdown
# CareGuard — Model Performance

## Dataset
- Source: Diabetes 130-US Hospitals (UCI / Kaggle)
- Records: ~101,766 inpatient encounters
- Target: Readmission within 30 days (~11% minority class)
- Split: 80/20 stratified

## Model
Stacking ensemble: RF + XGBoost (base) → Logistic Regression (meta)
Imbalance handling: class_weight='balanced' (RF), scale_pos_weight=8 (XGB)

## Performance (Test Set)

| Metric                  | Value              |
|-------------------------|--------------------|
| AUC-ROC                 | [run evaluate.py]  |
| PR-AUC                  | [run evaluate.py]  |
| Accuracy (t=0.45)       | [run evaluate.py]  |
| Sensitivity / Recall    | [run evaluate.py]  |
| Specificity             | [run evaluate.py]  |
| PPV / Precision         | [run evaluate.py]  |
| Brier Score             | [run evaluate.py]  |

## Risk Bucket Analysis

| Tier   | Threshold | Actual Readmit Rate |
|--------|-----------|---------------------|
| High   | >45%      | [run evaluate.py]   |
| Medium | 25–45%    | [run evaluate.py]   |
| Low    | <25%      | [run evaluate.py]   |

## Recommended Operating Point
Threshold: 0.45 — favours sensitivity. Missing a high-risk patient is clinically worse than a false alarm.

*Run `python -m model.evaluate` to populate all values.*
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASK 9 — FINAL STEPS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

After all code is written:
1. Run `python -m model.train` — confirm it completes and saves artifacts
2. Run `python -m model.evaluate` — capture output, fill all [run evaluate.py] placeholders in METRICS.md with real values
3. Start the backend: `uvicorn backend.main:app --reload --port 8000`
4. Run `python seed_demo.py` — confirm all 10 patients seeded
5. Print a final completion summary listing every task and its status (✓ Done / ✗ Failed)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CONSTRAINTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Python 3.10 throughout — no 3.11+ syntax (no X | Y unions, no match statements, no Self type)
- Use Optional[X] and Union[X, Y] from typing module for all type hints
- No new Python libraries beyond what is in requirements.txt
- No new npm packages beyond framer-motion (already installed)
- Do not change api.js, Vite config, or SQLite schema
- All existing API contracts remain identical
- Preserve the on-premise architecture — no external API calls added anywhere
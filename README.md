# CareGuard — Hospital Readmission Prevention System

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-2.1-orange)
![License](https://img.shields.io/badge/License-MIT-green)

> Predict 30-day hospital readmission risk at discharge — fully on-premise, no cloud, no PHI leaves the building.

---

## The Problem

Hospital readmissions within 30 days represent one of the most significant quality and cost challenges in modern healthcare. In India alone, the burden of preventable readmissions exceeds ₹8,500 crore annually, driven by inadequate post-discharge follow-up, polypharmacy complications, and poor glycaemic control in diabetic patients.

The critical window is the moment of discharge. Clinicians make complex risk decisions under time pressure, often without data-driven support. A patient sent home without proper follow-up protocols — even one flagged as "stable" — can deteriorate within days. CareGuard fills this gap by giving ward staff an instant, explainable risk score at the point of discharge.

---

## What CareGuard Does

- **Predicts** 30-day readmission probability using a stacked ML ensemble (RF + XGBoost → Logistic Regression)
- **Explains** every prediction with top-3 SHAP factors in plain English — no black box
- **Generates** an actionable 3-point care plan via Ollama LLM (Llama 3.1 8B, fully offline)
- **Tracks** patient outcomes to measure model performance over time and trigger retraining

---

## Architecture

```
Patient Discharge Form
        │
        ▼
  [FastAPI Backend]
        │
        ├──► ML Ensemble (RF + XGBoost → LogReg)
        │           │
        │           ▼
        │     Risk Score (High / Medium / Low)
        │           │
        │           ├──► SHAP Explainer (XGBoost native)
        │           │         │
        │           │         ▼
        │           │   Top-3 Risk Factors
        │           │
        │           └──► Ollama LLM (Llama 3.1 8B)
        │                     │
        │                     ▼
        │               3-Point Care Plan
        │
        ├──► SQLite (WAL mode)
        │
        ▼
  [React Dashboard]
        │
        ├── Risk Distribution Donut Chart
        ├── Patient List (search + filter)
        ├── PatientCard (gauge + SHAP + care plan)
        └── Outcome Feedback Loop → Retrain Trigger
```

---

## Tech Stack

| Layer          | Technology                           | Purpose                                        |
|----------------|--------------------------------------|------------------------------------------------|
| ML Model       | XGBoost 2.1 + scikit-learn RF        | Stacked ensemble, 10-feature readmission model |
| Explainability | XGBoost native pred_contribs         | SHAP values without library crash on XGB 2.x  |
| LLM            | Ollama + Llama 3.1 8B                | On-premise care plan generation                |
| Backend        | FastAPI 0.111 + Pydantic v2          | REST API, input validation                     |
| Database       | SQLite (WAL mode)                    | Patient records, outcomes, retrain trigger     |
| Frontend       | React 18 + Vite + Tailwind CSS       | Clinical dashboard UI                          |
| Animation      | Framer Motion                        | Page transitions, gauges, alerts               |
| Charts         | Recharts                             | Donut chart, SHAP bar chart                    |

---

## Model Performance

See [METRICS.md](METRICS.md) for full evaluation details.

| Metric               | Value          |
|----------------------|----------------|
| AUC-ROC              | see METRICS.md |
| PR-AUC               | see METRICS.md |
| Sensitivity / Recall | see METRICS.md |
| Brier Score          | see METRICS.md |

Run `python -m model.evaluate` to generate current values.

---

## Key Features

- **On-premise** — zero external API calls, all data stays local
- **Explainable AI** — SHAP factors rendered in plain English (VerdictCard)
- **LLM care plans** — structured 3-point discharge instructions from Llama 3.1
- **Alert system** — high-risk banner + Duty Nurse alert button
- **Search & filter** — instant client-side filtering by name and risk tier
- **Outcome tracking** — Y/N feedback loop with retrain threshold at 500 outcomes

---

## Setup & Running

### 1. Install Ollama and pull the model
```bash
# Download from https://ollama.ai
ollama pull llama3.1:8b
# Ollama runs as a background service automatically
```

### 2. Create Python environment (conda recommended)
```bash
conda create -n cgenv python=3.10 -y
conda activate cgenv
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

> **IMPORTANT:** Install ollama in cgenv specifically:
> ```
> C:\Users\ragha\miniconda3\envs\cgenv\python.exe -m pip install ollama>=0.3.0
> ```
> The `ollama` Python package must be installed in the same conda environment as the backend
> (cgenv). Installing it in base or another env will cause care plan generation to fail.

### 4. Train the model
```bash
python -m model.train
# Takes 2–5 minutes. Saves artifacts to model/saved/
```

### 5. Start the backend
```bash
uvicorn backend.main:app --reload --port 8000
```

### 6. Start the frontend (new terminal)
```bash
cd frontend
npm install
npm run dev
# Opens on http://localhost:3000
```

### 7. Seed demo data (optional)
```bash
python seed_demo.py
```

### 8. Evaluate model (optional)
```bash
python -m model.evaluate
```

---

## Project Structure

```
CareGuard/
├── data/
│   └── diabetic_data.csv           # UCI Diabetes 130-US dataset
├── model/
│   ├── train.py                    # Training pipeline (10 features, balanced)
│   ├── predict.py                  # Inference + feature encoding
│   ├── shap_explain.py             # XGBoost native SHAP
│   ├── evaluate.py                 # Full evaluation report
│   ├── test_cases.py               # 3-level smoke tests
│   └── saved/                      # Trained artifacts (gitignored)
├── llm/
│   └── ollama_client.py            # Ollama API + fallback plans
├── backend/
│   ├── main.py                     # FastAPI app, CORS, startup
│   ├── routes/patient.py           # REST endpoints
│   ├── models/patient.py           # Pydantic schemas
│   └── database/db.py              # SQLite WAL, retrain trigger
├── frontend/
│   ├── src/
│   │   ├── App.jsx                 # Auth gate, routing
│   │   ├── Dashboard.jsx           # Patient list, search, stats
│   │   ├── PatientCard.jsx         # SHAP, care plan, alert nurse
│   │   ├── PatientForm.jsx         # Discharge assessment form
│   │   ├── animations.js           # Framer Motion presets
│   │   ├── api.js                  # Axios client
│   │   └── utils/
│   │       └── explanations.js     # Plain-English SHAP descriptions
│   └── ...
├── seed_demo.py                    # Demo patient seeder
├── requirements.txt
└── METRICS.md
```

---

## Privacy & Deployment

- **No internet required** — Ollama, SQLite, and the ML model run entirely on the local machine
- **PHI never leaves the hospital network** — no cloud APIs, no telemetry
- **Production deployment** — run behind an Nginx reverse proxy; replace SQLite with PostgreSQL for multi-user concurrency

---

## Disclaimer

CareGuard is an **advisory tool only**. Risk scores and care plans are decision support — clinical decisions remain with the treating physician and nursing team. Not a substitute for clinical judgment.

---

*Built for Technoverse 2026 — Healthcare Track*

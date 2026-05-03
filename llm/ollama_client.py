import ollama

OLLAMA_MODEL = "llama3.2:3b"
TIMEOUT_SECONDS = 60

DIAG_NAMES = {
    '250': 'Diabetes Mellitus',
    '428': 'Heart Failure',
    '401': 'Essential Hypertension',
    '585': 'Chronic Kidney Disease',
    '584': 'Acute Renal Failure',
    '496': 'COPD',
    '491': 'Chronic Bronchitis/COPD',
    '486': 'Pneumonia',
    '038': 'Septicemia',
    '414': 'Chronic Ischaemic Heart Disease',
    '410': 'Acute Myocardial Infarction',
    '427': 'Cardiac Arrhythmia',
    '434': 'Cerebrovascular Disease',
    '707': 'Diabetic Foot Ulcer',
    '443': 'Peripheral Vascular Disease',
}

PROMPT_TMPL = (
    "You are a clinical decision support assistant helping ward nurses\n"
    "plan discharge care for diabetic inpatients in India.\n\n"
    "Patient: {name}\n"
    "Age: {age} | Primary Diagnosis: {diagnosis_name} ({diagnosis_code})\n"
    "Risk Level: {risk_level} ({probability}%)\n"
    "Length of Stay: {los} days | Prior Admissions: {prior_admissions}\n"
    "Medications: {medication_count} | Discharge: {discharge_dest}\n"
    "HbA1c: {hba1c} ({hba1c_label}) | Insulin: {insulin_status}\n\n"
    "Top factors driving this prediction:\n"
    "1. {shap1_name} ({shap1_value}) — {shap1_direction} readmission risk\n"
    "2. {shap2_name} ({shap2_value}) — {shap2_direction} readmission risk\n"
    "3. {shap3_name} ({shap3_value}) — {shap3_direction} readmission risk\n\n"
    "Generate exactly 4 discharge care plan bullets for the ward nurse.\n"
    "Rules:\n"
    "- Each bullet must reference at least one specific patient data point\n"
    "- Each bullet must address a different clinical concern\n"
    "- Use plain English a nurse can act on immediately\n"
    "- No generic advice — everything must be specific to this patient\n"
    "- Reference {name} by name at least once\n"
    "- Maximum 40 words per bullet\n\n"
    "Bullets must cover these 4 domains in order:\n"
    "1. Follow-up scheduling with specific timeframe and specialist\n"
    "2. Glycaemic or medication management referencing actual HbA1c/meds\n"
    "3. Patient self-management education for home\n"
    "4. Escalation criteria — at least 2 specific symptoms to return to ED\n\n"
    "Write only the 4 bullet points. No preamble. No summary sentence."
)

_DEFAULT_SHAP = {
    'display_name': 'Clinical profile',
    'value': 'N/A',
    'direction': 'influences',
}


def _hba1c_label(val: float) -> str:
    if val >= 10.0:
        return 'critically uncontrolled'
    if val >= 8.0:
        return 'poorly controlled'
    if val >= 6.5:
        return 'borderline controlled'
    return 'well controlled'


def _build_prompt(patient: dict, risk_level: str, shap_factors: list,
                  name: str = 'Patient', probability: float = 0.0) -> str:
    diagnosis_code = str(patient.get('diagnosis_code', '250')).strip()
    diagnosis_name = DIAG_NAMES.get(
        diagnosis_code[:3], 'Diagnosis {}'.format(diagnosis_code)
    )

    discharge_dest = (
        'Home' if patient.get('discharge_to_home', 1) == 1 else 'Care facility'
    )

    hba1c_val = float(patient.get('hba1c', 0))

    insulin_status = (
        'Adjusted during admission'
        if patient.get('insulin_flag', 0) == 1
        else 'No change during admission'
    )

    prob_pct = str(round(probability * 100, 1))

    factors = list(shap_factors) + [_DEFAULT_SHAP, _DEFAULT_SHAP, _DEFAULT_SHAP]
    s1, s2, s3 = factors[0], factors[1], factors[2]

    return PROMPT_TMPL.format(
        name=name,
        age=patient.get('age', '?'),
        diagnosis_name=diagnosis_name,
        diagnosis_code=diagnosis_code,
        risk_level=risk_level,
        probability=prob_pct,
        los=patient.get('length_of_stay', '?'),
        prior_admissions=patient.get('prior_admissions', '?'),
        medication_count=patient.get('medication_count', '?'),
        discharge_dest=discharge_dest,
        hba1c='{:.1f}%'.format(hba1c_val),
        hba1c_label=_hba1c_label(hba1c_val),
        insulin_status=insulin_status,
        shap1_name=s1['display_name'],
        shap1_value=str(s1['value']),
        shap1_direction=s1['direction'],
        shap2_name=s2['display_name'],
        shap2_value=str(s2['value']),
        shap2_direction=s2['direction'],
        shap3_name=s3['display_name'],
        shap3_value=str(s3['value']),
        shap3_direction=s3['direction'],
    )


def _fallback_care_plan(risk_level: str, shap_factors: list) -> str:
    top_factor = shap_factors[0]['display_name'] if shap_factors else 'clinical indicators'
    plans = {
        'High': (
            "[FALLBACK PLAN]\n"
            f"• Schedule follow-up appointment within 7 days of discharge and ensure patient "
            f"has transport; {top_factor} is a primary concern.\n"
            "• Review and reconcile all discharge medications with the patient and a family member "
            "before leaving; provide written instructions.\n"
            "• Arrange community nurse home visit within 48 hours to monitor vital signs and "
            "medication adherence."
        ),
        'Medium': (
            "[FALLBACK PLAN]\n"
            f"• Book outpatient follow-up within 14 days; flag {top_factor} for review.\n"
            "• Confirm patient understands discharge medications and self-monitoring plan; "
            "provide emergency contact numbers.\n"
            "• Provide written warning signs checklist (fever, worsening symptoms) and "
            "instruct patient to call if any occur."
        ),
        'Low': (
            "[FALLBACK PLAN]\n"
            "• Schedule routine outpatient follow-up within 4 weeks.\n"
            "• Ensure patient has a filled prescription for all discharge medications and "
            "understands dosing schedule.\n"
            "• Provide discharge education leaflet and GP contact details for any concerns."
        ),
    }
    return plans.get(risk_level, plans['Medium'])


def generate_care_plan(patient: dict, risk_level: str, shap_factors: list,
                       name: str = '', probability: float = 0.0) -> str:
    prompt = _build_prompt(patient, risk_level, shap_factors, name, probability)
    try:
        response = ollama.generate(
            model=OLLAMA_MODEL,
            prompt=prompt,
            options={
                "num_ctx": 1024,
                "num_predict": 200,
                "temperature": 0.85,
                "top_p": 0.9,
                "repeat_penalty": 1.3,
                "stop": ["\n\n", "###"],
            },
            stream=False,
        )
        text = response["response"].strip()
        if text:
            return text
        return _fallback_care_plan(risk_level, shap_factors)
    except Exception:
        return _fallback_care_plan(risk_level, shap_factors)

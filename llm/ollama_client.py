import ollama

OLLAMA_MODEL = "llama3.2:3b"
TIMEOUT_SECONDS = 60


def _build_prompt(patient: dict, risk_level: str, shap_factors: list,
                  name: str = "Patient", probability: float = 0.0) -> str:
    top = shap_factors[0] if shap_factors else {"display_name": "clinical indicators", "value": "N/A"}
    discharge = "Home" if patient.get("discharge_to_home") == 1 else "Facility/Other"
    prob_pct  = round(probability * 100, 1)
    return f"""You are a clinical decision support AI. Write a care plan for exactly this patient.

PATIENT DATA:
- Name: {name}
- Age: {patient.get('age')} years
- Risk Score: {prob_pct}%
- Prior Admissions: {patient.get('prior_admissions')}
- Length of Stay: {patient.get('length_of_stay')} days
- Primary Diagnosis Code: {patient.get('diagnosis_code')}
- Medications at Discharge: {patient.get('medication_count')}
- Discharge Destination: {discharge}
- Top SHAP Driver: {top['display_name']} = {top['value']}

STRICT RULES:
1. Every sentence MUST contain at least one number from the patient data above
2. NEVER use the phrase "strongly signal ongoing clinical instability"
3. NEVER use the phrase "repeated admissions"
4. Do not write more than 4 bullet points
5. Each bullet must be a different clinical concern — no repeating themes
6. Reference {name} by name at least once

FORMAT:
- [Specific intervention tied to {top['display_name']}]
- [Medication or follow-up action tied to {patient.get('medication_count')} drugs]
- [Monitoring plan tied to {patient.get('diagnosis_code')}]
- [Discharge risk tied to {discharge}]

Write only the bullet points. No preamble. No summary sentence."""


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
                       name: str = "", probability: float = 0.0) -> str:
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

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
  return shap_factors.map((f) => {
    const fn = explanations[f.feature]
    return fn
      ? fn(f.value, f.direction)
      : `${f.display_name}: contributes ${f.direction === 'increases' ? 'positively' : 'negatively'} to readmission risk`
  })
}

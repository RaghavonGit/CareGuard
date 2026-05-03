/**
 * LACE Index Calculator
 * L = Length of Stay (0-7 points)
 * A = Acuity of Admission (0 or 3 — we default to 3 = acute/emergency)
 * C = Charlson Comorbidity Index approximation (0-5 points)
 * E = Emergency dept visits in prior 6 months (we use prior_admissions as proxy)
 *
 * Score 0-4: Low risk | 5-9: Moderate | 10-19: High risk (>=10)
 */

export function calculateLACE(patient) {
  // L — Length of Stay
  const los = patient.length_of_stay
  let L = 0
  if (los >= 14) L = 7
  else if (los >= 7) L = 5
  else if (los >= 4) L = 4
  else if (los === 3) L = 3
  else if (los === 2) L = 2
  else if (los === 1) L = 1

  // A — Acuity (assume acute/emergency = 3 for inpatient diabetes dataset)
  const A = 3

  // C — Charlson Comorbidity Index approximation from available features
  let C = 0
  const diagCode = String(patient.diagnosis_code || '').substring(0, 3)
  const highComorbidity = ['428', '585', '584', '038', '491', '492', '496', '571']
  const moderateComorbidity = ['250', '401', '402', '410', '427', '414']
  if (highComorbidity.includes(diagCode)) C = Math.min(5, 2 + Math.floor(patient.num_diagnoses / 3))
  else if (moderateComorbidity.includes(diagCode)) C = Math.min(4, 1 + Math.floor(patient.num_diagnoses / 4))
  else C = Math.min(3, Math.floor(patient.num_diagnoses / 4))

  // E — Emergency visits (use prior_admissions as proxy — best available)
  const prior = patient.prior_admissions
  let E = 0
  if (prior >= 4) E = 4
  else if (prior >= 2) E = 2
  else if (prior === 1) E = 1

  const total = L + A + C + E

  return {
    total,
    components: { L, A, C, E },
    risk_level: total >= 10 ? 'High' : total >= 5 ? 'Moderate' : 'Low',
    interpretation: total >= 10
      ? 'High risk of readmission or death within 30 days (LACE >= 10)'
      : total >= 5
      ? 'Moderate risk — monitor closely'
      : 'Lower risk — standard discharge planning',
    note: 'A (Acuity) assumed acute admission. E uses prior admissions as ED visit proxy.',
    max_score: 19,
  }
}

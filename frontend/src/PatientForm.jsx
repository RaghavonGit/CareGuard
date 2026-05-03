import React, { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { predictPatient } from './api'
import { scaleIn, buttonMotion, prefersReducedMotion } from './animations'
import { lookupDiagnosis, isICD10, isDiabetesCode, RISK_CONTEXT_CONFIG } from './utils/diagnosisCodes'

const INITIAL = {
  name:             '',
  prior_admissions: '',
  diagnosis_code:   '',
  length_of_stay:   '',
  age:              '',
  hba1c:            '',
  medication_count: '',
}

const FIELDS = [
  {
    key: 'name',
    label: 'Patient Name',
    type: 'text',
    placeholder: 'Jane Smith',
    hint: '',
  },
  {
    key: 'age',
    label: 'Age (years)',
    type: 'number',
    placeholder: '65',
    hint: 'At discharge',
  },
  {
    key: 'diagnosis_code',
    label: 'Primary Diagnosis Code',
    type: 'text',
    placeholder: '250',
    hint: 'ICD-9 code (e.g. 250 = Diabetes, 428 = Heart Failure, 585 = CKD)',
  },
  {
    key: 'prior_admissions',
    label: 'Prior Inpatient Admissions',
    type: 'number',
    placeholder: '2',
    hint: 'Previous hospital stays',
  },
  {
    key: 'length_of_stay',
    label: 'Length of Stay (days)',
    type: 'number',
    placeholder: '5',
    hint: 'Days this visit',
  },
  {
    key: 'hba1c',
    label: 'HbA1c Level',
    type: 'number',
    placeholder: '7.8',
    hint: 'Most recent result',
  },
  {
    key: 'medication_count',
    label: 'Medications at Discharge',
    type: 'number',
    placeholder: '8',
    hint: 'Total prescribed',
  },
]

function getFieldWarning(key, rawValue) {
  if (rawValue === '' || rawValue === null || rawValue === undefined) return null
  const num = parseFloat(rawValue)
  if (isNaN(num)) return null

  if (key === 'age') {
    if (num < 18) return { text: 'CareGuard is validated for adult inpatients (18+)', level: 'warn' }
    if (num > 110) return { text: 'Age seems unusually high — please verify', level: 'warn' }
  }
  if (key === 'hba1c') {
    if (num < 4.0) return { text: 'HbA1c below 4.0 is extremely rare — verify value', level: 'warn' }
    if (num > 15.0) return { text: 'HbA1c above 15.0 is critically high — verify and note diabetes emergency', level: 'warn' }
    if (num > 9.0) return { text: 'HbA1c above 9.0 indicates poorly controlled diabetes — high readmission signal', level: 'info' }
  }
  if (key === 'length_of_stay') {
    if (num > 60) return { text: 'Stay over 60 days is unusual — verify or consider ICU/chronic care classification', level: 'warn' }
    if (num === 0) return { text: 'Length of stay cannot be 0 for an inpatient', level: 'warn' }
  }
  if (key === 'prior_admissions') {
    if (num > 10) return { text: 'More than 10 prior admissions is unusual — verify this is inpatient count', level: 'warn' }
  }
  if (key === 'medication_count') {
    if (num > 25) return { text: '25+ medications — verify this is discharge medication count (polypharmacy flag)', level: 'warn' }
    if (num === 0) return { text: 'Zero medications at discharge is unusual for a diabetic inpatient', level: 'warn' }
  }
  return null
}

export default function PatientForm({ onPrediction, onCancel }) {
  const [form, setForm]       = useState(INITIAL)
  const [focused, setFocus]   = useState({})
  const [touched, setTouched] = useState({})
  const [loading, setLoad]    = useState(false)
  const [error, setError]     = useState(null)
  const [diagnosisInfo, setDiagnosisInfo] = useState(null)
  const [icdVersion, setIcdVersion]       = useState(9)
  const [switchedCode, setSwitchedCode]   = useState(null)

  function handleChange(e) {
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }))
  }

  function handleFocus(key) {
    setFocus((f) => ({ ...f, [key]: true }))
  }

  function handleBlur(key) {
    setFocus((f) => ({ ...f, [key]: false }))
    setTouched((t) => ({ ...t, [key]: true }))
  }

  // Debounced diagnosis code lookup (300ms)
  useEffect(() => {
    const timer = setTimeout(() => {
      if (form.diagnosis_code.trim()) {
        setDiagnosisInfo(lookupDiagnosis(form.diagnosis_code))
      } else {
        setDiagnosisInfo(null)
      }
    }, 300)
    return () => clearTimeout(timer)
  }, [form.diagnosis_code])

  function handleUseIcd9Equivalent(code) {
    setSwitchedCode(code)
    setForm((f) => ({ ...f, diagnosis_code: code }))
    setTimeout(() => setSwitchedCode(null), 3000)
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setLoad(true)
    try {
      const payload = {
        name:             form.name.trim(),
        prior_admissions: parseInt(form.prior_admissions, 10),
        diagnosis_code:   form.diagnosis_code.trim().toUpperCase(),
        length_of_stay:   parseInt(form.length_of_stay, 10),
        age:              parseInt(form.age, 10),
        hba1c:            parseFloat(form.hba1c),
        medication_count: parseInt(form.medication_count, 10),
      }
      const res = await predictPatient(payload)
      onPrediction(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Prediction failed')
    } finally {
      setLoad(false)
    }
  }

  const filledCount = FIELDS.filter((f) => form[f.key] !== '').length
  const pct         = Math.round((filledCount / FIELDS.length) * 100)
  const allFilled   = filledCount === FIELDS.length

  const cardMotion = prefersReducedMotion ? {} : scaleIn

  return (
    <div className="form-root">
      <motion.div className="form-card" {...cardMotion}>
        {/* Progress dots */}
        <div className="progress-bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
          {FIELDS.map((_, i) => (
            <span
              key={i}
              className={`progress-dot ${i < filledCount ? 'filled' : ''}`}
            />
          ))}
          <span className="progress-pct">{pct}%</span>
        </div>

        <div className="form-title">Discharge Assessment</div>
        <div className="form-subtitle">
          Enter patient details to generate a 30-day readmission risk score and care plan.
        </div>

        {error && <div className="form-error">{error}</div>}

        <form onSubmit={handleSubmit} noValidate>
          {/* Diabetes eligibility banner */}
          <div style={{
            marginBottom: 16,
            padding: '10px 14px',
            borderLeft: '3px solid rgba(14,165,233,0.5)',
            background: 'rgba(14,165,233,0.06)',
            borderRadius: '0 8px 8px 0',
            fontSize: '0.75rem',
            color: 'rgba(148,163,184,0.7)',
            lineHeight: 1.6,
          }}>
            ℹ CareGuard is validated for diabetic inpatient encounters. Best accuracy for ICD-9 codes
            250.xx and common comorbidities (428, 401, 585, 491, 038). For non-diabetic patients, use
            alongside additional clinical judgment.
          </div>

          {FIELDS.map(({ key, label, type, placeholder, hint }) => {
            const isActive = focused[key] || form[key] !== ''
            const warning  = touched[key] ? getFieldWarning(key, form[key]) : null
            return (
              <div key={key}>
                {/* ICD version toggle — rendered above the diagnosis_code field */}
                {key === 'diagnosis_code' && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                    <span style={{ fontSize: '0.75rem', color: 'rgba(148,163,184,0.6)', fontWeight: 600 }}>
                      ICD Version
                    </span>
                    {[9, 10].map((v) => (
                      <button
                        key={v}
                        type="button"
                        onClick={() => setIcdVersion(v)}
                        style={{
                          padding: '3px 12px',
                          borderRadius: 20,
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          border: icdVersion === v ? 'none' : '1px solid rgba(148,163,184,0.3)',
                          background: icdVersion === v ? '#0ea5e9' : 'transparent',
                          color: icdVersion === v ? '#fff' : 'rgba(148,163,184,0.6)',
                          cursor: 'pointer',
                        }}
                      >
                        ICD-{v}
                      </button>
                    ))}
                  </div>
                )}

                {/* ICD-10 accuracy warning */}
                {key === 'diagnosis_code' && icdVersion === 10 && (
                  <div style={{
                    marginBottom: 8,
                    padding: '8px 12px',
                    background: 'rgba(245,158,11,0.07)',
                    border: '1px solid rgba(245,158,11,0.25)',
                    borderRadius: 8,
                    fontSize: '0.75rem',
                    color: '#f59e0b',
                    lineHeight: 1.6,
                  }}>
                    ⚠ CareGuard was trained on ICD-9 codes (Diabetes 130-US dataset, 1999–2008).
                    Entering ICD-10 codes will reduce prediction accuracy.
                    Where possible, use the ICD-9 equivalent shown below.
                  </div>
                )}

                <div className={`field-wrap ${isActive ? 'active' : ''}`}>
                  <input
                    id={`field-${key}`}
                    name={key}
                    type={type}
                    step={key === 'hba1c' ? '0.1' : undefined}
                    min={type === 'number' ? '0' : undefined}
                    value={form[key]}
                    onChange={handleChange}
                    onFocus={() => handleFocus(key)}
                    onBlur={() => handleBlur(key)}
                    placeholder={placeholder}
                    required
                    className="field-input"
                    autoComplete="off"
                  />
                  <label htmlFor={`field-${key}`} className="field-label">
                    {label}
                  </label>
                  {hint && <div className="field-hint">{hint}</div>}
                </div>

                {/* Diagnosis code live lookup panel */}
                {key === 'diagnosis_code' && form.diagnosis_code.trim() !== '' && (
                  <div style={{ marginTop: 6, marginBottom: 4 }}>
                    {switchedCode && (
                      <div style={{
                        marginBottom: 6,
                        padding: '4px 12px',
                        borderRadius: 8,
                        background: 'rgba(16,185,129,0.1)',
                        border: '1px solid rgba(16,185,129,0.3)',
                        fontSize: '0.75rem',
                        color: '#10b981',
                      }}>
                        ✓ Switched to ICD-9 equivalent: {switchedCode}
                      </div>
                    )}
                    {diagnosisInfo ? (() => {
                      const cfg     = RISK_CONTEXT_CONFIG[diagnosisInfo.risk_context]
                      const isIcd10 = isICD10(form.diagnosis_code)
                      const isDiab  = isDiabetesCode(form.diagnosis_code)
                      return (
                        <div style={{
                          padding: '8px 12px',
                          borderRadius: 8,
                          background: cfg.bg,
                          border: `1px solid ${cfg.color}33`,
                        }}>
                          <div style={{
                            fontSize: '0.82rem',
                            fontWeight: 600,
                            color: cfg.color,
                            marginBottom: 6,
                          }}>
                            {cfg.icon} {diagnosisInfo.name}
                          </div>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginBottom: 4 }}>
                            <span style={{
                              display: 'inline-flex', alignItems: 'center', gap: 4,
                              padding: '2px 8px', borderRadius: 20, fontSize: '0.7rem', fontWeight: 600,
                              background: `${cfg.color}22`, color: cfg.color,
                            }}>
                              <span style={{ width: 5, height: 5, borderRadius: '50%', background: cfg.color }} />
                              {cfg.label}
                            </span>
                            <span style={{
                              padding: '2px 8px', borderRadius: 20, fontSize: '0.7rem', fontWeight: 600,
                              background: 'rgba(148,163,184,0.1)', color: 'rgba(148,163,184,0.7)',
                            }}>
                              {diagnosisInfo.readmit_rate} national readmission rate
                            </span>
                            {isDiab && (
                              <span style={{
                                padding: '2px 8px', borderRadius: 20, fontSize: '0.7rem', fontWeight: 600,
                                background: 'rgba(16,185,129,0.12)', color: '#10b981',
                              }}>
                                ✓ In primary training domain
                              </span>
                            )}
                          </div>
                          {diagnosisInfo.note && (
                            <div style={{
                              fontSize: '0.7rem',
                              color: 'rgba(148,163,184,0.5)',
                              fontStyle: 'italic',
                              marginTop: 4,
                            }}>
                              {diagnosisInfo.note}
                            </div>
                          )}
                          {isIcd10 && diagnosisInfo.icd9_equivalent && (
                            <div style={{
                              marginTop: 8,
                              padding: '6px 10px',
                              borderRadius: 6,
                              background: 'rgba(245,158,11,0.08)',
                              border: '1px solid rgba(245,158,11,0.2)',
                            }}>
                              <div style={{ fontSize: '0.75rem', color: '#f59e0b', marginBottom: 4 }}>
                                ⚠ ICD-10 detected — model trained on ICD-9
                              </div>
                              <div style={{
                                fontSize: '0.72rem',
                                color: 'rgba(148,163,184,0.6)',
                                marginBottom: 6,
                              }}>
                                Suggested ICD-9 equivalent:{' '}
                                <strong style={{ color: '#f59e0b' }}>{diagnosisInfo.icd9_equivalent}</strong>
                              </div>
                              <button
                                type="button"
                                onClick={() => handleUseIcd9Equivalent(diagnosisInfo.icd9_equivalent)}
                                style={{
                                  padding: '3px 10px',
                                  borderRadius: 20,
                                  fontSize: '0.72rem',
                                  fontWeight: 600,
                                  background: 'rgba(245,158,11,0.15)',
                                  color: '#f59e0b',
                                  border: '1px solid rgba(245,158,11,0.3)',
                                  cursor: 'pointer',
                                }}
                              >
                                Use {diagnosisInfo.icd9_equivalent} instead
                              </button>
                            </div>
                          )}
                        </div>
                      )
                    })() : (
                      <div style={{
                        padding: '6px 12px',
                        borderRadius: 8,
                        background: 'rgba(245,158,11,0.07)',
                        border: '1px solid rgba(245,158,11,0.2)',
                        fontSize: '0.78rem',
                        color: '#f59e0b',
                      }}>
                        ⚠ Code not recognised — not in training vocabulary.
                        Model will use OOV fallback encoding. Prediction will rely on other 9 features.
                      </div>
                    )}
                  </div>
                )}

                {/* Clinical guardrail warning */}
                {warning && (
                  <div style={{
                    display: 'flex', alignItems: 'flex-start', gap: 5,
                    marginTop: 4, marginBottom: 4,
                    fontSize: '0.75rem',
                    color: '#f59e0b',
                    opacity: warning.level === 'info' ? 0.85 : 1,
                  }}>
                    <span style={{ flexShrink: 0 }}>⚠</span>
                    <span>{warning.text}</span>
                  </div>
                )}
              </div>
            )
          })}

          <div className="form-actions">
            <motion.button
              type="button"
              onClick={onCancel}
              className="btn btn-ghost"
              {...(prefersReducedMotion ? {} : buttonMotion)}
            >
              Cancel
            </motion.button>

            <motion.button
              type="submit"
              disabled={loading || !allFilled}
              className="btn btn-primary"
              {...(prefersReducedMotion ? {} : buttonMotion)}
            >
              {loading ? (
                <>
                  <span className="spinner" />
                  Analysing…
                </>
              ) : (
                'Assess Risk & Generate Care Plan'
              )}
            </motion.button>
          </div>

          {/* Form disclaimer */}
          <div style={{
            marginTop: 14, textAlign: 'center',
            fontSize: '0.72rem', color: 'rgba(100,116,139,0.8)',
            lineHeight: 1.5,
          }}>
            By submitting this form, you confirm that the data entered reflects the patient's clinical
            status at the time of discharge assessment. CareGuard predictions are advisory only.
          </div>
        </form>
      </motion.div>
    </div>
  )
}

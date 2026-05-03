import React, { useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell, ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { motion } from 'framer-motion'
import { saveOutcome } from './api'
import { slideFromRight, backdropFade, buttonMotion, prefersReducedMotion } from './animations'
import { getConfidenceLabel, generateExplanation } from './utils/explanations'
import { lookupDiagnosis, isDiabetesCode, RISK_CONTEXT_CONFIG } from './utils/diagnosisCodes'
import { calculateLACE } from './utils/laceScore'

const RISK_COLOR = { High: '#f43f5e', Medium: '#f59e0b', Low: '#10b981' }

const RISK_BG = {
  High:   'rgba(239,68,68,0.08)',
  Medium: 'rgba(245,158,11,0.08)',
  Low:    'rgba(16,185,129,0.08)',
}

function RiskBadge({ level }) {
  const cls = level === 'High' ? 'badge-high' : level === 'Medium' ? 'badge-medium' : 'badge-low'
  const dot = RISK_COLOR[level] || RISK_COLOR.Low
  return (
    <span className={`badge ${cls}`} style={{ fontSize: 12, padding: '4px 12px' }}>
      <span className="badge-dot" style={{ background: dot }} />
      {level} Risk
    </span>
  )
}

function GaugeCircle({ pct, level }) {
  const color = RISK_COLOR[level] || RISK_COLOR.Low
  const r     = 40
  const circ  = 2 * Math.PI * r
  const dash  = (pct / 100) * circ
  const glow  =
    level === 'High'   ? 'drop-shadow(0 0 6px rgba(244,63,94,0.8))'
    : level === 'Medium' ? 'drop-shadow(0 0 6px rgba(245,158,11,0.7))'
    : 'drop-shadow(0 0 6px rgba(16,185,129,0.7))'

  return (
    <div className="gauge-svg-container">
      <svg width="96" height="96" viewBox="0 0 96 96">
        <circle cx="48" cy="48" r={r} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="6" />
        <circle
          cx="48" cy="48" r={r} fill="none"
          stroke={color}
          strokeWidth="6"
          strokeDasharray={`${dash} ${circ - dash}`}
          strokeLinecap="round"
          transform="rotate(-90 48 48)"
          style={{ filter: glow, transition: 'stroke-dasharray 0.6s ease' }}
        />
      </svg>
      <div className="gauge-pct">{pct}%</div>
    </div>
  )
}

function VerdictCard({ patient }) {
  const { risk_level, risk_probability, shap_factors } = patient
  if (!shap_factors || shap_factors.length === 0) return null

  const color      = RISK_COLOR[risk_level] || RISK_COLOR.Low
  const bg         = RISK_BG[risk_level] || RISK_BG.Low
  const confidence = getConfidenceLabel(risk_level, risk_probability)
  const bullets    = generateExplanation(shap_factors)
  const topFactor  = shap_factors[0]
  const icon       = topFactor.direction === 'increases' ? '⚠' : '✓'

  return (
    <motion.div
      initial={prefersReducedMotion ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4, duration: 0.4 }}
      style={{
        background: bg,
        borderLeft: `3px solid ${color}`,
        borderRadius: 12,
        padding: 16,
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
        <span style={{ fontWeight: 700, color, fontSize: '0.9rem' }}>
          Why {risk_level.toUpperCase()} Risk?
        </span>
        <span style={{
          fontSize: '0.72rem',
          padding: '3px 9px',
          borderRadius: 20,
          background: `${color}22`,
          color,
          fontWeight: 600,
        }}>
          {confidence}
        </span>
      </div>

      <div style={{
        fontSize: '0.85rem',
        color,
        marginBottom: 10,
        fontWeight: 500,
      }}>
        {icon} Primary driver: {topFactor.display_name} ({topFactor.value}) — this {topFactor.direction} readmission risk
      </div>

      <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'flex', flexDirection: 'column', gap: 10 }}>
        {bullets.map((text, i) => (
          <li key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
            <span style={{
              width: 6, height: 6, borderRadius: '50%',
              background: color, flexShrink: 0, marginTop: 6,
            }} />
            <span style={{ fontSize: '0.875rem', color: '#94a3b8', lineHeight: 1.5 }}>
              {text}
            </span>
          </li>
        ))}
      </ul>
    </motion.div>
  )
}

function LacePanel({ patient }) {
  const features  = patient.input_features || {}
  const lace      = calculateLACE(features)
  const mlPct     = Math.round((patient.risk_probability || 0) * 100)
  const mlLevel   = patient.risk_level
  const mlColor   = RISK_COLOR[mlLevel] || RISK_COLOR.Low
  const laceColor = lace.risk_level === 'High' ? '#f43f5e'
                  : lace.risk_level === 'Moderate' ? '#f59e0b'
                  : '#10b981'

  const mlRiskNorm   = mlLevel === 'Medium' ? 'moderate' : mlLevel.toLowerCase()
  const laceRiskNorm = lace.risk_level.toLowerCase()
  const agree        = mlRiskNorm === laceRiskNorm

  return (
    <div style={{
      background: 'rgba(255,255,255,0.03)',
      border: '1px solid rgba(255,255,255,0.08)',
      borderRadius: 12, padding: 16,
    }}>
      <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.5)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 14 }}>
        LACE Comparison
      </div>

      <div style={{ display: 'flex', gap: 0 }}>
        {/* Left: CareGuard ML */}
        <div style={{ flex: 1, paddingRight: 16, borderRight: '1px solid rgba(255,255,255,0.08)' }}>
          <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.5)', textTransform: 'uppercase', marginBottom: 10 }}>
            CareGuard ML Score
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, color: mlColor, marginBottom: 8 }}>
            {mlPct}%
          </div>
          <RiskBadge level={mlLevel} />
          <div style={{ fontSize: '0.7rem', color: 'rgba(148,163,184,0.4)', marginTop: 8 }}>
            Stacked ensemble (RF + XGBoost)
          </div>
        </div>

        {/* Right: LACE Index */}
        <div style={{ flex: 1, paddingLeft: 16 }}>
          <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.5)', textTransform: 'uppercase', marginBottom: 10 }}>
            LACE Index (Clinical Benchmark)
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 700, color: laceColor, marginBottom: 8 }}>
            {lace.total}
            <span style={{ fontSize: '0.9rem', color: 'rgba(148,163,184,0.4)', fontWeight: 400 }}> / 19</span>
          </div>
          <span style={{
            display: 'inline-flex', alignItems: 'center', gap: 5,
            padding: '4px 12px', borderRadius: 20, fontSize: '0.78rem', fontWeight: 600,
            background: `${laceColor}22`, color: laceColor,
          }}>
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: laceColor }} />
            {lace.risk_level} Risk
          </span>
          <div style={{ fontFamily: 'monospace', fontSize: '0.72rem', color: 'rgba(148,163,184,0.5)', marginTop: 8 }}>
            L={lace.components.L} A={lace.components.A} C={lace.components.C} E={lace.components.E}
          </div>
          <div style={{ fontSize: '0.7rem', color: 'rgba(148,163,184,0.4)', marginTop: 6 }}>
            Validated clinical scoring tool (AUC ~0.77)
          </div>
        </div>
      </div>

      <div style={{
        marginTop: 12, padding: '7px 12px', borderRadius: 8, textAlign: 'center',
        background: agree ? 'rgba(16,185,129,0.08)' : 'rgba(245,158,11,0.08)',
        border: `1px solid ${agree ? 'rgba(16,185,129,0.2)' : 'rgba(245,158,11,0.2)'}`,
        fontSize: '0.8rem', fontWeight: 600,
        color: agree ? '#10b981' : '#f59e0b',
      }}>
        {agree ? '✓ Both tools agree' : '⚠ Tools diverge — apply clinical judgment'}
      </div>

      <div style={{ fontSize: '0.68rem', color: 'rgba(148,163,184,0.32)', fontStyle: 'italic', marginTop: 10, lineHeight: 1.5 }}>
        LACE Index (van Walraven 2010): L=Length of Stay, A=Acuity,
        C=Charlson Comorbidity Index, E=ED visits. Acuity assumed acute.
        E approximated from prior admissions.
      </div>
    </div>
  )
}

function AlertNurse() {
  const [state, setState] = useState('idle')

  function handleClick() {
    setState('loading')
    setTimeout(() => setState('confirmed'), 1200)
  }

  if (state === 'confirmed') {
    return (
      <button
        disabled
        style={{
          width: '100%', padding: '10px 0', borderRadius: 8, border: 'none',
          background: '#10b981', color: '#fff', fontWeight: 600, fontSize: '0.875rem',
          cursor: 'default',
        }}
      >
        ✓ Alert Sent
      </button>
    )
  }

  if (state === 'loading') {
    return (
      <button
        disabled
        style={{
          width: '100%', padding: '10px 0', borderRadius: 8,
          border: '1px solid rgba(245,158,11,0.4)', background: 'transparent',
          color: '#f59e0b', fontWeight: 600, fontSize: '0.875rem',
          cursor: 'not-allowed', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
        }}
      >
        <span className="spinner" style={{ borderTopColor: '#f59e0b' }} />
        Sending alert...
      </button>
    )
  }

  return (
    <motion.button
      onClick={handleClick}
      whileHover={{ scale: 1.01 }}
      whileTap={{ scale: 0.98 }}
      style={{
        width: '100%', padding: '10px 0', borderRadius: 8,
        border: '1px solid rgba(245,158,11,0.5)', background: 'transparent',
        color: '#f59e0b', fontWeight: 600, fontSize: '0.875rem', cursor: 'pointer',
      }}
    >
      🔔 Alert Duty Nurse
    </motion.button>
  )
}

function ShapChart({ factors }) {
  if (!factors || factors.length === 0) return null
  const data = factors.map((f) => ({
    name:  f.display_name,
    value: f.shap_value,
    raw:   f.value,
  }))

  return (
    <div>
      <div className="panel-section-title">Top Risk Factors (SHAP)</div>
      <ResponsiveContainer width="100%" height={110}>
        <BarChart data={data} layout="vertical" margin={{ left: 0, right: 28, top: 2, bottom: 2 }}>
          <XAxis
            type="number"
            domain={['auto', 'auto']}
            tickFormatter={(v) => v.toFixed(2)}
            tick={{ fontSize: 10, fill: 'rgba(228,236,250,0.35)' }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            type="category"
            dataKey="name"
            width={140}
            tick={{ fontSize: 11, fill: 'rgba(228,236,250,0.55)' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              background: 'rgba(14,22,45,0.97)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: 8,
              fontSize: 11,
              color: '#e4ecfa',
            }}
            formatter={(v, _, props) => [
              `SHAP: ${v > 0 ? '+' : ''}${v.toFixed(4)}  (value: ${props.payload.raw})`,
              props.payload.name,
            ]}
          />
          <ReferenceLine x={0} stroke="rgba(255,255,255,0.15)" />
          <Bar dataKey="value" radius={[0, 3, 3, 0]} maxBarSize={14}>
            {data.map((entry, i) => (
              <Cell key={i} fill={entry.value >= 0 ? '#f43f5e' : '#10b981'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <div className="shap-legend">
        <span>
          <span className="shap-legend-dot" style={{ background: '#f43f5e' }} />
          Increases risk
        </span>
        <span>
          <span className="shap-legend-dot" style={{ background: '#10b981' }} />
          Decreases risk
        </span>
      </div>
    </div>
  )
}

function CarePlan({ text }) {
  if (!text) return null

  const bullets = text
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l.startsWith('•') || l.startsWith('-') || l.startsWith('*'))
    .map((l) => l.replace(/^[•\-*]\s*/, ''))

  const items = bullets.length > 0 ? bullets : [text]

  return (
    <div>
      <div className="panel-section-title">Care Plan</div>
      <ul className="care-plan-list">
        {items.map((item, i) => (
          <li key={i} className="care-plan-item">
            <span className="care-plan-num">{i + 1}</span>
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function ClinicalDisclaimer() {
  return (
    <div style={{
      marginTop: 20,
      paddingTop: 14,
      borderTop: '1px solid rgba(255,255,255,0.07)',
      fontSize: '0.75rem',
      color: '#64748b',
      lineHeight: 1.6,
    }}>
      ⚕ <strong style={{ color: '#64748b' }}>Advisory only</strong> — This score is generated by a machine
      learning model trained on historical data. Clinical decisions remain entirely with the treating physician.
      Do not act on this score without clinical assessment.
    </div>
  )
}

export default function PatientCard({ patient, onClose, onOutcomeSaved }) {
  const [saving, setSaving]      = useState(false)
  const [outcomeSet, setOutcome] = useState(patient.outcome || null)

  async function handleOutcome(value) {
    setSaving(true)
    try {
      await saveOutcome(patient.id, value)
      setOutcome(value)
      onOutcomeSaved?.(patient.id, value)
    } finally {
      setSaving(false)
    }
  }

  const pct      = Math.round((patient.risk_probability || 0) * 100)
  const features = patient.input_features || {}

  const diagCode      = features.diagnosis_code || ''
  const diagInfo      = lookupDiagnosis(diagCode)
  const riskCtxCfg    = diagInfo ? RISK_CONTEXT_CONFIG[diagInfo.risk_context] : null
  const isDiabCode    = diagCode ? isDiabetesCode(diagCode) : false

  const panelMotion = prefersReducedMotion ? { initial: false } : slideFromRight
  const bgMotion    = prefersReducedMotion ? { initial: false } : backdropFade

  return (
    <>
      <motion.div className="panel-backdrop" onClick={onClose} {...bgMotion} />

      <motion.div className="patient-panel" {...panelMotion} role="dialog" aria-modal="true">
        {/* Header */}
        <div className="panel-header" style={{ position: 'relative' }}>
          <div className="panel-patient-name">{patient.name}</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <RiskBadge level={patient.risk_level} />
            <span className="panel-meta">
              Assessed {new Date(patient.created_at).toLocaleDateString([], {
                month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
              })}
            </span>
          </div>
          <button className="panel-close" onClick={onClose} aria-label="Close">✕</button>
        </div>

        {/* Scrollable body */}
        <div className="panel-body">
          {/* Risk gauge */}
          <div>
            <div className="panel-section-title">Readmission Risk</div>
            <div className="gauge-wrap">
              <GaugeCircle pct={pct} level={patient.risk_level} />
              <div className="gauge-meta">
                <RiskBadge level={patient.risk_level} />
                <div className="gauge-label">30-day readmission probability</div>
              </div>
            </div>
          </div>

          <div className="panel-divider" />

          {/* Verdict explanation card */}
          <VerdictCard patient={patient} />

          <div className="panel-divider" />

          {/* LACE Comparison */}
          <LacePanel patient={patient} />

          <div className="panel-divider" />

          {/* Discharge summary */}
          <div>
            <div className="panel-section-title">Discharge Summary</div>
            <div className="discharge-grid">
              {[
                ['Length of Stay',   features.length_of_stay != null ? `${features.length_of_stay}d` : '—'],
                ['Prior Admissions', features.prior_admissions],
                ['HbA1c',            features.hba1c],
                ['Medications',      features.medication_count],
                ['Age',              patient.age != null ? `${patient.age}y` : '—'],
              ].map(([label, val]) => (
                <div key={label} className="discharge-cell">
                  <div className="discharge-cell-label">{label}</div>
                  <div className="discharge-cell-value">{val ?? '—'}</div>
                </div>
              ))}
            </div>

            {/* Diagnosis with condition name and risk context */}
            <div style={{ marginTop: 12, padding: '10px 12px', background: 'rgba(255,255,255,0.03)', borderRadius: 8, border: '1px solid rgba(255,255,255,0.06)' }}>
              <div style={{ fontSize: '0.75rem', color: 'rgba(148,163,184,0.5)', marginBottom: 4 }}>Primary Diagnosis</div>
              <div style={{ fontSize: '0.9rem', color: '#e4ecfa', fontWeight: 600, marginBottom: diagInfo ? 8 : 0 }}>
                {diagCode}{diagInfo ? ` — ${diagInfo.name}` : ''}
              </div>
              {diagInfo && riskCtxCfg && (
                <>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginBottom: diagInfo.note || diagInfo.icd9_equivalent ? 6 : 0 }}>
                    <span style={{
                      display: 'inline-flex', alignItems: 'center', gap: 5,
                      padding: '3px 10px', borderRadius: 20, fontSize: '0.72rem', fontWeight: 600,
                      background: riskCtxCfg.bg, color: riskCtxCfg.color,
                    }}>
                      <span style={{ width: 5, height: 5, borderRadius: '50%', background: riskCtxCfg.color }} />
                      {riskCtxCfg.label} · {diagInfo.readmit_rate} national readmission rate
                    </span>
                    {isDiabCode && (
                      <span style={{
                        display: 'inline-flex', alignItems: 'center', gap: 4,
                        padding: '3px 9px', borderRadius: 20, fontSize: '0.7rem', fontWeight: 600,
                        background: 'rgba(16,185,129,0.12)', color: '#10b981',
                      }}>
                        ✓ Core training domain
                      </span>
                    )}
                  </div>
                  {diagInfo.note && (
                    <div style={{ fontSize: '0.72rem', color: 'rgba(148,163,184,0.45)', fontStyle: 'italic', marginTop: 4 }}>
                      {diagInfo.note}
                    </div>
                  )}
                  {diagInfo.icd9_equivalent && (
                    <div style={{ fontSize: '0.72rem', color: 'rgba(245,158,11,0.8)', marginTop: 4 }}>
                      ICD-10 entered — ICD-9 equivalent: {diagInfo.icd9_equivalent}
                    </div>
                  )}
                </>
              )}
              {!diagInfo && diagCode && (
                <div style={{ fontSize: '0.72rem', color: 'rgba(245,158,11,0.8)', fontStyle: 'italic' }}>
                  {diagCode} — Unrecognised code (OOV fallback used)
                </div>
              )}
            </div>
          </div>

          <div className="panel-divider" />

          {/* SHAP chart */}
          <ShapChart factors={patient.shap_factors} />

          <div className="panel-divider" />

          {/* Care plan */}
          <CarePlan text={patient.care_plan} />

          {/* Alert Nurse — High risk only */}
          {patient.risk_level === 'High' && (
            <div style={{ marginTop: 12 }}>
              <AlertNurse />
            </div>
          )}

          <div className="panel-divider" />

          {/* Outcome */}
          <div>
            <div className="panel-section-title">30-Day Outcome</div>
            {outcomeSet ? (
              <div className={`outcome-display ${outcomeSet === 'Y' ? 'outcome-y' : 'outcome-n'}`}>
                {outcomeSet === 'Y' ? '⚠ Readmitted' : '✓ Not Readmitted'}
              </div>
            ) : (
              <div className="outcome-btns">
                <motion.button
                  className="btn btn-danger-ghost"
                  disabled={saving}
                  onClick={() => handleOutcome('Y')}
                  {...(prefersReducedMotion ? {} : buttonMotion)}
                >
                  {saving ? <span className="spinner" /> : 'Readmitted (Y)'}
                </motion.button>
                <motion.button
                  className="btn btn-success-ghost"
                  disabled={saving}
                  onClick={() => handleOutcome('N')}
                  {...(prefersReducedMotion ? {} : buttonMotion)}
                >
                  {saving ? <span className="spinner" /> : 'Not Readmitted (N)'}
                </motion.button>
              </div>
            )}
          </div>

          <motion.button
            className="btn btn-ghost"
            style={{ width: '100%', marginTop: 4 }}
            onClick={onClose}
            {...(prefersReducedMotion ? {} : buttonMotion)}
          >
            Mark Follow-Up Done & Close
          </motion.button>

          {/* Clinical disclaimer */}
          <ClinicalDisclaimer />
        </div>
      </motion.div>
    </>
  )
}

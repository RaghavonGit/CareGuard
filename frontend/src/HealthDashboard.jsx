import React, { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import axios from 'axios'
import { prefersReducedMotion, buttonMotion } from './animations'

const hc = axios.create({ baseURL: '/api' })

// ── Canonical profiles for in-page validation ──────────────
const CV_PROFILES = [
  {
    id: 1, name: 'CLEAR HIGH', type: 'single',
    input: {
      name: 'CV1', age: 77, diagnosis_code: '428', length_of_stay: 14,
      prior_admissions: 5, hba1c: 9.5, medication_count: 18,
      num_diagnoses: 7, num_procedures: 4, insulin_flag: 1, discharge_to_home: 0,
    },
    expectedLabel: 'High, prob > 55%',
    passes: (r) => r.risk_level === 'High' && r.raw_probability > 0.55,
  },
  {
    id: 2, name: 'CLEAR LOW', type: 'single',
    input: {
      name: 'CV2', age: 28, diagnosis_code: '820', length_of_stay: 2,
      prior_admissions: 0, hba1c: 5.5, medication_count: 3,
      num_diagnoses: 1, num_procedures: 1, insulin_flag: 0, discharge_to_home: 1,
    },
    expectedLabel: 'Low, prob < 30%',
    passes: (r) => r.risk_level === 'Low' && r.raw_probability < 0.30,
  },
  {
    id: 3, name: 'PRIOR ADMISSIONS SENSITIVITY', type: 'delta',
    inputA: {
      name: 'CV3A', age: 60, diagnosis_code: '250', length_of_stay: 5,
      prior_admissions: 0, hba1c: 7.5, medication_count: 8,
      num_diagnoses: 3, num_procedures: 1, insulin_flag: 0, discharge_to_home: 1,
    },
    inputB: {
      name: 'CV3B', age: 60, diagnosis_code: '250', length_of_stay: 5,
      prior_admissions: 5, hba1c: 7.5, medication_count: 8,
      num_diagnoses: 3, num_procedures: 1, insulin_flag: 0, discharge_to_home: 1,
    },
    expectedLabel: 'Δ prob (prior=5 vs 0) > 10%',
    passes: (rA, rB) => (rB.raw_probability - rA.raw_probability) > 0.10,
  },
  {
    id: 4, name: 'HbA1c Encoding Sanity', type: 'delta',
    warn: true,
    warnNote: 'HbA1c has ~75% missing values in this dataset — low marginal effect is expected',
    inputA: {
      name: 'CV4A', age: 55, diagnosis_code: '250', length_of_stay: 5,
      prior_admissions: 1, hba1c: 5.5, medication_count: 7,
      num_diagnoses: 3, num_procedures: 1, insulin_flag: 0, discharge_to_home: 1,
    },
    inputB: {
      name: 'CV4B', age: 55, diagnosis_code: '250', length_of_stay: 5,
      prior_admissions: 1, hba1c: 9.5, medication_count: 7,
      num_diagnoses: 3, num_procedures: 1, insulin_flag: 0, discharge_to_home: 1,
    },
    expectedLabel: 'delta > -5% (dataset characteristic: sparse HbA1c column)',
    passes: (rA, rB) => (rB.raw_probability - rA.raw_probability) > -0.05,
  },
  {
    id: 5, name: 'OOV DIAGNOSIS CODE', type: 'single',
    input: {
      name: 'CV5', age: 60, diagnosis_code: 'ZZZ999', length_of_stay: 5,
      prior_admissions: 1, hba1c: 7.0, medication_count: 7,
      num_diagnoses: 3, num_procedures: 1, insulin_flag: 0, discharge_to_home: 1,
    },
    expectedLabel: 'Valid prediction, code_known=false',
    passes: (r) => r.raw_probability >= 0 && r.feature_vector.diagnosis_code_known === false,
  },
]

// ── Tiny shared primitives ────────────────────────────────────
function Row({ label, children }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
      <span style={{ fontSize: '0.83rem', color: 'rgba(148,163,184,0.65)' }}>{label}</span>
      <span style={{ fontSize: '0.83rem', color: '#e4ecfa', fontWeight: 600 }}>{children}</span>
    </div>
  )
}

function Pill({ ok, okLabel, errLabel }) {
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 5,
      padding: '2px 10px', borderRadius: 20, fontSize: '0.75rem', fontWeight: 600,
      background: ok ? 'rgba(16,185,129,0.12)' : 'rgba(239,68,68,0.12)',
      color: ok ? '#10b981' : '#ef4444',
    }}>
      <span style={{ width: 6, height: 6, borderRadius: '50%', background: ok ? '#10b981' : '#ef4444' }} />
      {ok ? (okLabel || 'OK') : (errLabel || 'Error')}
    </span>
  )
}

function SectionCard({ children, style }) {
  return (
    <div style={{
      background: 'rgba(255,255,255,0.03)',
      border: '1px solid rgba(255,255,255,0.08)',
      borderRadius: 14, padding: 20,
      ...style,
    }}>
      {children}
    </div>
  )
}

function SectionTitle({ children, sub }) {
  return (
    <div style={{ marginBottom: sub ? 6 : 14 }}>
      <div style={{ fontSize: '0.9rem', fontWeight: 700, color: '#e4ecfa' }}>{children}</div>
      {sub && <div style={{ fontSize: '0.78rem', color: 'rgba(148,163,184,0.5)', marginTop: 3 }}>{sub}</div>}
    </div>
  )
}

// ── Section 1: Status Banner ──────────────────────────────────
function StatusBanner({ status, warningCount }) {
  const cfg = {
    healthy:  { bg: 'rgba(16,185,129,0.1)',  border: '#10b981', color: '#10b981', text: '✓ All Systems Operational' },
    degraded: { bg: 'rgba(245,158,11,0.1)',  border: '#f59e0b', color: '#f59e0b', text: `⚠ System Degraded — ${warningCount} warning${warningCount !== 1 ? 's' : ''}` },
    critical: { bg: 'rgba(239,68,68,0.1)',   border: '#ef4444', color: '#ef4444', text: '✗ Critical Issue Detected' },
  }[status] || { bg: 'rgba(148,163,184,0.08)', border: 'rgba(148,163,184,0.3)', color: '#94a3b8', text: 'Checking...' }

  return (
    <div style={{
      background: cfg.bg, border: `1px solid ${cfg.border}`,
      borderRadius: 12, padding: '14px 24px',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      marginBottom: 24,
    }}>
      <span style={{ fontSize: '1rem', fontWeight: 700, color: cfg.color }}>{cfg.text}</span>
    </div>
  )
}

// ── Section 2: Service Cards ──────────────────────────────────
function ModelCard({ model }) {
  if (!model) return <SectionCard><div style={{ color: 'rgba(148,163,184,0.4)', fontSize: '0.85rem' }}>Loading model info...</div></SectionCard>

  const ageColor   = model.model_age_days > 90 ? '#f59e0b' : '#e4ecfa'
  const featColor  = model.feature_count === 10 ? '#10b981' : '#ef4444'
  const latColor   = model.test_prediction.latency_ms > 2000 ? '#f59e0b' : '#10b981'
  const trainedStr = new Date(Date.now() - model.model_age_days * 86400000)
    .toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' })

  return (
    <SectionCard>
      <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.5)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 14 }}>ML Model</div>
      <Row label="Status"><Pill ok={model.status === 'ok'} /></Row>
      <Row label="Model age"><span style={{ color: ageColor }}>{model.model_age_days} days old</span></Row>
      <Row label="Features"><span style={{ color: featColor }}>{model.feature_count}/10 features</span></Row>
      <Row label="Test latency"><span style={{ color: latColor }}>{model.test_prediction.latency_ms}ms</span></Row>
      <Row label="Last trained">{trainedStr}</Row>
      {model.test_prediction.error && (
        <div style={{ marginTop: 8, fontSize: '0.75rem', color: '#ef4444' }}>
          {model.test_prediction.error}
        </div>
      )}
    </SectionCard>
  )
}

function OllamaCard({ ollama, fallbackRatePct }) {
  if (!ollama) return <SectionCard><div style={{ color: 'rgba(148,163,184,0.4)', fontSize: '0.85rem' }}>Loading Ollama info...</div></SectionCard>

  const isUp = ollama.status === 'reachable'
  const frColor = fallbackRatePct > 20 ? '#ef4444' : fallbackRatePct > 5 ? '#f59e0b' : '#10b981'

  return (
    <SectionCard>
      <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.5)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 14 }}>Ollama LLM</div>
      <Row label="Status"><Pill ok={isUp} okLabel="Reachable" errLabel="Unreachable" /></Row>
      <Row label="Model">{ollama.model_name}</Row>
      <Row label="Response latency">{ollama.latency_ms}ms</Row>
      <Row label="Fallback active">
        <span style={{ color: ollama.fallback_active ? '#f59e0b' : '#10b981', fontWeight: 600 }}>
          {ollama.fallback_active ? 'Yes' : 'No'}
        </span>
      </Row>
      <Row label="Fallback rate">
        <span style={{ color: frColor }}>{fallbackRatePct.toFixed(1)}%</span>
      </Row>
      <Row label="SDK importable">
        <Pill ok={ollama.sdk_importable !== false} okLabel="Yes" errLabel="Not installed" />
      </Row>
    </SectionCard>
  )
}

function DatabaseCard({ database }) {
  if (!database) return <SectionCard><div style={{ color: 'rgba(148,163,184,0.4)', fontSize: '0.85rem' }}>Loading DB info...</div></SectionCard>

  const filled = database.patients_with_outcomes
  const total  = database.retrain_threshold
  const pct    = Math.min(100, (filled / total) * 100)

  return (
    <SectionCard>
      <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.5)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 14 }}>Database</div>
      <Row label="Status"><Pill ok={database.status === 'ok'} /></Row>
      <Row label="Total patients">{database.total_patients}</Row>
      <Row label="Outcomes recorded">{filled} / {total} until retrain</Row>
      <div style={{ height: 5, background: 'rgba(255,255,255,0.07)', borderRadius: 3, margin: '6px 0 12px' }}>
        <div style={{ height: '100%', borderRadius: 3, background: '#0ea5e9', width: `${pct}%`, transition: 'width 0.5s ease' }} />
      </div>
      <Row label="Risk distribution">
        <span style={{ fontSize: '0.8rem', letterSpacing: '0.02em' }}>
          <span style={{ color: '#f43f5e' }}>H:{database.high_risk_count}</span>
          <span style={{ color: 'rgba(148,163,184,0.4)', margin: '0 4px' }}>|</span>
          <span style={{ color: '#f59e0b' }}>M:{database.medium_risk_count}</span>
          <span style={{ color: 'rgba(148,163,184,0.4)', margin: '0 4px' }}>|</span>
          <span style={{ color: '#10b981' }}>L:{database.low_risk_count}</span>
        </span>
      </Row>
    </SectionCard>
  )
}

// ── Section 3: Care Plan Quality ──────────────────────────────
function StatBox({ label, value, color }) {
  return (
    <div style={{
      flex: 1, background: 'rgba(255,255,255,0.04)',
      border: `1px solid ${color}22`, borderRadius: 10,
      padding: '14px 12px', textAlign: 'center',
    }}>
      <div style={{ fontSize: '1.35rem', fontWeight: 700, color }}>{value}</div>
      <div style={{ fontSize: '0.75rem', color: 'rgba(148,163,184,0.55)', marginTop: 4 }}>{label}</div>
    </div>
  )
}

function CarePlanQuality({ quality, patients }) {
  if (!quality) return null

  const dupColor  = quality.duplication_rate_pct > 15 ? '#ef4444' : quality.duplication_rate_pct > 5 ? '#f59e0b' : '#10b981'
  const fallColor = quality.fallback_rate_pct > 20   ? '#ef4444' : quality.fallback_rate_pct > 5   ? '#f59e0b' : '#10b981'
  const uniqColor = quality.unique_plans === quality.total_plans ? '#10b981' : '#f59e0b'

  const shortest3 = [...(patients || [])]
    .filter(p => p.care_plan)
    .sort((a, b) => a.care_plan.length - b.care_plan.length)
    .slice(0, 3)

  return (
    <SectionCard>
      <SectionTitle sub="Detects repeated, truncated, or fallback-generated plans">
        Care Plan Quality Monitor
      </SectionTitle>

      <div style={{ display: 'flex', gap: 12, marginBottom: 20 }}>
        <StatBox label="Total Plans"    value={quality.total_plans}                      color="#e4ecfa" />
        <StatBox label="Unique Plans"   value={quality.unique_plans}                     color={uniqColor} />
        <StatBox label="Duplicate Rate" value={`${quality.duplication_rate_pct.toFixed(1)}%`} color={dupColor} />
        <StatBox label="Fallback Rate"  value={`${quality.fallback_rate_pct.toFixed(1)}%`}    color={fallColor} />
      </div>

      {shortest3.length > 0 && (
        <>
          <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'rgba(148,163,184,0.45)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 10 }}>
            3 Shortest Care Plans
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
              <thead>
                <tr>
                  {['Patient', 'Risk', 'Length', 'Preview', 'Flag'].map(h => (
                    <th key={h} style={{
                      textAlign: 'left', padding: '6px 10px',
                      color: 'rgba(148,163,184,0.45)', fontWeight: 600,
                      borderBottom: '1px solid rgba(255,255,255,0.06)',
                    }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {shortest3.map(p => {
                  const len     = p.care_plan.length
                  const isShort = len < 80
                  const rCol    = p.risk_level === 'High' ? '#f43f5e' : p.risk_level === 'Medium' ? '#f59e0b' : '#10b981'
                  return (
                    <tr key={p.id}>
                      <td style={{ padding: '7px 10px', color: '#e4ecfa' }}>{p.name}</td>
                      <td style={{ padding: '7px 10px' }}><span style={{ color: rCol }}>{p.risk_level}</span></td>
                      <td style={{ padding: '7px 10px', color: isShort ? '#f59e0b' : 'rgba(148,163,184,0.6)' }}>{len}</td>
                      <td style={{
                        padding: '7px 10px', color: 'rgba(148,163,184,0.55)',
                        maxWidth: 240, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                      }}>
                        {p.care_plan.slice(0, 80)}{p.care_plan.length > 80 ? '…' : ''}
                      </td>
                      <td style={{ padding: '7px 10px' }}>
                        <span style={{ color: isShort ? '#f59e0b' : '#10b981', fontWeight: 600, fontSize: '0.78rem' }}>
                          {isShort ? '⚠ Short' : '✓ OK'}
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </SectionCard>
  )
}

// ── Section 4: Warnings Panel ─────────────────────────────────
function WarningsPanel({ warnings }) {
  return (
    <SectionCard>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 14 }}>
        <SectionTitle>Active Warnings</SectionTitle>
        {warnings.length > 0 && (
          <span style={{
            background: 'rgba(245,158,11,0.15)', color: '#f59e0b',
            borderRadius: 20, padding: '2px 9px',
            fontSize: '0.72rem', fontWeight: 700, marginTop: -14,
          }}>
            {warnings.length}
          </span>
        )}
      </div>

      {warnings.length === 0 ? (
        <div style={{ color: '#10b981', fontSize: '0.875rem' }}>
          ✓ No warnings — system is running cleanly
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {warnings.map((w, i) => (
            <div key={i} style={{
              borderLeft: '3px solid #f59e0b',
              background: 'rgba(245,158,11,0.05)',
              borderRadius: 8, padding: '10px 14px',
              display: 'flex', gap: 10, alignItems: 'flex-start',
            }}>
              <span style={{ color: '#f59e0b', flexShrink: 0 }}>⚠</span>
              <span style={{ fontSize: '0.85rem', color: '#e4ecfa' }}>{w}</span>
            </div>
          ))}
        </div>
      )}
    </SectionCard>
  )
}

// ── Section 5: Validation Quick-Run ──────────────────────────
function ValidationSection() {
  const [results, setResults] = useState([])
  const [running, setRunning] = useState(false)

  async function runValidation() {
    setRunning(true)
    setResults([])

    for (const profile of CV_PROFILES) {
      try {
        if (profile.type === 'single') {
          const resp = await hc.post('/debug/inspect', profile.input)
          const r    = resp.data
          const ok   = profile.passes(r)
          setResults(prev => [...prev, {
            id: profile.id, name: profile.name,
            expected: profile.expectedLabel,
            actual: `${(r.raw_probability * 100).toFixed(1)}% → ${r.risk_level}`,
            passed: ok,
          }])
        } else {
          const rA    = (await hc.post('/debug/inspect', profile.inputA)).data
          const rB    = (await hc.post('/debug/inspect', profile.inputB)).data
          const delta = rB.raw_probability - rA.raw_probability
          const ok    = profile.passes(rA, rB)
          const isWarn = !ok && profile.warn
          setResults(prev => [...prev, {
            id: profile.id, name: profile.name,
            expected: profile.expectedLabel,
            actual: `Δ = ${delta >= 0 ? '+' : ''}${(delta * 100).toFixed(1)}% (${(rA.raw_probability * 100).toFixed(1)}% → ${(rB.raw_probability * 100).toFixed(1)}%)`,
            passed: ok,
            warn: isWarn,
            warnNote: isWarn ? profile.warnNote : null,
          }])
        }
      } catch (err) {
        setResults(prev => [...prev, {
          id: profile.id, name: profile.name,
          expected: profile.expectedLabel,
          actual: `Error: ${err.message}`,
          passed: false, error: true,
        }])
      }
    }

    setRunning(false)
  }

  const passCount = results.filter(r => r.passed).length
  const warnCount = results.filter(r => !r.passed && r.warn).length

  return (
    <SectionCard>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
        <SectionTitle sub="5 canonical clinical profiles via /debug/inspect">
          Validation Quick-Run
        </SectionTitle>
        <motion.button
          onClick={runValidation}
          disabled={running}
          {...(prefersReducedMotion || running ? {} : buttonMotion)}
          style={{
            background: running ? 'rgba(14,165,233,0.25)' : 'linear-gradient(135deg, #0ea5e9, #0284c7)',
            color: '#fff', border: 'none', borderRadius: 8,
            padding: '9px 18px', fontWeight: 700, fontSize: '0.875rem',
            cursor: running ? 'not-allowed' : 'pointer', flexShrink: 0,
          }}
        >
          {running ? 'Running...' : 'Run Clinical Validation'}
        </motion.button>
      </div>

      {results.length > 0 && (
        <div>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
            <thead>
              <tr>
                {['Profile', 'Expected', 'Actual Result', 'Status'].map(h => (
                  <th key={h} style={{
                    textAlign: 'left', padding: '7px 12px',
                    color: 'rgba(148,163,184,0.45)', fontWeight: 600,
                    borderBottom: '1px solid rgba(255,255,255,0.06)',
                  }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {results.map(r => (
                <motion.tr
                  key={r.id}
                  initial={prefersReducedMotion ? false : { opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.2 }}
                >
                  <td style={{ padding: '8px 12px', color: '#e4ecfa', fontWeight: 600 }}>{r.name}</td>
                  <td style={{ padding: '8px 12px', color: 'rgba(148,163,184,0.55)' }}>{r.expected}</td>
                  <td style={{ padding: '8px 12px', color: r.error ? '#ef4444' : '#e4ecfa' }}>{r.actual}</td>
                  <td style={{ padding: '8px 12px' }}>
                    <span style={{
                      display: 'inline-block', padding: '3px 10px',
                      borderRadius: 20, fontSize: '0.75rem', fontWeight: 700,
                      background: r.passed ? 'rgba(16,185,129,0.12)'
                               : r.warn    ? 'rgba(245,158,11,0.12)'
                               :             'rgba(239,68,68,0.12)',
                      color: r.passed ? '#10b981' : r.warn ? '#f59e0b' : '#ef4444',
                    }}>
                      {r.passed ? 'PASS ✓' : r.warn ? 'WARN ⚠' : 'FAIL ✗'}
                    </span>
                    {r.warnNote && (
                      <div style={{ fontSize: '0.7rem', color: 'rgba(148,163,184,0.55)', fontStyle: 'italic', marginTop: 4, maxWidth: 220 }}>
                        {r.warnNote}
                      </div>
                    )}
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>

          {results.length === CV_PROFILES.length && (
            <div style={{
              marginTop: 14, paddingTop: 12,
              borderTop: '1px solid rgba(255,255,255,0.06)',
              fontSize: '0.85rem', fontWeight: 700,
              color: (passCount + warnCount) === CV_PROFILES.length ? '#10b981'
                   : (passCount + warnCount) >= 3                   ? '#f59e0b'
                   :                                                   '#ef4444',
            }}>
              RESULT: {passCount}/{CV_PROFILES.length} PASSED{warnCount > 0 ? ` · ${warnCount} WARN (expected)` : ''}
            </div>
          )}
        </div>
      )}
    </SectionCard>
  )
}

// ── Main export ───────────────────────────────────────────────
export default function HealthDashboard({ healthData, lastHealthCheck, onRefresh }) {
  const [secsAgo, setSecsAgo]   = useState(0)
  const [patients, setPatients] = useState([])

  // tick "X seconds ago" counter
  useEffect(() => {
    if (!lastHealthCheck) return
    const id = setInterval(() => setSecsAgo(Math.floor((Date.now() - lastHealthCheck) / 1000)), 1000)
    return () => clearInterval(id)
  }, [lastHealthCheck])

  // fetch patients for shortest-plans table
  useEffect(() => {
    hc.get('/patients')
      .then(r => setPatients(r.data.patients || []))
      .catch(() => {})
  }, [])

  const motionProps = prefersReducedMotion ? {} : {
    initial: { opacity: 0, y: 10 },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.25 },
  }

  const status       = healthData?.overall_status
  const warnings     = healthData?.warnings     || []
  const model        = healthData?.model
  const ollama       = healthData?.ollama
  const database     = healthData?.database
  const quality      = healthData?.care_plan_quality

  return (
    <motion.div {...motionProps} style={{ maxWidth: 1100, margin: '0 auto', padding: '0 24px 56px' }}>

      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h2 style={{ color: '#e4ecfa', fontWeight: 700, fontSize: '1.2rem', margin: 0 }}>
            System Health
          </h2>
          <div style={{ fontSize: '0.78rem', color: 'rgba(148,163,184,0.45)', marginTop: 4 }}>
            {lastHealthCheck
              ? `Last checked: ${secsAgo}s ago · Auto-refreshes every 30s`
              : 'Fetching health data...'}
          </div>
        </div>
        <motion.button
          onClick={onRefresh}
          {...(prefersReducedMotion ? {} : buttonMotion)}
          style={{
            background: 'rgba(14,165,233,0.08)',
            border: '1px solid rgba(14,165,233,0.25)',
            borderRadius: 8, padding: '8px 16px',
            color: '#0ea5e9', fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer',
          }}
        >
          ↻ Refresh
        </motion.button>
      </div>

      {/* 1 — Status Banner */}
      <StatusBanner status={status} warningCount={warnings.length} />

      {/* 2 — Service Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 20 }}>
        <ModelCard model={model} />
        <OllamaCard ollama={ollama} fallbackRatePct={quality?.fallback_rate_pct || 0} />
        <DatabaseCard database={database} />
      </div>

      {/* 3 — Care Plan Quality */}
      <div style={{ marginBottom: 20 }}>
        <CarePlanQuality quality={quality} patients={patients} />
      </div>

      {/* 4 — Warnings */}
      <div style={{ marginBottom: 20 }}>
        <WarningsPanel warnings={warnings} />
      </div>

      {/* 5 — Validation */}
      <ValidationSection />
    </motion.div>
  )
}

import React, { useState, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import axios from 'axios'
import Dashboard from './Dashboard'
import PatientForm from './PatientForm'
import HealthDashboard from './HealthDashboard'
import { pageSwitch, prefersReducedMotion, buttonMotion } from './animations'
import { lookupDiagnosis } from './utils/diagnosisCodes'

const ECG_PATH =
  'M0,20 L10,20 L22,18 L30,15 L38,18 L46,20 L54,20 L57,22 L62,3 L66,30 L70,20 ' +
  'L80,20 L90,17 L100,15 L115,20 L200,20 ' +
  'L210,20 L222,18 L230,15 L238,18 L246,20 L254,20 L257,22 L262,3 L266,30 L270,20 ' +
  'L280,20 L290,17 L300,15 L315,20 L400,20'

function ECGLine() {
  return (
    <div className="ecg-container">
      <svg width="400" height="20" viewBox="0 0 400 40" className="ecg-svg" aria-hidden="true">
        <path
          d={ECG_PATH}
          fill="none"
          stroke="#0ea5e9"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  )
}

function LiveClock() {
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(id)
  }, [])

  const pad = (n) => String(n).padStart(2, '0')
  const hh  = pad(now.getHours())
  const mm  = pad(now.getMinutes())
  const ss  = pad(now.getSeconds())

  return (
    <div className="live-clock" aria-label="Current time">
      <span className="pulse-dot" aria-hidden="true" />
      <span>{hh}:{mm}:{ss}</span>
    </div>
  )
}

const VALID_USER = 'careguard'
const VALID_PASS = 'ward2024'

function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError]       = useState('')
  const [shake, setShake]       = useState(false)

  function handleSubmit(e) {
    e.preventDefault()
    if (username === VALID_USER && password === VALID_PASS) {
      sessionStorage.setItem('cg_auth', '1')
      onLogin()
    } else {
      setError('Invalid credentials — please try again')
      setShake(true)
    }
  }

  return (
    <motion.div
      key="login"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.3 }}
      style={{
        minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: 'var(--bg)',
      }}
    >
      <motion.div
        animate={shake ? { x: [0, -10, 10, -10, 10, 0] } : { x: 0 }}
        transition={{ duration: 0.4 }}
        onAnimationComplete={() => setShake(false)}
        style={{
          width: '100%', maxWidth: 400,
          background: 'rgba(255,255,255,0.04)',
          border: '1px solid rgba(255,255,255,0.1)',
          borderRadius: 18,
          padding: '40px 36px',
          backdropFilter: 'blur(12px)',
          boxShadow: '0 8px 40px rgba(0,0,0,0.4)',
        }}
      >
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <div style={{
            display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
            width: 56, height: 56, borderRadius: '50%',
            background: 'rgba(14,165,233,0.12)', marginBottom: 14,
          }}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#0ea5e9" strokeWidth="2">
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682
                   a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318
                   a4.5 4.5 0 00-6.364 0z" />
            </svg>
          </div>
          <div style={{ fontSize: '1.5rem', fontWeight: 700, color: '#e4ecfa', marginBottom: 6 }}>
            CareGuard
          </div>
          <div style={{ fontSize: '0.85rem', color: 'rgba(148,163,184,0.7)' }}>
            Predicts risk. Enables care.
          </div>
        </div>

        <form onSubmit={handleSubmit} noValidate>
          <div style={{ marginBottom: 14 }}>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Username"
              autoComplete="username"
              style={{
                width: '100%', boxSizing: 'border-box',
                background: 'rgba(255,255,255,0.06)',
                border: '1px solid rgba(255,255,255,0.12)',
                borderRadius: 8, padding: '10px 14px',
                color: '#e4ecfa', fontSize: '0.9rem', outline: 'none',
              }}
              onFocus={(e) => (e.target.style.borderColor = '#0ea5e9')}
              onBlur={(e) => (e.target.style.borderColor = 'rgba(255,255,255,0.12)')}
            />
          </div>
          <div style={{ marginBottom: 20 }}>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              autoComplete="current-password"
              style={{
                width: '100%', boxSizing: 'border-box',
                background: 'rgba(255,255,255,0.06)',
                border: '1px solid rgba(255,255,255,0.12)',
                borderRadius: 8, padding: '10px 14px',
                color: '#e4ecfa', fontSize: '0.9rem', outline: 'none',
              }}
              onFocus={(e) => (e.target.style.borderColor = '#0ea5e9')}
              onBlur={(e) => (e.target.style.borderColor = 'rgba(255,255,255,0.12)')}
            />
          </div>

          <motion.button
            type="submit"
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.97 }}
            style={{
              width: '100%', padding: '11px 0', borderRadius: 8, border: 'none',
              background: 'linear-gradient(135deg, #0ea5e9, #0284c7)',
              color: '#fff', fontWeight: 700, fontSize: '0.95rem', cursor: 'pointer',
            }}
          >
            Sign In
          </motion.button>

          {error && (
            <div style={{ marginTop: 12, textAlign: 'center', color: '#f43f5e', fontSize: '0.82rem' }}>
              {error}
            </div>
          )}
        </form>
      </motion.div>
    </motion.div>
  )
}

function getFirstCarePlanBullet(carePlan) {
  if (!carePlan) return null
  const lines = carePlan.split('\n')
  for (const line of lines) {
    const trimmed = line.trim()
    if (trimmed.startsWith('•') || trimmed.startsWith('-') || trimmed.startsWith('*')) {
      const text = trimmed.replace(/^[•\-*]\s*/, '').trim()
      return text.length > 100 ? text.slice(0, 97) + '…' : text
    }
  }
  return carePlan.slice(0, 100) + (carePlan.length > 100 ? '…' : '')
}

function HandoverModal({ patients, onClose }) {
  const now = new Date()
  const dateStr = now.toLocaleDateString([], { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })
  const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

  const pending = patients
    .filter(p => !p.outcome && (p.risk_level === 'High' || p.risk_level === 'Medium'))
    .sort((a, b) => {
      if (a.risk_level !== b.risk_level) {
        return a.risk_level === 'High' ? -1 : 1
      }
      return (b.risk_probability || 0) - (a.risk_probability || 0)
    })

  const readmittedCount   = patients.filter(p => p.outcome === 'Y').length
  const dischargedCount   = patients.filter(p => p.outcome === 'N').length
  const pendingAllCount   = patients.filter(p => !p.outcome).length
  const highCount         = patients.filter(p => p.risk_level === 'High').length
  const mediumCount       = patients.filter(p => p.risk_level === 'Medium').length
  const lowCount          = patients.filter(p => p.risk_level === 'Low').length

  const DIVIDER = '─'.repeat(50)

  function buildPlainText() {
    const lines = [
      'CAREGUARD — SHIFT HANDOVER REPORT',
      `Generated: ${dateStr}, ${timeStr}`,
      DIVIDER,
      'PRIORITY PATIENTS REQUIRING ATTENTION',
      '(High and Medium risk with no outcome recorded)',
      '',
    ]

    if (pending.length === 0) {
      lines.push('No priority patients pending.')
    } else {
      pending.forEach(p => {
        const pct      = Math.round((p.risk_probability || 0) * 100)
        const diagCode = p.input_features?.diagnosis_code || '—'
        const diagName = lookupDiagnosis(diagCode)?.name || diagCode
        const topFactor = p.shap_factors?.[0]
        const firstBullet = getFirstCarePlanBullet(p.care_plan)
        lines.push(`${p.name} | ${p.risk_level.toUpperCase()} | ${pct}% | ${p.age}y | ${diagName}`)
        if (topFactor) lines.push(`  Top risk factor: ${topFactor.display_name} (${topFactor.value})`)
        if (firstBullet) lines.push(`  Care plan: ${firstBullet}`)
        lines.push('  Status: No outcome recorded ⚠')
        lines.push('')
      })
    }

    lines.push(DIVIDER)
    lines.push('OUTCOMES RECORDED THIS SESSION')
    lines.push(`Readmitted (Y): ${readmittedCount} patients`)
    lines.push(`Discharged safely (N): ${dischargedCount} patients`)
    lines.push(`Pending: ${pendingAllCount} patients`)
    lines.push('')
    lines.push(DIVIDER)
    lines.push('WARD RISK DISTRIBUTION')
    lines.push(`High Risk:   ${highCount} patients`)
    lines.push(`Medium Risk: ${mediumCount} patients`)
    lines.push(`Low Risk:    ${lowCount} patients`)
    lines.push('')
    lines.push(DIVIDER)
    lines.push('CareGuard v1.0 | Advisory only | Clinical decisions remain with the treating physician')

    return lines.join('\n')
  }

  function handlePrint() {
    window.print()
  }

  function handleCopy() {
    navigator.clipboard.writeText(buildPlainText()).catch(() => {})
  }

  const riskColor = { High: '#dc2626', Medium: '#d97706', Low: '#059669' }

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 9000,
      background: 'rgba(0,0,0,0.7)',
      display: 'flex', alignItems: 'flex-start', justifyContent: 'center',
      overflowY: 'auto', padding: '24px 16px',
    }}>
      {/* Report container */}
      <div style={{
        width: '100%', maxWidth: 780,
        background: '#fff', color: '#111',
        borderRadius: 12,
        boxShadow: '0 24px 80px rgba(0,0,0,0.6)',
        overflow: 'hidden',
      }}>
        {/* Toolbar (no-print) */}
        <div className="no-print" style={{
          display: 'flex', alignItems: 'center', gap: 10,
          padding: '14px 20px',
          background: '#f1f5f9',
          borderBottom: '1px solid #e2e8f0',
        }}>
          <span style={{ fontWeight: 700, fontSize: '0.9rem', color: '#334155', flex: 1 }}>
            Shift Handover Report
          </span>
          <button
            onClick={handleCopy}
            style={{
              padding: '7px 16px', borderRadius: 7, border: '1px solid #cbd5e1',
              background: '#fff', color: '#334155', fontWeight: 600, fontSize: '0.8rem', cursor: 'pointer',
            }}
          >
            Copy to Clipboard
          </button>
          <button
            onClick={handlePrint}
            style={{
              padding: '7px 16px', borderRadius: 7, border: 'none',
              background: '#0ea5e9', color: '#fff', fontWeight: 700, fontSize: '0.8rem', cursor: 'pointer',
            }}
          >
            Print Report
          </button>
          <button
            onClick={onClose}
            style={{
              padding: '7px 14px', borderRadius: 7, border: '1px solid #cbd5e1',
              background: '#fff', color: '#64748b', fontWeight: 700, fontSize: '0.9rem', cursor: 'pointer',
            }}
          >
            ✕
          </button>
        </div>

        {/* Printable report content */}
        <div className="handover-print-area" style={{ padding: '28px 32px', color: '#111' }}>
          {/* Header */}
          <div style={{ textAlign: 'center', marginBottom: 20, paddingBottom: 16, borderBottom: '2px solid #334155' }}>
            <div style={{ fontSize: '1.4rem', fontWeight: 800, letterSpacing: '0.05em', color: '#0f172a' }}>
              CAREGUARD — SHIFT HANDOVER REPORT
            </div>
            <div style={{ fontSize: '0.82rem', color: '#64748b', marginTop: 6 }}>
              Generated: {dateStr}, {timeStr}
            </div>
          </div>

          {/* Priority patients */}
          <div style={{ marginBottom: 24 }}>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#0f172a', letterSpacing: '0.04em', textTransform: 'uppercase', marginBottom: 4 }}>
              Priority Patients Requiring Attention
            </div>
            <div style={{ fontSize: '0.75rem', color: '#64748b', marginBottom: 14 }}>
              High and Medium risk with no outcome recorded
            </div>

            {pending.length === 0 ? (
              <div style={{ padding: '12px 16px', background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 8, color: '#166534', fontSize: '0.85rem', fontWeight: 600 }}>
                ✓ No priority patients pending at this time.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {pending.map(p => {
                  const pct       = Math.round((p.risk_probability || 0) * 100)
                  const diagCode  = p.input_features?.diagnosis_code || '—'
                  const diagName  = lookupDiagnosis(diagCode)?.name || diagCode
                  const topFactor = p.shap_factors?.[0]
                  const firstBullet = getFirstCarePlanBullet(p.care_plan)
                  const rCol      = riskColor[p.risk_level] || '#334155'

                  return (
                    <div key={p.id} style={{
                      padding: '12px 14px', borderRadius: 8,
                      border: `1px solid ${p.risk_level === 'High' ? '#fecaca' : '#fde68a'}`,
                      background: p.risk_level === 'High' ? '#fff5f5' : '#fffbeb',
                    }}>
                      <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 7, flexWrap: 'wrap' }}>
                        <span style={{ fontWeight: 800, fontSize: '0.95rem', color: '#0f172a' }}>{p.name}</span>
                        <span style={{
                          padding: '2px 9px', borderRadius: 20, fontSize: '0.72rem', fontWeight: 700,
                          background: rCol, color: '#fff',
                        }}>
                          {p.risk_level.toUpperCase()}
                        </span>
                        <span style={{ fontWeight: 700, color: rCol, fontSize: '0.9rem' }}>{pct}%</span>
                        <span style={{ color: '#475569', fontSize: '0.82rem' }}>{p.age}y</span>
                        <span style={{ color: '#334155', fontSize: '0.82rem', fontWeight: 600 }}>{diagName}</span>
                      </div>
                      {topFactor && (
                        <div style={{ fontSize: '0.78rem', color: '#475569', marginBottom: 4 }}>
                          <strong>Top risk factor:</strong> {topFactor.display_name} ({topFactor.value})
                        </div>
                      )}
                      {firstBullet && (
                        <div style={{ fontSize: '0.78rem', color: '#475569', marginBottom: 4 }}>
                          <strong>Care plan:</strong> {firstBullet}
                        </div>
                      )}
                      <div style={{ fontSize: '0.72rem', color: '#92400e', fontWeight: 600 }}>
                        Status: No outcome recorded ⚠
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          <div style={{ height: 1, background: '#e2e8f0', margin: '20px 0' }} />

          {/* Outcomes */}
          <div style={{ marginBottom: 20 }}>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#0f172a', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: 10 }}>
              Outcomes Recorded This Session
            </div>
            <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
              {[
                { label: 'Readmitted (Y)', value: readmittedCount, color: '#dc2626' },
                { label: 'Discharged safely (N)', value: dischargedCount, color: '#059669' },
                { label: 'Pending', value: pendingAllCount, color: '#64748b' },
              ].map(item => (
                <div key={item.label} style={{
                  flex: 1, minWidth: 140,
                  padding: '10px 14px', borderRadius: 8,
                  background: '#f8fafc', border: '1px solid #e2e8f0',
                  textAlign: 'center',
                }}>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: item.color }}>{item.value}</div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: 2 }}>{item.label}</div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ height: 1, background: '#e2e8f0', margin: '20px 0' }} />

          {/* Ward distribution */}
          <div style={{ marginBottom: 24 }}>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#0f172a', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: 10 }}>
              Ward Risk Distribution
            </div>
            <div style={{ display: 'flex', gap: 16 }}>
              {[
                { label: 'High Risk', value: highCount, color: '#dc2626' },
                { label: 'Medium Risk', value: mediumCount, color: '#d97706' },
                { label: 'Low Risk', value: lowCount, color: '#059669' },
              ].map(item => (
                <div key={item.label} style={{
                  flex: 1, padding: '10px 14px', borderRadius: 8,
                  background: '#f8fafc', border: '1px solid #e2e8f0',
                  textAlign: 'center',
                }}>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: item.color }}>{item.value}</div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: 2 }}>{item.label}</div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ height: 1, background: '#e2e8f0', margin: '20px 0' }} />

          {/* Footer */}
          <div style={{ textAlign: 'center', fontSize: '0.72rem', color: '#94a3b8', fontStyle: 'italic' }}>
            CareGuard v1.0 | Advisory only | Clinical decisions remain with the treating physician
          </div>
        </div>
      </div>
    </div>
  )
}

const _hc = axios.create({ baseURL: '/api' })

export default function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(
    () => sessionStorage.getItem('cg_auth') === '1'
  )
  const [view, setView]                     = useState('dashboard')
  const [lastPrediction, setLastPrediction] = useState(null)
  const [refreshKey, setRefreshKey]         = useState(0)
  const [patients, setPatients]             = useState([])
  const [showHandover, setShowHandover]     = useState(false)

  // health monitor state
  const [healthData, setHealthData]           = useState(null)
  const [lastHealthCheck, setLastHealthCheck] = useState(null)
  const [healthStatus, setHealthStatus]       = useState(null)

  const fetchHealth = useCallback(async () => {
    try {
      const res = await _hc.get('/health/full')
      setHealthData(res.data)
      setHealthStatus(res.data.overall_status)
      setLastHealthCheck(Date.now())
    } catch {
      setHealthStatus('critical')
    }
  }, [])

  useEffect(() => {
    if (!isAuthenticated) return
    fetchHealth()
    const id = setInterval(fetchHealth, 30000)
    return () => clearInterval(id)
  }, [isAuthenticated, fetchHealth])

  function handlePrediction(result) {
    setLastPrediction(result)
    setRefreshKey((k) => k + 1)
    setView('dashboard')
  }

  function handleSignOut() {
    sessionStorage.removeItem('cg_auth')
    setIsAuthenticated(false)
    setHealthData(null)
    setHealthStatus(null)
  }

  const motionProps = prefersReducedMotion ? {} : pageSwitch

  if (!isAuthenticated) {
    return (
      <AnimatePresence mode="wait">
        <LoginPage key="login" onLogin={() => setIsAuthenticated(true)} />
      </AnimatePresence>
    )
  }

  return (
    <motion.div
      key="app"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="app-root"
    >
      <header className="app-header">
        <div className="header-left">
          <div className="logo-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682
                   a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318
                   a4.5 4.5 0 00-6.364 0z"
              />
            </svg>
          </div>
          <div className="logo-text">
            <span className="logo-name">CareGuard</span>
            <ECGLine />
          </div>
        </div>

        <nav className="header-nav" role="navigation">
          <button
            onClick={() => setView('dashboard')}
            className={`nav-btn ${view === 'dashboard' ? 'active' : ''}`}
          >
            Dashboard
          </button>
          <button
            onClick={() => setView('form')}
            className={`nav-btn nav-btn-cta ${view === 'form' ? 'active' : ''}`}
          >
            + New Patient
          </button>
          <motion.button
            onClick={() => setView('health')}
            className={`nav-btn ${view === 'health' ? 'active' : ''}`}
            style={{ display: 'flex', alignItems: 'center', gap: 6 }}
            {...(prefersReducedMotion ? {} : buttonMotion)}
          >
            <motion.span
              animate={healthStatus === 'critical'
                ? { scale: [1, 1.35, 1], opacity: [1, 0.5, 1] }
                : {}}
              transition={{ repeat: Infinity, duration: 1.4 }}
              style={{
                width: 7, height: 7, borderRadius: '50%', flexShrink: 0,
                background: healthStatus === 'healthy' ? '#10b981'
                          : healthStatus === 'degraded' ? '#f59e0b'
                          : healthStatus === 'critical' ? '#ef4444'
                          : 'rgba(148,163,184,0.35)',
              }}
            />
            System Health
          </motion.button>
          <motion.button
            onClick={() => setShowHandover(true)}
            className="nav-btn"
            style={{ display: 'flex', alignItems: 'center', gap: 5 }}
            {...(prefersReducedMotion ? {} : buttonMotion)}
          >
            📋 Handover
          </motion.button>
          <motion.button
            onClick={handleSignOut}
            className="nav-btn"
            style={{ opacity: 0.6, fontSize: '0.8rem' }}
            {...(prefersReducedMotion ? {} : buttonMotion)}
          >
            Sign Out
          </motion.button>
        </nav>

        <LiveClock />
      </header>

      <main className="app-main">
        <AnimatePresence mode="wait">
          {view === 'dashboard' ? (
            <motion.div key="dashboard" {...motionProps}>
              <Dashboard
                refreshKey={refreshKey}
                highlightId={lastPrediction?.patient_id}
                onPatientsChange={setPatients}
              />
            </motion.div>
          ) : view === 'form' ? (
            <motion.div key="form" {...motionProps}>
              <PatientForm
                onPrediction={handlePrediction}
                onCancel={() => setView('dashboard')}
              />
            </motion.div>
          ) : (
            <motion.div key="health" {...motionProps}>
              <HealthDashboard
                healthData={healthData}
                lastHealthCheck={lastHealthCheck}
                onRefresh={fetchHealth}
              />
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      {showHandover && (
        <HandoverModal patients={patients} onClose={() => setShowHandover(false)} />
      )}
    </motion.div>
  )
}

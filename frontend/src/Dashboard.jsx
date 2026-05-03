import React, { useCallback, useEffect, useRef, useState } from 'react'
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { motion, AnimatePresence } from 'framer-motion'
import { fetchPatients } from './api'
import PatientCard from './PatientCard'
import {
  listVariants,
  itemVariants,
  prefersReducedMotion,
} from './animations'

const RISK_COLORS = { High: '#f43f5e', Medium: '#f59e0b', Low: '#10b981' }
const FILTER_OPTS = ['All', 'High', 'Medium', 'Low']
const CHIP_COLORS = {
  All:    { active: '#0ea5e9', border: '#0ea5e9', text: '#0ea5e9' },
  High:   { active: '#f43f5e', border: '#f43f5e', text: '#f43f5e' },
  Medium: { active: '#f59e0b', border: '#f59e0b', text: '#f59e0b' },
  Low:    { active: '#10b981', border: '#10b981', text: '#10b981' },
}

function RiskBadge({ level }) {
  const cls = level === 'High' ? 'badge-high' : level === 'Medium' ? 'badge-medium' : 'badge-low'
  const dot = level === 'High' ? '#f43f5e' : level === 'Medium' ? '#f59e0b' : '#10b981'
  return (
    <span className={`badge ${cls}`}>
      <span className="badge-dot" style={{ background: dot }} />
      {level}
    </span>
  )
}

function ScoreClass(level) {
  return level === 'High' ? 'score-high' : level === 'Medium' ? 'score-medium' : 'score-low'
}

function StatCard({ label, value, variant, index }) {
  const motionProps = prefersReducedMotion
    ? {}
    : { initial: { opacity: 0, y: 14 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.25, delay: index * 0.07 } }

  return (
    <motion.div className={`stat-card stat-${variant}`} {...motionProps}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
    </motion.div>
  )
}

function DonutChart({ patients }) {
  const counts = { High: 0, Medium: 0, Low: 0 }
  patients.forEach((p) => {
    if (counts[p.risk_level] !== undefined) counts[p.risk_level]++
  })
  const data = Object.entries(counts)
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value }))

  if (data.length === 0) return null

  return (
    <div className="card donut-card">
      <div className="section-title">Risk Distribution</div>
      <ResponsiveContainer width="100%" height={190}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={52}
            outerRadius={76}
            paddingAngle={3}
            dataKey="value"
            strokeWidth={0}
          >
            {data.map((entry) => (
              <Cell key={entry.name} fill={RISK_COLORS[entry.name]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              background: 'rgba(14,22,45,0.97)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: 8,
              fontSize: 12,
              color: '#e4ecfa',
            }}
            formatter={(v, name) => [`${v} patients`, name]}
          />
          <Legend
            iconType="circle"
            iconSize={8}
            formatter={(value) => (
              <span style={{ color: 'rgba(228,236,250,0.6)', fontSize: 12 }}>{value}</span>
            )}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

function SkeletonRows() {
  return (
    <>
      {[120, 90, 110, 80, 100].map((w, i) => (
        <div key={i} className="skeleton-row">
          <div className="skeleton" style={{ width: w, height: 14, borderRadius: 6 }} />
          <div className="skeleton" style={{ width: 70, height: 14, borderRadius: 6, marginLeft: 'auto' }} />
        </div>
      ))}
    </>
  )
}

function formatTime(iso) {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  } catch {
    return '—'
  }
}

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString([], { month: 'short', day: 'numeric' })
  } catch {
    return '—'
  }
}

function OutcomeIndicator({ outcome }) {
  if (outcome === 'Y') {
    return <span style={{ color: '#f43f5e', fontSize: '0.78rem', fontWeight: 600, whiteSpace: 'nowrap' }}>↩ Readmitted</span>
  }
  if (outcome === 'N') {
    return <span style={{ color: '#10b981', fontSize: '0.78rem', fontWeight: 600, whiteSpace: 'nowrap' }}>✓ Discharged safely</span>
  }
  return <span style={{ color: 'rgba(148,163,184,0.5)', fontSize: '0.78rem', whiteSpace: 'nowrap' }}>— Pending</span>
}

export default function Dashboard({ refreshKey, highlightId, onPatientsChange }) {
  const [patients, setPatients] = useState([])
  const [loading, setLoading]   = useState(true)
  const [selected, setSelected] = useState(null)
  const [error, setError]       = useState(null)
  const [search, setSearch]     = useState('')
  const [chip, setChip]         = useState('All')
  const highlightRef            = useRef(null)

  const load = useCallback(async () => {
    try {
      setError(null)
      const res = await fetchPatients()
      const loaded = res.data.patients || []
      setPatients(loaded)
      onPatientsChange?.(loaded)
    } catch {
      setError('Could not reach the CareGuard API — is the backend running?')
    } finally {
      setLoading(false)
    }
  }, [onPatientsChange])

  useEffect(() => { load() }, [load, refreshKey])

  useEffect(() => {
    if (highlightId && highlightRef.current) {
      highlightRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [highlightId, patients])

  const unacknowledged = patients.filter((p) => p.risk_level === 'High' && !p.outcome)

  const filtered = patients.filter((p) => {
    const matchName = p.name.toLowerCase().includes(search.toLowerCase())
    const matchChip = chip === 'All' || p.risk_level === chip
    return matchName && matchChip
  })

  function handleOutcomeSaved(id, outcome) {
    setPatients((prev) => {
      const updated = prev.map((p) => (p.id === id ? { ...p, outcome } : p))
      onPatientsChange?.(updated)
      return updated
    })
    setSelected((s) => (s?.id === id ? { ...s, outcome } : s))
  }

  return (
    <div className="dashboard-root">
      {/* Alert banner */}
      <AnimatePresence>
        {unacknowledged.length > 0 && (
          <motion.div
            className="alert-banner"
            initial={prefersReducedMotion ? false : { opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.22 }}
          >
            <span className="alert-icon" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor">
                <path
                  fillRule="evenodd"
                  d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875
                     c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625
                     L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5
                     A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z"
                  clipRule="evenodd"
                />
              </svg>
            </span>
            <span>
              <strong>{unacknowledged.length}</strong> high-risk patient
              {unacknowledged.length > 1 ? 's' : ''} with no outcome recorded.
            </span>
            <button className="alert-link" onClick={() => setSelected(unacknowledged[0])}>
              Review now →
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {error && (
        <div style={{
          background: 'rgba(245,158,11,0.1)',
          border: '1px solid rgba(245,158,11,0.3)',
          borderRadius: 10, padding: '12px 18px',
          fontSize: 13, color: '#fbbf24',
        }}>
          {error}
        </div>
      )}

      {/* Main two-column grid */}
      <div className="dashboard-grid">
        {/* LEFT — Patient table */}
        <div className="patient-panel-card">
          {/* Search + filter bar */}
          <div style={{ padding: '12px 16px 0', display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ position: 'relative' }}>
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search patient name..."
                style={{
                  width: '100%', boxSizing: 'border-box',
                  background: 'rgba(255,255,255,0.06)',
                  border: '1px solid rgba(255,255,255,0.12)',
                  borderRadius: 8, padding: '8px 32px 8px 12px',
                  color: '#e4ecfa', fontSize: '0.875rem', outline: 'none',
                }}
                onFocus={(e) => (e.target.style.borderColor = '#0ea5e9')}
                onBlur={(e) => (e.target.style.borderColor = 'rgba(255,255,255,0.12)')}
              />
              {search && (
                <button
                  onClick={() => setSearch('')}
                  style={{
                    position: 'absolute', right: 8, top: '50%', transform: 'translateY(-50%)',
                    background: 'none', border: 'none', color: 'rgba(148,163,184,0.7)',
                    cursor: 'pointer', fontSize: 14, lineHeight: 1,
                  }}
                >
                  ×
                </button>
              )}
            </div>

            {/* Filter chips */}
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {FILTER_OPTS.map((opt) => {
                const c = CHIP_COLORS[opt]
                const isActive = chip === opt
                return (
                  <button
                    key={opt}
                    onClick={() => setChip(opt)}
                    style={{
                      padding: '4px 14px', borderRadius: 20, fontSize: '0.78rem',
                      fontWeight: 600, cursor: 'pointer', transition: 'all 0.15s',
                      background: isActive ? c.active : 'transparent',
                      border: `1px solid ${c.border}`,
                      color: isActive ? '#fff' : c.text,
                    }}
                  >
                    {opt === 'All' ? 'All' : `${opt} Risk`}
                  </button>
                )
              })}
            </div>

            {/* Count line */}
            {!loading && (
              <div style={{ fontSize: '0.75rem', color: 'rgba(148,163,184,0.6)' }}>
                Showing {filtered.length} of {patients.length} patient{patients.length !== 1 ? 's' : ''}
              </div>
            )}
          </div>

          {/* Sticky column headers */}
          <div className="table-header-row" style={{ marginTop: 8 }}>
            <span className="table-col-label">Patient</span>
            <span className="table-col-label">Risk</span>
            <span className="table-col-label" style={{ textAlign: 'center' }}>Score</span>
            <span className="table-col-label">Age</span>
            <span className="table-col-label">Diagnosis</span>
            <span className="table-col-label">Outcome</span>
            <span className="table-col-label">Added</span>
            <span />
          </div>

          <div className="table-body">
            {loading ? (
              <SkeletonRows />
            ) : filtered.length === 0 ? (
              <div className="empty-state" style={{ textAlign: 'center', padding: '32px 0' }}>
                {patients.length === 0
                  ? 'No patients yet — use "New Patient" to add one.'
                  : (
                    <span>
                      <span style={{ display: 'block', fontSize: '1.5rem', marginBottom: 8 }}>🔍</span>
                      No patients match your search
                    </span>
                  )
                }
              </div>
            ) : (
              <motion.div
                variants={prefersReducedMotion ? undefined : listVariants}
                initial={prefersReducedMotion ? false : 'hidden'}
                animate="show"
              >
                {filtered.map((p) => {
                  const pct        = Math.round((p.risk_probability || 0) * 100)
                  const isHl       = p.id === highlightId
                  const scoreClass = ScoreClass(p.risk_level)

                  return (
                    <motion.div
                      key={p.id}
                      ref={isHl ? highlightRef : null}
                      className={`patient-row ${isHl ? 'highlighted' : ''}`}
                      onClick={() => setSelected(p)}
                      variants={prefersReducedMotion ? undefined : itemVariants}
                    >
                      <div style={{ minWidth: 0 }}>
                        <div className="row-name">{p.name}</div>
                      </div>

                      <RiskBadge level={p.risk_level} />

                      <span className={`row-score ${scoreClass}`} style={{ textAlign: 'center' }}>
                        {pct}%
                      </span>

                      <span className="row-secondary">{p.age}y</span>

                      <span className="row-diag">
                        {p.input_features?.diagnosis_code || '—'}
                      </span>

                      <OutcomeIndicator outcome={p.outcome} />

                      <div>
                        <div className="row-time">{formatDate(p.created_at)}</div>
                        <div className="row-secondary">{formatTime(p.created_at)}</div>
                      </div>

                      <span className="row-arrow">
                        <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <path d="M3 8h10M9 4l4 4-4 4" />
                        </svg>
                      </span>
                    </motion.div>
                  )
                })}
              </motion.div>
            )}
          </div>
        </div>

        {/* RIGHT — Stats + donut + outcome */}
        <div className="right-col">
          <div className="stats-grid">
            <StatCard label="Total"     value={patients.length}                                         variant="total"  index={0} />
            <StatCard label="High Risk" value={patients.filter((p) => p.risk_level === 'High').length}  variant="high"   index={1} />
            <StatCard label="Medium"    value={patients.filter((p) => p.risk_level === 'Medium').length} variant="medium" index={2} />
            <StatCard label="Low Risk"  value={patients.filter((p) => p.risk_level === 'Low').length}   variant="low"    index={3} />
          </div>

          {!loading && <DonutChart patients={patients} />}

          <div className="card outcome-track-card">
            <div className="section-title">Outcome Tracking</div>
            <div className="outcome-row">
              <span>With outcome</span>
              <span>{patients.filter((p) => p.outcome).length}</span>
            </div>
            <div className="outcome-row">
              <span>Pending</span>
              <span>{patients.filter((p) => !p.outcome).length}</span>
            </div>
            <div className="outcome-row">
              <span>Readmitted</span>
              <span style={{ color: 'var(--high)' }}>
                {patients.filter((p) => p.outcome === 'Y').length}
              </span>
            </div>
            <div className="outcome-row">
              <span>Recovered</span>
              <span style={{ color: 'var(--low)' }}>
                {patients.filter((p) => p.outcome === 'N').length}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Side panel */}
      <AnimatePresence>
        {selected && (
          <PatientCard
            patient={selected}
            onClose={() => setSelected(null)}
            onOutcomeSaved={handleOutcomeSaved}
          />
        )}
      </AnimatePresence>
    </div>
  )
}

import { useEffect, useRef, useState } from 'react'

function SvgLineChart({ series, height = 180, yLabel = '' }) {
  const width = 560
  const pad = 28
  const allVals = series.flatMap((s) => s.data)
  const minY = allVals.length ? Math.min(...allVals, 0) : 0
  const maxY = allVals.length ? Math.max(...allVals, 0.01) : 1
  const spanY = maxY - minY || 1

  const toPath = (data) => {
    if (!data.length) return ''
    return data
      .map((v, i) => {
        const x = pad + (i / Math.max(1, data.length - 1)) * (width - 2 * pad)
        const y = height - pad - ((v - minY) / spanY) * (height - 2 * pad)
        return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`
      })
      .join(' ')
  }

  return (
    <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', background: '#0b0e14', borderRadius: 8 }}>
      <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="#2a313c" />
      <line x1={pad} y1={pad} x2={pad} y2={height - pad} stroke="#2a313c" />
      <text x={6} y={pad + 4} fill="#8b949e" fontSize="10">{maxY.toFixed(2)}</text>
      <text x={6} y={height - pad} fill="#8b949e" fontSize="10">{minY.toFixed(2)}</text>
      {yLabel && <text x={pad + 6} y={16} fill="#8b949e" fontSize="11">{yLabel}</text>}
      {series.map((s, idx) => (
        <path key={idx} d={toPath(s.data)} fill="none" stroke={s.color} strokeWidth="2" />
      ))}
    </svg>
  )
}

export default function App() {
  const [runMode, setRunMode] = useState('simulation')
  const [permMic, setPermMic] = useState(false)
  const [permCam, setPermCam] = useState(false)
  const [devices, setDevices] = useState({ audio: [], audio_out: [], cameras: [] })

  const [enableMic, setEnableMic] = useState(true)
  const [enableCam, setEnableCam] = useState(true)
  const [selectedMic, setSelectedMic] = useState('')
  const [selectedOut, setSelectedOut] = useState('')
  const [selectedCam, setSelectedCam] = useState('Camera 0')
  const [durationSec, setDurationSec] = useState(0.5)
  const [micGain, setMicGain] = useState(1.0)
  const [playTone, setPlayTone] = useState(false)
  const [speakerGain, setSpeakerGain] = useState(1.0)

  const [minFreq, setMinFreq] = useState(50)
  const [maxFreq, setMaxFreq] = useState(500)
  const [maxAmp, setMaxAmp] = useState(0.85)
  const [maxCurrent, setMaxCurrent] = useState(1.5)
  const [maxTemp, setMaxTemp] = useState(60)

  const [numTicks, setNumTicks] = useState(5)
  const [continuousRt, setContinuousRt] = useState(false)
  const [seed, setSeed] = useState(42)
  const [targetCurrent, setTargetCurrent] = useState(0.5)
  const [simTemp, setSimTemp] = useState(25)
  const [humanOverride, setHumanOverride] = useState(false)

  const [tab, setTab] = useState('live')
  const [showDetails, setShowDetails] = useState(false)
  const [state, setState] = useState(null)
  const [rtActive, setRtActive] = useState(false)
  const [busy, setBusy] = useState(false)
  const [activeStep, setActiveStep] = useState(0)
  const [faultMsg, setFaultMsg] = useState('')
  const rtRemaining = useRef(0)

  const micSim = runMode === 'simulation' || !permMic
  const camSim = runMode === 'simulation' || !permCam

  const parseId = (label) => {
    const part = String(label || '').split(':')[0]
    const n = parseInt(part, 10)
    return Number.isNaN(n) ? null : n
  }
  const parseCamIdx = (label) => {
    const n = parseInt(String(label || '').replace('Camera', '').trim(), 10)
    return Number.isNaN(n) ? 0 : n
  }

  const refreshDevices = async () => {
    const res = await fetch('/api/devices')
    const data = await res.json()
    setDevices(data)
    if (data.audio?.length && !selectedMic) setSelectedMic(data.audio[0])
    if (data.audio_out?.length && !selectedOut) setSelectedOut(data.audio_out[0])
    if (data.cameras?.length && !selectedCam) setSelectedCam(data.cameras[0])
  }

  const fetchState = async () => {
    const res = await fetch('/api/state')
    setState(await res.json())
  }

  useEffect(() => {
    if (!busy && !rtActive) {
      if ((state?.tick_count ?? 0) > 0) setActiveStep(9)
      return
    }
    setActiveStep(1)
    const id = setInterval(() => {
      setActiveStep((prev) => (prev >= 9 ? 1 : prev + 1))
    }, 180)
    return () => clearInterval(id)
  }, [busy, rtActive])

  useEffect(() => {
    refreshDevices()
    fetchState()
  }, [])

  const buildPayload = (ticks) => ({
    num_ticks: ticks,
    seed: Number(seed),
    min_freq_hz: Number(minFreq),
    max_freq_hz: Number(maxFreq),
    max_amp: Number(maxAmp),
    max_current_a: Number(maxCurrent),
    max_temp_c: Number(maxTemp),
    target_current_a: Number(targetCurrent),
    sim_temp_c: Number(simTemp),
    human_override: humanOverride,
    enable_mic: enableMic,
    enable_camera: enableCam,
    mic_simulated: micSim,
    camera_simulated: camSim,
    device_id: parseId(selectedMic),
    device_name: selectedMic || 'Realtek',
    output_device_id: parseId(selectedOut),
    duration_sec: Number(durationSec),
    mic_gain: Number(micGain),
    play_audio_out: playTone,
    speaker_gain: Number(speakerGain),
    camera_index: parseCamIdx(selectedCam),
  })

  const runBatch = async () => {
    setBusy(true)
    try {
      const res = await fetch('/api/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(buildPayload(Number(numTicks))),
      })
      setState(await res.json())
    } finally {
      setBusy(false)
    }
  }

  const stopDevices = async () => {
    setRtActive(false)
    const res = await fetch('/api/stop', { method: 'POST' })
    setState(await res.json())
  }

  const resetEngine = async () => {
    setRtActive(false)
    const res = await fetch('/api/reset', { method: 'POST' })
    setState(await res.json())
  }

  const clearHistory = async () => {
    setRtActive(false)
    const res = await fetch('/api/clear', { method: 'POST' })
    setState(await res.json())
  }

  const triggerFault = async (kind) => {
    const res = await fetch(`/api/fault/${kind}`, { method: 'POST' })
    const data = await res.json()
    setFaultMsg(data.message)
  }

  useEffect(() => {
    if (!rtActive) return
    let cancelled = false
    const stepLoop = async () => {
      const res = await fetch('/api/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(buildPayload(1)),
      })
      const next = await res.json()
      if (cancelled) return
      setState(next)
      rtRemaining.current -= 1
      if (next.system_state !== 'RUNNING' || (!continuousRt && rtRemaining.current <= 0)) {
        await stopDevices()
      } else {
        setTimeout(stepLoop, 150)
      }
    }
    stepLoop()
    return () => { cancelled = true }
  }, [rtActive])

  const history = state?.history || []
  const latest = history[history.length - 1] || {}

  const downloadJson = () => {
    const blob = new Blob([state?.telemetry_json || '[]'], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'infinity_telemetry.json'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <h3>1. Mic & Camera Selection</h3>
        <button className="btn" onClick={refreshDevices}>🔄 Refresh Audio & Camera</button>

        <label className="check">
          <input type="checkbox" checked={enableMic} onChange={(e) => setEnableMic(e.target.checked)} />
          Enable Microphone ({micSim ? 'Simulated' : 'Live'})
        </label>
        <div className="field">
          <span>Select Microphone</span>
          <select value={selectedMic} onChange={(e) => setSelectedMic(e.target.value)} disabled={micSim}>
            {(devices.audio || []).map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="field">
          <span>Mic Capture Duration (s): {durationSec}</span>
          <input type="range" min="0.2" max="3.0" step="0.1" value={durationSec} onChange={(e) => setDurationSec(e.target.value)} disabled={micSim} />
        </div>
        <div className="field">
          <span>Mic Calibration Gain</span>
          <input type="number" step="5" min="0.1" max="500" value={micGain} onChange={(e) => setMicGain(e.target.value)} disabled={micSim} />
        </div>
        <label className="check">
          <input type="checkbox" checked={playTone} onChange={(e) => setPlayTone(e.target.checked)} disabled={micSim} />
          🔊 Play Synthesized Tone on Speaker
        </label>
        <div className="field">
          <span>Select Speaker Output</span>
          <select value={selectedOut} onChange={(e) => setSelectedOut(e.target.value)} disabled={micSim || !playTone}>
            {(devices.audio_out || []).map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>

        <label className="check">
          <input type="checkbox" checked={enableCam} onChange={(e) => setEnableCam(e.target.checked)} />
          Enable Camera ({camSim ? 'Simulated' : 'Live'})
        </label>
        <div className="field">
          <span>Select Camera</span>
          <select value={selectedCam} onChange={(e) => setSelectedCam(e.target.value)} disabled={camSim}>
            {(devices.cameras || ['Camera 0']).map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>

        <h3>2. Safety Envelope</h3>
        <div className="field"><span>Min Freq (Hz)</span><input type="number" value={minFreq} onChange={(e) => setMinFreq(e.target.value)} /></div>
        <div className="field"><span>Max Freq (Hz)</span><input type="number" value={maxFreq} onChange={(e) => setMaxFreq(e.target.value)} /></div>
        <div className="field"><span>Max Amplitude: {maxAmp}</span><input type="range" min="0.1" max="1" step="0.05" value={maxAmp} onChange={(e) => setMaxAmp(e.target.value)} /></div>
        <div className="field"><span>Max Current (A): {maxCurrent}</span><input type="range" min="0.5" max="3" step="0.1" value={maxCurrent} onChange={(e) => setMaxCurrent(e.target.value)} /></div>
        <div className="field"><span>Max Temp (°C): {maxTemp}</span><input type="range" min="30" max="80" step="1" value={maxTemp} onChange={(e) => setMaxTemp(e.target.value)} /></div>

        <h3>3. Loop & Driver Controls</h3>
        <div className="field"><span>Ticks per Batch: {numTicks}</span><input type="range" min="1" max="20" step="1" value={numTicks} onChange={(e) => setNumTicks(e.target.value)} /></div>
        <label className="check"><input type="checkbox" checked={continuousRt} onChange={(e) => setContinuousRt(e.target.checked)} /> Continuous Real-Time (No Limit)</label>
        <div className="field"><span>Genesis Seed</span><input type="number" value={seed} onChange={(e) => setSeed(e.target.value)} /></div>
        <div className="field"><span>Simulated Driver Current (A): {targetCurrent}</span><input type="range" min="0" max="2" step="0.1" value={targetCurrent} onChange={(e) => setTargetCurrent(e.target.value)} /></div>
        <div className="field"><span>Simulated Temp (°C): {simTemp}</span><input type="range" min="20" max="75" step="1" value={simTemp} onChange={(e) => setSimTemp(e.target.value)} /></div>
        <label className="check"><input type="checkbox" checked={humanOverride} onChange={(e) => setHumanOverride(e.target.checked)} /> Human Override (E-Stop)</label>
      </aside>

      <main className="main">
        <div className="header">
          <div>
            <h1>INFINITY A.I. // QUANTUM ORB CONSOLE</h1>
            <p>Closed-Loop Physical AI Testbed | No Direct AI-to-Hardware Link | EM Output: SIMULATED</p>
          </div>
          <div className={`orb-pill ${state?.orb_status === 'SUSTAINED ORB' ? 'active' : ''}`}>
            {state?.orb_status === 'SUSTAINED ORB' ? '◉ SUSTAINED ORB ACTIVE' : '○ ORB INACTIVE'}
          </div>
        </div>

        {/* Live 9-Step Architecture Pipeline */}
        <div className="pipeline">
          {[
            { idx: 1, n: 'STEP 1', t: 'Tick Engine', v: `${state?.system_state || 'RUNNING'} (#${state?.tick_count ?? 0})`, ok: state?.system_state === 'RUNNING' },
            { idx: 2, n: 'STEP 2', t: 'Sensors', v: `Mic:${state?.mic_status || 'IDLE'} Cam:${state?.cam_status || 'IDLE'}`, ok: (state?.tick_count ?? 0) > 0 },
            { idx: 3, n: 'STEP 3', t: 'CartesianDB', v: `${state?.db_records?.length ?? 0} records`, ok: (state?.db_records?.length ?? 0) > 0 },
            { idx: 4, n: 'STEP 4', t: 'Genesis', v: '5 candidates', ok: (state?.tick_count ?? 0) > 0 },
            { idx: 5, n: 'STEP 5', t: 'SafetyCheck', v: state?.safety_status || 'READY', ok: state?.safety_status === 'PASSED', warn: String(state?.safety_status || '').includes('QUARANTIN') },
            { idx: 6, n: 'STEP 6', t: 'InfinityAI', v: latest.freq_hz ? `${latest.freq_hz} Hz` : '1 Token', ok: Boolean(latest.freq_hz) },
            { idx: 7, n: 'STEP 7', t: 'Synthesizer', v: latest.freq_hz ? '48 kHz / 50ms' : 'Idle', ok: Boolean(latest.freq_hz) },
            { idx: 8, n: 'STEP 8', t: 'EM Driver', v: `${(latest.current_a ?? 0.5).toFixed(2)} A (Sim)`, ok: Boolean(latest.freq_hz) },
            { idx: 9, n: 'STEP 9', t: 'Telemetry', v: `Coh ${(latest.coherence ?? 0).toFixed(2)} | Drift ${((latest.drift ?? 0) * 100).toFixed(0)}%`, ok: latest.orb_met },
          ].map((s) => {
            const isRunning = (busy || rtActive) && activeStep === s.idx
            const cls = s.warn ? 'warn' : isRunning ? 'active' : s.ok ? 'ok' : ''
            return (
              <div key={s.n} className={`step-node ${cls}`}>
                <div className="step-num">{s.n} {isRunning ? '● LIVE' : ''}</div>
                <div className="step-title">{s.t}</div>
                <div className="step-val" title={s.v}>{s.v}</div>
              </div>
            )
          })}
        </div>

        {/* Final Output Strip */}
        <div className={`final-output-bar ${state?.orb_status === 'SUSTAINED ORB' ? '' : 'inactive'}`}>
          <div>
            <b>Final Output {latest.tick ? `(Tick #${latest.tick})` : ''}:</b>{' '}
            {latest.tick ? (
              <>
                Picked <code>{latest.freq_hz} Hz</code> (amp <code>{latest.amp}</code>) →{' '}
                Coherence <b>{(latest.coherence ?? 0).toFixed(3)}</b> (Target ≥ 0.70) |{' '}
                Drift <b>{((latest.drift ?? 0) * 100).toFixed(2)}%</b> (Target &lt; 5%)
              </>
            ) : (
              <span style={{ color: '#8b949e' }}>Click Run Batch or Start Real-Time Loop to generate final output.</span>
            )}
          </div>
          <div>
            <b>Orb:</b> <span style={{ color: state?.orb_status === 'SUSTAINED ORB' ? '#10b981' : '#f59e0b', fontWeight: 700 }}>{state?.orb_status || 'INACTIVE'}</span>
          </div>
        </div>

        <div className="row">
          <button
            className={`btn ${runMode === 'simulation' ? 'primary' : ''}`}
            onClick={() => { setRunMode('simulation'); setPermMic(false); setPermCam(false); stopDevices() }}
          >
            🧪 Simulation Mode
          </button>
          <button
            className={`btn ${runMode === 'hardware' ? 'primary' : ''}`}
            onClick={() => { setRunMode('hardware'); setRtActive(false) }}
          >
            🔌 Hardware Mode (Mic & Camera)
          </button>
          <span className="banner">Active Mode: <b>{runMode.toUpperCase()}</b> | EM Actuation: <b>Simulated</b></span>
        </div>

        {runMode === 'hardware' && (
          <div className="card">
            <div style={{ fontSize: 13, marginBottom: 8 }}><b>Hardware Permissions (Category-wise)</b> — If OFF, that sensor automatically simulates:</div>
            <div className="perm-grid">
              <div>
                <label className="check"><input type="checkbox" checked={permMic} onChange={(e) => setPermMic(e.target.checked)} /> 🎙️ Allow Microphone (Live Hardware)</label>
                <div style={{ fontSize: 12, color: permMic ? '#10b981' : '#8b949e', marginTop: 4 }}>{permMic ? '✅ Live Microphone' : '🧪 OFF → Simulating Microphone'}</div>
              </div>
              <div>
                <label className="check"><input type="checkbox" checked={permCam} onChange={(e) => setPermCam(e.target.checked)} /> 📷 Allow Camera (Live Hardware)</label>
                <div style={{ fontSize: 12, color: permCam ? '#10b981' : '#8b949e', marginTop: 4 }}>{permCam ? '✅ Live Camera' : '🧪 OFF → Simulating Camera'}</div>
              </div>
            </div>
          </div>
        )}

        <div className="row">
          <button className="btn primary" disabled={busy || rtActive} onClick={runBatch}>▶ Run Batch</button>
          {!rtActive ? (
            <button className="btn blue" disabled={busy} onClick={() => { rtRemaining.current = Number(numTicks); setRtActive(true) }}>🔴 Start Real-Time Loop</button>
          ) : (
            <button className="btn" onClick={stopDevices}>⏹ Stop & Release Devices</button>
          )}
          <button className="btn" onClick={resetEngine}>🔄 Reset Engine</button>
          <button className="btn" onClick={clearHistory}>🗑 Clear History</button>
        </div>

        <div className="tabs">
          <button className={`tab ${tab === 'live' ? 'active' : ''}`} onClick={() => setTab('live')}>📷🎙️ Live Camera & Mic + Waveforms</button>
          <button className={`tab ${tab === 'history' ? 'active' : ''}`} onClick={() => setTab('history')}>📈 Coherence, Drift & Frequency</button>
          <button className={`tab ${tab === 'db' ? 'active' : ''}`} onClick={() => setTab('db')}>🗄️ Cartesian DB & Logs</button>
          <button className={`tab ${tab === 'fault' ? 'active' : ''}`} onClick={() => setTab('fault')}>🛡️ Fault Injection</button>
        </div>

        {tab === 'live' && (
          <div className="two-col">
            <div className="card">
              <h3>Camera Live Preview</h3>
              {state?.last_frame_b64 ? (
                <img className="cam-img" src={`data:image/jpeg;base64,${state.last_frame_b64}`} alt="Live Camera" />
              ) : (
                <p style={{ color: '#8b949e', fontSize: 13 }}>Enable Allow Camera (Live Hardware) in Hardware Mode to view live webcam frames.</p>
              )}
            </div>
            <div className="card">
              <h3>Microphone Live Waveform {latest.tick ? `(Tick ${latest.tick} — Picked: ${latest.freq_hz} Hz)` : ''}</h3>
              {state?.last_observed?.length ? (
                <SvgLineChart
                  series={[
                    { data: state.last_wave, color: '#f59e0b' },
                    { data: state.last_observed, color: '#3b82f6' },
                  ]}
                  yLabel="Orange: Intended | Blue: Mic"
                />
              ) : (
                <p style={{ color: '#8b949e', fontSize: 13 }}>Click Run Batch or Start Real-Time Loop to view waveforms.</p>
              )}
            </div>
          </div>
        )}

        {tab === 'history' && (
          <>
            <div className="card">
              <h3>Picked Frequency (Orange) vs. Mic Heard (Blue) per Cycle (Hz)</h3>
              <SvgLineChart
                series={[
                  { data: history.map((h) => h.freq_hz), color: '#f59e0b' },
                  { data: history.map((h) => h.mic_heard_hz), color: '#3b82f6' },
                ]}
              />
            </div>
            <div className="two-col">
              <div className="card">
                <h3>Coherence per Tick (Target ≥ 0.70)</h3>
                <SvgLineChart series={[{ data: history.map((h) => h.coherence), color: '#10b981' }]} />
              </div>
              <div className="card">
                <h3>Drift per Tick (Target &lt; 0.05)</h3>
                <SvgLineChart series={[{ data: history.map((h) => h.drift), color: '#ef4444' }]} />
              </div>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Tick</th><th>Mic</th><th>Cam</th><th>Picked Hz</th><th>Mic Hz</th><th>Amp</th><th>RMS</th><th>Coherence</th><th>Drift</th><th>Orb Met</th>
                  </tr>
                </thead>
                <tbody>
                  {history.map((h) => (
                    <tr key={h.tick}>
                      <td>{h.tick}</td><td>{h.mic_mode}</td><td>{h.cam_mode}</td><td>{h.freq_hz}</td><td>{h.mic_heard_hz}</td>
                      <td>{h.amp}</td><td>{h.mic_rms}</td><td>{h.coherence}</td><td>{h.drift}</td><td>{h.orb_met ? '✅' : '❌'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {tab === 'db' && (
          <div className="two-col">
            <div className="card">
              <h3>CartesianDB Records ({state?.db_records?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>N</th><th>x</th><th>y</th><th>z</th><th>P</th><th>J</th><th>K</th><th>S</th><th>α</th><th>β</th><th>Label</th><th>Tick</th></tr>
                  </thead>
                  <tbody>
                    {(state?.db_records || []).map((r, i) => (
                      <tr key={i}>
                        <td>{r.N}</td><td>{r.x}</td><td>{r.y}</td><td>{r.z}</td><td>{r.P}</td><td>{r.J}</td>
                        <td>{r.K}</td><td>{r.S}</td><td>{r.alpha_deg}</td><td>{r.beta_deg}</td><td>{r.pattern_label}</td><td>{r.tick}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <button className="btn" style={{ marginTop: 10 }} onClick={downloadJson}>Download Telemetry JSON</button>
            </div>
            <div className="card">
              <h3>Engine Events ({state?.events?.length || 0})</h3>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Tick</th><th>Kind</th><th>Data</th></tr></thead>
                  <tbody>
                    {(state?.events || []).map((ev, i) => (
                      <tr key={i}><td>{ev.tick}</td><td>{ev.kind}</td><td><code>{JSON.stringify(ev.data)}</code></td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === 'fault' && (
          <div className="card">
            <h3>Fault Injection Sandbox (Section 8.3)</h3>
            <div className="row">
              <button className="btn" onClick={() => triggerFault('nyquist')}>Nyquist Violation (25 kHz)</button>
              <button className="btn" onClick={() => triggerFault('amplitude')}>Amplitude &gt; Max (1.0)</button>
              <button className="btn" onClick={() => triggerFault('current')}>Current &gt; 1.5 A (2.0 A)</button>
              <button className="btn" onClick={() => triggerFault('thermal')}>Thermal &gt; 60 °C (65 °C)</button>
            </div>
            {faultMsg && <div className="fault-box">{faultMsg}</div>}
          </div>
        )}

        {/* Collapsible Details Dropdown */}
        <div>
          <button className="details-toggle" onClick={() => setShowDetails((v) => !v)}>
            <span>{showDetails ? '▾' : '▸'} Detailed Telemetry &amp; System Metrics</span>
            <span className="details-summary">
              State: {state?.system_state || 'RUNNING'} | Tick: {state?.tick_count ?? 0} | Coh: {(latest.coherence ?? 0).toFixed(3)} | Drift: {((latest.drift ?? 0) * 100).toFixed(1)}%
            </span>
          </button>

          {showDetails && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 10 }}>
              <div className="kpi-grid">
                <div className="kpi"><div className="label">System State</div><div className="val">{state?.system_state || 'RUNNING'}</div></div>
                <div className="kpi"><div className="label">Tick Count</div><div className="val">{state?.tick_count ?? 0}</div></div>
                <div className="kpi"><div className="label">Safety Status</div><div className="val">{state?.safety_status || 'READY'}</div></div>
                <div className="kpi"><div className="label">Coherence</div><div className="val">{(latest.coherence ?? 0).toFixed(3)}</div><div className="sub">Mean {(state?.mean_coherence ?? 0).toFixed(3)}</div></div>
                <div className="kpi"><div className="label">Drift</div><div className="val">{((latest.drift ?? 0) * 100).toFixed(2)}%</div><div className="sub">Mean {((state?.mean_drift ?? 0) * 100).toFixed(2)}%</div></div>
                <div className="kpi"><div className="label">Orb Status</div><div className="val">{state?.orb_status || 'INACTIVE'}</div></div>
                <div className="kpi"><div className="label">Camera Status</div><div className="val">{state?.cam_status || 'IDLE'}</div></div>
                <div className="kpi"><div className="label">Microphone Status</div><div className="val">{state?.mic_status || 'IDLE'}</div></div>
                <div className="kpi"><div className="label">Frame Rate (FPS)</div><div className="val">{(latest.cam_fps ?? 0).toFixed(1)}</div></div>
                <div className="kpi"><div className="label">Motion Level</div><div className="val">{(latest.motion ?? 0).toFixed(4)}</div></div>
                <div className="kpi"><div className="label">Mic Volume (Peak)</div><div className="val">{(latest.mic_vol ?? 0).toFixed(4)}</div></div>
                <div className="kpi"><div className="label">Generated Freq</div><div className="val">{(latest.freq_hz ?? 0).toFixed(2)} Hz</div></div>
              </div>
              {state?.last_pattern && (
                <div className="banner">
                  <b>Selected Pattern (InfinityAI Action Token):</b> <code>{state.last_pattern}</code> | <b>EM Output:</b> Simulated ({(latest.current_a ?? 0.5).toFixed(2)} A)
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}

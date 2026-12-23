"""Infinity a.i. — Project Infinity: Quantum Orb (Futuristic Streamlit Dashboard)."""
import io
import time
from datetime import datetime
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

from infinity_ai.core.engine import Engine, State
from infinity_ai.db.schema import CartesianDB, CartesianRecord
from infinity_ai.patterns.models import SafetyEnvelope, OscillationParams
from infinity_ai.patterns.genesis import GenesisEngine
from infinity_ai.intelligence.mathematical_engine import MathematicalEngine
from infinity_ai.intelligence.safety_check import SafetyCheck
from infinity_ai.intelligence.infinity_ai import InfinityAI
from infinity_ai.signal.synthesizer import synthesize
from infinity_ai.hardware.em_driver import CalibratedEMDriver
from infinity_ai.hardware.sensors import SensorConfig, SensorInterface, scan_hardware_devices
from infinity_ai.telemetry.metrics import compute_coherence, compute_drift
from infinity_ai.telemetry.logger import TelemetryLogger
from browser_capture import (
    WEBRTC_AVAILABLE,
    WEBRTC_ERROR,
    decode_camera_bytes,
    parse_wav_bytes,
    start_browser_webrtc,
)
from orb_engine import (
    CosmicLibrary,
    InfinityAISafety,
    Pattern as OrbPattern,
    SafetyEnvelope as OrbSafetyEnvelope,
    TransducerBridge,
)

st.set_page_config(page_title="Infinity a.i. — Quantum Orb", layout="wide")

CUSTOM_CSS = """
<style>
.stApp {
    background: radial-gradient(circle at 15% 10%, rgba(0, 212, 255, 0.10), transparent 35%),
                radial-gradient(circle at 85% 15%, rgba(139, 92, 246, 0.14), transparent 40%),
                #060b18;
    color: #e2e8f0;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #091128 0%, #060b18 100%);
    border-right: 1px solid rgba(56, 189, 248, 0.22);
}
.glass-card,
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(13, 21, 42, 0.72) !important;
    border: 1px solid rgba(56, 189, 248, 0.35) !important;
    border-radius: 14px !important;
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.08);
    overflow: visible !important;
}
[data-testid="stImage"] img {
    max-height: 295px !important;
    width: 100% !important;
    object-fit: contain !important;
    border-radius: 8px;
}
.kpi-card {
    background: rgba(13, 21, 42, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 12px;
    padding: 12px 14px;
    min-height: 92px;
}
.kpi-label { font-size: 12px; color: #94a3b8; font-weight: 600; }
.kpi-val { font-size: 24px; font-weight: 800; color: #ffffff; margin-top: 2px; }
.kpi-sub { font-size: 11px; color: #38bdf8; margin-top: 2px; }
.pipe-outer {
    width: 100%;
    box-sizing: border-box;
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 16px;
    padding: 14px 10px 12px 10px;
    margin: 12px 0 16px 0;
    background: rgba(9, 15, 32, 0.65);
    position: relative;
    overflow: hidden;
}
.pipe-header {
    text-align: center;
    margin-bottom: 12px;
}
.pipe-header span {
    display: inline-block;
    padding: 5px 18px;
    border-radius: 999px;
    background: linear-gradient(90deg, #4338ca, #7c3aed);
    color: #ffffff;
    font-weight: 700;
    font-size: 13px;
    box-shadow: 0 0 14px rgba(124, 58, 237, 0.5);
}
.pipe-wrap {
    display: flex;
    align-items: stretch;
    justify-content: space-between;
    gap: 4px;
    width: 100%;
    box-sizing: border-box;
}
.pipe-arrow {
    color: #7dd3fc;
    font-size: 12px;
    font-weight: 800;
    flex: 0 0 auto;
    display: flex;
    align-items: center;
}
.pipe-step {
    flex: 1 1 0;
    min-width: 0;
    height: 195px;
    box-sizing: border-box;
    border-radius: 12px;
    padding: 12px 4px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    text-align: center;
    color: #0b1120;
    font-weight: 700;
    font-size: 11px;
    overflow: hidden;
    box-shadow: 0 6px 18px rgba(0,0,0,0.4);
}
.pipe-num {
    display: inline-block;
    width: 24px; height: 24px; line-height: 24px;
    border-radius: 50%;
    background: rgba(15, 23, 42, 0.88);
    color: #fff;
    font-size: 12px;
    flex-shrink: 0;
}
.pipe-icon { font-size: 22px; line-height: 1.1; }
.pipe-img {
    width: 44px;
    height: 44px;
    border-radius: 9px;
    object-fit: cover;
    flex-shrink: 0;
    border: 2px solid rgba(15, 23, 42, 0.75);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
}
.pipe-title {
    font-size: 11px;
    line-height: 1.2;
    font-weight: 800;
    word-break: break-word;
    overflow-wrap: break-word;
    max-width: 100%;
}
.pipe-badge {
    width: 100%;
    max-width: 100%;
    box-sizing: border-box;
    background: rgba(15, 23, 42, 0.86);
    color: #34d399;
    border-radius: 7px;
    padding: 3px 4px;
    font-size: 9px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.status-pill {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid #10b981;
    color: #6ee7b7;
}
.status-pill.warn {
    background: rgba(244, 63, 94, 0.16);
    border-color: #f43f5e;
    color: #fda4af;
}
.orb-footer {
    margin-top: 18px;
    padding: 12px;
    border-radius: 12px;
    text-align: center;
    background: radial-gradient(circle, rgba(56,189,248,0.22), rgba(13,21,42,0.8));
    border: 1px solid rgba(56, 189, 248, 0.3);
    font-size: 11px;
    letter-spacing: 0.08em;
    color: #7dd3fc;
}
</style>
"""


def init_state():
    defaults = {
        "nav_page": "Dashboard",
        "run_mode": "simulation",
        "realtime_active": False,
        "rt_ticks_remaining": 0,
        "perm_mic": False,
        "perm_camera": False,
        "history": [],
        "last_candidates": [],
        "sensor_suite_log": {},
        "sensor_context": None,
        "safety_status": "PASSED",
        "last_pattern": None,
        "cam_status": "IDLE",
        "mic_status": "IDLE",
        "last_wave": None,
        "last_observed": None,
        "last_frame": None,
        "last_sr": 48000,
        "scanned_hw": None,
        "last_temp_c": 25.0,
        "last_current_a": 0.50,
        "last_orb_class": "IDLE",
        "last_orb_resonance": 0.0,
        "last_wav_bytes": None,
        "last_wav_info": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    if "db" not in st.session_state:
        st.session_state.db = CartesianDB()
    if "logger" not in st.session_state:
        st.session_state.logger = TelemetryLogger()
    if "engine" not in st.session_state:
        st.session_state.engine = Engine()
        st.session_state.engine.state = State.RUNNING
    if "sensors" not in st.session_state:
        st.session_state.sensors = SensorInterface(simulated=True)
    if "cosmic_lib" not in st.session_state:
        st.session_state.cosmic_lib = CosmicLibrary()
    if "orb_safety" not in st.session_state:
        st.session_state.orb_safety = InfinityAISafety()
    if "orb_bridge" not in st.session_state:
        st.session_state.orb_bridge = TransducerBridge()


def release_devices():
    if "sensors" in st.session_state and st.session_state.sensors is not None:
        st.session_state.sensors.release_hardware()
    st.session_state.cam_status = "STOPPED"
    st.session_state.mic_status = "STOPPED"


def get_scanned_devices():
    if st.session_state.scanned_hw is None:
        st.session_state.scanned_hw = scan_hardware_devices()
    return st.session_state.scanned_hw


def parse_audio_choice(choice: str):
    try:
        idx_str, name = choice.split(":", 1)
        return int(idx_str.strip()), name.strip()
    except Exception:
        return None, choice


def parse_camera_choice(choice: str) -> int:
    try:
        return int(choice.replace("Camera", "").strip())
    except Exception:
        return 0


def execute_single_tick(
    safety: SafetyEnvelope,
    sensor_cfg: SensorConfig,
    genesis: GenesisEngine,
    math_engine: MathematicalEngine,
    infinity_ai: InfinityAI,
    driver: CalibratedEMDriver,
    sensors: SensorInterface,
    target_current: float,
    sim_temp_c: float,
    wav_duration_s: float = 3.0,
    auto_wav_duration: bool = True,
) -> bool:
    engine: Engine = st.session_state.engine
    db: CartesianDB = st.session_state.db
    logger: TelemetryLogger = st.session_state.logger

    if not engine.step():
        st.session_state.safety_status = "HALTED"
        return False

    candidates = genesis.generate_batch(
        safety, n=5, sensor_context=st.session_state.sensor_context
    )
    sc = SafetyCheck()
    best, status = infinity_ai.decide(candidates, safety)

    cand_rows = []
    labels = ["A", "B", "C", "D", "E"]
    for idx, c in enumerate(candidates):
        ok, _ = sc.validate(c, safety)
        cand_rows.append({
            "#": labels[idx] if idx < len(labels) else str(idx + 1),
            "Freq (Hz)": round(c.freq_hz, 1),
            "Amp": round(c.amp, 2),
            "Score": round(math_engine.score(c, safety), 3),
            "Status": "🏆 Selected" if (best is not None and c == best) else ("✅ Safe" if ok else "❌ Blocked"),
        })
    st.session_state.last_candidates = cand_rows

    if best is None:
        engine.quarantine("no_approved_candidates")
        st.session_state.safety_status = "QUARANTINED"
        logger.log("quarantine", {"tick": engine.tick_count, "reason": status})
        return False

    st.session_state.safety_status = "PASSED"
    st.session_state.last_pattern = f"{best.waveform} | {best.freq_hz:.1f} Hz | amp={best.amp:.3f}"

    try:
        wave = synthesize([best], safety)
    except ValueError as e:
        engine.quarantine(str(e))
        st.session_state.safety_status = "QUARANTINED"
        logger.log("quarantine", {"tick": engine.tick_count, "reason": str(e)})
        return False

    try:
        driver.set_current(target_current)
    except (ValueError, RuntimeError) as e:
        engine.quarantine(str(e))
        st.session_state.safety_status = "QUARANTINED"
        logger.log("quarantine", {"tick": engine.tick_count, "reason": str(e)})
        return False

    sensors.config = sensor_cfg
    sensors.simulated = sensor_cfg.mic_simulated
    sensors.device_name = sensor_cfg.device_name
    sensors.hw_sample_rate = sensor_cfg.hw_sample_rate
    sensors.duration_sec = sensor_cfg.duration_sec

    try:
        suite = sensors.read_all(
            wave,
            sr=safety.sample_rate_hz,
            current_a=driver.current_a,
            ambient_temp_c=sim_temp_c,
        )
    except Exception as e:
        engine.quarantine(str(e))
        st.session_state.safety_status = f"SENSOR ERROR"
        logger.log("sensor_error", {"tick": engine.tick_count, "reason": str(e)})
        st.error(f"Sensor Error (Tick {engine.tick_count}): {e}")
        return False

    st.session_state.mic_status = ("SIM" if sensor_cfg.mic_simulated else "LIVE") if sensor_cfg.enable_mic else "OFF"
    st.session_state.cam_status = ("SIM" if sensor_cfg.camera_simulated else "LIVE") if sensor_cfg.enable_camera else "OFF"

    if "mic" in suite:
        observed = suite["mic"].pop("waveform", None)
        coherence = suite["mic"]["coherence"]
        drift = suite["mic"]["drift"]
        rms_val = suite["mic"]["rms"]
        vol_peak = suite["mic"].get("volume_peak", 0.0)
        mic_freq = suite["mic"].get("top_freq_hz", 0.0)
    else:
        observed = wave if sensor_cfg.mic_simulated else np.zeros_like(wave)
        coherence = compute_coherence(wave, observed)
        drift = compute_drift(wave, observed)
        rms_val = float(np.sqrt(np.mean(observed ** 2)))
        vol_peak = float(np.max(np.abs(observed)))
        mic_freq = 0.0

    frame_rgb = None
    brightness = 0.0
    motion_level = 0.0
    cam_fps = 0.0
    if "camera" in suite:
        frame_rgb = suite["camera"].pop("frame_rgb", None)
        brightness = suite["camera"].get("mean_luminance", 0.0)
        motion_level = suite["camera"].get("motion_level", 0.0)
        cam_fps = suite["camera"].get("fps", 0.0)

    st.session_state.sensor_context = {
        "mic_freq_hz": mic_freq,
        "mic_rms": rms_val,
        "brightness": brightness,
        "motion_level": motion_level,
    }

    energy_j = math_engine.estimate_energy_j(best)

    # Feed real/live sensor readings into orb_engine (CosmicLibrary + 3-Class Safety + WAV Bridge)
    cosmic_lib: CosmicLibrary = st.session_state.cosmic_lib
    orb_safety: InfinityAISafety = st.session_state.orb_safety
    orb_bridge: TransducerBridge = st.session_state.orb_bridge
    orb_pat = OrbPattern(
        x=float(brightness),
        y=float(motion_level),
        z=float(rms_val),
        planck_N=4,
        energy_J=max(1e-6, float(energy_j)),
        mass_kg=1.0,
        speed_kmh=float(best.freq_hz),
        alpha_deg=float(mic_freq % 360.0),
        beta_deg=0.0,
        coherence=float(coherence),
        drift=float(drift),
    )
    cosmic_lib._store[orb_pat.key()] = orb_pat
    extrapolated = cosmic_lib.scan_entanglement_index(orb_pat, samples=20)
    orb_res = cosmic_lib._resonance(orb_pat, extrapolated)
    orb_cls = orb_safety.classify(orb_pat, float(best.freq_hz))
    st.session_state.last_orb_class = orb_cls
    st.session_state.last_orb_resonance = round(orb_res, 4)

    if orb_cls == "SAFE":
        if auto_wav_duration:
            coh_clamped = max(0.0, min(1.0, float(coherence)))
            effective_wav_dur = round(max(0.5, min(10.0, float(wav_duration_s) * (0.6 + 0.4 * coh_clamped))), 2)
        else:
            effective_wav_dur = round(max(0.5, min(10.0, float(wav_duration_s))), 2)
        wav_path, wav_samples = orb_bridge.synthesize_wav(
            orb_pat,
            float(best.freq_hz),
            filename="transducer_output.wav",
            duration_s=effective_wav_dur,
            mic_freq_hz=float(mic_freq),
            camera_motion=float(motion_level),
            brightness=float(brightness),
            mic_rms=float(rms_val),
        )
        with open(wav_path, "rb") as wf_bin:
            st.session_state.last_wav_bytes = wf_bin.read()
        wav_rms = float(np.sqrt(np.mean((np.array(wav_samples, dtype=np.float64) / 32767.0) ** 2)))
        eff_step_hz = round(12.5 + max(0.0, min(1.0, float(motion_level) * 4.0)) * 60.0, 1)
        st.session_state.last_wav_info = {
            "freq_hz": round(float(best.freq_hz), 1),
            "mic_freq_hz": round(float(mic_freq), 1),
            "step_hz": eff_step_hz,
            "sr": OrbSafetyEnvelope.sample_rate_hz,
            "duration_s": effective_wav_dur,
            "rms": round(wav_rms, 4),
            "samples": len(wav_samples),
        }
    else:
        st.session_state.last_wav_bytes = None
        st.session_state.last_wav_info = None

    db.insert(CartesianRecord(
        N=4, x=brightness, y=motion_level, z=rms_val, P=1.0,
        J=energy_j, K=1.0, S=best.freq_hz, alpha_deg=0.0, beta_deg=0.0,
        pattern_label="valid" if coherence >= 0.7 else "deviating",
        tick=engine.tick_count,
    ))

    row = {
        "tick": engine.tick_count,
        "mic_mode": suite.get("mic", {}).get("mode", "off"),
        "cam_mode": suite.get("camera", {}).get("mode", "off"),
        "freq_hz": round(best.freq_hz, 2),
        "mic_heard_hz": round(mic_freq, 1),
        "amp": round(best.amp, 4),
        "current_a": round(driver.current_a, 2),
        "temp_c": round(driver.temperature_c, 1),
        "mic_rms": round(rms_val, 4),
        "mic_vol": round(vol_peak, 4),
        "cam_fps": round(cam_fps, 1),
        "motion": round(motion_level, 4),
        "brightness": round(brightness, 3),
        "coherence": round(coherence, 4),
        "drift": round(drift, 4),
        "orb_class": orb_cls,
        "cosmic_res": round(orb_res, 4),
        "orb_met": coherence >= 0.7 and drift < 0.05,
    }
    st.session_state.history.append(row)
    st.session_state.sensor_suite_log = suite
    st.session_state.last_wave = wave
    st.session_state.last_observed = observed
    st.session_state.last_frame = frame_rgb
    st.session_state.last_sr = safety.sample_rate_hz
    st.session_state.last_temp_c = driver.temperature_c
    st.session_state.last_current_a = driver.current_a
    logger.log("tick_complete", {"tick": row, "sensors": suite})
    return True


def run_batch(
    safety: SafetyEnvelope,
    sensor_cfg: SensorConfig,
    num_ticks: int,
    seed: int,
    target_current: float,
    sim_temp_c: float,
    human_override: bool,
    wav_duration_s: float = 3.0,
    auto_wav_duration: bool = True,
):
    math_engine = MathematicalEngine()
    infinity_ai = InfinityAI(math_engine, SafetyCheck())
    driver = CalibratedEMDriver(safety=safety)
    if human_override:
        driver.set_human_override(True)
    driver.update_temperature(sim_temp_c)

    for _ in range(num_ticks):
        genesis = GenesisEngine(seed=seed + st.session_state.engine.tick_count)
        ok = execute_single_tick(
            safety, sensor_cfg, genesis, math_engine, infinity_ai,
            driver, st.session_state.sensors, target_current, sim_temp_c,
            wav_duration_s=wav_duration_s, auto_wav_duration=auto_wav_duration,
        )
        if not ok:
            break


def render_pipeline_strip(engine_state: str, tick_count: int, safety_status: str, latest: dict, db_size: int):
    q = "?auto=format&fit=crop&w=120&h=120&q=80"
    steps = [
        ("1", f"https://images.unsplash.com/photo-1640955785023-1854685dae05{q}", "Tick<br>Engine", f"Done ({tick_count})", "#93c5fd, #60a5fa"),
        ("2", f"https://images.unsplash.com/photo-1709846487437-7445553bb6ed{q}", "Sensors", f"{st.session_state.mic_status}/{st.session_state.cam_status}", "#7dd3fc, #38bdf8"),
        ("3", f"https://images.unsplash.com/photo-1782330136873-6dcaf500f366{q}", "Cartesian<br>DB", f"{db_size} rows", "#5eead4, #2dd4bf"),
        ("4", f"https://images.unsplash.com/photo-1476136236990-838240be4859{q}", "Genesis<br>Engine", "5 waves", "#bef264, #84cc16"),
        ("5", f"https://images.unsplash.com/photo-1756083895945-a37995995b2a{q}", "Safety<br>Check", safety_status, "#fde047, #f59e0b"),
        ("6", f"https://images.unsplash.com/photo-1697577418970-95d99b5a55cf{q}", "Math Engine<br>& Infinity AI", f"{latest.get('freq_hz', 0):.0f} Hz" if latest else "1 Token", "#fdba74, #f97316"),
        ("7", f"https://images.unsplash.com/photo-1698199071311-bd5fe0e37449{q}", "Waveform<br>Synthesizer", "48 kHz", "#d8b4fe, #a855f7"),
        ("8", f"https://images.unsplash.com/photo-1713282458834-e384c2b70901{q}", "EM Driver<br>(Simulated)", f"{st.session_state.last_current_a:.2f} A", "#a5b4fc, #6366f1"),
        ("9", f"https://images.unsplash.com/photo-1764664035176-8e92ff4f128e{q}", "Telemetry &<br>Metrics", "Running..." if st.session_state.realtime_active else "Done", "#e879f9, #a855f7"),
    ]
    parts = []
    for idx, (num, img_url, title, badge, grad) in enumerate(steps):
        parts.append(
            f'<div class="pipe-step" style="background:linear-gradient(180deg,{grad});">'
            f'<div class="pipe-num">{num}</div>'
            f'<img class="pipe-img" src="{img_url}" alt="Step {num}" />'
            f'<div class="pipe-title">{title}</div>'
            f'<div class="pipe-badge">{badge}</div>'
            f'</div>'
        )
        if idx < len(steps) - 1:
            parts.append('<div class="pipe-arrow">→</div>')

    st.markdown(
        f'<div class="pipe-outer">'
        f'<div class="pipe-header"><span>9-Step Closed-Loop Pipeline</span></div>'
        f'<div class="pipe-wrap">{"".join(parts)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def main():
    init_state()
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # Sidebar Navigation & Hardware Config
    with st.sidebar:
        st.markdown("## ∞ Infinity a.i.")
        st.caption("Quantum Orb • Physical AI Console")
        nav = st.radio(
            "Navigation",
            ["Dashboard", "Experiments", "Analytics", "Safety", "Settings", "About"],
            label_visibility="collapsed",
        )

        st.divider()
        mode_choice = st.radio(
            "Sensor Mode",
            ["Simulation Mode", "Browser Mode (Cloud-Ready)", "Hardware Mode (Mic & Cam)"],
        )
        if mode_choice.startswith("Simulation"):
            st.session_state.run_mode = "simulation"
        elif mode_choice.startswith("Browser"):
            st.session_state.run_mode = "browser"
        else:
            st.session_state.run_mode = "hardware"

        if st.session_state.run_mode == "hardware":
            st.checkbox("🎙️ Allow Microphone", key="perm_mic")
            st.checkbox("📷 Allow Camera", key="perm_camera")
        else:
            st.session_state.perm_mic = False
            st.session_state.perm_camera = False

        mic_sim = st.session_state.run_mode != "hardware" or not st.session_state.perm_mic
        cam_sim = st.session_state.run_mode != "hardware" or not st.session_state.perm_camera

        hw = get_scanned_devices()
        audio_list = [a for a in hw.get("audio", []) if not a.startswith("Error:")] or ["0: Default Mic"]
        audio_out_list = [a for a in hw.get("audio_out", []) if not a.startswith("Error:")] or ["0: Default Speaker"]
        cam_list = [c for c in hw.get("cameras", []) if not c.startswith("Error:")] or ["Camera 0"]

        with st.expander("Device & Envelope Settings", expanded=(nav == "Settings")):
            if st.button("🔄 Refresh Devices", width="stretch"):
                st.session_state.scanned_hw = scan_hardware_devices()
            selected_audio = st.selectbox("Microphone", audio_list, disabled=mic_sim)
            mic_id, mic_name = parse_audio_choice(selected_audio)
            duration_sec = st.slider("Mic Duration (s)", 0.2, 3.0, 0.5, 0.1, disabled=mic_sim)
            mic_gain = st.number_input("Mic Calibration Gain", 0.1, 500.0, 1.0, 5.0, disabled=mic_sim)
            play_tone = st.checkbox("🔊 Play Tone on Speaker", value=False, disabled=mic_sim)
            selected_out = st.selectbox("Speaker Output", audio_out_list, disabled=mic_sim or not play_tone)
            out_id, _ = parse_audio_choice(selected_out)
            speaker_gain = st.slider("Speaker Gain", 0.1, 2.0, 1.0, 0.1, disabled=mic_sim or not play_tone)
            selected_cam = st.selectbox("Camera", cam_list, disabled=cam_sim)
            cam_idx = parse_camera_choice(selected_cam)

            min_freq = st.number_input("Min Freq (Hz)", value=50.0, step=10.0)
            max_freq = st.number_input("Max Freq (Hz)", value=500.0, step=10.0)
            max_amp = st.slider("Max Amp", 0.1, 1.0, 0.85, 0.05)
            max_current = st.slider("Max Current (A)", 0.5, 3.0, 1.5, 0.1)
            max_temp = st.slider("Max Temp (°C)", 30.0, 80.0, 60.0, 1.0)
            num_ticks = st.slider("Ticks per Batch", 1, 20, 5)
            continuous_rt = st.checkbox("Continuous Loop", value=False)
            seed = st.number_input("Genesis Seed", value=42, step=1)
            target_current = st.slider("Sim Current (A)", 0.0, 2.0, 0.5, 0.1)
            sim_temp_c = st.slider("Sim Temp (°C)", 20.0, 75.0, 25.0, 1.0)
            wav_duration_s = st.slider("WAV Duration (s)", 0.5, 10.0, 3.0, 0.5)
            auto_wav_duration = st.checkbox("Dynamic WAV Duration (by Coherence)", value=True)
            human_override = st.checkbox("Human Override (E-Stop)", value=False)

        sensor_cfg = SensorConfig(
            enable_mic=True, enable_camera=True,
            enable_eeg=False, enable_temp=False, enable_motion=False,
            mic_simulated=mic_sim, camera_simulated=cam_sim,
            device_name=mic_name, device_id=mic_id, output_device_id=out_id,
            duration_sec=float(duration_sec), camera_index=cam_idx,
            play_audio_out=play_tone, speaker_gain=float(speaker_gain), mic_gain=float(mic_gain),
        )
        safety = SafetyEnvelope(
            max_amp=max_amp, max_current_a=max_current, max_temp_c=max_temp,
            min_freq_hz=min_freq, max_freq_hz=max_freq, sample_rate_hz=48000,
        )

        st.markdown('<div class="orb-footer">EXPLORE • OPTIMIZE • STABILIZE</div>', unsafe_allow_html=True)

    # Top Header
    h1, h2 = st.columns([3, 1.4])
    with h1:
        st.markdown("### Infinity a.i. — Project Infinity: Quantum Orb")
        st.caption("Closed-Loop Physical AI Testbed | No Direct AI-to-Hardware Link | EM Driver: Simulated")
    with h2:
        eng_state = st.session_state.engine.state.name
        pill_cls = "status-pill warn" if eng_state in ("QUARANTINED", "HALTED") else "status-pill"
        st.markdown(
            f'<div style="text-align:right;padding-top:6px;">'
            f'<span class="{pill_cls}">● System {eng_state}</span>'
            f'<div style="font-size:11px;color:#94a3b8;margin-top:4px;">{datetime.now().strftime("%b %d, %Y • %I:%M:%S %p")}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Real-Time Loop Tick
    if st.session_state.realtime_active:
        genesis = GenesisEngine(seed=int(seed) + st.session_state.engine.tick_count)
        math_engine = MathematicalEngine()
        infinity_ai = InfinityAI(math_engine, SafetyCheck())
        driver = CalibratedEMDriver(safety=safety)
        if human_override:
            driver.set_human_override(True)
        driver.update_temperature(float(sim_temp_c))
        ok = execute_single_tick(
            safety, sensor_cfg, genesis, math_engine, infinity_ai,
            driver, st.session_state.sensors, float(target_current), float(sim_temp_c),
            wav_duration_s=float(wav_duration_s), auto_wav_duration=auto_wav_duration,
        )
        st.session_state.rt_ticks_remaining -= 1
        if not ok or (not continuous_rt and st.session_state.rt_ticks_remaining <= 0):
            st.session_state.realtime_active = False
            release_devices()

    history = st.session_state.history
    latest = history[-1] if history else {}
    orb_active = len(history) >= 2 and all(h["orb_met"] for h in history[-2:])

    # Top 5 KPI Cards (Matching Mockup)
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Orb Status</div>'
        f'<div class="kpi-val" style="color:{"#34d399" if orb_active else "#fbbf24"};">'
        f'{"STABLE ✅" if orb_active else "INACTIVE"}</div>'
        f'<div class="kpi-sub">Tick #{st.session_state.engine.tick_count}</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Coherence</div>'
        f'<div class="kpi-val">{latest.get("coherence", 0.0):.2f}</div>'
        f'<div class="kpi-sub">Target ≥ 0.70</div></div>',
        unsafe_allow_html=True,
    )
    k3.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Drift</div>'
        f'<div class="kpi-val">{latest.get("drift", 0.0) * 100:.1f}%</div>'
        f'<div class="kpi-sub">Target &lt; 5%</div></div>',
        unsafe_allow_html=True,
    )
    k4.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Temperature</div>'
        f'<div class="kpi-val">{st.session_state.last_temp_c:.1f} °C</div>'
        f'<div class="kpi-sub">≤ {max_temp:.0f} °C (Sim)</div></div>',
        unsafe_allow_html=True,
    )
    k5.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Current</div>'
        f'<div class="kpi-val">{st.session_state.last_current_a:.2f} A</div>'
        f'<div class="kpi-sub">≤ {max_current:.1f} A (Sim)</div></div>',
        unsafe_allow_html=True,
    )

    # 9-Step Pipeline Strip
    render_pipeline_strip(
        eng_state, st.session_state.engine.tick_count,
        st.session_state.safety_status, latest, st.session_state.db.size(),
    )

    # Browser Capture / Live WebRTC Panel (works on Streamlit Cloud & local browsers)
    if st.session_state.run_mode == "browser":
        with st.container(border=True):
            st.markdown("**🌐 Browser Audio & Camera Capture** *(Cloud-Ready — asks your browser directly)*")
            bt1, bt2 = st.tabs(["🎙️📷 Browser Capture (Built-in)", "📡 Live WebRTC Stream"])
            with bt1:
                bc1, bc2 = st.columns(2)
                with bc1:
                    b_audio = st.audio_input("Record from browser microphone", key="qo_browser_audio")
                with bc2:
                    b_cam = st.camera_input("Capture from browser camera", key="qo_browser_cam")

                if st.button(f"▶ Run Batch with Browser Capture ({int(num_ticks)} Ticks)", type="primary", width="stretch"):
                    b_rms, b_freq, b_bright = 0.0, 0.0, 0.0
                    b_frame = None
                    if b_audio is not None:
                        try:
                            b_samples, b_sr = parse_wav_bytes(b_audio.getvalue())
                            if b_samples.size > 0:
                                b_rms = float(np.sqrt(np.mean(b_samples.astype(np.float64) ** 2)))
                                freqs = np.fft.rfftfreq(b_samples.size, 1.0 / b_sr)
                                mags = np.abs(np.fft.rfft(b_samples))
                                if mags.size > 1:
                                    b_freq = float(freqs[int(np.argmax(mags[1:])) + 1])
                                st.session_state.mic_status = "BROWSER"
                        except Exception as exc:
                            st.error(f"Browser audio decode error: {exc}")
                    if b_cam is not None:
                        b_frame, b_bright = decode_camera_bytes(b_cam.getvalue())
                        if b_frame is not None:
                            st.session_state.last_frame = b_frame
                            st.session_state.cam_status = "BROWSER"
                    st.session_state.sensor_context = {
                        "mic_freq_hz": b_freq,
                        "mic_rms": b_rms,
                        "brightness": b_bright,
                        "motion_level": 0.0,
                    }
                    run_batch(
                        safety, sensor_cfg, int(num_ticks), int(seed), float(target_current), float(sim_temp_c),
                        human_override, wav_duration_s=float(wav_duration_s), auto_wav_duration=auto_wav_duration,
                    )
                    if b_audio is not None:
                        st.session_state.mic_status = "BROWSER"
                    if b_cam is not None:
                        st.session_state.cam_status = "BROWSER"
                        if b_frame is not None:
                            st.session_state.last_frame = b_frame
                    st.rerun()
            with bt2:
                st.caption("Continuous real-time browser audio + video streaming via `streamlit-webrtc`.")
                if WEBRTC_AVAILABLE:
                    start_browser_webrtc(key="qo-live-webrtc")
                else:
                    st.info(
                        "WebRTC streaming requires `streamlit-webrtc` and `av`. "
                        "Install locally with `pip install streamlit-webrtc av` "
                        "(already added to `requirements.txt` for Streamlit Cloud)."
                    )
                    st.caption(f"Current status: `{WEBRTC_ERROR}`")

    # Quick Action Bar
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        if st.button("▶ Run Batch", type="primary", width="stretch"):
            st.session_state.realtime_active = False
            run_batch(
                safety, sensor_cfg, int(num_ticks), int(seed), float(target_current), float(sim_temp_c),
                human_override, wav_duration_s=float(wav_duration_s), auto_wav_duration=auto_wav_duration,
            )
            st.rerun()
    with a2:
        if not st.session_state.realtime_active:
            if st.button("🔴 Start Real-Time Loop", width="stretch"):
                st.session_state.rt_ticks_remaining = int(num_ticks)
                st.session_state.realtime_active = True
                st.rerun()
        else:
            if st.button("⏹ Stop & Release", width="stretch"):
                st.session_state.realtime_active = False
                release_devices()
                st.rerun()
    with a3:
        if st.button("🔄 Reset System", width="stretch"):
            st.session_state.realtime_active = False
            release_devices()
            st.session_state.engine.reset()
            if st.session_state.engine.state != State.RUNNING:
                st.session_state.engine.state = State.RUNNING
            st.session_state.safety_status = "PASSED"
            st.rerun()
    with a4:
        if st.button("🗑 Clear History", width="stretch"):
            st.session_state.realtime_active = False
            release_devices()
            st.session_state.history = []
            st.session_state.last_candidates = []
            st.session_state.sensor_context = None
            st.session_state.db = CartesianDB()
            st.session_state.logger = TelemetryLogger()
            st.session_state.engine = Engine()
            st.session_state.engine.state = State.RUNNING
            st.session_state.last_wave = None
            st.session_state.last_observed = None
            st.session_state.last_frame = None
            st.session_state.cosmic_lib = CosmicLibrary()
            st.session_state.last_orb_class = "IDLE"
            st.session_state.last_orb_resonance = 0.0
            st.session_state.last_wav_bytes = None
            st.session_state.last_wav_info = None
            st.rerun()

    if nav in ("Dashboard", "Experiments"):
        # Middle 3-Column Row: Equal Width & Equal Height
        m_left, m_mid, m_right = st.columns(3)

        with m_left:
            with st.container(border=True, height=400):
                st.markdown(f"**Sensor Monitoring** (`{st.session_state.cam_status}` / `{st.session_state.mic_status}`)")
                if st.session_state.last_frame is not None:
                    import base64, cv2
                    bgr = cv2.cvtColor(st.session_state.last_frame, cv2.COLOR_RGB2BGR)
                    ok_enc, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                    if ok_enc:
                        b64 = base64.b64encode(buf.tobytes()).decode("ascii")
                        st.markdown(
                            f'<img src="data:image/jpeg;base64,{b64}" style="width:100%;height:265px;object-fit:contain;background:#060b18;border-radius:8px;border:1px solid #334155;" />',
                            unsafe_allow_html=True,
                        )
                else:
                    st.info("Camera: Simulated / Idle")
                st.caption(
                    f"**Brightness:** {latest.get('brightness', 0.0):.2f} | **Motion:** {latest.get('motion', 0.0):.3f} | **FPS:** {latest.get('cam_fps', 0.0):.1f}  \n"
                    f"**Mic RMS:** {latest.get('mic_rms', 0.0):.4f} | **Peak:** {latest.get('mic_vol', 0.0):.4f} | **Heard:** {latest.get('mic_heard_hz', 0.0):.0f} Hz"
                )

        with m_mid:
            with st.container(border=True, height=400):
                st.markdown("**Signal Analysis** *(Waveform & Spectrum)*")
                if st.session_state.last_wave is not None and st.session_state.last_observed is not None:
                    wave = st.session_state.last_wave
                    obs = st.session_state.last_observed
                    sr = st.session_state.last_sr
                    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.2, 3.45), facecolor="#0d152a")
                    for ax in (ax1, ax2):
                        ax.set_facecolor("#091124")
                        ax.tick_params(colors="#94a3b8", labelsize=8)
                        for spine in ax.spines.values():
                            spine.set_color("#334155")

                    t_ms = np.arange(len(wave)) / sr * 1000.0
                    ax1.plot(t_ms, wave, color="#38bdf8", label="Intended", linewidth=1.4)
                    if len(obs) == len(wave):
                        ax1.plot(t_ms, obs, color="#a855f7", label="Observed", alpha=0.8, linewidth=1.1)
                    ax1.set_title("Intended vs Observed", color="#e2e8f0", fontsize=9)
                    ax1.set_xlabel("Time (ms)", color="#94a3b8", fontsize=8)
                    ax1.legend(fontsize=7, facecolor="#0d152a", labelcolor="#e2e8f0")
                    ax1.grid(True, color="#1e293b", alpha=0.6)

                    freqs = np.fft.rfftfreq(len(wave), 1.0 / sr)
                    fft_exp = np.abs(np.fft.rfft(wave))
                    mask = freqs <= max_freq * 1.25
                    ax2.plot(freqs[mask], fft_exp[mask], color="#c084fc", linewidth=1.5)
                    ax2.fill_between(freqs[mask], fft_exp[mask], color="#8b5cf6", alpha=0.25)
                    ax2.set_title("Frequency Spectrum", color="#e2e8f0", fontsize=9)
                    ax2.set_xlabel("Freq (Hz)", color="#94a3b8", fontsize=8)
                    ax2.grid(True, color="#1e293b", alpha=0.6)

                    fig.tight_layout()
                    st.pyplot(fig, width="stretch")
                    plt.close(fig)
                else:
                    st.info("Click **▶ Run Batch** or **🔴 Start Real-Time Loop** to render live waveforms.")

        with m_right:
            with st.container(border=True, height=400):
                st.markdown("**Safety Controls**")
                st.markdown(
                    f"✅ Freq: `{min_freq:.0f}–{max_freq:.0f} Hz`  \n"
                    f"✅ Amp: `≤ {max_amp:.2f}`  \n"
                    f"✅ Current: `≤ {max_current:.1f} A`  \n"
                    f"✅ Temp: `≤ {max_temp:.0f} °C`  \n"
                    f"✅ Nyquist: `< 24,000 Hz`"
                )
                st.caption(
                    f"Safety Gate: **{st.session_state.safety_status}** | State: **{eng_state}** | Override: **{'ON' if human_override else 'OFF'}**  \n"
                    f"Orb Class: **{st.session_state.last_orb_class}** | Cosmic Library: **{len(st.session_state.cosmic_lib._store)}** | Res: **{st.session_state.last_orb_resonance:.3f}**"
                )
                if st.button("🚨 Emergency Halt", width="stretch"):
                    st.session_state.realtime_active = False
                    release_devices()
                    st.session_state.engine.halt("Emergency Halt triggered from UI")
                    st.session_state.safety_status = "HALTED"
                    st.rerun()
                if st.button("🔄 Reset Safety Gate", width="stretch"):
                    st.session_state.realtime_active = False
                    release_devices()
                    st.session_state.engine.reset()
                    if st.session_state.engine.state != State.RUNNING:
                        st.session_state.engine.state = State.RUNNING
                    st.session_state.safety_status = "PASSED"
                    st.rerun()
                if st.session_state.last_wav_bytes is not None:
                    wi = st.session_state.last_wav_info or {}
                    st.caption(
                        f"🔊 **Transducer WAV** (`{wi.get('freq_hz', 0):.1f} Hz` • `+{wi.get('step_hz', 12.5):.1f} Hz/step` • `48 kHz` • `{wi.get('duration_s', 3.0):.2f}s` • RMS `{wi.get('rms', 0):.3f}`)"
                    )
                    st.audio(st.session_state.last_wav_bytes, format="audio/wav")
                    st.download_button(
                        "⬇ Download WAV",
                        data=st.session_state.last_wav_bytes,
                        file_name="transducer_output.wav",
                        mime="audio/wav",
                        width="stretch",
                    )
                else:
                    st.caption("Transducer WAV: Run a safe tick to generate 48 kHz audio.")

        with st.expander('See more', expanded=False):
            import openpyxl
            wb = openpyxl.Workbook()
            ws_hist = wb.active
            ws_hist.title = "Tick History"
            if history:
                headers = list(history[0].keys())
                ws_hist.append(headers)
                for h in history:
                    ws_hist.append([h[k] for k in headers])
            else:
                ws_hist.append(["tick", "freq_hz", "amp", "coherence", "drift", "orb_met"])

            ws_db = wb.create_sheet("CartesianDB")
            ws_db.append(["N", "x", "y", "z", "P (m)", "J (J)", "K (kg)", "S (km/h)", "alpha_deg", "beta_deg", "pattern_label", "tick"])
            for rec in st.session_state.db.all_records():
                ws_db.append([
                    rec.N, round(rec.x, 4), round(rec.y, 4), round(rec.z, 4),
                    rec.P, round(rec.J, 6), rec.K, round(rec.S, 2),
                    round(rec.alpha_deg, 2), round(rec.beta_deg, 2), rec.pattern_label, rec.tick,
                ])
            xlsx_buf = io.BytesIO()
            wb.save(xlsx_buf)

            dl_sp, dl_lbl, dl_xl, dl_js = st.columns([2.9, 0.7, 0.7, 0.7])
            with dl_lbl:
                st.markdown('<div style="text-align:right;padding-top:8px;font-size:13px;color:#94a3b8;font-weight:600;">Download as:</div>', unsafe_allow_html=True)
            with dl_xl:
                st.download_button(
                    "📊 Excel",
                    data=xlsx_buf.getvalue(),
                    file_name="infinity_telemetry.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    help="Export Excel (.xlsx)",
                    width="stretch",
                )
            with dl_js:
                st.download_button(
                    "📄 JSON",
                    data=st.session_state.logger.export(),
                    file_name="infinity_telemetry.json",
                    mime="application/json",
                    help="Export JSON (.json)",
                    width="stretch",
                )

            b1, b2, b3 = st.columns([1.15, 0.95, 1.7])

            with b1:
                with st.container(border=True):
                    st.markdown("**Genesis Engine** *(5 Candidate Waves)*")
                    if st.session_state.last_candidates:
                        st.dataframe(st.session_state.last_candidates, hide_index=True, width="stretch")
                    else:
                        st.caption("Run a tick to inspect the 5 candidates & scores.")

            with b2:
                with st.container(border=True):
                    st.markdown(f"**Cartesian DB** *(12 Fields • Tick {latest.get('tick', 0)})*")
                    recs = st.session_state.db.all_records()
                    if recs:
                        r = recs[-1]
                        db_view = [
                            {"Field": "N", "Value": str(r.N), "Unit": "-"},
                            {"Field": "x", "Value": f"{r.x:.3f}", "Unit": "-"},
                            {"Field": "y", "Value": f"{r.y:.4f}", "Unit": "-"},
                            {"Field": "z", "Value": f"{r.z:.4f}", "Unit": "-"},
                            {"Field": "P", "Value": f"{r.P:.2f}", "Unit": "m"},
                            {"Field": "J", "Value": f"{r.J:.5f}", "Unit": "J"},
                            {"Field": "K", "Value": f"{r.K:.2f}", "Unit": "kg"},
                            {"Field": "S", "Value": f"{r.S:.2f}", "Unit": "km/h"},
                            {"Field": "α", "Value": f"{r.alpha_deg:.1f}", "Unit": "°"},
                            {"Field": "β", "Value": f"{r.beta_deg:.1f}", "Unit": "°"},
                            {"Field": "pattern", "Value": r.pattern_label, "Unit": "-"},
                            {"Field": "tick", "Value": str(r.tick), "Unit": "-"},
                        ]
                        st.dataframe(db_view, height=215, hide_index=True, width="stretch")
                    else:
                        st.info("No DB records yet.")

            with b3:
                with st.container(border=True):
                    st.markdown("**Telemetry** *(Live Coherence & Drift)*")
                    if history:
                        coh_pct = min(100, max(0, int(round(latest.get("coherence", 0.0) * 100))))
                        drift_pct = latest.get("drift", 0.0) * 100.0
                        drift_ring = min(100, max(0, int(round(drift_pct))))

                        pill_bg = "rgba(16,185,129,0.16)" if orb_active else "rgba(245,158,11,0.16)"
                        pill_bd = "#10b981" if orb_active else "#f59e0b"
                        pill_tx = "#6ee7b7" if orb_active else "#fcd34d"
                        pill_msg = "Orb Conditions Met • 2+ Ticks" if orb_active else "Orb Inactive • Coh ≥ 70% & Drift < 5%"

                        st.markdown(
                            f'<div style="display:flex;align-items:center;justify-content:space-evenly;gap:14px;flex-wrap:wrap;margin:4px 0 8px 0;">'
                            f'  <div style="display:flex;align-items:center;gap:16px;flex-shrink:0;">'
                            f'    <div style="text-align:center;">'
                            f'      <div style="width:62px;height:62px;border-radius:50%;margin:0 auto;'
                            f'        background:conic-gradient(#10b981 {coh_pct * 3.6}deg, #1e293b 0deg);'
                            f'        display:flex;align-items:center;justify-content:center;">'
                            f'        <div style="width:46px;height:46px;border-radius:50%;background:#091124;'
                            f'          display:flex;align-items:center;justify-content:center;font-weight:800;font-size:13px;color:#fff;">'
                            f'          {coh_pct}%</div></div>'
                            f'      <div style="font-size:11px;font-weight:700;margin-top:3px;color:#e2e8f0;">Coherence</div>'
                            f'      <div style="font-size:9px;color:#94a3b8;">(≥ 70%)</div>'
                            f'    </div>'
                            f'    <div style="text-align:center;">'
                            f'      <div style="width:62px;height:62px;border-radius:50%;margin:0 auto;'
                            f'        background:conic-gradient(#3b82f6 {drift_ring * 3.6}deg, #1e293b 0deg);'
                            f'        display:flex;align-items:center;justify-content:center;">'
                            f'        <div style="width:46px;height:46px;border-radius:50%;background:#091124;'
                            f'          display:flex;align-items:center;justify-content:center;font-weight:800;font-size:13px;color:#fff;">'
                            f'          {drift_pct:.1f}%</div></div>'
                            f'      <div style="font-size:11px;font-weight:700;margin-top:3px;color:#e2e8f0;">Drift</div>'
                            f'      <div style="font-size:9px;color:#94a3b8;">(&lt; 5%)</div>'
                            f'    </div>'
                            f'  </div>'
                            f'  <div style="background:{pill_bg};border:1px solid {pill_bd};color:{pill_tx};'
                            f'    border-radius:10px;padding:7px 14px;font-size:12px;font-weight:700;white-space:nowrap;">'
                            f'    {pill_msg}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                        fig_t, ax_t = plt.subplots(figsize=(5.6, 1.55), facecolor="#0d152a")
                        ax_t.set_facecolor("#091124")
                        ax_t.tick_params(colors="#94a3b8", labelsize=7)
                        for spine in ax_t.spines.values():
                            spine.set_color("#334155")
                        ticks_x = [h["tick"] for h in history]
                        ax_t.plot(ticks_x, [h["coherence"] for h in history], color="#10b981", marker="o", markersize=3, linewidth=1.4, label="Coherence")
                        ax_t.plot(ticks_x, [h["drift"] for h in history], color="#38bdf8", marker="o", markersize=3, linewidth=1.4, label="Drift")
                        ax_t.set_ylim(-0.05, 1.08)
                        ax_t.legend(fontsize=7, facecolor="#0d152a", labelcolor="#e2e8f0", loc="right")
                        ax_t.grid(True, color="#1e293b", alpha=0.6)
                        fig_t.tight_layout(pad=0.6)
                        st.pyplot(fig_t, width="stretch")
                        plt.close(fig_t)
                    else:
                        st.caption("Telemetry gauges & trend will appear after Tick 1.")

            st.markdown("**Full Tick History**")
            if history:
                st.dataframe(history, hide_index=True, width="stretch")
            else:
                st.caption("No tick history yet.")

            sm1, sm2 = st.columns([1.4, 1.0])
            with sm1:
                st.markdown("**All CartesianDB Records**")
                all_db = [
                    {
                        "N": r.N, "x": round(r.x, 4), "y": round(r.y, 4), "z": round(r.z, 4),
                        "P": r.P, "J": round(r.J, 6), "K": r.K, "S": round(r.S, 2),
                        "α": round(r.alpha_deg, 1), "β": round(r.beta_deg, 1),
                        "pattern": r.pattern_label, "tick": r.tick,
                    }
                    for r in st.session_state.db.all_records()
                ]
                if all_db:
                    st.dataframe(all_db, hide_index=True, width="stretch")
                else:
                    st.caption("No CartesianDB records yet.")
            with sm2:
                st.markdown("**Engine Events**")
                if st.session_state.engine.events:
                    st.dataframe(st.session_state.engine.events, hide_index=True, width="stretch")
                else:
                    st.caption("No engine events yet.")

    elif nav == "Analytics":
        st.subheader("Tick History & Full CartesianDB")
        if history:
            st.dataframe(history, width="stretch")
        recs = [
            {
                "N": r.N, "x": round(r.x, 4), "y": round(r.y, 4), "z": round(r.z, 4),
                "P": r.P, "J": round(r.J, 6), "K": r.K, "S": round(r.S, 2),
                "alpha": r.alpha_deg, "beta": r.beta_deg, "pattern": r.pattern_label, "tick": r.tick,
            }
            for r in st.session_state.db.all_records()
        ]
        if recs:
            st.dataframe(recs, width="stretch")

    elif nav == "Safety":
        st.subheader("Fault Injection Sandbox (Section 8.3)")
        f1, f2, f3, f4 = st.columns(4)
        sc = SafetyCheck()
        drv = CalibratedEMDriver(safety=safety)
        with f1:
            if st.button("Nyquist Violation (25 kHz)"):
                ok, errs = sc.validate(OscillationParams(freq_hz=25000.0, amp=0.5), safety)
                st.error(f"QUARANTINED — {errs}" if not ok else "Passed")
        with f2:
            if st.button("Amplitude > Max (1.0)"):
                ok, errs = sc.validate(OscillationParams(freq_hz=100.0, amp=1.0), safety)
                st.error(f"QUARANTINED — {errs}" if not ok else "Passed")
        with f3:
            if st.button("Current > 1.5 A (2.0 A)"):
                try:
                    drv.set_current(2.0)
                except ValueError as e:
                    st.error(f"QUARANTINED — {e}")
        with f4:
            if st.button("Thermal > 60 °C (65 °C)"):
                drv.update_temperature(65.0)
                st.error(f"HALTED={drv.is_halted} ({drv.halt_reason})")

    elif nav == "About":
        st.subheader("About Infinity a.i. — Project Infinity: Quantum Orb")
        st.write(
            "Closed-loop physical AI testbed with 4 architectural layers: "
            "CartesianDB, Software Intelligence Pipeline (Genesis → SafetyCheck → MathEngine → InfinityAI), "
            "Signal Bridge & Simulated EM Driver, and Telemetry/Orb Verification."
        )

    if st.session_state.realtime_active:
        time.sleep(0.15)
        st.rerun()


if __name__ == "__main__":
    main()

"""FastAPI backend exposing Infinity a.i. closed-loop engine for the React frontend."""
import base64
from typing import Optional
import numpy as np
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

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

app = FastAPI(title="Infinity a.i. — Quantum Orb API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AppState:
    def __init__(self):
        self.reset_all()

    def reset_all(self):
        self.db = CartesianDB()
        self.logger = TelemetryLogger()
        self.engine = Engine()
        self.engine.state = State.RUNNING
        self.sensors = SensorInterface(simulated=True)
        self.history = []
        self.sensor_context = None
        self.sensor_suite_log = {}
        self.safety_status = "READY"
        self.last_pattern = None
        self.cam_status = "IDLE"
        self.mic_status = "IDLE"
        self.last_wave = []
        self.last_observed = []
        self.last_frame_b64 = None


STATE = AppState()


class RunRequest(BaseModel):
    num_ticks: int = 1
    seed: int = 42
    min_freq_hz: float = 50.0
    max_freq_hz: float = 500.0
    max_amp: float = 0.85
    max_current_a: float = 1.5
    max_temp_c: float = 60.0
    target_current_a: float = 0.5
    sim_temp_c: float = 25.0
    human_override: bool = False
    enable_mic: bool = True
    enable_camera: bool = True
    mic_simulated: bool = True
    camera_simulated: bool = True
    device_id: Optional[int] = None
    device_name: str = "Realtek"
    output_device_id: Optional[int] = None
    duration_sec: float = 0.5
    mic_gain: float = 1.0
    play_audio_out: bool = False
    speaker_gain: float = 1.0
    camera_index: int = 0


def _downsample(arr: np.ndarray, max_pts: int = 240) -> list:
    if arr is None or len(arr) == 0:
        return []
    if len(arr) <= max_pts:
        return [round(float(x), 5) for x in arr]
    idx = np.linspace(0, len(arr) - 1, max_pts, dtype=int)
    return [round(float(arr[i]), 5) for i in idx]


def _encode_frame(frame_rgb: Optional[np.ndarray]) -> Optional[str]:
    if frame_rgb is None:
        return None
    try:
        import cv2
        bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        if ok:
            return base64.b64encode(buf.tobytes()).decode("ascii")
    except Exception:
        pass
    return None


def _snapshot():
    history = STATE.history
    mean_coh = float(np.mean([h["coherence"] for h in history])) if history else 0.0
    mean_drift = float(np.mean([h["drift"] for h in history])) if history else 0.0
    orb_active = len(history) >= 2 and all(h["orb_met"] for h in history[-2:])
    db_records = [
        {
            "N": r.N,
            "x": round(r.x, 4),
            "y": round(r.y, 4),
            "z": round(r.z, 4),
            "P": r.P,
            "J": round(r.J, 6),
            "K": r.K,
            "S": round(r.S, 2),
            "alpha_deg": round(r.alpha_deg, 2),
            "beta_deg": round(r.beta_deg, 2),
            "pattern_label": r.pattern_label,
            "tick": r.tick,
        }
        for r in STATE.db.all_records()
    ]
    return {
        "system_state": STATE.engine.state.name,
        "tick_count": STATE.engine.tick_count,
        "safety_status": STATE.safety_status,
        "last_pattern": STATE.last_pattern,
        "cam_status": STATE.cam_status,
        "mic_status": STATE.mic_status,
        "mean_coherence": round(mean_coh, 4),
        "mean_drift": round(mean_drift, 4),
        "orb_status": "SUSTAINED ORB" if orb_active else "INACTIVE",
        "history": history,
        "sensor_suite": STATE.sensor_suite_log,
        "last_wave": STATE.last_wave,
        "last_observed": STATE.last_observed,
        "last_frame_b64": STATE.last_frame_b64,
        "db_records": db_records,
        "events": STATE.engine.events,
        "telemetry_json": STATE.logger.export(),
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/devices")
def devices():
    return scan_hardware_devices()


@app.get("/api/state")
def get_state():
    return _snapshot()


@app.post("/api/run")
def run_ticks(req: RunRequest):
    safety = SafetyEnvelope(
        max_amp=req.max_amp,
        max_current_a=req.max_current_a,
        max_temp_c=req.max_temp_c,
        min_freq_hz=req.min_freq_hz,
        max_freq_hz=req.max_freq_hz,
        sample_rate_hz=48000,
    )
    sensor_cfg = SensorConfig(
        enable_mic=req.enable_mic,
        enable_camera=req.enable_camera,
        enable_eeg=False,
        enable_temp=False,
        enable_motion=False,
        mic_simulated=req.mic_simulated,
        camera_simulated=req.camera_simulated,
        device_name=req.device_name,
        device_id=req.device_id,
        output_device_id=req.output_device_id,
        duration_sec=req.duration_sec,
        camera_index=req.camera_index,
        play_audio_out=req.play_audio_out,
        speaker_gain=req.speaker_gain,
        mic_gain=req.mic_gain,
    )

    math_engine = MathematicalEngine()
    infinity_ai = InfinityAI(math_engine, SafetyCheck())
    driver = CalibratedEMDriver(safety=safety)
    if req.human_override:
        driver.set_human_override(True)
    driver.update_temperature(req.sim_temp_c)

    STATE.sensors.config = sensor_cfg
    STATE.sensors.simulated = req.mic_simulated
    STATE.sensors.device_name = req.device_name
    STATE.sensors.duration_sec = req.duration_sec

    for _ in range(max(1, min(req.num_ticks, 20))):
        if not STATE.engine.step():
            STATE.safety_status = "HALTED"
            break

        genesis = GenesisEngine(seed=req.seed + STATE.engine.tick_count)
        candidates = genesis.generate_batch(safety, n=5, sensor_context=STATE.sensor_context)
        best, status = infinity_ai.decide(candidates, safety)

        if best is None:
            STATE.engine.quarantine("no_approved_candidates")
            STATE.safety_status = "QUARANTINED (No safe candidates)"
            STATE.logger.log("quarantine", {"tick": STATE.engine.tick_count, "reason": status})
            break

        STATE.safety_status = "PASSED"
        STATE.last_pattern = f"{best.waveform} | {best.freq_hz:.1f} Hz | amp={best.amp:.3f} | phase={best.phase_rad:.2f} rad"

        try:
            wave = synthesize([best], safety)
        except ValueError as e:
            STATE.engine.quarantine(str(e))
            STATE.safety_status = f"QUARANTINED ({e})"
            STATE.logger.log("quarantine", {"tick": STATE.engine.tick_count, "reason": str(e)})
            break

        try:
            driver.set_current(req.target_current_a)
        except (ValueError, RuntimeError) as e:
            STATE.engine.quarantine(str(e))
            STATE.safety_status = f"QUARANTINED ({e})"
            STATE.logger.log("quarantine", {"tick": STATE.engine.tick_count, "reason": str(e)})
            break

        try:
            suite = STATE.sensors.read_all(
                wave, sr=safety.sample_rate_hz, current_a=driver.current_a, ambient_temp_c=req.sim_temp_c
            )
        except Exception as e:
            STATE.engine.quarantine(str(e))
            STATE.safety_status = f"SENSOR ERROR ({e})"
            STATE.logger.log("sensor_error", {"tick": STATE.engine.tick_count, "reason": str(e)})
            break

        STATE.mic_status = ("SIMULATED" if req.mic_simulated else "LIVE") if req.enable_mic else "DISABLED"
        STATE.cam_status = ("SIMULATED" if req.camera_simulated else "LIVE") if req.enable_camera else "DISABLED"

        if "mic" in suite:
            observed = suite["mic"].pop("waveform", None)
            coherence = suite["mic"]["coherence"]
            drift = suite["mic"]["drift"]
            rms_val = suite["mic"]["rms"]
            vol_peak = suite["mic"].get("volume_peak", 0.0)
            mic_freq = suite["mic"].get("top_freq_hz", 0.0)
        else:
            observed = wave if req.mic_simulated else np.zeros_like(wave)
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

        STATE.sensor_context = {
            "mic_freq_hz": mic_freq,
            "mic_rms": rms_val,
            "brightness": brightness,
            "motion_level": motion_level,
        }

        STATE.db.insert(CartesianRecord(
            N=4, x=brightness, y=motion_level, z=rms_val, P=1.0,
            J=math_engine.estimate_energy_j(best), K=1.0, S=best.freq_hz,
            alpha_deg=0.0, beta_deg=0.0,
            pattern_label="valid" if coherence >= 0.7 else "deviating",
            tick=STATE.engine.tick_count,
        ))

        row = {
            "tick": STATE.engine.tick_count,
            "mic_mode": suite.get("mic", {}).get("mode", "off"),
            "cam_mode": suite.get("camera", {}).get("mode", "off"),
            "freq_hz": round(best.freq_hz, 2),
            "mic_heard_hz": round(mic_freq, 1),
            "amp": round(best.amp, 4),
            "current_a": round(driver.current_a, 2),
            "mic_rms": round(rms_val, 4),
            "mic_vol": round(vol_peak, 4),
            "cam_fps": round(cam_fps, 1),
            "motion": round(motion_level, 4),
            "coherence": round(coherence, 4),
            "drift": round(drift, 4),
            "orb_met": coherence >= 0.7 and drift < 0.05,
        }
        STATE.history.append(row)
        STATE.sensor_suite_log = suite
        STATE.last_wave = _downsample(wave)
        STATE.last_observed = _downsample(observed)
        if frame_rgb is not None:
            STATE.last_frame_b64 = _encode_frame(frame_rgb)
        STATE.logger.log("tick_complete", {"tick": row, "sensors": suite})

    return _snapshot()


@app.post("/api/stop")
def stop_devices():
    STATE.sensors.release_hardware()
    STATE.cam_status = "STOPPED"
    STATE.mic_status = "STOPPED"
    return _snapshot()


@app.post("/api/reset")
def reset_engine():
    STATE.sensors.release_hardware()
    STATE.engine.reset()
    if STATE.engine.state != State.RUNNING:
        STATE.engine.state = State.RUNNING
    STATE.safety_status = "READY"
    STATE.cam_status = "STOPPED"
    STATE.mic_status = "STOPPED"
    return _snapshot()


@app.post("/api/clear")
def clear_all():
    STATE.sensors.release_hardware()
    STATE.reset_all()
    return _snapshot()


@app.post("/api/fault/{kind}")
def inject_fault(kind: str):
    safety = SafetyEnvelope()
    sc = SafetyCheck()
    drv = CalibratedEMDriver(safety=safety)
    if kind == "nyquist":
        ok, errs = sc.validate(OscillationParams(freq_hz=25000.0, amp=0.5), safety)
        return {"blocked": not ok, "message": f"QUARANTINED — {errs}"}
    if kind == "amplitude":
        ok, errs = sc.validate(OscillationParams(freq_hz=100.0, amp=1.0), safety)
        return {"blocked": not ok, "message": f"QUARANTINED — {errs}"}
    if kind == "current":
        try:
            drv.set_current(2.0)
        except ValueError as e:
            return {"blocked": True, "message": f"QUARANTINED — {e}"}
    if kind == "thermal":
        drv.update_temperature(65.0)
        return {"blocked": drv.is_halted, "message": f"HALTED={drv.is_halted} ({drv.halt_reason})"}
    return {"blocked": False, "message": "Unknown fault"}

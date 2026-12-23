"""Multi-modal sensor interface (Mic, Camera, EEG, Temp, Motion)."""
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


@dataclass
class SensorReading:
    timestamp_ms: float
    rms: float
    fft_peaks: List[Tuple[float, float]]
    temperature_c: float
    coherence: float
    drift: float


@dataclass
class SensorConfig:
    """Configuration for all five sensor modalities."""
    enable_mic: bool = True
    enable_camera: bool = True
    enable_eeg: bool = True
    enable_temp: bool = True
    enable_motion: bool = True

    mic_simulated: bool = True
    camera_simulated: bool = True
    eeg_simulated: bool = True
    temp_simulated: bool = True
    motion_simulated: bool = True

    device_name: str = "Realtek"
    device_id: Optional[int] = None
    output_device_id: Optional[int] = None
    hw_sample_rate: int = 16000
    duration_sec: float = 2.0
    channels: int = 1
    show_plot: bool = False
    play_audio_out: bool = False
    speaker_gain: float = 1.0
    mic_gain: float = 1.0

    camera_index: int = 0
    eeg_port: str = "COM3"
    temp_port: str = "COM4"
    motion_port: str = "COM5"
    baud_rate: int = 115200


def _spectral_metrics(
    observed: np.ndarray,
    expected: np.ndarray,
    sr: int,
) -> Tuple[float, List[Tuple[float, float]], float, float]:
    """Compute RMS, top-5 FFT peaks, coherence, and drift."""
    observed = np.nan_to_num(np.asarray(observed, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    expected = np.nan_to_num(np.asarray(expected, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    if len(observed) == 0:
        return 0.0, [], 0.0, 0.0

    rms = float(np.sqrt(np.mean(observed ** 2)))
    fft_mag = np.abs(np.fft.rfft(observed))
    freqs = np.fft.rfftfreq(len(observed), 1.0 / sr)
    top_idx = np.argsort(fft_mag)[-min(5, len(fft_mag)):][::-1]
    fft_peaks = [(float(freqs[i]), float(fft_mag[i])) for i in top_idx]

    if len(expected) > 0:
        if len(observed) != len(expected):
            aligned = np.interp(
                np.linspace(0, len(observed) - 1, len(expected)),
                np.arange(len(observed)),
                observed,
            )
            obs_mag = np.abs(np.fft.rfft(aligned))
        else:
            obs_mag = fft_mag
        exp_mag = np.abs(np.fft.rfft(expected))
        denom = np.linalg.norm(obs_mag) * np.linalg.norm(exp_mag)
        coherence = float(np.dot(obs_mag, exp_mag) / denom) if denom > 1e-12 else 0.0
        expected_rms = float(np.sqrt(np.mean(expected ** 2))) + 1e-12
        drift = float(abs(rms - expected_rms) / expected_rms)
    else:
        coherence = 0.0
        drift = 0.0

    return rms, fft_peaks, coherence, drift


def scan_hardware_devices() -> Dict[str, List[str]]:
    """Scan available audio inputs/outputs, OpenCV cameras, and serial COM ports."""
    results: Dict[str, List[str]] = {"audio": [], "audio_out": [], "cameras": [], "serial": []}

    try:
        import sounddevice as sd
        for i, d in enumerate(sd.query_devices()):
            if d["max_input_channels"] > 0:
                results["audio"].append(f"{i}: {d['name']}")
            if d["max_output_channels"] > 0:
                results["audio_out"].append(f"{i}: {d['name']}")
    except Exception as e:
        results["audio"].append(f"Error: {e}")

    try:
        import cv2
        for idx in range(4):
            cap = cv2.VideoCapture(idx)
            if cap.isOpened():
                results["cameras"].append(f"Camera {idx}")
                cap.release()
            else:
                cap.release()
                break
    except Exception as e:
        results["cameras"].append(f"Error: {e}")

    try:
        import serial.tools.list_ports
        for p in serial.tools.list_ports.comports():
            results["serial"].append(f"{p.device}: {p.description}")
    except Exception as e:
        results["serial"].append(f"Error: {e}")

    return results


class SensorInterface:
    def __init__(
        self,
        simulated: bool = True,
        device_name: str = "Realtek",
        hw_sample_rate: int = 16000,
        duration_sec: float = 5.0,
        channels: int = 1,
        show_plot: bool = False,
        config: Optional[SensorConfig] = None,
    ):
        self.simulated = simulated
        self.device_name = device_name
        self.hw_sample_rate = hw_sample_rate
        self.duration_sec = duration_sec
        self.channels = channels
        self.show_plot = show_plot
        self.config = config or SensorConfig(
            mic_simulated=simulated,
            camera_simulated=simulated,
            eeg_simulated=simulated,
            temp_simulated=simulated,
            motion_simulated=simulated,
            device_name=device_name,
            hw_sample_rate=hw_sample_rate,
            duration_sec=duration_sec,
            channels=channels,
            show_plot=show_plot,
        )
        if config is not None:
            self.device_name = config.device_name
            self.hw_sample_rate = config.hw_sample_rate
            self.duration_sec = config.duration_sec
        self._last_reading: Optional[SensorReading] = None
        self._last_audio: Optional[np.ndarray] = None
        self._sim_temp_c: float = 25.0
        self._cap = None
        self._cap_index: Optional[int] = None
        self._prev_gray: Optional[np.ndarray] = None
        self._last_cam_time: Optional[float] = None

    def release_hardware(self) -> None:
        """Cleanly release camera and audio resources when stopped."""
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
            self._cap_index = None
        self._prev_gray = None
        self._last_cam_time = None
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass

    def read(self, expected_waveform: np.ndarray, sr: int = 48000) -> SensorReading:
        if self.simulated:
            return self._simulate(expected_waveform, sr)
        return self._read_mic_hardware(expected_waveform)

    def read_all(
        self,
        expected_waveform: np.ndarray,
        sr: int = 48000,
        current_a: float = 0.5,
        ambient_temp_c: float = 25.0,
    ) -> Dict[str, dict]:
        """Read all enabled modalities (mic, camera, eeg, temp, motion)."""
        readings: Dict[str, dict] = {}
        cfg = self.config

        if cfg.enable_mic:
            r = self._simulate(expected_waveform, sr) if cfg.mic_simulated else self._read_mic_hardware(expected_waveform)
            wave_arr = self._last_audio if self._last_audio is not None else np.zeros(0)
            readings["mic"] = {
                "mode": "sim" if cfg.mic_simulated else "hw",
                "rms": r.rms,
                "volume_peak": float(np.max(np.abs(wave_arr))) if len(wave_arr) else 0.0,
                "coherence": r.coherence,
                "drift": r.drift,
                "top_freq_hz": r.fft_peaks[0][0] if r.fft_peaks else 0.0,
                "waveform": wave_arr,
            }

        if cfg.enable_camera:
            readings["camera"] = self._read_camera(expected_waveform, sr, cfg.camera_simulated, cfg.camera_index)

        if cfg.enable_eeg:
            readings["eeg"] = self._read_eeg(expected_waveform, sr, cfg.eeg_simulated, cfg.eeg_port, cfg.baud_rate)

        if cfg.enable_temp:
            readings["temp"] = self._read_temp(cfg.temp_simulated, current_a, ambient_temp_c, cfg.temp_port, cfg.baud_rate)

        if cfg.enable_motion:
            readings["motion"] = self._read_motion(expected_waveform, sr, cfg.motion_simulated, cfg.motion_port, cfg.baud_rate)

        return readings

    def _simulate(self, expected: np.ndarray, sr: int) -> SensorReading:
        if len(expected) == 0:
            r = SensorReading(0.0, 0.0, [], self._sim_temp_c, 0.0, 0.0)
            self._last_reading = r
            self._last_audio = np.zeros(0)
            return r

        observed = expected + np.random.normal(0.0, 0.01, len(expected))
        self._last_audio = observed
        rms, fft_peaks, coherence, drift = _spectral_metrics(observed, expected, sr)
        r = SensorReading(0.0, rms, fft_peaks, self._sim_temp_c, coherence, drift)
        self._last_reading = r
        return r

    # --- 1. Microphone ---
    def find_microphone(self) -> Optional[int]:
        """Find configured audio input device (default: Sony Realtek)."""
        import sounddevice as sd

        devices = sd.query_devices()
        for index, device in enumerate(devices):
            if device["max_input_channels"] > 0:
                if self.device_name.lower() in device["name"].lower():
                    return index
        return None

    def record_audio(self, device_id: int) -> np.ndarray:
        import sounddevice as sd

        audio = sd.rec(
            int(self.duration_sec * self.hw_sample_rate),
            samplerate=self.hw_sample_rate,
            channels=self.channels,
            dtype="float32",
            device=device_id,
        )
        sd.wait()
        return audio.flatten()

    def _read_mic_hardware(self, expected: np.ndarray) -> SensorReading:
        device_id = self.config.device_id
        if device_id is None:
            device_id = self.find_microphone()
        if device_id is None:
            raise RuntimeError(
                f"{self.device_name} microphone not found! "
                "Check Bluetooth and Windows input settings."
            )

        if self.config.play_audio_out and len(expected) > 0:
            import sounddevice as sd

            total_samples = int(self.duration_sec * self.hw_sample_rate)
            # Resample 48 kHz expected wave to hw_sample_rate and loop it for duration_sec
            one_cycle = np.interp(
                np.linspace(0, len(expected) - 1, max(1, int(len(expected) * self.hw_sample_rate / 48000))),
                np.arange(len(expected)),
                expected,
            )
            repeats = int(np.ceil(total_samples / max(1, len(one_cycle))))
            play_buf = np.tile(one_cycle, repeats)[:total_samples]
            play_buf = np.clip(play_buf * self.config.speaker_gain, -1.0, 1.0).astype(np.float32)
            sd.play(play_buf, samplerate=self.hw_sample_rate, device=self.config.output_device_id)

        audio = self.record_audio(device_id) * self.config.mic_gain
        if self.config.play_audio_out:
            import sounddevice as sd
            sd.wait()

        if len(expected) > 0 and len(audio) > 0:
            n_hw = max(1, int(round(len(expected) * self.hw_sample_rate / 48000)))
            if len(audio) >= n_hw:
                start = (len(audio) - n_hw) // 2
                window = audio[start : start + n_hw]
            else:
                window = audio
            aligned_audio = np.interp(
                np.linspace(0, len(window) - 1, len(expected)),
                np.arange(len(window)),
                window,
            )
            rms, fft_peaks, coherence, drift = _spectral_metrics(aligned_audio, expected, 48000)
            self._last_audio = aligned_audio
        else:
            rms, fft_peaks, coherence, drift = _spectral_metrics(audio, expected, self.hw_sample_rate)
            self._last_audio = audio
        r = SensorReading(0.0, rms, fft_peaks, self._sim_temp_c, coherence, drift)
        self._last_reading = r
        return r

    # --- 2. Camera ---
    def _read_camera(self, expected: np.ndarray, sr: int, simulated: bool, camera_index: int) -> dict:
        if simulated:
            n = max(len(expected), 256)
            base = expected[:n] if len(expected) >= n else np.zeros(n)
            frame_signal = 0.5 + 0.3 * base + np.random.normal(0.0, 0.015, n)
            rms, peaks, coh, _ = _spectral_metrics(frame_signal - np.mean(frame_signal), expected, sr)
            return {
                "mode": "sim",
                "mean_luminance": float(np.mean(frame_signal)),
                "motion_level": float(np.std(frame_signal) * 0.1),
                "fps": 30.0,
                "rms": rms,
                "coherence": coh,
                "top_freq_hz": peaks[0][0] if peaks else 0.0,
            }

        import cv2
        if self._cap is None or self._cap_index != camera_index or not self._cap.isOpened():
            if self._cap is not None:
                self._cap.release()
            self._cap = cv2.VideoCapture(camera_index)
            self._cap_index = camera_index
        if not self._cap.isOpened():
            self._cap = None
            raise RuntimeError(f"Camera index {camera_index} could not be opened or permission denied.")

        ret, frame = self._cap.read()
        if not ret or frame is None:
            raise RuntimeError(f"Failed to read frame from camera {camera_index}.")

        now = time.monotonic()
        fps = (1.0 / max(now - self._last_cam_time, 1e-4)) if self._last_cam_time is not None else float(self._cap.get(cv2.CAP_PROP_FPS) or 30.0)
        self._last_cam_time = now

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(float) / 255.0
        motion_level = (
            float(np.mean(np.abs(gray - self._prev_gray)))
            if self._prev_gray is not None and self._prev_gray.shape == gray.shape
            else 0.0
        )
        self._prev_gray = gray

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        row_profile = np.mean(gray, axis=0)
        rms, peaks, coh, _ = _spectral_metrics(row_profile - np.mean(row_profile), expected, sr)
        return {
            "mode": "hw",
            "mean_luminance": float(np.mean(gray)),
            "motion_level": motion_level,
            "fps": round(min(fps, 120.0), 1),
            "rms": rms,
            "coherence": coh,
            "top_freq_hz": peaks[0][0] if peaks else 0.0,
            "frame_rgb": frame_rgb,
        }

    # --- 3. EEG ---
    def _read_eeg(self, expected: np.ndarray, sr: int, simulated: bool, port: str, baud_rate: int) -> dict:
        if simulated:
            eeg_sr = 256
            t = np.arange(eeg_sr) / eeg_sr
            # Alpha (10 Hz) + Beta (20 Hz) + noise
            eeg_sig = (
                0.6 * np.sin(2 * np.pi * 10.0 * t)
                + 0.25 * np.sin(2 * np.pi * 20.0 * t)
                + np.random.normal(0.0, 0.05, len(t))
            )
            rms, peaks, _, _ = _spectral_metrics(eeg_sig, np.zeros(0), eeg_sr)
            return {
                "mode": "sim",
                "rms": rms,
                "dominant_hz": peaks[0][0] if peaks else 0.0,
                "band": "Alpha (8-12 Hz)" if (peaks and 8.0 <= peaks[0][0] <= 12.0) else "Beta/Other",
            }

        samples = self._read_serial_floats(port, baud_rate, count=128)
        rms, peaks, _, _ = _spectral_metrics(samples, np.zeros(0), 256)
        dom = peaks[0][0] if peaks else 0.0
        return {
            "mode": "hw",
            "rms": rms,
            "dominant_hz": dom,
            "band": "Alpha (8-12 Hz)" if 8.0 <= dom <= 12.0 else "Other",
        }

    # --- 4. Temperature ---
    def _read_temp(self, simulated: bool, current_a: float, ambient_temp_c: float, port: str, baud_rate: int) -> dict:
        if simulated:
            # Simple I^2 * R heating + cooling toward ambient
            self._sim_temp_c = float(
                0.85 * max(self._sim_temp_c, ambient_temp_c)
                + 0.15 * (ambient_temp_c + 12.0 * (current_a ** 2))
            )
            return {"mode": "sim", "temperature_c": round(self._sim_temp_c, 2)}

        vals = self._read_serial_floats(port, baud_rate, count=1)
        temp_c = float(vals[0])
        self._sim_temp_c = temp_c
        return {"mode": "hw", "temperature_c": round(temp_c, 2)}

    # --- 5. Motion (3-Axis Accelerometer / IMU) ---
    def _read_motion(self, expected: np.ndarray, sr: int, simulated: bool, port: str, baud_rate: int) -> dict:
        if simulated:
            n = max(len(expected), 128)
            base = expected[:n] if len(expected) >= n else np.zeros(n)
            ax = 0.05 * base + np.random.normal(0.0, 0.005, n)
            ay = 0.03 * base + np.random.normal(0.0, 0.005, n)
            az = 9.81 + 0.04 * base + np.random.normal(0.0, 0.005, n)
            vib = np.sqrt(ax ** 2 + ay ** 2 + (az - 9.81) ** 2)
            rms, peaks, coh, _ = _spectral_metrics(vib - np.mean(vib), expected, sr)
            return {
                "mode": "sim",
                "vib_rms": rms,
                "az_mean": float(np.mean(az)),
                "top_freq_hz": peaks[0][0] if peaks else 0.0,
                "coherence": coh,
            }

        vals = self._read_serial_floats(port, baud_rate, count=64)
        rms, peaks, coh, _ = _spectral_metrics(vals - np.mean(vals), expected, sr)
        return {
            "mode": "hw",
            "vib_rms": rms,
            "az_mean": float(np.mean(vals)),
            "top_freq_hz": peaks[0][0] if peaks else 0.0,
            "coherence": coh,
        }

    @staticmethod
    def _read_serial_floats(port: str, baud_rate: int, count: int) -> np.ndarray:
        import serial

        values = []
        with serial.Serial(port, baud_rate, timeout=2.0) as ser:
            for _ in range(count):
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line:
                    values.append(float(line.split(",")[0]))
        if not values:
            raise RuntimeError(f"No data received from serial port {port}.")
        return np.array(values, dtype=float)

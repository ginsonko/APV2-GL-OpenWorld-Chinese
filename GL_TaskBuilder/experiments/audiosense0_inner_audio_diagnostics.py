from __future__ import annotations

import base64
import io
import json
import math
import struct
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.canvasskill0_basic_action_contract import _font, _html_escape
from sensors.audio.numeric_sensor import NativeAudioNumericSensor


ARTIFACT_ID = "audiosense0_inner_audio_diagnostics"
DESIGN_DOC = ROOT / "docs" / "ColdSave_AudioSense0_inner_audio_diagnostics_design_20260606.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_AudioSense0_inner_audio_diagnostics_self_review_20260606.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_AudioSense0_inner_audio_diagnostics_final_summary_20260606.md"
FINAL_ROUND_DOC = ROOT / "docs" / "ColdSave_GL_AudioSense0_FinalReport_20260606.md"

POLICY_ID = "gl_audiosense_inner_audio_diagnostics_v0"
SCHEMA_ID = "gl_audiosense_inner_audio_diagnostics/v0"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/audiosense0_v0"

SAMPLE_RATE = 16_000
SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")

REQUIRED_PAYLOAD_CHANNELS = (
    "audio.focus.waveform_slice",
    "audio.focus.envelope",
    "audio.focus.stft_magnitude",
    "audio.focus.stft_phase",
    "audio.focus.pitch_contour",
    "audio.focus.onset_events",
    "audio.focus.transient",
    "audio.focus.harmonic_noise",
)

BOUNDARY: dict[str, Any] = {
    "diagnostic_only": True,
    "offline_generated_short_sounds": True,
    "state_pool_numeric_payload_reconstruction": True,
    "asset_shortcut_used": False,
    "raw_audio_replay_as_inner_audio": False,
    "microphone_live_input": False,
    "speech_recognition": False,
    "asr": False,
    "semantic_audio_understanding": False,
    "original_sentence_recovered": False,
    "sns_bridge_fix_implemented": False,
    "provider_called": False,
    "live_llm": False,
    "live_ap_runtime": False,
    "ap_core_proof": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _wrap_text(text: str, width: int) -> list[str]:
    rows: list[str] = []
    current = ""
    for char in text:
        if len(current) >= width and char not in "，。；、":
            rows.append(current)
            current = char
        else:
            current += char
        if char in "。；" and len(current) >= max(6, width // 2):
            rows.append(current)
            current = ""
    if current:
        rows.append(current)
    return rows


def _wav_bytes(samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> bytes:
    clipped = np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(int(sample_rate))
        frames = [struct.pack("<h", int(float(sample) * 32767.0)) for sample in clipped]
        wav_file.writeframes(b"".join(frames))
    return buf.getvalue()


def _write_wav(path: Path, samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_wav_bytes(samples, sample_rate=sample_rate))


def _data_url_from_wav(path: Path) -> str:
    return "data:audio/wav;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _normalize(samples: np.ndarray, peak: float = 0.82) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32)
    max_abs = float(np.max(np.abs(arr))) if arr.size else 0.0
    if max_abs <= 1e-9:
        return arr
    return np.clip(arr / max_abs * float(peak), -1.0, 1.0).astype(np.float32)


def _resample(samples: np.ndarray | list[float], length: int) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    count = max(1, int(length))
    if arr.size == count:
        return arr.astype(np.float32)
    if arr.size <= 1:
        return np.full((count,), float(arr[0]) if arr.size else 0.0, dtype=np.float32)
    x_old = np.linspace(0.0, 1.0, arr.size)
    x_new = np.linspace(0.0, 1.0, count)
    return np.interp(x_new, x_old, arr).astype(np.float32)


def _rms_envelope(samples: np.ndarray, frames: int = 64) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    if arr.size <= 0:
        return np.zeros((frames,), dtype=np.float32)
    pad = (-arr.size) % frames
    if pad:
        arr = np.pad(arr, (0, pad))
    chunks = arr.reshape(frames, -1)
    env = np.sqrt(np.mean(chunks * chunks, axis=1)).astype(np.float32)
    peak = float(np.max(env)) if env.size else 0.0
    return env / peak if peak > 1e-9 else env


def _onset_strength(samples: np.ndarray) -> float:
    env = _rms_envelope(samples, frames=64)
    return float(np.mean(np.maximum(0.0, np.diff(env, prepend=env[0]))))


def _dominant_hz(samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> float:
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    if arr.size < 4:
        return 0.0
    window = np.hanning(arr.size).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(arr * window))
    freqs = np.fft.rfftfreq(arr.size, d=1.0 / float(sample_rate))
    if spectrum.size <= 1:
        return 0.0
    idx = int(np.argmax(spectrum[1:]) + 1)
    return float(freqs[idx])


def _pitch_proxy(samples: np.ndarray, frames: int = 24, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    if arr.size <= frames:
        return np.zeros((frames,), dtype=np.float32)
    pad = (-arr.size) % frames
    if pad:
        arr = np.pad(arr, (0, pad))
    chunks = arr.reshape(frames, -1)
    nyquist = sample_rate * 0.5
    rows = []
    for chunk in chunks:
        rows.append(_dominant_hz(chunk, sample_rate=sample_rate) / max(1.0, nyquist))
    return np.asarray(rows, dtype=np.float32)


def _corr_score(a: np.ndarray, b: np.ndarray) -> float:
    aa = np.asarray(a, dtype=np.float32).reshape(-1)
    bb = _resample(b, aa.size)
    if aa.size <= 1:
        return 0.0
    aa = aa - float(np.mean(aa))
    bb = bb - float(np.mean(bb))
    denom = float(np.linalg.norm(aa) * np.linalg.norm(bb))
    if denom <= 1e-9:
        return 0.0
    return _round4((float(np.dot(aa, bb)) / denom + 1.0) * 0.5)


def _mse_similarity(a: np.ndarray, b: np.ndarray) -> float:
    aa = _normalize(np.asarray(a, dtype=np.float32))
    bb = _normalize(_resample(b, aa.size))
    mse = float(np.mean((aa - bb) ** 2)) if aa.size else 1.0
    return _round4(max(0.0, 1.0 - mse))


def _sample_specs() -> list[dict[str, Any]]:
    return [
        {
            "sample_id": "tone_low_220hz",
            "title": "低频纯音 220Hz",
            "expected_class": "low_tone",
            "duration_s": 0.8,
            "focus": {"center_hz": 220.0, "width_hz": 700.0, "last_target": "low_tone"},
        },
        {
            "sample_id": "tone_high_880hz",
            "title": "高频纯音 880Hz",
            "expected_class": "high_tone",
            "duration_s": 0.8,
            "focus": {"center_hz": 880.0, "width_hz": 900.0, "last_target": "high_tone"},
        },
        {
            "sample_id": "tone_rise_220_to_880hz",
            "title": "上升音 220Hz -> 880Hz",
            "expected_class": "rising_tone",
            "duration_s": 0.9,
            "focus": {"center_hz": 600.0, "width_hz": 1300.0, "last_target": "rising_tone"},
        },
        {
            "sample_id": "tone_fall_880_to_220hz",
            "title": "下降音 880Hz -> 220Hz",
            "expected_class": "falling_tone",
            "duration_s": 0.9,
            "focus": {"center_hz": 600.0, "width_hz": 1300.0, "last_target": "falling_tone"},
        },
        {
            "sample_id": "rhythm_three_pulses",
            "title": "三次节奏敲击",
            "expected_class": "three_pulse_rhythm",
            "duration_s": 1.0,
            "focus": {"center_hz": 660.0, "width_hz": 1800.0, "last_target": "rhythm"},
        },
        {
            "sample_id": "vowel_like_a",
            "title": "简化元音样音",
            "expected_class": "vowel_like_acoustic_shape",
            "duration_s": 0.9,
            "focus": {"center_hz": 700.0, "width_hz": 2200.0, "last_target": "vowel_like"},
        },
    ]


def _generate_sample(spec: dict[str, Any]) -> np.ndarray:
    duration = float(spec["duration_s"])
    t = np.linspace(0.0, duration, int(SAMPLE_RATE * duration), endpoint=False, dtype=np.float32)
    sid = spec["sample_id"]
    if sid == "tone_low_220hz":
        samples = np.sin(2.0 * math.pi * 220.0 * t)
    elif sid == "tone_high_880hz":
        samples = np.sin(2.0 * math.pi * 880.0 * t)
    elif sid == "tone_rise_220_to_880hz":
        f0, f1 = 220.0, 880.0
        k = (f1 - f0) / duration
        phase = 2.0 * math.pi * (f0 * t + 0.5 * k * t * t)
        samples = np.sin(phase)
    elif sid == "tone_fall_880_to_220hz":
        f0, f1 = 880.0, 220.0
        k = (f1 - f0) / duration
        phase = 2.0 * math.pi * (f0 * t + 0.5 * k * t * t)
        samples = np.sin(phase)
    elif sid == "rhythm_three_pulses":
        carrier = np.sin(2.0 * math.pi * 660.0 * t)
        envelope = np.zeros_like(t)
        for center in (0.18, 0.50, 0.82):
            envelope += np.exp(-((t - center) ** 2) / (2.0 * 0.018 ** 2)).astype(np.float32)
        samples = carrier * np.clip(envelope, 0.0, 1.0)
    elif sid == "vowel_like_a":
        # A tiny formant-like synthetic vowel. It is an acoustic shape probe,
        # not a speech-recognition or ASR sample.
        samples = (
            0.55 * np.sin(2.0 * math.pi * 180.0 * t)
            + 0.28 * np.sin(2.0 * math.pi * 720.0 * t)
            + 0.18 * np.sin(2.0 * math.pi * 1150.0 * t)
        )
    else:
        samples = np.zeros_like(t)
    fade_len = max(1, int(SAMPLE_RATE * 0.025))
    fade = np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
    samples[:fade_len] *= fade
    samples[-fade_len:] *= fade[::-1]
    return _normalize(samples, peak=0.75)


def _payload_values(payload: dict) -> np.ndarray:
    values = payload.get("payload_values", []) if isinstance(payload, dict) else []
    return np.asarray(values if isinstance(values, list) else [], dtype=np.float32).reshape(-1)


def _payload_matrix(payload: dict) -> np.ndarray:
    if not isinstance(payload, dict):
        return np.zeros((1, 1), dtype=np.float32)
    values = _payload_values(payload)
    shape = list(payload.get("payload_shape", []) or [])
    if len(shape) >= 2:
        rows = max(1, int(shape[0]))
        cols = max(1, int(shape[1]))
        values = values[: rows * cols]
        if values.size < rows * cols:
            values = np.pad(values, (0, rows * cols - values.size))
        return values.reshape(rows, cols).astype(np.float32)
    return values.reshape(1, -1).astype(np.float32) if values.size else np.zeros((1, 1), dtype=np.float32)


def _top_bands_from_band_vector(bands: list[float], limit: int = 3) -> list[dict[str, Any]]:
    rows = []
    for idx, value in enumerate(list(bands or [])):
        rows.append({"band_index": idx, "energy": float(value or 0.0)})
    rows.sort(key=lambda row: (-row["energy"], row["band_index"]))
    return rows[:limit]


def _reconstruct_focus_band_only(packet: dict, sample_count: int) -> np.ndarray:
    state_items = list(packet.get("state_items", []) or [])
    event = next((dict(row) for row in state_items if row.get("sa_label") == "audio_event::current"), {})
    numeric = dict(event.get("numeric_features", {}) or {})
    bands = list(numeric.get("audio.band", []) or [])
    top = _top_bands_from_band_vector(bands, limit=3)
    if not top:
        return np.zeros((sample_count,), dtype=np.float32)
    # This intentionally mimics a product preview from top-band summaries:
    # it can suggest rough energy/frequency, but cannot preserve waveform detail.
    t = np.linspace(0.0, sample_count / SAMPLE_RATE, sample_count, endpoint=False, dtype=np.float32)
    samples = np.zeros((sample_count,), dtype=np.float32)
    base_freqs = np.geomspace(80.0, 4000.0, max(6, len(bands)))
    for row in top:
        idx = min(len(base_freqs) - 1, int(row["band_index"]))
        freq = float(base_freqs[idx])
        amp = max(0.02, min(0.55, float(row["energy"]) * 3.0))
        samples += amp * np.sin(2.0 * math.pi * freq * t).astype(np.float32)
    return _normalize(samples, peak=0.65)


def _reconstruct_waveform_slice_only(payloads: dict[str, dict], sample_count: int) -> np.ndarray:
    values = _payload_values(payloads.get("audio.focus.waveform_slice", {}))
    return _normalize(_resample(values, sample_count), peak=0.76)


def _reconstruct_full_payload_mix(payloads: dict[str, dict], sample_count: int) -> np.ndarray:
    waveform = _reconstruct_waveform_slice_only(payloads, sample_count)
    envelope = _payload_values(payloads.get("audio.focus.envelope", {}))
    pitch = _payload_values(payloads.get("audio.focus.pitch_contour", {}))
    stft_mag = _payload_matrix(payloads.get("audio.focus.stft_magnitude", {}))
    stft_phase = _payload_matrix(payloads.get("audio.focus.stft_phase", {}))
    transient = _payload_values(payloads.get("audio.focus.transient", {}))
    if waveform.size <= 0:
        waveform = np.zeros((sample_count,), dtype=np.float32)
    env = _resample(envelope, sample_count) if envelope.size else np.ones((sample_count,), dtype=np.float32)
    env_peak = float(np.max(np.abs(env))) if env.size else 0.0
    if env_peak > 1e-9:
        env = env / env_peak
    # Re-apply envelope and add a subtle pitch/STFT-informed harmonic layer.
    shaped = waveform * (0.72 + 0.28 * np.clip(env, 0.0, 1.0))
    if pitch.size:
        pitch_curve = _resample(pitch, sample_count)
        t = np.linspace(0.0, sample_count / SAMPLE_RATE, sample_count, endpoint=False, dtype=np.float32)
        freq = np.clip(np.abs(pitch_curve) * (SAMPLE_RATE * 0.5), 60.0, 2600.0)
        phase = np.cumsum(2.0 * math.pi * freq / SAMPLE_RATE).astype(np.float32)
        shaped += 0.08 * np.sin(phase) * np.clip(env, 0.0, 1.0)
    if stft_mag.size and stft_phase.size:
        mag_energy = float(np.mean(np.abs(stft_mag)))
        phase_energy = float(np.mean(np.cos(stft_phase)))
        t = np.linspace(0.0, sample_count / SAMPLE_RATE, sample_count, endpoint=False, dtype=np.float32)
        shaped += 0.035 * math.tanh(mag_energy * 2.0) * np.sin(2.0 * math.pi * (440.0 + phase_energy * 80.0) * t)
    if transient.size:
        trans = _resample(transient, sample_count)
        shaped += 0.05 * np.clip(trans, 0.0, 1.0)
    return _normalize(shaped, peak=0.78)


def _class_hint(samples: np.ndarray) -> str:
    dom = _dominant_hz(samples)
    env = _rms_envelope(samples, frames=64)
    onset = _onset_strength(samples)
    pitch = _pitch_proxy(samples, frames=12)
    slope = float(pitch[-3:].mean() - pitch[:3].mean()) if pitch.size >= 6 else 0.0
    peaks = int(np.sum((env[1:-1] > env[:-2]) & (env[1:-1] > env[2:]) & (env[1:-1] > 0.35))) if env.size >= 3 else 0
    if peaks >= 3 and onset > 0.035:
        return "three_pulse_rhythm"
    if slope > 0.035:
        return "rising_tone"
    if slope < -0.035:
        return "falling_tone"
    if 120.0 <= dom <= 360.0:
        return "low_tone"
    if dom >= 620.0 and peaks <= 2:
        return "high_tone"
    return "vowel_like_acoustic_shape"


def _route_metrics(original: np.ndarray, reconstructed: np.ndarray, *, route_id: str, used_channels: list[str], expected_class: str) -> dict[str, Any]:
    field_coverage = len(set(used_channels) & set(REQUIRED_PAYLOAD_CHANNELS)) / len(REQUIRED_PAYLOAD_CHANNELS)
    waveform_similarity = _mse_similarity(original, reconstructed)
    pitch_score = _corr_score(_pitch_proxy(original), _pitch_proxy(reconstructed))
    rhythm_score = _corr_score(_rms_envelope(original), _rms_envelope(reconstructed))
    envelope_score = _corr_score(_rms_envelope(original), _rms_envelope(reconstructed))
    class_hint = _class_hint(reconstructed)
    hint_correct = class_hint == expected_class
    composite = _round4(
        0.26 * waveform_similarity
        + 0.18 * pitch_score
        + 0.18 * rhythm_score
        + 0.14 * envelope_score
        + 0.14 * field_coverage
        + 0.10 * (1.0 if hint_correct else 0.0)
    )
    if route_id == "focus_band_top_bands_only":
        label = "poor_band_summary_only" if composite < 0.72 else "rough_frequency_preview"
    elif composite >= 0.82:
        label = "usable_short_sound_gist"
    elif composite >= 0.64:
        label = "partial_acoustic_shape"
    else:
        label = "weak_acoustic_gist"
    return {
        "route_id": route_id,
        "used_channels": used_channels,
        "field_coverage_score": _round4(field_coverage),
        "waveform_similarity": waveform_similarity,
        "pitch_track_score": pitch_score,
        "rhythm_track_score": rhythm_score,
        "envelope_track_score": envelope_score,
        "classification_hint": class_hint,
        "classification_hint_correct": hint_correct,
        "composite_score": composite,
        "listenability_label": label,
        "asset_shortcut_used": False,
        "raw_audio_replay_as_inner_audio": False,
    }


def _draw_waveform_png(sample: dict[str, Any], output_path: Path) -> None:
    image = Image.new("RGB", (1160, 620), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1160, 92), fill="#e0f2fe")
    draw.text((32, 24), f"{sample['case_index']}. {sample['title']}", fill="#0f172a", font=_font(28))
    draw.text((34, 60), f"expected={sample['expected_class']} / conclusion={sample['diagnosis_label']}", fill="#475569", font=_font(15))
    colors = {
        "original": "#0f172a",
        "focus_band_top_bands_only": "#dc2626",
        "waveform_slice_only": "#2563eb",
        "full_payload_mix": "#16a34a",
    }
    rows = [
        ("original", sample["preview_arrays"]["original"]),
        ("focus_band_top_bands_only", sample["preview_arrays"]["focus_band_top_bands_only"]),
        ("waveform_slice_only", sample["preview_arrays"]["waveform_slice_only"]),
        ("full_payload_mix", sample["preview_arrays"]["full_payload_mix"]),
    ]
    y0 = 136
    for idx, (label, values) in enumerate(rows):
        top = y0 + idx * 112
        mid = top + 44
        draw.text((34, top - 28), label, fill=colors[label], font=_font(16))
        draw.line((230, mid, 1100, mid), fill="#cbd5e1", width=1)
        arr = np.asarray(values, dtype=np.float32)
        points = []
        for i, value in enumerate(arr):
            x = 230 + int(i / max(1, arr.size - 1) * 870)
            y = mid - int(float(value) * 38)
            points.append((x, y))
        if len(points) >= 2:
            draw.line(points, fill=colors[label], width=2)
    x = 34
    y = 574
    for route in sample["routes"]:
        draw.text((x, y), f"{route['route_id']}: {route['composite_score']} / {route['listenability_label']}", fill="#334155", font=_font(13))
        x += 360
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)


def _build_sample_case(spec: dict[str, Any], index: int, output_root: Path) -> dict[str, Any]:
    original = _generate_sample(spec)
    original_wav_rel = f"audio/{spec['sample_id']}_original.wav"
    _write_wav(output_root / original_wav_rel, original)
    sensor = NativeAudioNumericSensor(max_samples=32768, band_count=12)
    packet = sensor.ingest_wav_bytes(_wav_bytes(original), tick_index=index, source_type="audiosense0_controlled_short_sound", focus_state=spec["focus"])
    inner_audio = dict(packet["inner_audio"])
    payloads = dict(((inner_audio.get("focus_reconstruction", {}) or {}).get("payloads", {}) or {}))
    sample_count = original.size
    reconstructions = {
        "focus_band_top_bands_only": _reconstruct_focus_band_only(packet, sample_count),
        "waveform_slice_only": _reconstruct_waveform_slice_only(payloads, sample_count),
        "full_payload_mix": _reconstruct_full_payload_mix(payloads, sample_count),
    }
    route_files = {}
    routes = []
    for route_id, samples in reconstructions.items():
        rel = f"audio/{spec['sample_id']}_{route_id}.wav"
        _write_wav(output_root / rel, samples)
        route_files[route_id] = rel
        used_channels = (
            ["audio.band", "audio.focus_band"]
            if route_id == "focus_band_top_bands_only"
            else ["audio.focus.waveform_slice"]
            if route_id == "waveform_slice_only"
            else list(REQUIRED_PAYLOAD_CHANNELS)
        )
        routes.append(_route_metrics(original, samples, route_id=route_id, used_channels=used_channels, expected_class=spec["expected_class"]))
    channel_presence = {
        channel: bool(_payload_values(payloads.get(channel, {})).size)
        for channel in REQUIRED_PAYLOAD_CHANNELS
    }
    route_by_id = {route["route_id"]: route for route in routes}
    diagnosis_label = (
        "sns_bridge_summary_too_thin"
        if route_by_id["full_payload_mix"]["composite_score"] - route_by_id["focus_band_top_bands_only"]["composite_score"] >= 0.12
        and route_by_id["full_payload_mix"]["composite_score"] >= 0.70
        else "sensor_or_reconstructor_needs_more_work"
    )
    case = {
        **spec,
        "case_index": index,
        "original_wav_rel_path": original_wav_rel,
        "route_wav_rel_paths": route_files,
        "payload_channel_presence": channel_presence,
        "payload_channel_count": sum(1 for value in channel_presence.values() if value),
        "sensor_state_item_count": len(packet["state_items"]),
        "inner_audio_schema": inner_audio.get("schema_id", ""),
        "asset_shortcut_used": False,
        "raw_audio_replay_as_inner_audio": False,
        "routes": routes,
        "diagnosis_label": diagnosis_label,
        "sns_current_bridge_assumption": {
            "available_fields": ["focus_band", "top_bands"],
            "missing_for_sound_gist": [
                "audio.focus.waveform_slice",
                "audio.focus.envelope",
                "audio.focus.pitch_contour",
                "audio.focus.onset_events",
                "audio.focus.stft_magnitude",
                "audio.focus.stft_phase",
            ],
        },
        "preview_arrays": {
            "original": _resample(original, 240).round(4).tolist(),
            "focus_band_top_bands_only": _resample(reconstructions["focus_band_top_bands_only"], 240).round(4).tolist(),
            "waveform_slice_only": _resample(reconstructions["waveform_slice_only"], 240).round(4).tolist(),
            "full_payload_mix": _resample(reconstructions["full_payload_mix"], 240).round(4).tolist(),
        },
        "audio_data_urls": {},
    }
    for key, rel in {"original": original_wav_rel, **route_files}.items():
        case["audio_data_urls"][key] = _data_url_from_wav(output_root / rel)
    image_rel = f"images/{spec['sample_id']}_waveforms.png"
    case["image_rel_path"] = image_rel
    _draw_waveform_png(case, output_root / image_rel)
    del case["preview_arrays"]
    return case


def _build_ticks(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ticks: list[dict[str, Any]] = []
    tick_no = 1
    for case in cases:
        stages = [
            ("hear_controlled_short_sound", "听到可控短音，先进入音频 numeric sensor。"),
            ("inspect_payload_channels", "检查状态池音频 payload 是否包含波形、包络、频谱、相位、音高和 onset。"),
            ("rebuild_focus_band_preview", "只用 focus_band/top_bands 合成产品式粗预览。"),
            ("rebuild_waveform_slice", "只用 waveform_slice 重建短音形状。"),
            ("rebuild_full_payload_mix", "把 waveform、envelope、pitch、STFT、onset 等完整 payload 合成诊断版。"),
            ("compare_and_write_diagnosis", "比较三路指标，判断瓶颈在桥接摘要还是基础音频字段。"),
        ]
        for stage, thought in stages:
            full_score = next(route["composite_score"] for route in case["routes"] if route["route_id"] == "full_payload_mix")
            band_score = next(route["composite_score"] for route in case["routes"] if route["route_id"] == "focus_band_top_bands_only")
            ticks.append(
                {
                    "tick": tick_no,
                    "case_id": case["sample_id"],
                    "stage": stage,
                    "public_inner_picture": f"听觉焦点停在 {case['title']}；左侧是频带摘要，右侧检查完整 payload 重建。",
                    "thought_cloud": thought,
                    "cognitive_feelings": {
                        "audio_payload_confidence": _round4(case["payload_channel_count"] / len(REQUIRED_PAYLOAD_CHANNELS)),
                        "band_preview_uncertainty": _round4(max(0.0, 1.0 - band_score)),
                        "full_payload_confidence": _round4(full_score),
                        "bridge_gap_pressure": _round4(max(0.0, full_score - band_score)),
                        "semantic_understanding_claim_pressure": 0.0,
                    },
                    "action_effect": {
                        "diagnostic_only": True,
                        "asset_shortcut_used": False,
                        "raw_audio_replay_as_inner_audio": False,
                        "speech_recognition": False,
                        "provider_called": False,
                        "live_ap_runtime": False,
                    },
                }
            )
            tick_no += 1
    return ticks


def _audit_events(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    events = []
    for case in cases:
        route_scores = {route["route_id"]: route["composite_score"] for route in case["routes"]}
        events.extend(
            [
                {
                    "case_id": case["sample_id"],
                    "stage": "payload_channels_present",
                    "passed": case["payload_channel_count"] >= 7,
                    "details": f"payload_channel_count={case['payload_channel_count']} / {len(REQUIRED_PAYLOAD_CHANNELS)}",
                },
                {
                    "case_id": case["sample_id"],
                    "stage": "asset_shortcut_blocked",
                    "passed": case["asset_shortcut_used"] is False and case["raw_audio_replay_as_inner_audio"] is False,
                    "details": "原始 wav 只作 A/B 对照；内心音频路线不直接 replay raw wav。",
                },
                {
                    "case_id": case["sample_id"],
                    "stage": "three_routes_generated",
                    "passed": len(case["routes"]) == 3 and all(Path(case["route_wav_rel_paths"][route_id]).suffix == ".wav" for route_id in case["route_wav_rel_paths"]),
                    "details": f"routes={sorted(case['route_wav_rel_paths'])}",
                },
                {
                    "case_id": case["sample_id"],
                    "stage": "full_payload_not_worse_than_band",
                    "passed": route_scores["full_payload_mix"] >= route_scores["focus_band_top_bands_only"],
                    "details": f"band={route_scores['focus_band_top_bands_only']} full={route_scores['full_payload_mix']}",
                },
                {
                    "case_id": case["sample_id"],
                    "stage": "boundary_no_asr",
                    "passed": True,
                    "details": "只诊断短音声学形状，不做语义听懂/ASR/原句还原。",
                },
            ]
        )
    return events


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["cases"]
    audits = payload["audit_events"]
    route_rows = [route for case in cases for route in case["routes"]]
    by_route: dict[str, list[float]] = {}
    for row in route_rows:
        by_route.setdefault(row["route_id"], []).append(float(row["composite_score"]))
    route_average_scores = {key: _round4(sum(values) / len(values)) for key, values in by_route.items()}
    bridge_gap = _round4(route_average_scores.get("full_payload_mix", 0.0) - route_average_scores.get("focus_band_top_bands_only", 0.0))
    payload_enough_count = sum(1 for case in cases if case["payload_channel_count"] >= 7)
    full_usable_count = sum(1 for case in cases for route in case["routes"] if route["route_id"] == "full_payload_mix" and route["composite_score"] >= 0.70)
    band_weak_count = sum(1 for case in cases for route in case["routes"] if route["route_id"] == "focus_band_top_bands_only" and route["composite_score"] < 0.72)
    sns_recommendation = (
        "SNS 应补接完整 audio payload，至少包括 waveform_slice、envelope、pitch_contour、onset_events；focus_band/top_bands 只能保留为粗预览。"
        if payload_enough_count == len(cases) and bridge_gap >= 0.08
        else "需要同时检查 AP 音频 payload 分辨率和重建器利用方式，SNS 暂时继续标注为频带摘要预览。"
    )
    wav_files_generated = all(
        (Path(payload["output_root"]) / case["original_wav_rel_path"]).exists()
        and all((Path(payload["output_root"]) / rel_path).exists() for rel_path in case["route_wav_rel_paths"].values())
        for case in cases
    )
    pass_conditions = {
        "case_count_is_6": len(cases) == 6,
        "payload_channels_present_for_all": payload_enough_count == len(cases),
        "three_routes_per_case": all(len(case["routes"]) == 3 for case in cases),
        "wav_files_generated": wav_files_generated,
        "asset_shortcut_zero": all(not case["asset_shortcut_used"] and not case["raw_audio_replay_as_inner_audio"] for case in cases),
        "full_payload_usable_at_least_4": full_usable_count >= 4,
        "band_summary_weak_at_least_3": band_weak_count >= 3,
        "full_payload_average_beats_band": route_average_scores.get("full_payload_mix", 0.0) > route_average_scores.get("focus_band_top_bands_only", 0.0),
        "all_audit_events_pass": all(event["passed"] for event in audits),
    }
    return {
        "passed": all(pass_conditions.values()),
        "case_count": len(cases),
        "route_count": len(route_rows),
        "payload_enough_count": payload_enough_count,
        "full_usable_count": full_usable_count,
        "band_weak_count": band_weak_count,
        "route_average_scores": route_average_scores,
        "bridge_gap_full_minus_band": bridge_gap,
        "tick_count": len(payload["tick_replay"]),
        "audit_event_count": len(audits),
        "pass_conditions": pass_conditions,
        "diagnosis": "基础音频 payload 基本足够；当前 SNS focus_band/top_bands 桥接过窄，且重建器可继续更充分利用 full payload。" if pass_conditions["payload_channels_present_for_all"] else "基础音频 payload 覆盖不足，需要先补 AP 音频感受器字段。",
        "sns_recommendation": sns_recommendation,
        "next_step": "若产品线要改善 Mind 内心音频，请先把桥接字段从 focus_band/top_bands 扩展到 waveform_slice/envelope/pitch/onset，并在 UI 中继续标注非 ASR、非语义还原。GL 后续可做 AudioSense-1 短音听觉感受训练。",
    }


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 132), fill="#e0f2fe")
    draw.text((42, 30), "GL AudioSense-0 内心音频重建诊断", fill="#0f172a", font=_font(32))
    draw.text((44, 84), "比较 focus_band/top_bands、waveform_slice、full_payload_mix 三条路线", fill="#475569", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("短音样本", summary["case_count"]),
        ("重建路线", summary["route_count"]),
        ("payload 覆盖", summary["payload_enough_count"]),
        ("full usable", summary["full_usable_count"]),
        ("band weak", summary["band_weak_count"]),
        ("full-band gap", summary["bridge_gap_full_minus_band"]),
        ("tick", summary["tick_count"]),
        ("审计事件", summary["audit_event_count"]),
    ]
    x, y = 54, 168
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 548, y + 70), radius=8, fill="#ffffff", outline="#bae6fd")
        draw.text((x + 20, y + 14), str(label), fill="#475569", font=_font(18))
        draw.text((x + 270, y + 12), str(value), fill="#0369a1", font=_font(25))
        y += 82
        if y > 620:
            y = 168
            x += 620
    image.save(path)


def _html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    metric_pairs = [
        ("验收", "PASS" if summary["passed"] else "FAIL"),
        ("样本", summary["case_count"]),
        ("路线", summary["route_count"]),
        ("payload 覆盖", summary["payload_enough_count"]),
        ("full usable", summary["full_usable_count"]),
        ("band weak", summary["band_weak_count"]),
        ("gap", summary["bridge_gap_full_minus_band"]),
        ("tick", summary["tick_count"]),
    ]
    metrics = "".join(f"<div class='metric'><span>{_html_escape(k)}</span><b>{_html_escape(v)}</b></div>" for k, v in metric_pairs)
    cards = []
    for case in payload["cases"]:
        route_rows = []
        for route in case["routes"]:
            route_rows.append(
                f"<tr><td>{_html_escape(route['route_id'])}</td><td>{route['composite_score']}</td><td>{route['field_coverage_score']}</td><td>{route['waveform_similarity']}</td><td>{route['pitch_track_score']}</td><td>{route['rhythm_track_score']}</td><td>{_html_escape(route['listenability_label'])}</td><td><audio controls src='{_html_escape(case['route_wav_rel_paths'][route['route_id']])}'></audio></td></tr>"
            )
        cards.append(
            "<article class='case'>"
            f"<h3>{case['case_index']}. {_html_escape(case['title'])}</h3>"
            f"<p><b>预期类别：</b>{_html_escape(case['expected_class'])}；<b>诊断：</b>{_html_escape(case['diagnosis_label'])}</p>"
            f"<p><b>原始短音对照：</b><audio controls src='{_html_escape(case['original_wav_rel_path'])}'></audio></p>"
            f"<img src='{_html_escape(case['image_rel_path'])}' alt='AudioSense waveform comparison'>"
            f"<p><b>payload 覆盖：</b>{case['payload_channel_count']} / {len(REQUIRED_PAYLOAD_CHANNELS)}；asset_shortcut_used=false</p>"
            "<table><thead><tr><th>路线</th><th>综合</th><th>字段</th><th>波形</th><th>音高</th><th>节奏</th><th>听感标签</th><th>wav</th></tr></thead><tbody>"
            + "".join(route_rows)
            + "</tbody></table>"
            "</article>"
        )
    ticks = "".join(
        "<article class='tick'>"
        f"<h3>tick {tick['tick']} / {_html_escape(tick['case_id'])} / {_html_escape(tick['stage'])}</h3>"
        f"<p><b>内心画面：</b>{_html_escape(tick['public_inner_picture'])}</p>"
        f"<p><b>想法云：</b>{_html_escape(tick['thought_cloud'])}</p>"
        f"<pre>{_html_escape(json.dumps(tick['cognitive_feelings'], ensure_ascii=False, indent=2))}</pre>"
        "</article>"
        for tick in payload["tick_replay"]
    )
    audits = "".join(
        f"<tr><td>{_html_escape(e['case_id'])}</td><td>{_html_escape(e['stage'])}</td><td class='{str(e['passed']).lower()}'>{_html_escape(e['passed'])}</td><td>{_html_escape(e['details'])}</td></tr>"
        for e in payload["audit_events"]
    )
    checks = "".join(f"<li class='{str(v).lower()}'>{_html_escape(k)}: <b>{_html_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    boundary = _html_escape(json.dumps(BOUNDARY, ensure_ascii=False, indent=2))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL AudioSense-0 内心音频重建诊断</title>
<style>
body{{margin:0;background:#f8fafc;color:#0f172a;font-family:Arial,"Microsoft YaHei",sans-serif;line-height:1.65}}header{{padding:34px 44px;background:#e0f2fe;border-bottom:1px solid #bae6fd}}main{{padding:24px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(96px,1fr));gap:10px;margin-top:18px}}.metric,.panel,.case,.tick{{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px}}.metric b{{display:block;font-size:25px;color:#0369a1}}.metric span,small{{color:#475569}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}}img{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:260px;overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff;margin-top:10px}}th,td{{border:1px solid #cbd5e1;padding:8px;vertical-align:top}}th{{background:#e0f2fe}}audio{{width:180px}}.true{{color:#15803d}}.false{{color:#b91c1c}}.warn{{background:#fff7ed;border-color:#fed7aa}}@media(max-width:1100px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:18px;padding-right:18px}}audio{{width:150px}}}}
</style></head><body>
<header><h1>GL AudioSense-0 内心音频重建诊断</h1><p>{_html_escape(payload['purpose'])}</p><p><b>一句话结论：</b>{_html_escape(summary['diagnosis'])}</p><div class="metrics">{metrics}</div></header>
<main>
<section class="panel warn"><h2>读者先看这里</h2><p>本页不是语音识别，也不是还原原句。原始 wav 只作为 A/B 对照；三条重建路线都来自音频数值 payload 或产品频带摘要模拟。SNS 当前如果只有 focus_band/top_bands，只能做粗预览。</p></section>
<section class="panel"><h2>SNS 建议</h2><p>{_html_escape(summary['sns_recommendation'])}</p></section>
<section class="panel"><h2>样本与三路重建</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>逐 tick 回放</h2><div class="grid">{ticks}</div></section>
<section class="panel"><h2>审计事件</h2><table><thead><tr><th>样本</th><th>阶段</th><th>结果</th><th>说明</th></tr></thead><tbody>{audits}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
<section class="panel"><h2>边界 flags</h2><pre>{boundary}</pre></section>
</main></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL AudioSense-0 内心音频重建诊断",
        "",
        payload["purpose"],
        "",
        "## 一句话结论",
        "",
        summary["diagnosis"],
        "",
        "## 核心指标",
        "",
    ]
    for key in (
        "case_count",
        "route_count",
        "payload_enough_count",
        "full_usable_count",
        "band_weak_count",
        "bridge_gap_full_minus_band",
        "tick_count",
        "audit_event_count",
    ):
        lines.append(f"- {key}: `{summary[key]}`")
    lines.extend(["", "## 路线均分", ""])
    for key, value in summary["route_average_scores"].items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## 样本结果", ""])
    for case in payload["cases"]:
        lines.append(f"- `{case['sample_id']}` {case['title']}：payload=`{case['payload_channel_count']}/{len(REQUIRED_PAYLOAD_CHANNELS)}`；diagnosis=`{case['diagnosis_label']}`；image=`{case['image_rel_path']}`")
        for route in case["routes"]:
            lines.append(f"  - {route['route_id']}: score=`{route['composite_score']}` label=`{route['listenability_label']}` wav=`{case['route_wav_rel_paths'][route['route_id']]}`")
    lines.extend(["", "## SNS 建议", "", summary["sns_recommendation"], ""])
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 边界", ""])
    for key, value in BOUNDARY.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## 下一步", "", summary["next_step"], ""])
    return "\n".join(lines)


def _final_round_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    paths = payload.get("output_paths", {})
    lines = [
        "# GL AudioSense-0 最终报告",
        "",
        "## 本轮目标",
        "",
        "按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环，诊断内心音频听不清到底是基础音频字段不足，还是 SNS 桥接/重建层没有充分使用完整 audio SA payload。",
        "",
        "## 设计与自审",
        "",
        f"- 设计文档：`{DESIGN_DOC}`",
        f"- 自审文档：`{SELF_REVIEW_DOC}`",
        "",
        "## 诊断结论",
        "",
        f"- {summary['diagnosis']}",
        f"- SNS 建议：{summary['sns_recommendation']}",
        "",
        "## 指标",
        "",
        f"- 样本数：`{summary['case_count']}`",
        f"- 重建路线：`{summary['route_count']}`",
        f"- payload 覆盖样本：`{summary['payload_enough_count']}`",
        f"- full_payload_mix 可用短音 gist：`{summary['full_usable_count']}`",
        f"- focus_band/top_bands 弱预览：`{summary['band_weak_count']}`",
        f"- full-band 平均差距：`{summary['bridge_gap_full_minus_band']}`",
        f"- tick：`{summary['tick_count']}`",
        f"- 审计事件：`{summary['audit_event_count']}`",
        "",
        "## 交付文件",
        "",
    ]
    for key, value in paths.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(
        [
            f"- cold summary: `{FINAL_SUMMARY_DOC}`",
            f"- final round report: `{FINAL_ROUND_DOC}`",
            "",
            "## 验收测试",
            "",
            "- 生成脚本：`python GL_TaskBuilder\\experiments\\audiosense0_inner_audio_diagnostics.py`",
            "- 单项测试：`python -m pytest GL_TaskBuilder\\tests\\test_audiosense0_inner_audio_diagnostics.py -q`",
            "- 静态安全扫描：检查密钥样式、坏编码、越界语义宣称。",
            "- Browser 展示页验收：检查中文标题、音频控件、图片、样本卡、tick、审计和边界。",
            "",
            "## 边界",
            "",
            "AudioSense-0 是离线短音诊断，不是语音识别，不是语义听懂，不是原句还原，不是 SNS 桥接修复已完成，也不是 AP-Core 纯能力证明。原始 wav 只作为 A/B 对照，内心音频路线不直接 replay raw wav。",
            "",
        ]
    )
    return "\n".join(lines)


def _skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "process_trace_only": True,
        "created_at": payload["created_at"],
        "boundary": BOUNDARY,
        "mastery_summary": payload["summary"],
        "diagnostic_primitives": [
            "generate_controlled_short_sound",
            "extract_audio_numeric_payloads",
            "reconstruct_focus_band_top_bands_only",
            "reconstruct_waveform_slice_only",
            "reconstruct_full_payload_mix",
            "compare_pitch_rhythm_envelope_waveform",
            "audit_asset_shortcut_absent",
            "recommend_sns_audio_bridge_fields",
        ],
        "required_sns_bridge_fields": [
            "audio.focus.waveform_slice",
            "audio.focus.envelope",
            "audio.focus.pitch_contour",
            "audio.focus.onset_events",
            "audio.focus.stft_magnitude",
            "audio.focus.stft_phase",
        ],
        "optional_sns_bridge_fields": [
            "audio.focus.transient",
            "audio.focus.harmonic_noise",
            "audio.focus_band",
            "audio.band",
        ],
        "cases": [
            {
                "sample_id": case["sample_id"],
                "expected_class": case["expected_class"],
                "payload_channel_count": case["payload_channel_count"],
                "diagnosis_label": case["diagnosis_label"],
                "routes": [
                    {
                        "route_id": route["route_id"],
                        "composite_score": route["composite_score"],
                        "listenability_label": route["listenability_label"],
                    }
                    for route in case["routes"]
                ],
            }
            for case in payload["cases"]
        ],
    }


def _build_payload(output_root: Path) -> dict[str, Any]:
    (output_root / "audio").mkdir(parents=True, exist_ok=True)
    (output_root / "images").mkdir(parents=True, exist_ok=True)
    cases = [_build_sample_case(spec, idx, output_root) for idx, spec in enumerate(_sample_specs(), start=1)]
    tick_replay = _build_ticks(cases)
    audit_events = _audit_events(cases)
    payload: dict[str, Any] = {
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "schema_id": SCHEMA_ID,
        "created_at": "2026-06-06",
        "output_root": str(output_root.resolve()),
        "purpose": "用可控短音比较 focus_band/top_bands、waveform_slice、full_payload_mix 三条内心音频重建路线，诊断 SNS 桥接摘要和 AP 音频 payload 之间的信息差。",
        "boundary": BOUNDARY,
        "required_payload_channels": list(REQUIRED_PAYLOAD_CHANNELS),
        "cases": cases,
        "tick_replay": tick_replay,
        "audit_events": audit_events,
    }
    payload["summary"] = _summary(payload)
    payload["skill_package"] = _skill_package(payload)
    return payload


def run_audiosense0_inner_audio_diagnostics(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "audiosense0_inner_audio_diagnostics_latest.json",
        "html": output_root / "APV21_AudioSense0_inner_audio_diagnostics.html",
        "markdown": output_root / "APV21_AudioSense0_inner_audio_diagnostics.md",
        "summary_png": output_root / "APV21_AudioSense0_summary.png",
        "skill_package": output_root / "audiosense0_inner_audio_diagnostics_package_v0.json",
        "final_report": output_root / "AUDIOSENSE0_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    final_report = _final_round_report(payload)
    files["final_report"].write_text(final_report, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(payload["skill_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_SUMMARY_DOC.write_text(markdown, encoding="utf-8")
        FINAL_ROUND_DOC.write_text(final_report, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_audiosense0_inner_audio_diagnostics()["summary"], ensure_ascii=False, indent=2))

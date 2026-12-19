from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import math
import socket
import subprocess
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np

from .models import SfxEvent


SAMPLE_RATE = 22050

MUSIC_BPM: dict[str, float] = {
    "upbeat_tech": 124.0,
    "ambient_pulse": 104.0,
    "lo_fi_chill": 90.0,
    "cinematic_build": 110.0,
    "clean_corporate": 116.0,
    "dark_focus_beat": 126.0,
    "warm_acoustic_pulse": 96.0,
    "none": 120.0,
}

NEURAL_VOICES: list[dict[str, str]] = [
    {"id": "en-IN-PrabhatNeural", "label": "Prabhat · Indian English (Natural Reels Male)", "lang": "en-IN", "style": "reels"},
    {"id": "en-IN-NeerjaNeural", "label": "Neerja · Indian English (Warm Expressive Female)", "lang": "en-IN", "style": "explainer"},
    {"id": "en-GB-RyanNeural", "label": "Ryan · British English (Crisp SaaS Launch Male)", "lang": "en-GB", "style": "launch"},
    {"id": "en-US-AndrewMultilingualNeural", "label": "Andrew · US English (Modern Creator Male)", "lang": "en-US", "style": "creator"},
    {"id": "en-US-AvaMultilingualNeural", "label": "Ava · US English (Smooth Explainer Female)", "lang": "en-US", "style": "explainer"},
    {"id": "en-US-BrianMultilingualNeural", "label": "Brian · US English (Documentary Deep Male)", "lang": "en-US", "style": "documentary"},
    {"id": "hi-IN-MadhurNeural", "label": "Madhur · Hindi / Hinglish (Conversational Male)", "lang": "hi-IN", "style": "reels"},
    {"id": "hi-IN-SwaraNeural", "label": "Swara · Hindi / Hinglish (Clear Natural Female)", "lang": "hi-IN", "style": "reels"},
]

_NEURAL_IDS = {v["id"] for v in NEURAL_VOICES}
_EDGE_OFFLINE_UNTIL: float = 0.0


def get_bpm_for_style(style: str) -> float:
    return MUSIC_BPM.get(style, 120.0)


def list_neural_voices() -> list[dict[str, str]]:
    return [dict(v) for v in NEURAL_VOICES]


def estimate_speech_duration(text: str, rate: int = 1) -> float:
    """Deterministic zero-LLM speech duration estimate matching Windows SAPI cadence."""
    clean = " ".join((text or "").split())
    if not clean:
        return 0.0
    words = len(clean.split())
    wps = max(1.4, min(3.8, 2.35 + int(rate) * 0.22))
    pauses = (clean.count(",") + clean.count(";") + clean.count(".")) * 0.14
    return round(max(2.0, words / wps + min(1.2, pauses) + 0.55), 2)


def compute_beat_grid(total_duration: float, bpm: float) -> list[float]:
    """Return all beat timestamps across [0, total_duration] for rhythmic cut syncing."""
    if total_duration <= 0.0 or bpm <= 0.0:
        return []
    beat_dur = 60.0 / bpm
    beats: list[float] = []
    t = 0.0
    while t <= total_duration + 1e-6:
        beats.append(round(t, 3))
        t += beat_dur
    return beats


def list_windows_voices() -> list[str]:
    """Query installed offline Windows SAPI voices via PowerShell."""
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode == 0:
            return [line.strip() for line in res.stdout.splitlines() if line.strip()]
    except Exception:
        pass
    return []


def _run_coro_sync(coro: Any) -> Any:
    """Execute an async coroutine safely whether or not an event loop is already running."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _rate_to_edge_str(rate: int) -> str:
    pct = max(-40, min(50, int(rate) * 9))
    return f"+{pct}%" if pct >= 0 else f"{pct}%"


def _trim_silence_wav(path: Path, pad_sec: float = 0.055, threshold: float = 0.014) -> float:
    """Trim dead leading/trailing silence in a WAV file for tight Reels pacing."""
    if not path.exists():
        return 0.0
    data = _read_wav_resampled(path, SAMPLE_RATE)
    if len(data) < int(0.15 * SAMPLE_RATE):
        return len(data) / float(SAMPLE_RATE)

    abs_env = np.abs(data)
    active = np.where(abs_env >= threshold)[0]
    if len(active) == 0:
        return len(data) / float(SAMPLE_RATE)

    pad = int(pad_sec * SAMPLE_RATE)
    start = max(0, int(active[0]) - pad)
    end = min(len(data), int(active[-1]) + pad + 1)
    trimmed = data[start:end]

    # Tiny 6ms anti-click fade on edges
    fade = min(len(trimmed) // 6, int(0.006 * SAMPLE_RATE))
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        trimmed = trimmed.copy()
        trimmed[:fade] *= ramp
        trimmed[-fade:] *= ramp[::-1]

    pcm = (np.clip(trimmed, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return len(trimmed) / float(SAMPLE_RATE)


def _decode_audio_to_wav(src_path: Path, out_wav: Path, sample_rate: int = SAMPLE_RATE) -> Path:
    """Decode any audio/video stream (.mp3, .m4a, .ogg, .wav, etc.) to mono PCM WAV via FFmpeg."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(src_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if res.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size < 64:
        raise RuntimeError(f"Audio decode failed for {src_path.name}: {res.stderr[-250:]}")
    return out_wav


def _load_audio_resampled(path: Path, target_rate: int = SAMPLE_RATE) -> np.ndarray:
    if path.suffix.lower() == ".wav":
        return _read_wav_resampled(path, target_rate)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        _decode_audio_to_wav(path, tmp_wav, target_rate)
        return _read_wav_resampled(tmp_wav, target_rate)
    finally:
        tmp_wav.unlink(missing_ok=True)


def analyze_music_beats(audio_path: Path) -> dict[str, Any]:
    """Detect real BPM and beat timestamps from an uploaded track using NumPy onset autocorrelation."""
    data = _load_audio_resampled(audio_path, SAMPLE_RATE)
    duration = len(data) / float(SAMPLE_RATE)
    if len(data) < SAMPLE_RATE:
        return {"bpm": 120.0, "duration": round(duration, 2), "beat_times": [0.0]}

    hop = 512
    frame_rate = SAMPLE_RATE / float(hop)
    n_frames = len(data) // hop
    if n_frames < 12:
        return {"bpm": 120.0, "duration": round(duration, 2), "beat_times": [0.0]}

    frames = data[: n_frames * hop].reshape(n_frames, hop)
    # Emphasize transient kicks & snares via high-difference energy + RMS
    rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-9)
    flux = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
    onset = flux * 0.72 + np.maximum(0.0, rms - np.mean(rms)) * 0.28

    # Smooth lightly & normalize
    if onset.max() > 1e-6:
        onset = onset / float(onset.max())

    min_bpm, max_bpm = 72.0, 168.0
    min_lag = max(2, int(round(60.0 * frame_rate / max_bpm)))
    max_lag = min(n_frames // 2, int(round(60.0 * frame_rate / min_bpm)))

    best_bpm = 120.0
    best_score = -1.0
    centered = onset - float(np.mean(onset))
    for lag in range(min_lag, max_lag + 1):
        ac = float(np.dot(centered[:-lag], centered[lag:]))
        bpm_cand = 60.0 * frame_rate / float(lag)
        # Gentle Gaussian prior around 116 BPM avoids 75 vs 150 octave errors
        prior = math.exp(-0.5 * ((bpm_cand - 116.0) / 34.0) ** 2)
        score = ac * prior
        if score > best_score:
            best_score = score
            best_bpm = bpm_cand

    best_bpm = float(round(max(70.0, min(170.0, best_bpm)), 1))
    beat_period = 60.0 / best_bpm

    # Pick optimal beat phase inside [0, beat_period)
    phase_steps = max(4, int(round(beat_period * frame_rate)))
    best_phase_idx = 0
    best_phase_energy = -1.0
    for p_idx in range(phase_steps):
        idxs = np.arange(p_idx, n_frames, phase_steps)
        e = float(np.mean(onset[idxs])) if len(idxs) else 0.0
        if e > best_phase_energy:
            best_phase_energy = e
            best_phase_idx = p_idx

    first_beat = best_phase_idx / frame_rate
    beat_times: list[float] = []
    t = first_beat
    window_frames = max(1, int(0.06 * frame_rate))
    while t <= duration - 0.05:
        center_f = int(round(t * frame_rate))
        lo = max(0, center_f - window_frames)
        hi = min(n_frames, center_f + window_frames + 1)
        if hi > lo:
            local_peak = lo + int(np.argmax(onset[lo:hi]))
            snapped = local_peak / frame_rate
            beat_times.append(round(float(snapped), 3))
        else:
            beat_times.append(round(float(t), 3))
        t += beat_period

    if not beat_times or beat_times[0] > 0.35:
        beat_times.insert(0, 0.0)

    return {
        "bpm": best_bpm,
        "duration": round(duration, 2),
        "beat_times": beat_times[:400],
    }


def _can_reach_edge_tts() -> bool:
    """Fast 2s TCP preflight so offline/sandboxed environments fail cleanly instead of stalling aiohttp."""
    try:
        with socket.create_connection(("speech.platform.bing.com", 443), timeout=2.0):
            return True
    except OSError:
        return False


def _synthesize_edge_tts(
    clean_text: str,
    out_path: Path,
    rate: int,
    voice_id: str,
) -> float | None:
    """Try synthesizing natural neural speech with free Microsoft Edge TTS (no API key)."""
    global _EDGE_OFFLINE_UNTIL
    if time.monotonic() < _EDGE_OFFLINE_UNTIL:
        return None
    if not _can_reach_edge_tts():
        _EDGE_OFFLINE_UNTIL = time.monotonic() + 45.0
        return None
    try:
        import edge_tts
    except Exception:
        return None

    rate_str = _rate_to_edge_str(rate)
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
        tmp_mp3 = Path(tf.name)

    async def _save() -> None:
        comm = edge_tts.Communicate(clean_text, voice=voice_id, rate=rate_str)
        await comm.save(str(tmp_mp3))

    try:
        _run_coro_sync(asyncio.wait_for(_save(), timeout=12.0))
        if not tmp_mp3.exists() or tmp_mp3.stat().st_size < 128:
            return None
        _decode_audio_to_wav(tmp_mp3, out_path, SAMPLE_RATE)
        dur = _trim_silence_wav(out_path, pad_sec=0.055, threshold=0.012)
        return max(1.2, dur) if dur > 0.2 else None
    except Exception:
        _EDGE_OFFLINE_UNTIL = time.monotonic() + 45.0
        return None
    finally:
        tmp_mp3.unlink(missing_ok=True)


def synthesize_wav(
    text: str,
    out_path: Path,
    rate: int = 1,
    voice_name: str | None = None,
) -> float:
    """Generate voiceover WAV via free Neural Edge TTS with automatic offline Windows SAPI fallback."""
    clean_text = " ".join((text or "").split())
    if not clean_text:
        write_silence_wav(out_path, 0.5)
        return 0.5

    out_path.parent.mkdir(parents=True, exist_ok=True)

    # 1) Try free Neural Voice first unless user explicitly requested a legacy SAPI desktop voice
    req_voice = (voice_name or "").strip()
    prefer_neural = (not req_voice) or (req_voice in _NEURAL_IDS) or ("Neural" in req_voice)
    if prefer_neural:
        edge_id = req_voice if ("Neural" in req_voice) else NEURAL_VOICES[0]["id"]
        neural_dur = _synthesize_edge_tts(clean_text, out_path, rate=rate, voice_id=edge_id)
        if neural_dur is not None:
            return neural_dur

    # 2) Offline fallback: Windows System.Speech.Synthesis
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as tf:
        tf.write(clean_text)
        txt_path = Path(tf.name)

    try:
        voice_select = ""
        if req_voice and "Neural" not in req_voice:
            safe_voice = req_voice.replace("'", "''")
            voice_select = f"try {{ $s.SelectVoice('{safe_voice}') }} catch {{}}; "

        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {max(-5, min(5, int(rate)))}; "
            "$s.Volume = 100; "
            f"{voice_select}"
            f"$s.SetOutputToWaveFile('{str(out_path).replace(chr(39), chr(39)*2)}'); "
            f"$txt = [System.IO.File]::ReadAllText('{str(txt_path).replace(chr(39), chr(39)*2)}', [System.Text.Encoding]::UTF8); "
            "$s.Speak($txt); "
            "$s.Dispose()"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0 or not out_path.exists() or out_path.stat().st_size < 100:
            est = max(2.2, len(clean_text.split()) / 2.5 + 0.6)
            write_silence_wav(out_path, est)
            return est

        return max(1.2, _trim_silence_wav(out_path, pad_sec=0.06, threshold=0.012))
    finally:
        txt_path.unlink(missing_ok=True)


def get_wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / float(rate or SAMPLE_RATE)


def write_silence_wav(path: Path, duration: float, sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = max(1, int(duration * sample_rate))
    zeros = np.zeros(n_samples, dtype=np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(zeros.tobytes())


def _read_wav_resampled(path: Path, target_rate: int = SAMPLE_RATE) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        width = wf.getsampwidth()
        rate = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    if width == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif width == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)

    if rate != target_rate and len(data) > 1:
        old_idx = np.linspace(0, len(data) - 1, num=len(data))
        new_len = max(1, int(len(data) * target_rate / rate))
        new_idx = np.linspace(0, len(data) - 1, num=new_len)
        data = np.interp(new_idx, old_idx, data).astype(np.float32)

    return data


def _synth_sfx(kind: str, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    """Procedural UI sound effects in pure NumPy (zero external files)."""
    if kind == "pop":
        dur = 0.085
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        freq = np.linspace(380.0, 920.0, len(t), dtype=np.float32)
        phase = 2.0 * math.pi * np.cumsum(freq) / sample_rate
        env = np.exp(-t * 42.0)
        return (np.sin(phase) * env * 0.42).astype(np.float32)

    if kind == "click":
        dur = 0.045
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        rng = np.random.default_rng(7)
        noise = rng.normal(0.0, 1.0, len(t)).astype(np.float32)
        env = np.exp(-t * 110.0)
        tone = np.sin(2.0 * math.pi * 1450.0 * t) * np.exp(-t * 90.0)
        return ((noise * 0.25 + tone * 0.75) * env * 0.48).astype(np.float32)

    if kind == "key":
        dur = 0.025
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        tone = np.sin(2.0 * math.pi * 1900.0 * t) * np.exp(-t * 150.0)
        return (tone * 0.24).astype(np.float32)

    if kind == "whoosh":
        dur = 0.26
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        rng = np.random.default_rng(19)
        noise = rng.normal(0.0, 1.0, len(t)).astype(np.float32)
        # Simple low-pass smoothing + bell envelope
        k = np.ones(9, dtype=np.float32) / 9.0
        smooth = np.convolve(noise, k, mode="same")
        env = np.sin(math.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.4
        return (smooth * env * 0.34).astype(np.float32)

    if kind == "chime":
        dur = 0.42
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        n1 = np.sin(2.0 * math.pi * 587.33 * t) * np.exp(-t * 9.0)
        n2_mask = (t >= 0.08).astype(np.float32)
        n2_t = np.maximum(0.0, t - 0.08)
        n2 = np.sin(2.0 * math.pi * 880.0 * n2_t) * np.exp(-n2_t * 7.5) * n2_mask
        return ((n1 * 0.5 + n2 * 0.7) * 0.42).astype(np.float32)

    if kind == "slide_in":
        dur = 0.18
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        freq = np.linspace(210.0, 620.0, len(t), dtype=np.float32)
        phase = 2.0 * math.pi * np.cumsum(freq) / sample_rate
        env = np.maximum(0.0, np.sin(math.pi * np.clip(t / dur, 0.0, 1.0))) ** 1.2
        return (np.sin(phase) * env * 0.32).astype(np.float32)

    if kind == "notification":
        dur = 0.22
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        n1 = np.sin(2.0 * math.pi * 784.0 * t) * np.exp(-t * 16.0)
        n2_mask = (t >= 0.075).astype(np.float32)
        n2_t = np.maximum(0.0, t - 0.075)
        n2 = np.sin(2.0 * math.pi * 987.77 * n2_t) * np.exp(-n2_t * 13.0) * n2_mask
        return ((n1 * 0.45 + n2 * 0.65) * 0.44).astype(np.float32)

    if kind == "sparkle":
        dur = 0.18
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        freqs = (2093.0, 2637.0, 3136.0, 3951.0)
        wave_sum = np.zeros_like(t)
        for i, f in enumerate(freqs):
            delay = i * 0.025
            dt = np.maximum(0.0, t - delay)
            m = (t >= delay).astype(np.float32)
            wave_sum += np.sin(2.0 * math.pi * f * dt) * np.exp(-dt * 28.0) * m
        return (wave_sum * 0.14).astype(np.float32)

    if kind == "bass_drop":
        dur = 0.32
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        freq = 40.0 + 95.0 * np.exp(-t * 16.0)
        phase = 2.0 * math.pi * np.cumsum(freq) / sample_rate
        env = np.exp(-t * 9.5)
        sub = np.sin(phase) * env
        punch = np.sin(2.0 * math.pi * 160.0 * t) * np.exp(-t * 48.0) * 0.35
        return ((sub * 0.65 + punch) * 0.62).astype(np.float32)

    if kind == "snap":
        dur = 0.035
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        rng = np.random.default_rng(31)
        noise = rng.normal(0.0, 1.0, len(t)).astype(np.float32)
        env = np.exp(-t * 145.0)
        tone = np.sin(2.0 * math.pi * 2200.0 * t) * np.exp(-t * 115.0)
        return ((noise * 0.32 + tone * 0.68) * env * 0.42).astype(np.float32)

    if kind == "ding":
        dur = 0.48
        t = np.arange(int(dur * sample_rate), dtype=np.float32) / sample_rate
        fund = np.sin(2.0 * math.pi * 880.0 * t) * np.exp(-t * 7.5)
        over = np.sin(2.0 * math.pi * 1760.0 * t) * np.exp(-t * 14.0) * 0.35
        return ((fund + over) * 0.38).astype(np.float32)

    return np.zeros(1, dtype=np.float32)


def generate_music_track(duration: float, style: str, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    """Generate a crisp, royalty-free procedural synth groove in pure NumPy."""
    n_samples = max(1, int(duration * sample_rate))
    if style == "none":
        return np.zeros(n_samples, dtype=np.float32)

    t = np.arange(n_samples, dtype=np.float32) / sample_rate
    bpm = get_bpm_for_style(style)
    beat_dur = 60.0 / bpm

    if style == "lo_fi_chill":
        # Warm 7th chords + lazy kick + soft crackle + brushed off-beat hat
        chords = [
            (261.63, 329.63, 392.00, 493.88),  # Cmaj7
            (220.00, 261.63, 329.63, 392.00),  # Am7
            (293.66, 349.23, 440.00, 523.25),  # Dm7
            (196.00, 246.94, 293.66, 349.23),  # G7
        ]
        bar_dur = beat_dur * 4.0
        pad = np.zeros(n_samples, dtype=np.float32)
        bar_pos = np.mod(t, bar_dur * len(chords))
        for idx, freqs in enumerate(chords):
            mask = ((bar_pos >= idx * bar_dur) & (bar_pos < (idx + 1) * bar_dur)).astype(np.float32)
            local_t = np.clip((bar_pos - idx * bar_dur) / bar_dur, 0.0, 1.0)
            env = np.maximum(0.0, np.sin(math.pi * local_t)) ** 0.35
            chord_wave = sum(np.sin(2.0 * math.pi * f * t + 0.02 * np.sin(2.0 * math.pi * 1.2 * t)) for f in freqs) / len(freqs)
            pad += chord_wave * mask * env

        # Half-time lazy kick + soft snare on beats 2 & 4
        kick_period = beat_dur * 2.0
        k_phase = np.mod(t, kick_period)
        kick = np.sin(2.0 * math.pi * (48.0 + 70.0 * np.exp(-k_phase * 28.0)) * k_phase) * np.exp(-k_phase * 15.0)

        beat_idx = np.floor(t / beat_dur)
        snare_phase = np.mod(t, beat_dur)
        is_backbeat = (np.mod(beat_idx, 2) == 1).astype(np.float32)
        rng = np.random.default_rng(101)
        snare_noise = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
        snare = snare_noise * np.exp(-snare_phase * 34.0) * is_backbeat * 0.08

        # Gentle warm crackle texture
        crackle = (rng.uniform(-1.0, 1.0, n_samples).astype(np.float32) ** 5) * 0.035
        mix = pad * 0.24 + kick * 0.28 + snare + crackle
    elif style == "cinematic_build":
        # Progressive atmospheric pad -> sub pulse -> rhythmic rise -> climax
        chords = [
            (196.00, 293.66, 392.00),
            (174.61, 261.63, 349.23),
            (220.00, 329.63, 440.00),
            (164.81, 246.94, 329.63),
        ]
        bar_dur = beat_dur * 4.0
        pad = np.zeros(n_samples, dtype=np.float32)
        bar_pos = np.mod(t, bar_dur * len(chords))
        prog = np.clip(t / max(0.5, duration), 0.0, 1.0)
        energy_curve = np.where(prog < 0.75, 0.25 + 0.75 * (prog / 0.75) ** 1.3, 1.0 - 0.35 * ((prog - 0.75) / 0.25))

        for idx, freqs in enumerate(chords):
            mask = ((bar_pos >= idx * bar_dur) & (bar_pos < (idx + 1) * bar_dur)).astype(np.float32)
            local_t = np.clip((bar_pos - idx * bar_dur) / bar_dur, 0.0, 1.0)
            env = np.maximum(0.0, np.sin(math.pi * local_t)) ** 0.4
            chord_wave = sum(np.sin(2.0 * math.pi * f * t) + 0.35 * np.sin(2.0 * math.pi * (f * 2.0) * t) for f in freqs) / (len(freqs) * 1.35)
            pad += chord_wave * mask * env

        beat_phase = np.mod(t, beat_dur)
        pulse_gate = (prog >= 0.22).astype(np.float32)
        kick = np.sin(2.0 * math.pi * (46.0 + 75.0 * np.exp(-beat_phase * 34.0)) * beat_phase) * np.exp(-beat_phase * 20.0) * pulse_gate

        step_dur = beat_dur * 0.5
        step_phase = np.mod(t, step_dur)
        arp_gate = (prog >= 0.45).astype(np.float32)
        arp = np.sin(2.0 * math.pi * 587.33 * t) * np.exp(-step_phase * 24.0) * 0.08 * arp_gate

        mix = (pad * 0.22 + kick * 0.30 + arp) * energy_curve
    elif style == "clean_corporate":
        # Crisp launch marimba-pluck + clean shaker + balanced sub (Fluentio Video 1 feel)
        chords = [
            (261.63, 329.63, 392.00),  # C
            (196.00, 246.94, 293.66),  # G
            (220.00, 261.63, 329.63),  # Am
            (174.61, 220.00, 261.63),  # F
        ]
        bar_dur = beat_dur * 4.0
        pad = np.zeros(n_samples, dtype=np.float32)
        bar_pos = np.mod(t, bar_dur * len(chords))
        for idx, freqs in enumerate(chords):
            mask = ((bar_pos >= idx * bar_dur) & (bar_pos < (idx + 1) * bar_dur)).astype(np.float32)
            local_t = np.clip((bar_pos - idx * bar_dur) / bar_dur, 0.0, 1.0)
            env = np.maximum(0.0, np.sin(math.pi * local_t)) ** 0.35
            chord_wave = sum(np.sin(2.0 * math.pi * f * t) for f in freqs) / 3.0
            pad += chord_wave * mask * env

        step_dur = beat_dur * 0.5
        step_phase = np.mod(t, step_dur)
        step_idx = np.floor(t / step_dur).astype(np.int32)
        pluck_notes = np.array([523.25, 659.25, 783.99, 659.25, 440.00, 523.25, 659.25, 587.33], dtype=np.float32)
        f_seq = pluck_notes[np.mod(step_idx, len(pluck_notes))]
        pluck = np.sin(2.0 * math.pi * f_seq * t) * np.exp(-step_phase * 22.0) * 0.14

        beat_phase = np.mod(t, beat_dur)
        kick = np.sin(2.0 * math.pi * (50.0 + 78.0 * np.exp(-beat_phase * 36.0)) * beat_phase) * np.exp(-beat_phase * 24.0)
        rng = np.random.default_rng(77)
        shaker = rng.normal(0.0, 1.0, n_samples).astype(np.float32) * np.exp(-step_phase * 70.0) * 0.055
        mix = pad * 0.18 + pluck + kick * 0.28 + shaker
    elif style == "dark_focus_beat":
        # Tight Reels minimal percussion tick + atmospheric bass bed (Video 2 feel)
        bar_dur = beat_dur * 4.0
        sub_notes = (55.00, 65.41, 61.74, 49.00)
        bar_pos = np.mod(t, bar_dur * len(sub_notes))
        bass = np.zeros(n_samples, dtype=np.float32)
        for idx, f in enumerate(sub_notes):
            mask = ((bar_pos >= idx * bar_dur) & (bar_pos < (idx + 1) * bar_dur)).astype(np.float32)
            bass += (np.sin(2.0 * math.pi * f * t) + 0.35 * np.sin(2.0 * math.pi * f * 2.0 * t)) * mask

        beat_phase = np.mod(t, beat_dur)
        kick = np.sin(2.0 * math.pi * (44.0 + 88.0 * np.exp(-beat_phase * 42.0)) * beat_phase) * np.exp(-beat_phase * 24.0)
        step_dur = beat_dur * 0.5
        step_phase = np.mod(t, step_dur)
        tick = np.sin(2.0 * math.pi * 1650.0 * t) * np.exp(-step_phase * 95.0) * 0.055
        mix = bass * 0.17 + kick * 0.32 + tick
    elif style == "warm_acoustic_pulse":
        # Soft atmospheric pads + subtle finger snap on backbeat
        chords = [
            (293.66, 369.99, 440.00),  # D
            (246.94, 293.66, 369.99),  # Bm
            (196.00, 246.94, 293.66),  # G
            (220.00, 277.18, 329.63),  # A
        ]
        bar_dur = beat_dur * 4.0
        pad = np.zeros(n_samples, dtype=np.float32)
        bar_pos = np.mod(t, bar_dur * len(chords))
        for idx, freqs in enumerate(chords):
            mask = ((bar_pos >= idx * bar_dur) & (bar_pos < (idx + 1) * bar_dur)).astype(np.float32)
            local_t = np.clip((bar_pos - idx * bar_dur) / bar_dur, 0.0, 1.0)
            env = np.maximum(0.0, np.sin(math.pi * local_t)) ** 0.45
            chord_wave = sum(np.sin(2.0 * math.pi * f * t) for f in freqs) / 3.0
            pad += chord_wave * mask * env
        beat_idx = np.floor(t / beat_dur)
        beat_phase = np.mod(t, beat_dur)
        is_back = (np.mod(beat_idx, 2) == 1).astype(np.float32)
        snap = np.sin(2.0 * math.pi * 1850.0 * beat_phase) * np.exp(-beat_phase * 75.0) * is_back * 0.09
        kick = np.sin(2.0 * math.pi * (48.0 + 60.0 * np.exp(-beat_phase * 30.0)) * beat_phase) * np.exp(-beat_phase * 19.0) * (1.0 - is_back * 0.5)
        mix = pad * 0.22 + kick * 0.24 + snap
    else:
        chords = [
            (220.00, 261.63, 329.63),
            (174.61, 220.00, 261.63),
            (261.63, 329.63, 392.00),
            (196.00, 246.94, 293.66),
        ]
        bar_dur = beat_dur * 4.0
        pad = np.zeros(n_samples, dtype=np.float32)
        cycle_len = bar_dur * len(chords)
        bar_pos = np.mod(t, cycle_len)

        for idx, freqs in enumerate(chords):
            mask = ((bar_pos >= idx * bar_dur) & (bar_pos < (idx + 1) * bar_dur)).astype(np.float32)
            local_t = np.clip((bar_pos - idx * bar_dur) / bar_dur, 0.0, 1.0)
            env = np.maximum(0.0, np.sin(math.pi * local_t)) ** 0.45
            chord_wave = sum(np.sin(2.0 * math.pi * f * t) for f in freqs) / 3.0
            pad += chord_wave * mask * env

        # Pluck bass + kick
        beat_phase = np.mod(t, beat_dur)
        kick_env = np.exp(-beat_phase * (26.0 if style == "upbeat_tech" else 18.0))
        kick_freq = 52.0 + 82.0 * np.exp(-beat_phase * 38.0)
        kick = np.sin(2.0 * math.pi * kick_freq * beat_phase) * kick_env

        if style == "upbeat_tech":
            step_dur = beat_dur * 0.5
            step_phase = np.mod(t, step_dur)
            rng = np.random.default_rng(42)
            hat_noise = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
            hat_env = np.exp(-step_phase * 65.0) * (np.mod(np.floor(t / step_dur), 2) == 1).astype(np.float32)
            hat = hat_noise * hat_env * 0.09
            arp = np.sin(2.0 * math.pi * 440.0 * t) * np.exp(-step_phase * 22.0) * 0.08
        else:
            hat = 0.0
            arp = 0.0

        mix = pad * 0.20 + kick * 0.30 + hat + arp

    fade_n = min(n_samples // 4, int(0.6 * sample_rate))
    if fade_n > 0:
        ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        mix[:fade_n] *= ramp
        mix[-fade_n:] *= ramp[::-1]

    return np.nan_to_num(mix, nan=0.0, posinf=1.0, neginf=-1.0).astype(np.float32)


def mix_audio_master(
    total_duration: float,
    scene_audio_events: list[tuple[float, Path]],
    out_path: Path,
    sfx_events: list[SfxEvent] | None = None,
    sfx_enabled: bool = True,
    music_enabled: bool = True,
    music_style: str = "upbeat_tech",
    custom_music_wav: Path | None = None,
) -> Path:
    """Mix TTS speech, procedural music (auto-ducked), and timed UI SFX."""
    n_samples = max(1, int(total_duration * SAMPLE_RATE))
    speech = np.zeros(n_samples, dtype=np.float32)
    duck_mask = np.zeros(n_samples, dtype=np.float32)

    for start_sec, wav_path in scene_audio_events:
        if not wav_path or not wav_path.exists():
            continue
        clip = _read_wav_resampled(wav_path, SAMPLE_RATE)
        offset = max(0, int((start_sec + 0.16) * SAMPLE_RATE))
        end = min(n_samples, offset + len(clip))
        if end > offset:
            seg_len = end - offset
            speech[offset:end] += clip[:seg_len]
            duck_mask[offset:end] = 1.0

    sfx_track = np.zeros(n_samples, dtype=np.float32)
    if sfx_enabled and sfx_events:
        sfx_cache: dict[str, np.ndarray] = {}
        for ev in sfx_events:
            if ev.kind not in sfx_cache:
                sfx_cache[ev.kind] = _synth_sfx(ev.kind, SAMPLE_RATE)
            clip = sfx_cache[ev.kind]
            offset = max(0, int(ev.time * SAMPLE_RATE))
            end = min(n_samples, offset + len(clip))
            if end > offset:
                sfx_track[offset:end] += clip[: end - offset]

    if music_enabled and music_style != "none":
        if custom_music_wav and custom_music_wav.exists():
            raw_music = _load_audio_resampled(custom_music_wav, SAMPLE_RATE)
            if len(raw_music) > 0:
                repeats = int(math.ceil(n_samples / max(1, len(raw_music))))
                music = np.tile(raw_music, repeats)[:n_samples]
            else:
                music = generate_music_track(total_duration, music_style, SAMPLE_RATE)
        else:
            music = generate_music_track(total_duration, music_style, SAMPLE_RATE)

        kernel_len = int(0.25 * SAMPLE_RATE)
        if kernel_len > 1:
            kernel = np.ones(kernel_len, dtype=np.float32) / kernel_len
            smooth_speech = np.convolve(duck_mask, kernel, mode="same")
        else:
            smooth_speech = duck_mask
        music_gain = 0.34 * (1.0 - 0.72 * np.clip(smooth_speech, 0.0, 1.0))
        master = speech * 0.90 + music * music_gain + sfx_track * 0.72
    else:
        master = speech * 0.95 + sfx_track * 0.80

    master = np.nan_to_num(master, nan=0.0, posinf=1.0, neginf=-1.0)
    peak = float(np.max(np.abs(master))) if len(master) else 0.0
    if peak > 0.95:
        master = master * (0.95 / peak)

    pcm = (np.clip(master, -1.0, 1.0) * 32767.0).astype(np.int16)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return out_path


def suggest_social_music(
    topic: str = "",
    domain: str = "general_topic",
    bpm: float = 118.0,
    aspect_ratio: str = "16:9",
) -> list[dict[str, str]]:
    """Curate social-platform audio search queries & moods matched to topic, BPM, and format."""
    t_clean = (topic or "").strip()
    is_vertical = aspect_ratio in ("9:16", "1:1")
    bpm_int = int(round(bpm or 118))

    if domain == "tech_systems" or "product" in domain:
        return [
            {
                "platform": "Instagram Reels / TikTok",
                "mood": "Minimal Tech / SaaS Groove",
                "search_query": "clean minimal tech beat instrumental",
                "bpm_fit": f"{bpm_int - 6}–{bpm_int + 6} BPM",
                "why": "Soft plucks & crisp micro-perc keep focus on fast UI cuts and voiceover.",
            },
            {
                "platform": "YouTube Shorts / Library",
                "mood": "Future Bass Light / Crisp Pulse",
                "search_query": "corporate ambient tech background no copyright",
                "bpm_fit": "115–128 BPM",
                "why": "Fits step-by-step diagrams without competing with midrange speech.",
            },
            {
                "platform": "LinkedIn Video",
                "mood": "Modern Product Launch (Fluentio style)",
                "search_query": "uplifting minimalist corporate pluck",
                "bpm_fit": "110–122 BPM",
                "why": "Polished startup trailer feel—keep volume at 12–18% underneath voice.",
            },
        ]

    if domain in ("politics_policy", "economics_finance"):
        return [
            {
                "platform": "YouTube / Instagram Reels",
                "mood": "Vox Editorial / Documentary Pluck",
                "search_query": "investigative documentary marimba pulse instrumental",
                "bpm_fit": f"{max(85, bpm_int - 8)}–{bpm_int + 5} BPM",
                "why": "Keeps tension steady across timelines, comparisons, and policy cards.",
            },
            {
                "platform": "TikTok / Reels",
                "mood": "Dark Focus Ticker",
                "search_query": "minimalist ticking suspense beat instrumental",
                "bpm_fit": "118–130 BPM",
                "why": "Locks into counter ticks and checklist rows cleanly when uploaded mute-music + voice.",
            },
            {
                "platform": "YouTube Shorts",
                "mood": "Calm Piano & Sub Pulse",
                "search_query": "editorial explainer warm piano instrumental",
                "bpm_fit": "92–108 BPM",
                "why": "Works well under analytical breakdown voiceovers.",
            },
        ]

    return [
        {
            "platform": "Instagram Reels" if is_vertical else "YouTube / LinkedIn",
            "mood": "Lo-Fi Study / Clean Reels Rhythm",
            "search_query": f"{(t_clean.split()[0].lower() + ' ') if t_clean else ''}lo-fi chill focus beat",
            "bpm_fit": f"{max(85, bpm_int - 10)}–{bpm_int + 8} BPM",
            "why": "Easy listening groove—export Voice + Hush SFX Only here, then add trending audio at 10–15% on upload.",
        },
        {
            "platform": "YouTube Shorts",
            "mood": "Motivational Dark Synth",
            "search_query": "clean dark synth explainer instrumental",
            "bpm_fit": "116–126 BPM",
            "why": "Great match for crisp dark-gold / dot-matrix visual reveals.",
        },
        {
            "platform": "Instagram Reels / TikTok",
            "mood": "Soft Acoustic Warmth",
            "search_query": "warm ambient acoustic guitar loop instrumental",
            "bpm_fit": "90–106 BPM",
            "why": "Feels organic and approachable under natural conversational narration.",
        },
    ]

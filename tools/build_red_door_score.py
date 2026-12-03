#!/usr/bin/env python3
"""Render the original, loopable Red Door cue with the Python standard library.

The only external program is FFmpeg with its libvorbis encoder.  The composition
is authored below as pitches, timings, resonator envelopes and reflection taps;
there are no samples, soundfonts, voices, API calls or third-party presets.
"""

from __future__ import annotations

import argparse
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_RATE = 24_000
CHANNELS = 2
SECONDS_PER_BAR = 4.0  # eight bars at 60 BPM, 4/4
DURATION_SECONDS = 32.0
FRAME_COUNT = int(SAMPLE_RATE * DURATION_SECONDS)
TAU = math.tau

DEFAULT_OUTPUT = ROOT / "game/audio/red-door/last-shift.ogg"
DEFAULT_RECEIPT = ROOT / "source/music/red-door/last-shift-render-receipt.json"

# Prepared-steel resonators: an inharmonic, dark partial bank rather than a
# borrowed instrument or bell sample. Tau values leave a long but quiet room tail.
PARTIALS = (
    (1.0000, 0.55, 2.35),
    (2.7130, 0.23, 1.72),
    (4.9370, 0.115, 1.24),
    (7.4210, 0.062, 0.88),
    (10.1630, 0.030, 0.62),
)
REFLECTIONS = (
    (0.043, 0.135, -0.30),
    (0.079, 0.096, 0.24),
    (0.127, 0.067, -0.15),
    (0.193, 0.043, 0.31),
    (0.281, 0.026, -0.24),
    (0.397, 0.014, 0.18),
)


def midi_hz(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def pan_gains(pan: float) -> tuple[float, float]:
    """Equal-power pan for -1 (left) to +1 (right)."""
    position = max(0.0, min(1.0, (pan + 1.0) * 0.5))
    return math.cos(position * math.pi * 0.5), math.sin(position * math.pi * 0.5)


def add_cyclic(destination: array, start: int, clip: array, gain: float) -> None:
    """Add a mono clip at a loop-relative sample position, wrapping its tail."""
    if not clip or gain == 0.0:
        return
    start %= FRAME_COUNT
    first_count = min(len(clip), FRAME_COUNT - start)
    for index in range(first_count):
        destination[start + index] += clip[index] * gain
    remaining = len(clip) - first_count
    for index in range(remaining):
        destination[index] += clip[first_count + index] * gain


def make_bed() -> tuple[array, array]:
    """Low, restrained transformer bed; all oscillators are cycle-locked."""
    left = array("f", [0.0]) * FRAME_COUNT
    right = array("f", [0.0]) * FRAME_COUNT
    roots = (
        (36.71875, 0.0080, 0.31),
        (36.68750, 0.0034, -0.46),
        (73.43750, 0.0021, 0.14),
        (55.00000, 0.0010, 1.03),
    )
    for frame in range(FRAME_COUNT):
        phase = TAU * frame / FRAME_COUNT
        slow_breath = 0.90 + 0.10 * math.sin(phase - 0.82)
        bed = 0.0
        for frequency, amplitude, initial_phase in roots:
            bed += amplitude * math.sin(TAU * frequency * frame / SAMPLE_RATE + initial_phase)
        value = bed * slow_breath
        left[frame] = value
        right[frame] = value
    return left, right


def make_pulse(strength: float, seed: int) -> array:
    """A soft sub-register relay pulse, not a drum hit or transition sting."""
    length = int(0.72 * SAMPLE_RATE)
    pulse = array("f", [0.0]) * length
    # Tiny, deterministic irregularity makes the relay feel like a worn motor.
    rng = random.Random(seed)
    drift = 0.0
    phase_a = 0.0
    phase_b = 0.0
    inc_a = TAU * 47.875 / SAMPLE_RATE
    inc_b = TAU * 52.125 / SAMPLE_RATE
    for frame in range(length):
        seconds = frame / SAMPLE_RATE
        drift = drift * 0.998 + (rng.random() - 0.5) * 0.0008
        attack = min(1.0, seconds / 0.028)
        envelope = attack * math.exp(-seconds / 0.245)
        low = 0.62 * math.sin(phase_a) + 0.38 * math.sin(phase_b)
        pulse[frame] = strength * envelope * (low + drift)
        phase_a += inc_a
        phase_b += inc_b
    return pulse


def make_pluck(note: int, seed: int, brightness: float) -> array:
    """Synthesize one weathered metal pluck with a small, diffused room tail."""
    # At 4.8 s, all resonators are below the useful level but can still overlap
    # cyclically; the composed loop is additive across its exact endpoint.
    length = int(4.8 * SAMPLE_RATE)
    clip = array("f", [0.0]) * length
    fundamental = midi_hz(note)
    rng = random.Random(seed)
    phases = [rng.random() * TAU for _ in PARTIALS]
    increments = [TAU * fundamental * ratio / SAMPLE_RATE for ratio, _, _ in PARTIALS]
    levels = [amplitude * brightness for _, amplitude, _ in PARTIALS]
    decays = [math.exp(-1.0 / (SAMPLE_RATE * tau)) for _, _, tau in PARTIALS]
    envelopes = [1.0] * len(PARTIALS)

    # A filtered, very quiet contact texture supplies material grain without a
    # bright click. Its fixed seed makes the render repeatable.
    noise = 0.0
    noise_rng = random.Random(seed ^ 0x4C415354)
    noise_frames = int(0.010 * SAMPLE_RATE)
    for frame in range(length):
        sample = 0.0
        for partial_index in range(len(PARTIALS)):
            sample += levels[partial_index] * envelopes[partial_index] * math.sin(phases[partial_index])
            phases[partial_index] += increments[partial_index]
            envelopes[partial_index] *= decays[partial_index]
        if frame < noise_frames:
            noise = 0.76 * noise + 0.24 * (noise_rng.random() * 2.0 - 1.0)
            sample += 0.014 * brightness * noise * (1.0 - frame / noise_frames)
        # Soft strike onset prevents a discontinuity while preserving the pluck.
        attack = min(1.0, frame / 56.0)
        clip[frame] = 0.086 * sample * attack
    return clip


def add_stereo_event(
    left: array,
    right: array,
    start_frame: int,
    clip: array,
    gain: float,
    pan: float,
) -> None:
    """Add a centered dry image and quiet, slightly wider room reflections."""
    left_gain, right_gain = pan_gains(pan)
    add_cyclic(left, start_frame, clip, gain * left_gain)
    add_cyclic(right, start_frame, clip, gain * right_gain)
    for delay_seconds, reflection_gain, offset in REFLECTIONS:
        reflection_left, reflection_right = pan_gains(max(-1.0, min(1.0, pan + offset)))
        delayed = start_frame + int(round(delay_seconds * SAMPLE_RATE))
        room_gain = gain * reflection_gain
        add_cyclic(left, delayed, clip, room_gain * reflection_left)
        add_cyclic(right, delayed, clip, room_gain * reflection_right)


def compose() -> tuple[array, array]:
    """Arrange eight slow bars; sparse rests and the motif carry the narrative."""
    left, right = make_bed()

    # Sparse 4/4 relay pattern at 60 BPM. Missing beat-3 entries are intentional.
    # Every downbeat is quiet; a few bars have no secondary pulse at all.
    pulse_pattern = (
        (0.00, 0.78), (2.00, 0.29),
        (4.00, 0.66),
        (8.00, 0.70), (10.00, 0.24),
        (12.00, 0.42),
        (16.00, 0.78), (18.00, 0.34),
        (20.00, 0.64),
        (24.00, 0.72), (26.00, 0.25),
        (28.00, 0.48),
    )
    pulse = make_pulse(0.018, 0x52454C41)
    for seconds, strength in pulse_pattern:
        add_cyclic(left, round(seconds * SAMPLE_RATE), pulse, strength)
        add_cyclic(right, round(seconds * SAMPLE_RATE), pulse, strength)

    # MIDI note numbers: D4=62, E-flat4=63, A-flat3=56. The order and unequal
    # waits are the recurring "Last Shift" three-note figure.
    phrases = (
        # opening: close, hesitant, with enough space for the radio/door cues
        (1.20, (62, 63, 56), (0.74, 2.88, 5.46), 0.92, 0.93),
        # the line sinks into the room, nearly swallowed by the low machinery
        (8.00, (50, 51, 56), (0.94, 2.65, 5.20), 0.76, 0.82),
        # the center reveals a little more register and dissonant metal shimmer
        (16.00, (62, 63, 68), (1.04, 2.66, 5.18), 1.00, 1.12),
        # retreat to the opening register and balance; tails wrap to the start
        (24.00, (62, 63, 56), (1.20, 2.88, 5.20), 0.80, 0.92),
    )
    pans = (-0.18, 0.16, 0.02)
    event_index = 0
    for base, notes, offsets, phrase_gain, brightness in phrases:
        for note, offset, pan in zip(notes, offsets, pans):
            pluck = make_pluck(note, 0x53484946 + event_index * 977, brightness)
            add_stereo_event(
                left,
                right,
                round((base + offset) * SAMPLE_RATE),
                pluck,
                phrase_gain,
                pan,
            )
            event_index += 1

    # Quiet broad-band ceiling reflection: two very low resonances move in
    # opposite directions only over the center bars, then close back down.
    for event_index, (seconds, note, gain, pan) in enumerate(
        ((18.35, 38, 0.085, -0.24), (22.10, 39, 0.070, 0.27))
    ):
        shadow = make_pluck(note, 0x4348414D + event_index * 313, 0.68)
        add_stereo_event(left, right, round(seconds * SAMPLE_RATE), shadow, gain, pan)

    # Keep a quiet bed while leaving useful source-level headroom for the
    # parent-owned radio/knock ducking and game effects mix.
    for frame in range(FRAME_COUNT):
        left[frame] *= 2.50
        right[frame] *= 2.50
    return left, right


def interleave_float32(left: array, right: array) -> bytes:
    interleaved = array("f")
    for l_value, r_value in zip(left, right):
        interleaved.append(l_value)
        interleaved.append(r_value)
    if sys.byteorder != "little":
        interleaved.byteswap()
    return interleaved.tobytes()


def decode_ogg(path: Path, ffmpeg: str) -> array:
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-nostdin",
        "-i", str(path),
        "-f", "f32le",
        "-acodec", "pcm_f32le",
        "-ar", str(SAMPLE_RATE),
        "-ac", str(CHANNELS),
        "pipe:1",
    ]
    result = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    decoded = array("f")
    decoded.frombytes(result.stdout)
    if sys.byteorder != "little":
        decoded.byteswap()
    if len(decoded) % CHANNELS:
        raise RuntimeError("Decoded Ogg contained an incomplete stereo frame")
    return decoded


def probe_ogg(path: Path, ffprobe: str) -> dict:
    command = [
        ffprobe,
        "-v", "error",
        "-show_entries",
        "stream=codec_name,codec_long_name,sample_rate,channels,bit_rate:format=format_name,duration,size,bit_rate",
        "-of", "json",
        str(path),
    ]
    result = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return json.loads(result.stdout)


def audio_metrics(decoded: array) -> dict:
    frames = len(decoded) // CHANNELS
    if not frames:
        raise RuntimeError("Decoded Ogg is empty")
    peak = 0.0
    square_sum = 0.0
    for value in decoded:
        magnitude = abs(value)
        if magnitude > peak:
            peak = magnitude
        square_sum += value * value
    rms = math.sqrt(square_sum / len(decoded))
    edge_frames = min(int(0.100 * SAMPLE_RATE), frames // 4)
    seam_deltas = []
    edge_steps = []
    for channel in range(CHANNELS):
        seam_deltas.append(abs(decoded[channel] - decoded[(frames - 1) * CHANNELS + channel]))
        local_max = 0.0
        for frame in range(edge_frames - 1):
            delta = abs(decoded[(frame + 1) * CHANNELS + channel] - decoded[frame * CHANNELS + channel])
            local_max = max(local_max, delta)
        end_start = frames - edge_frames
        for frame in range(end_start, frames - 1):
            delta = abs(decoded[(frame + 1) * CHANNELS + channel] - decoded[frame * CHANNELS + channel])
            local_max = max(local_max, delta)
        edge_steps.append(local_max)
    max_seam = max(seam_deltas)
    max_edge = max(edge_steps)
    return {
        "decoded_frames": frames,
        "decoded_duration_seconds": frames / SAMPLE_RATE,
        "peak_dbfs": round(20.0 * math.log10(max(peak, 1e-12)), 3),
        "rms_dbfs": round(20.0 * math.log10(max(rms, 1e-12)), 3),
        "peak_linear": round(peak, 8),
        "rms_linear": round(rms, 8),
        "peak_clipping_detected": peak >= 1.0,
        "loop_seam": {
            "left_sample_delta": round(seam_deltas[0], 8),
            "right_sample_delta": round(seam_deltas[1], 8),
            "max_boundary_step": round(max_seam, 8),
            "max_adjacent_step_within_100ms_edge_windows": round(max_edge, 8),
            "boundary_to_edge_step_ratio": round(max_seam / max(max_edge, 1e-12), 4),
        },
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def render(output: Path, receipt: Path) -> dict:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and ffprobe are required for authoring; neither is a game runtime dependency")

    output.parent.mkdir(parents=True, exist_ok=True)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    left, right = compose()
    input_audio = interleave_float32(left, right)

    # Write beside the final asset and replace it only after encoding and decode
    # validation succeed. This keeps partial Ogg files out of the runtime tree.
    with tempfile.NamedTemporaryFile(prefix=".last-shift-", suffix=".ogg", dir=output.parent, delete=False) as temp_file:
        temporary_output = Path(temp_file.name)
    try:
        command = [
            ffmpeg,
            "-hide_banner",
            "-loglevel", "error",
            "-nostdin",
            "-y",
            "-fflags", "+bitexact",
            "-f", "f32le",
            "-ar", str(SAMPLE_RATE),
            "-ac", str(CHANNELS),
            "-i", "pipe:0",
            "-map", "0:a:0",
            "-map_metadata", "-1",
            "-strict", "-2",
            "-c:a", "vorbis",
            "-q:a", "3",
            "-flags:a", "+bitexact",
            str(temporary_output),
        ]
        encoded = subprocess.run(command, input=input_audio, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if encoded.returncode:
            detail = encoded.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"FFmpeg encode failed ({encoded.returncode}): {detail}")
        probe = probe_ogg(temporary_output, ffprobe)
        decoded = decode_ogg(temporary_output, ffmpeg)
        metrics = audio_metrics(decoded)
        stream = probe.get("streams", [{}])[0]
        if stream.get("codec_name") != "vorbis":
            raise RuntimeError(f"Expected Vorbis stream, got {stream.get('codec_name')!r}")
        if int(stream.get("sample_rate", 0)) != SAMPLE_RATE or int(stream.get("channels", 0)) != CHANNELS:
            raise RuntimeError(f"Unexpected decoded stream format: {stream}")
        if metrics["decoded_frames"] != FRAME_COUNT:
            raise RuntimeError(
                f"Expected {FRAME_COUNT} decoded frames ({DURATION_SECONDS}s), "
                f"got {metrics['decoded_frames']} ({metrics['decoded_duration_seconds']}s)"
            )
        if metrics["peak_clipping_detected"]:
            raise RuntimeError(f"Decoded Ogg clipped: peak={metrics['peak_linear']}")

        os.replace(temporary_output, output)
    finally:
        if temporary_output.exists():
            temporary_output.unlink()

    receipt_data = {
        "asset": "game/audio/red-door/last-shift.ogg",
        "resource_path": "res://audio/red-door/last-shift.ogg",
        "authoring_source": "tools/build_red_door_score.py",
        "source_sha256": sha256_file(Path(__file__).resolve()),
        "asset_sha256": sha256_file(output),
        "composition": {
            "title": "Last Shift",
            "duration_seconds": DURATION_SECONDS,
            "meter": "4/4",
            "tempo_bpm": 60,
            "sample_rate_hz": SAMPLE_RATE,
            "channels": CHANNELS,
            "authoring_sample_format": "32-bit float",
            "selected_encoder": "FFmpeg native Vorbis encoder, quality 3",
            "motif": ["D", "E-flat", "A-flat"],
            "looping": "full-file, cycle-locked underbed and cyclically wrapped note tails",
        },
        "encoded_probe": {
            "codec": stream.get("codec_name"),
            "codec_long_name": stream.get("codec_long_name"),
            "container": probe.get("format", {}).get("format_name"),
            "sample_rate_hz": int(stream.get("sample_rate", 0)),
            "channels": int(stream.get("channels", 0)),
            "stream_bit_rate_bps": int(stream.get("bit_rate") or 0),
            "container_bit_rate_bps": int(probe.get("format", {}).get("bit_rate") or 0),
            "file_size_bytes": int(probe.get("format", {}).get("size") or output.stat().st_size),
        },
        "decoded_measurements": metrics,
        "tool_versions": {
            "python": sys.version.split()[0],
            "ffmpeg": subprocess.run([ffmpeg, "-version"], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout.splitlines()[0],
            "ffprobe": subprocess.run([ffprobe, "-version"], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout.splitlines()[0],
        },
        "scope_limits": [
            "Vorbis is lossy; 32-bit float describes the authoring render, not the encoded Ogg precision.",
            "Decoded duration, level, clipping, and edge continuity are technical measurements only.",
            "No human audition, Godot playback, gameplay mix, radio/knock masking test, or player acceptance was performed.",
        ],
    }
    receipt.write_text(json.dumps(receipt_data, indent=2) + "\n", encoding="utf-8")
    return receipt_data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="destination Ogg Vorbis file")
    parser.add_argument("--receipt", type=Path, default=DEFAULT_RECEIPT, help="decoded-measurement JSON receipt")
    args = parser.parse_args()
    result = render(args.output.resolve(), args.receipt.resolve())
    measurements = result["decoded_measurements"]
    seam = measurements["loop_seam"]
    print(
        f"Rendered {args.output} | {measurements['decoded_duration_seconds']:.3f}s | "
        f"peak {measurements['peak_dbfs']:.3f} dBFS | RMS {measurements['rms_dbfs']:.3f} dBFS | "
        f"seam step {seam['max_boundary_step']:.8f}"
    )
    print(f"Receipt: {args.receipt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

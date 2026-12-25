#!/usr/bin/env python3
"""Original synthesized audio for Above the Puddle (Defold).

All sounds generated from scratch with numpy (sines, harmonics,
filtered noise) - no samples, no AI audio. Writes 16-bit mono WAV
at 22050 Hz into sounds/wav/, a .sound file per sound in sounds/,
and sounds/sounds.go. Music loops use wrap-around note placement
so they loop seamlessly. Steppe-folk feel: bright dombra-like pluck
pairs over a low drone, original melodies in A minor / D major."""
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUNDS = os.path.join(ROOT, "sounds")
WAVDIR = os.path.join(SOUNDS, "wav")
os.makedirs(WAVDIR, exist_ok=True)
SR = 22050
rng = np.random.default_rng(20261225)


def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def env_exp(n, attack=0.005, decay_tau=0.12):
    t = np.arange(n) / SR
    e = np.exp(-t / decay_tau)
    a = min(n, max(1, int(attack * SR)))
    e[:a] *= np.linspace(0, 1, a)
    return e


def tone(freq, dur, harmonics=((1, 1.0),), decay_tau=0.15, attack=0.005,
         glide_to=None):
    t = t_axis(dur)
    if glide_to is not None:
        f = freq * (glide_to / freq) ** (t / dur)
        phase = 2 * np.pi * np.cumsum(f) / SR
    else:
        phase = 2 * np.pi * freq * t
    out = np.zeros_like(t)
    for mult, amp in harmonics:
        out += amp * np.sin(mult * phase)
    return out * env_exp(len(t), attack, decay_tau)


def filtered_noise(dur, smooth=24, decay_tau=0.15, attack=0.004):
    n = int(SR * dur)
    x = rng.standard_normal(n + smooth)
    kernel = np.ones(smooth) / smooth
    y = np.convolve(x, kernel, mode="valid")[:n]
    y /= (np.max(np.abs(y)) + 1e-9)
    return y * env_exp(n, attack, decay_tau)


def bright_noise(dur, decay_tau=0.03):
    """Highpassed noise (metallic snips / shutter clicks)."""
    n = int(SR * dur)
    x = rng.standard_normal(n + 1)
    y = np.diff(x)[:n]
    y /= (np.max(np.abs(y)) + 1e-9)
    return y * env_exp(n, 0.001, decay_tau)


def place(buf, sig, start_s, wrap=False):
    start = int(start_s * SR)
    if wrap:
        idx = (start + np.arange(len(sig))) % len(buf)
        np.add.at(buf, idx, sig)
    else:
        end = min(len(buf), start + len(sig))
        if end > start:
            buf[start:end] += sig[:end - start]
    return buf


def finish(name, buf, peak=0.85, fade_out=0.01):
    if fade_out:
        n = min(len(buf), int(fade_out * SR))
        buf = buf.copy()
        buf[-n:] *= np.linspace(1, 0, n)
    m = np.max(np.abs(buf)) + 1e-9
    buf = buf * (peak / m)
    assert np.max(np.abs(buf)) <= 0.9
    pcm = (buf * 32767).astype(np.int16)
    path = os.path.join(WAVDIR, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("%s.wav: %.2fs %d bytes peak=%.2f"
          % (name, len(buf) / SR, os.path.getsize(path),
             np.max(np.abs(buf))))
    return buf


def note_freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def pluck(midi, dur=0.5, amp=1.0):
    """Dombra-like pluck: paired-string brightness, quick decay."""
    f = note_freq(midi)
    a = tone(f, dur, harmonics=((1, 1.0), (2, 0.5), (3, 0.22),
                                (4, 0.09)), decay_tau=0.17, attack=0.002)
    b = tone(f * 1.003, dur, harmonics=((1, 0.7), (2, 0.3)),
             decay_tau=0.13, attack=0.002)
    return (a + b) * amp


def swish(dur=0.22, amp=0.8):
    t = t_axis(dur)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    return filtered_noise(dur, smooth=34, decay_tau=10.0,
                          attack=0.01) * env * amp


# ------------------------------------------------------------------- sfx
def make_sfx():
    buf = np.zeros(int(SR * 0.12))
    place(buf, tone(920, 0.1, harmonics=((1, 1.0), (2, 0.3)),
                    decay_tau=0.03), 0)
    finish("sfx_click", buf, peak=0.55)

    buf = np.zeros(int(SR * 0.2))
    place(buf, pluck(76, 0.18, 0.8), 0)
    place(buf, swish(0.12, 0.3), 0.01)
    finish("sfx_select", buf, peak=0.6)

    # Garment onto a person: cloth swish + warm two-note settle.
    buf = np.zeros(int(SR * 0.38))
    place(buf, swish(0.28, 0.9), 0)
    place(buf, pluck(69, 0.26, 0.7), 0.08)
    place(buf, pluck(76, 0.26, 0.55), 0.15)
    finish("sfx_assign", buf, peak=0.8)

    # Scissors: two metallic snips.
    buf = np.zeros(int(SR * 0.34))
    for at in (0.0, 0.16):
        place(buf, bright_noise(0.07, decay_tau=0.018), at)
        place(buf, tone(2400, 0.06, harmonics=((1, 0.5), (1.7, 0.3)),
                        decay_tau=0.02), at + 0.01)
        place(buf, swish(0.1, 0.25), at + 0.02)
    finish("sfx_cut", buf, peak=0.8)

    # Hand sewing: soft stitch ticks with a thread pull.
    buf = np.zeros(int(SR * 0.62))
    for k in range(6):
        at = 0.03 + k * 0.09
        place(buf, filtered_noise(0.03, smooth=10, decay_tau=0.01) * 0.7,
              at)
        place(buf, tone(1500, 0.035, decay_tau=0.012), at)
        place(buf, swish(0.07, 0.22), at + 0.03)
    place(buf, pluck(81, 0.22, 0.45), 0.52)
    finish("sfx_sew", buf, peak=0.75)

    buf = np.zeros(int(SR * 0.3))
    place(buf, tone(185, 0.26, harmonics=((1, 1.0), (2, 0.35)),
                    decay_tau=0.1, glide_to=155), 0)
    place(buf, tone(139, 0.26, harmonics=((1, 0.8),), decay_tau=0.1),
          0.02)
    finish("sfx_refuse", buf, peak=0.65)

    # Undo: reverse-feel descending plucks + cloth lift.
    buf = np.zeros(int(SR * 0.36))
    place(buf, swish(0.24, 0.6), 0.04)
    for k, midi in enumerate((76, 72, 69)):
        place(buf, pluck(midi, 0.2, 0.6), k * 0.07)
    finish("sfx_undo", buf, peak=0.72)

    # Camera shutter (family photo) + happy chime.
    buf = np.zeros(int(SR * 0.72))
    place(buf, bright_noise(0.05, decay_tau=0.014), 0)
    place(buf, bright_noise(0.06, decay_tau=0.02), 0.09)
    place(buf, tone(340, 0.18, harmonics=((1, 0.7), (2.4, 0.25)),
                    decay_tau=0.06, glide_to=260), 0.09)
    for k, midi in enumerate((76, 81, 84)):
        place(buf, pluck(midi, 0.4, 0.65), 0.24 + k * 0.1)
    finish("sfx_send", buf, peak=0.85)

    buf = np.zeros(int(SR * 1.2))
    for k, midi in enumerate((69, 72, 76, 81, 84, 88)):
        place(buf, pluck(midi, 0.55, 0.85), k * 0.11)
    place(buf, tone(note_freq(45), 0.95,
                    harmonics=((1, 0.8), (2, 0.3)), decay_tau=0.42), 0)
    finish("sfx_win", buf, peak=0.9)

    buf = np.zeros(int(SR * 0.95))
    for k, midi in enumerate((72, 69, 64, 57)):
        place(buf, tone(note_freq(midi), 0.5,
                        harmonics=((1, 1.0), (2, 0.3)), decay_tau=0.24),
              k * 0.16)
    place(buf, swish(0.7, 0.3), 0.05)
    finish("sfx_lose", buf, peak=0.8)

    buf = np.zeros(int(SR * 0.5))
    for k, midi in enumerate((88, 93, 96)):
        place(buf, tone(note_freq(midi), 0.4,
                        harmonics=((1, 1.0), (3, 0.25)), decay_tau=0.16),
              k * 0.07)
    finish("sfx_star", buf, peak=0.75)

    buf = np.zeros(int(SR * 0.22))
    place(buf, tone(540, 0.18, harmonics=((1, 1.0), (2, 0.25)),
                    decay_tau=0.07, glide_to=450), 0)
    finish("sfx_pause", buf, peak=0.6)


# ----------------------------------------------------------------- music
def music(name, melody, bass, beat=0.5, amp=0.5, drone=None):
    """Plucked folk loop. melody/bass are (beat, midi, beats) lists."""
    total_beats = max(b + ln for b, _, ln in melody + bass)
    dur = total_beats * beat
    buf = np.zeros(int(SR * dur))
    for b, midi, ln in melody:
        place(buf, pluck(midi, max(0.45, ln * beat * 1.5), amp),
              b * beat, wrap=True)
    for b, midi, ln in bass:
        place(buf, tone(note_freq(midi), ln * beat * 1.3,
                        harmonics=((1, 0.9), (2, 0.35), (3, 0.12)),
                        decay_tau=0.5, attack=0.01), b * beat, wrap=True)
    if drone is not None:
        # Low fifth drone, amplitude breathing once per loop (seamless).
        t = t_axis(dur)
        env = 0.16 * (0.75 + 0.25 * np.sin(2 * np.pi * t / dur - np.pi / 2))
        buf += env * np.sin(2 * np.pi * note_freq(drone) * t)
        buf += env * 0.6 * np.sin(2 * np.pi * note_freq(drone + 7) * t)
    # Soft steppe-wind bed, one swell per loop (seamless).
    wind = filtered_noise(dur, smooth=90, decay_tau=100.0, attack=0.4)
    t = t_axis(dur)
    wind *= 0.09 * (0.6 + 0.4 * np.sin(2 * np.pi * t / dur * 2))
    buf += wind
    finish(name, buf, peak=0.62, fade_out=0)


def make_music():
    # Menu: slow original A-minor steppe line, 32 beats x 0.56 = 17.9 s.
    melody = [(0, 76, 1), (1, 79, 1), (2, 81, 2), (4, 79, 1), (5, 76, 1),
              (6, 74, 2), (8, 72, 1), (9, 74, 1), (10, 76, 2),
              (12, 74, 1), (13, 72, 1), (14, 69, 2), (16, 76, 1),
              (17, 79, 1), (18, 81, 2), (20, 84, 1), (21, 81, 1),
              (22, 79, 2), (24, 76, 1), (25, 74, 1), (26, 72, 1),
              (27, 74, 1), (28, 69, 4)]
    bass = [(0, 45, 4), (4, 50, 4), (8, 45, 4), (12, 52, 4),
            (16, 45, 4), (20, 50, 4), (24, 52, 4), (28, 45, 4)]
    music("bgm_menu", melody, bass, beat=0.56, amp=0.5, drone=33)
    # Game: same family, busier eighth-note plucks, 40 x 0.44 = 17.6 s.
    melody = [(0, 76, 0.5), (0.5, 79, 0.5), (1, 81, 1), (2, 79, 0.5),
              (2.5, 76, 0.5), (3, 74, 1), (4, 72, 0.5), (4.5, 74, 0.5),
              (5, 76, 1), (6, 79, 1), (7, 76, 1), (8, 74, 0.5),
              (8.5, 72, 0.5), (9, 69, 1), (10, 72, 1), (11, 74, 1),
              (12, 76, 0.5), (12.5, 79, 0.5), (13, 81, 1), (14, 79, 0.5),
              (14.5, 76, 0.5), (15, 74, 1), (16, 76, 2), (18, 72, 1),
              (19, 69, 1), (20, 74, 0.5), (20.5, 76, 0.5), (21, 79, 1),
              (22, 81, 1), (23, 79, 1), (24, 76, 0.5), (24.5, 74, 0.5),
              (25, 72, 1), (26, 74, 1), (27, 76, 1), (28, 69, 2),
              (30, 72, 1), (31, 74, 1), (32, 76, 4)]
    bass = [(b, 45 if (b // 4) % 2 == 0 else 50, 1)
            for b in range(0, 36, 2)]
    bass += [(36, 45, 4)]
    music("bgm_game", melody, bass, beat=0.44, amp=0.46, drone=33)


SOUND_FILES = [
    ("sfx_click", "sfx", 0.55), ("sfx_select", "sfx", 0.6),
    ("sfx_assign", "sfx", 0.8), ("sfx_cut", "sfx", 0.8),
    ("sfx_sew", "sfx", 0.75), ("sfx_refuse", "sfx", 0.65),
    ("sfx_undo", "sfx", 0.72), ("sfx_send", "sfx", 0.85),
    ("sfx_win", "sfx", 0.9), ("sfx_lose", "sfx", 0.8),
    ("sfx_star", "sfx", 0.75), ("sfx_pause", "sfx", 0.6),
    ("bgm_menu", "music", 0.62), ("bgm_game", "music", 0.62),
]


def write_sound_files():
    for name, group, gain in SOUND_FILES:
        looping = 1 if name.startswith("bgm") else 0
        with open(os.path.join(SOUNDS, name + ".sound"), "w") as f:
            f.write('sound: "/sounds/wav/%s.wav"\n' % name)
            f.write("looping: %d\n" % looping)
            f.write('group: "%s"\n' % group)
            f.write("gain: %.2f\n" % gain)
            f.write("pan: 0.0\nspeed: 1.0\n")
    with open(os.path.join(SOUNDS, "sounds.go"), "w") as f:
        f.write("components {\n  id: \"audio_manager\"\n"
                "  component: \"/audio/audio.script\"\n}\n")
        for name, _, _ in SOUND_FILES:
            f.write("components {\n  id: \"%s\"\n"
                    "  component: \"/sounds/%s.sound\"\n}\n" % (name, name))
    print("sounds.go +", len(SOUND_FILES), ".sound files")


if __name__ == "__main__":
    make_sfx()
    make_music()
    write_sound_files()

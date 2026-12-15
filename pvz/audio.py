"""程序化音效：不依赖音频文件，直接合成简单的 8-bit 风格音效。"""

from __future__ import annotations

import array
import math
import random

import pygame

SAMPLE_RATE = 44100


def _build(duration: float, fn) -> bytes:
    n = max(1, int(SAMPLE_RATE * duration))
    buf = array.array("h")
    for i in range(n):
        t = i / SAMPLE_RATE
        p = i / (n - 1)
        v = max(-1.0, min(1.0, fn(t, p)))
        s = int(v * 32000)
        buf.append(s)
        buf.append(s)
    return buf.tobytes()


def _tone(duration: float, f0: float, f1: float | None = None, vol: float = 0.25,
          shape: str = "sine", attack: float = 0.005, release: float = 0.04) -> bytes:
    def fn(t, p):
        f = f0 if f1 is None else f0 + (f1 - f0) * p
        phase = 2 * math.pi * f * t
        s = math.sin(phase)
        if shape == "square":
            s = 1.0 if s >= 0 else -1.0
        elif shape == "saw":
            s = 2.0 * ((f * t) % 1.0) - 1.0
        env = 1.0
        if t < attack:
            env = t / attack
        if t > duration - release:
            env = min(env, max(0.0, (duration - t) / release))
        return s * vol * env

    return _build(duration, fn)


def _noise(duration: float, vol: float = 0.35, smooth: float = 0.25) -> bytes:
    rnd = random.Random(2024)
    state = [0.0]

    def fn(t, p):
        x = rnd.uniform(-1.0, 1.0)
        state[0] += smooth * (x - state[0])
        return state[0] * vol * (1.0 - p) ** 2

    return _build(duration, fn)


def _join(*chunks: bytes) -> bytes:
    return b"".join(chunks)


def _mix_layers(*chunks: bytes) -> bytes:
    """把等长或不等长的音效按位相加。"""
    arrays = [array.array("h", c) for c in chunks]
    length = max(len(a) for a in arrays)
    out = array.array("h", [0]) * length
    for a in arrays:
        for i, v in enumerate(a):
            s = out[i] + v
            out[i] = 32000 if s > 32000 else (-32000 if s < -32000 else s)
    return out.tobytes()


class Audio:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=1024)
            self.enabled = True
        except pygame.error:
            return
        try:
            self._build_all()
        except (pygame.error, MemoryError):
            self.enabled = False

    def _build_all(self) -> None:
        add = self.sounds.__setitem__
        add("plant", self._sound(_tone(0.10, 320, 620, 0.28)))
        add("shoot", self._sound(_tone(0.07, 900, 520, 0.12, shape="square", release=0.03)))
        add("hit", self._sound(_mix_layers(_noise(0.06, 0.22, 0.5), _tone(0.06, 180, 120, 0.18))))
        add("sun", self._sound(_join(
            _tone(0.07, 880, 880, 0.18),
            _tone(0.07, 1174, 1174, 0.18),
            _tone(0.10, 1568, 1568, 0.16),
        )))
        add("explode", self._sound(_mix_layers(
            _noise(0.55, 0.5, 0.12), _tone(0.55, 90, 40, 0.3, shape="sine", release=0.25)
        )))
        add("mower", self._sound(_mix_layers(
            _noise(0.9, 0.22, 0.08), _tone(0.9, 70, 110, 0.25, shape="square", release=0.3)
        )))
        add("wave", self._sound(_join(
            _tone(0.35, 138, 138, 0.25, shape="saw", release=0.1),
            _tone(0.45, 110, 104, 0.25, shape="saw", release=0.2),
        )))
        add("error", self._sound(_tone(0.14, 180, 150, 0.2, shape="square")))
        add("eat", self._sound(_mix_layers(
            _noise(0.07, 0.24, 0.45), _tone(0.07, 150, 95, 0.14, shape="square")
        )))
        add("chomp", self._sound(_join(
            _mix_layers(_noise(0.08, 0.4, 0.4), _tone(0.08, 140, 90, 0.25, shape="square")),
            _mix_layers(_noise(0.10, 0.45, 0.35), _tone(0.10, 110, 60, 0.3, shape="square")),
        )))
        add("jump", self._sound(_tone(0.22, 300, 760, 0.18, shape="square", release=0.1)))
        add("fire", self._sound(_mix_layers(
            _noise(0.7, 0.45, 0.2), _tone(0.7, 220, 90, 0.2, shape="saw", release=0.3)
        )))
        add("food", self._sound(_join(
            _tone(0.06, 660, 660, 0.16), _tone(0.06, 880, 880, 0.16),
            _tone(0.06, 1100, 1100, 0.16), _tone(0.12, 1320, 1760, 0.16),
        )))
        add("lose", self._sound(_join(
            _tone(0.3, 330, 300, 0.24, shape="saw"),
            _tone(0.3, 262, 250, 0.24, shape="saw"),
            _tone(0.6, 196, 150, 0.26, shape="saw", release=0.3),
        )))
        add("win", self._sound(_join(
            _tone(0.14, 523, 523, 0.2),
            _tone(0.14, 659, 659, 0.2),
            _tone(0.14, 784, 784, 0.2),
            _tone(0.45, 1046, 1046, 0.22, release=0.3),
        )))

    @staticmethod
    def _sound(buffer: bytes) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=buffer)

    def play(self, name: str, volume: float = 1.0) -> None:
        if not self.enabled or self.muted:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.set_volume(max(0.0, min(1.0, volume)))
            snd.play()

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted

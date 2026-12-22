# -*- coding: utf-8 -*-
"""Áudio: sons sintetizados por código (nenhum arquivo externo)."""
from __future__ import annotations

import array
import math
import random
from typing import Dict

import pygame

from config import *


# =============================================================================
# 3. ÁUDIO (sons sintetizados — sem arquivos externos)
# =============================================================================
def synth(f0: float, f1: float, duration: float, volume: float = 0.3,
          wave: str = "sine", rate: int = SAMPLE_RATE) -> "array.array":
    """
    Gera um som simples.

    f0 -> f1 : frequência inicial e final (varredura de tom, em Hz)
    wave     : "sine" (suave), "square" (retrô) ou "noise" (ruído/impacto)
    """
    total = max(1, int(rate * duration))
    attack = max(1, int(rate * 0.004))      # 4 ms de entrada para evitar "estalos"
    samples = array.array("h")
    phase = 0.0
    for i in range(total):
        t = i / total
        phase += 2.0 * math.pi * (f0 + (f1 - f0) * t) / rate
        if wave == "square":
            raw = 1.0 if math.sin(phase) >= 0.0 else -1.0
        elif wave == "noise":
            raw = random.uniform(-1.0, 1.0)
        else:
            raw = math.sin(phase)
        envelope = min(1.0, i / attack) * (1.0 - t)   # entrada rápida + decaimento
        samples.append(int(raw * envelope * volume * 32767))
    return samples


MUSIC_BASE_GAIN = 0.30          # ganho de referência da música (o volume do jogador multiplica isto)

# Nomes de notas -> frequência (afinação padrão, lá central = 440 Hz).
_SEMITONES = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def note_freq(name: str) -> float:
    """'A4' -> 440.0, 'F#3' -> 185.0, 'Bb4' -> 466.2 ..."""
    letter, rest = name[0], name[1:]
    accidental = 0
    if rest and rest[0] in "#b":
        accidental = 1 if rest[0] == "#" else -1
        rest = rest[1:]
    octave = int(rest)
    semitones = _SEMITONES[letter] + accidental + (octave - 4) * 12
    return 440.0 * 2.0 ** (semitones / 12.0)


def _wave(freq: float, seconds: float, rate: int, amp: int, shape: str) -> "array.array":
    """Nota de onda quadrada ou triangular, montada repetindo um único ciclo."""
    count = int(seconds * rate)
    period = max(2, round(rate / freq))
    half = period // 2
    if shape == "square":
        cycle = array.array("h", [amp] * half + [-amp] * (period - half))
    else:   # triângulo
        up = [int(-amp + 2 * amp * i / max(1, half)) for i in range(half)]
        down = [int(amp - 2 * amp * i / max(1, period - half)) for i in range(period - half)]
        cycle = array.array("h", up + down)
    return (cycle * (count // period + 1))[:count]


def _noise(seconds: float, rate: int, amp: int) -> "array.array":
    count = int(seconds * rate)
    return array.array("h", [int(random.uniform(-1, 1) * amp * (1 - i / count)) for i in range(count)])


# Cada trilha: andamento, acordes (4 notas do arpejo por compasso), baixo, formas de onda e percussão.
TRACKS = {
    "menu": {   # calma e acolhedora (Dó maior)
        "bpm": 84, "lead": "triangle", "lead_amp": 4200, "bass_amp": 3600, "gate": 0.9,
        "chords": (("C5", "E5", "G5", "C6"), ("A4", "C5", "E5", "A5"),
                   ("F4", "A4", "C5", "F5"), ("G4", "B4", "D5", "G5")),
        "pattern": (0, 1, 2, 3, 2, 1, 2, 1), "bass": ("C3", "A2", "F2", "G2"),
        "bass_steps": 2, "drums": False,
    },
    "game": {   # animada (Lá menor), a trilha original com percussão leve
        "bpm": 120, "lead": "square", "lead_amp": 2600, "bass_amp": 4200, "gate": 0.78,
        "chords": (("A4", "C5", "E5", "A5"), ("F4", "A4", "C5", "F5"),
                   ("C5", "E5", "G5", "C6"), ("G4", "B4", "D5", "G5")),
        "pattern": (0, 1, 2, 3, 2, 1, 2, 1), "bass": ("A2", "F2", "C3", "G2"),
        "bass_steps": 4, "drums": "hat",
    },
    "boss": {   # tensa e rápida (Ré menor)
        "bpm": 148, "lead": "square", "lead_amp": 2800, "bass_amp": 4600, "gate": 0.7,
        "chords": (("D5", "F5", "A5", "D6"), ("Bb4", "D5", "F5", "Bb5"),
                   ("G4", "Bb4", "D5", "G5"), ("A4", "C#5", "E5", "A5")),
        "pattern": (0, 0, 2, 0, 3, 0, 2, 1), "bass": ("D3", "Bb2", "G2", "A2"),
        "bass_steps": 8, "drums": "kit",
    },
}


def build_track(name: str, rate: int = SAMPLE_RATE) -> "array.array":
    """Monta uma trilha de 4 compassos pronta para repetir sem emendas."""
    spec = TRACKS[name]
    eighth = 60.0 / spec["bpm"] / 2.0
    eighth_len = int(eighth * rate)
    lead, bass = array.array("h"), array.array("h")
    hat = _noise(0.035, rate, 1500) if spec["drums"] else None
    kick = _wave(60.0, 0.09, rate, 5200, "triangle") if spec["drums"] == "kit" else None
    snare = _noise(0.09, rate, 3000) if spec["drums"] == "kit" else None
    for bar, notes in enumerate(spec["chords"]):
        for step in spec["pattern"]:
            tone = _wave(note_freq(notes[step]), eighth * spec["gate"], rate, spec["lead_amp"], spec["lead"])
            lead.extend(tone)
            lead.extend(array.array("h", [0] * (eighth_len - len(tone))))
        steps = spec["bass_steps"]                       # quantas notas de baixo por compasso
        bass_len = eighth_len * 8 // steps
        for _ in range(steps):
            tone = _wave(note_freq(spec["bass"][bar]), bass_len / rate * 0.85, rate, spec["bass_amp"], "triangle")
            bass.extend(tone)
            bass.extend(array.array("h", [0] * (bass_len - len(tone))))
    length = min(len(lead), len(bass))
    mix = array.array("h", (max(-32000, min(32000, lead[i] + bass[i])) for i in range(length)))
    if hat is not None:                                  # percussão por cima (somada nos tempos fracos)
        for beat in range(0, length // eighth_len):
            offset = beat * eighth_len
            layers = []
            if beat % 2 == 1:
                layers.append(hat)
            if kick is not None and beat % 4 == 0:
                layers.append(kick)
            if snare is not None and beat % 4 == 2:
                layers.append(snare)
            for layer in layers:
                for i in range(min(len(layer), length - offset)):
                    mix[offset + i] = max(-32000, min(32000, mix[offset + i] + layer[i]))
    return mix


class SoundManager:
    """Efeitos sonoros e música, com volumes separados. Se o áudio falhar, o jogo segue mudo."""

    def __init__(self) -> None:
        self.available = False
        self.muted = False
        self.music_on = True
        self.music_volume = DEFAULT_MUSIC_VOLUME
        self.sfx_volume = DEFAULT_SFX_VOLUME
        self._sounds: Dict[str, "pygame.mixer.Sound"] = {}
        self._tracks: Dict[str, "pygame.mixer.Sound"] = {}
        self._channels = []
        self._levels = [0.0, 0.0]            # volume atual de cada canal de música (0 a 1)
        self._targets = [0.0, 0.0]           # volume para onde cada canal está indo
        self._slot = 0
        self._track = None
        self._fade_speed = 1.0
        self._duck = 1.0                     # "abafa" a música durante jingles e pausa
        self._duck_target = 1.0
        self._duck_hold = 0.0

        info = pygame.mixer.get_init()
        if info is None:
            return
        rate, fmt, channels = info
        # Aceitamos áudio de 16 bits (mono ou estéreo); qualquer outra coisa deixa o jogo mudo
        if fmt not in (-16, 0x8010) or channels not in (1, 2):
            return
        self._rate, self._channels_count = rate, channels

        def build(samples: "array.array"):
            return pygame.mixer.Sound(buffer=self._to_channels(samples).tobytes())

        try:
            self._sounds = self._build_effects(build, rate)
            pygame.mixer.set_reserved(2)             # canais 0 e 1 são só da música
            self._channels = [pygame.mixer.Channel(0), pygame.mixer.Channel(1)]
            self.available = True
        except (pygame.error, ValueError, TypeError):
            self._sounds = {}

    # ------------------------------------------------------------------ construção
    def _to_channels(self, samples: "array.array") -> "array.array":
        if self._channels_count == 2:      # duplica cada amostra para os canais esquerdo e direito
            return array.array("h", (s for s in samples for _ in (0, 1)))
        return samples

    @staticmethod
    def _build_effects(build, rate: int) -> Dict[str, "pygame.mixer.Sound"]:
        def tone(f0, f1, duration, volume, wave="sine"):
            return synth(f0, f1, duration, volume, wave, rate)

        def seq(*parts):
            merged = array.array("h")
            for part in parts:
                merged.extend(part)
            return merged

        return {
            "flap": build(tone(360, 640, 0.10, 0.22, "square")),
            "point": build(seq(tone(880, 880, 0.06, 0.25), tone(1320, 1320, 0.12, 0.25))),
            "star": build(tone(1040, 1560, 0.10, 0.22)),
            "shield": build(tone(300, 920, 0.22, 0.28)),
            "dash": build(tone(180, 720, 0.13, 0.25, "square")),
            "fire": build(tone(140, 520, 0.20, 0.24, "noise")),
            "challenge": build(tone(660, 1320, 0.24, 0.22)),
            "hit": build(tone(220, 60, 0.20, 0.45, "noise")),
            "die": build(tone(520, 110, 0.40, 0.25, "square")),
            "powerup": build(seq(tone(700, 1050, 0.09, 0.22), tone(1050, 1500, 0.12, 0.22))),
            "heart": build(seq(tone(660, 660, 0.07, 0.22), tone(880, 880, 0.07, 0.22),
                               tone(1320, 1320, 0.14, 0.22))),
            "phase": build(tone(300, 1200, 0.30, 0.22)),
            "pulse": build(tone(500, 90, 0.35, 0.30, "noise")),
            "blink": build(tone(1100, 260, 0.11, 0.22, "square")),
            "slow": build(tone(700, 180, 0.35, 0.22)),
            "vision": build(tone(500, 1250, 0.32, 0.18)),
            "bat": build(tone(1500, 500, 0.10, 0.22, "square")),
            "boss": build(tone(110, 45, 0.60, 0.40, "noise")),
            "zap": build(tone(1800, 150, 0.22, 0.30, "noise")),
            "fanfare": build(seq(tone(523, 523, 0.10, 0.25, "square"), tone(659, 659, 0.10, 0.25, "square"),
                                 tone(784, 784, 0.10, 0.25, "square"), tone(1047, 1047, 0.28, 0.25, "square"))),
            "revive": build(tone(220, 880, 0.55, 0.28)),
            # --- interface ---
            "ui_move": build(tone(900, 900, 0.025, 0.14)),
            "ui_click": build(seq(tone(620, 620, 0.04, 0.22), tone(940, 940, 0.07, 0.22))),
            "ui_back": build(seq(tone(700, 700, 0.04, 0.2), tone(430, 430, 0.07, 0.2))),
            "ui_toggle": build(seq(tone(760, 760, 0.04, 0.2), tone(1100, 1100, 0.05, 0.2))),
            "ui_tick": build(tone(1300, 1300, 0.018, 0.13)),
            "ui_error": build(tone(260, 190, 0.12, 0.25, "square")),
            "swoosh": build(tone(260, 760, 0.16, 0.12, "noise")),
            # --- jingles de fim ---
            "win": build(seq(*[tone(f, f, 0.12, 0.26, "square") for f in (523, 659, 784, 1047, 784, 1047)],
                             tone(1319, 1319, 0.5, 0.26, "square"))),
            "lose": build(seq(tone(494, 494, 0.14, 0.24, "square"), tone(440, 440, 0.14, 0.24, "square"),
                              tone(392, 392, 0.14, 0.24, "square"), tone(262, 233, 0.5, 0.24, "square"))),
        }

    # ------------------------------------------------------------------ efeitos
    def play(self, name: str) -> None:
        """Toca um efeito (respeita o mudo e o volume dos efeitos)."""
        if not self.available or self.muted or self.sfx_volume <= 0.001:
            return
        sound = self._sounds.get(name)
        if sound is not None:
            sound.set_volume(self.sfx_volume)
            sound.play()

    def toggle_mute(self) -> None:
        self.muted = not self.muted

    def set_sfx_volume(self, value: float) -> None:
        self.sfx_volume = min(1.0, max(0.0, value))

    def set_music_volume(self, value: float) -> None:
        self.music_volume = min(1.0, max(0.0, value))

    # ------------------------------------------------------------------ música
    def _track_sound(self, name: str):
        sound = self._tracks.get(name)
        if sound is None:
            samples = self._to_channels(build_track(name, self._rate))
            sound = pygame.mixer.Sound(buffer=samples.tobytes())
            self._tracks[name] = sound
        return sound

    def play_music(self, name: str, fade: float = 0.9) -> None:
        """Troca de trilha com transição suave (a atual some enquanto a nova aparece)."""
        if not self.available or name == self._track:
            return
        try:
            sound = self._track_sound(name)
        except (pygame.error, ValueError, TypeError, KeyError):
            return
        old, new = self._slot, 1 - self._slot
        self._channels[new].play(sound, loops=-1)
        self._levels[new], self._targets[new] = 0.0, 1.0
        self._targets[old] = 0.0
        self._slot, self._track = new, name
        self._fade_speed = 1.0 / max(0.05, fade)
        self._apply_music_volume()

    def stop_music(self, fade: float = 0.6) -> None:
        if not self.available:
            return
        self._targets = [0.0, 0.0]
        self._fade_speed = 1.0 / max(0.05, fade)
        self._track = None

    def start_music(self) -> None:
        """Compatibilidade: liga a trilha atual (ou a do menu)."""
        track, self._track = (self._track or "menu"), None
        self.play_music(track, 0.4)

    def set_music(self, enabled: bool) -> None:
        self.music_on = enabled
        if enabled and self._track is None:
            self.start_music()
        self._apply_music_volume()

    def duck(self, factor: float, seconds: float = 0.0) -> None:
        """Abaixa a música (ex.: durante a pausa ou um jingle). seconds=0: até chamar de novo."""
        self._duck_target = min(1.0, max(0.0, factor))
        self._duck_hold = seconds

    def _music_gain(self) -> float:
        if self.muted or not self.music_on:
            return 0.0
        return self.music_volume * MUSIC_BASE_GAIN * self._duck

    def _apply_music_volume(self) -> None:
        if not self._channels:
            return
        gain = self._music_gain()
        for index, channel in enumerate(self._channels):
            channel.set_volume(self._levels[index] * gain)

    def update(self, dt: float) -> None:
        """Chamado todo quadro: anda as transições de volume da música."""
        if not self._channels:
            return
        if self._duck_hold > 0:
            self._duck_hold -= dt
            if self._duck_hold <= 0:
                self._duck_target = 1.0
        self._duck += (self._duck_target - self._duck) * min(1.0, 4.0 * dt)
        step = self._fade_speed * dt
        for index in (0, 1):
            level, target = self._levels[index], self._targets[index]
            if level < target:
                level = min(target, level + step)
            elif level > target:
                level = max(target, level - step)
                if level <= 0.0 and target <= 0.0:
                    self._channels[index].stop()
            self._levels[index] = level
        self._apply_music_volume()

    @property
    def current_track(self):
        return self._track

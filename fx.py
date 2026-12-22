# -*- coding: utf-8 -*-
"""Efeitos visuais extras: rastro do voo, linhas de vento, poeira do pulo e explosões de brilho.

Só decora: usa um gerador aleatório próprio para não interferir na geração das fases.
"""
from __future__ import annotations

import math
import random
from collections import deque

import pygame

from config import *
from entities import Particle, Ring
from lighting import LIGHT

TRAIL_COLORS = ((255, 160, 70), (120, 230, 110), (120, 205, 255), (205, 190, 255), (255, 205, 110),
                (255, 120, 60), (255, 225, 140), (190, 130, 255), (90, 245, 235))


CAST_TIME = 0.9
CAST_STYLES = (((255, 140, 50), "flame"), ((120, 225, 90), "leaf"), ((130, 215, 255), "feather"),
               ((215, 225, 255), "bubble"), ((255, 220, 90), "star"), ((255, 110, 40), "flame"),
               ((140, 235, 245), "spike"), ((235, 70, 90), "spike"), ((80, 245, 230), "square"),
               ((165, 225, 255), "star"))
# Contornos em coordenadas (ângulo em radianos, distância relativa).
SHAPES = {
    "flame": ((0, 1.5), (2.2, 0.7), (3.14, 0.5), (4.08, 0.7)),
    "leaf": ((0, 1.4), (1.57, 0.6), (3.14, 1.4), (4.71, 0.6)),
    "feather": ((0, 1.8), (1.57, 0.35), (3.14, 1.2), (4.71, 0.35)),
    "star": ((0, 1.4), (0.78, 0.35), (1.57, 1.4), (2.36, 0.35), (3.14, 1.4), (3.93, 0.35), (4.71, 1.4), (5.5, 0.35)),
    "spike": ((0, 1.7), (2.5, 0.8), (3.78, 0.8)),
    "square": ((0.78, 1.0), (2.36, 1.0), (3.93, 1.0), (5.5, 1.0)),
}


def _symbol(canvas, shape: str, center, size: float, angle: float, color: Color) -> None:
    if shape == "bubble":
        pygame.draw.circle(canvas, color, (int(center[0]), int(center[1])), int(size), 2)
        return
    points = [(center[0] + math.cos(angle + a) * size * r, center[1] + math.sin(angle + a) * size * r)
              for a, r in SHAPES[shape]]
    pygame.draw.polygon(canvas, color, points)
    pygame.draw.polygon(canvas, (255, 255, 255), points, 1)


class VisualFX:
    def __init__(self) -> None:
        self.rng = random.Random()
        self.trail: deque = deque(maxlen=12)
        self.streaks: list = []
        self.timer = 0.0
        self.casts: list = []          # [personagem, idade]
        self.streak = pygame.Surface((70, 2), pygame.SRCALPHA)     # risco que esmaece na ponta
        for x in range(70):
            pygame.draw.line(self.streak, (255, 255, 255, int(150 * (1 - x / 70))), (x, 0), (x, 1))

    def reset(self) -> None:
        self.trail.clear()
        self.streaks.clear()
        self.casts.clear()

    def update(self, dt: float, x: float, y: float, speed: float, score: int) -> None:
        self.timer += dt
        if self.timer >= 0.025:
            self.timer = 0.0
            self.trail.appendleft([x, y])
        for point in self.trail:
            point[0] -= speed * dt
        if score >= 10 and len(self.streaks) < 14 and self.rng.random() < dt * min(score, 80) / 5:
            self.streaks.append([WIDTH, self.rng.uniform(40, GROUND_Y - 40), self.rng.uniform(2.6, 3.8)])
        for line in self.streaks:
            line[0] -= speed * line[2] * dt
        self.streaks = [line for line in self.streaks if line[0] > -70]

    def draw(self, canvas, character: int) -> None:
        for x, y, _ in self.streaks:
            canvas.blit(self.streak, (int(x), int(y)))
        color = TRAIL_COLORS[character % len(TRAIL_COLORS)]
        total = len(self.trail)
        for index in range(total - 1, 1, -1):
            strength = 1 - index / total
            radius = 4 + int(8 * strength)
            LIGHT.draw_ring(canvas, self.trail[index], radius, radius, color, int(130 * strength))

    def cast(self, character: int) -> None:
        """Começa o efeito de ativação (9 = sopro gélido do Dragão)."""
        self.casts.append([character, 0.0])

    def tick_casts(self, dt: float) -> None:
        for cast in self.casts:
            cast[1] += dt
        self.casts = [c for c in self.casts if c[1] < CAST_TIME]

    def draw_casts(self, canvas, x: float, y: float) -> None:
        """Clarão, ondas de choque e símbolos próprios do personagem girando e se abrindo."""
        for character, age in self.casts:
            t = age / CAST_TIME
            fade = 1.0 - t
            color, shape = CAST_STYLES[character]
            LIGHT.add_glow(canvas, (x, y), int(50 + 90 * t), color, fade * 0.3)
            for delay in (0.0, 0.18):
                if t > delay:
                    LIGHT.draw_ring(canvas, (x, y), int(16 + 100 * (t - delay)), 3, color, int(220 * fade))
            for index in range(8):
                angle = math.tau * index / 8 + t * 3.5
                reach = 24 + 44 * (1 - fade ** 3)
                center = (x + math.cos(angle) * reach, y + math.sin(angle) * reach)
                _symbol(canvas, shape, center, 3 + 7 * fade, angle, color)

    def puff(self, particles: list, x: float, y: float) -> None:
        for _ in range(5):
            particles.append(Particle(x - 8, y + 12, self.rng.uniform(-130, -40), self.rng.uniform(20, 120),
                                      self.rng.uniform(0.18, 0.34), (235, 244, 255),
                                      self.rng.uniform(2, 4), gravity=60.0))

    def burst(self, particles: list, rings: list, x: float, y: float, color: Color, amount: int) -> None:
        rings.append(Ring(x, y, 24 + amount * 2, 0.4, color))
        for index in range(amount):
            angle = math.tau * index / amount
            force = self.rng.uniform(110, 210)
            particles.append(Particle(x, y, math.cos(angle) * force, math.sin(angle) * force,
                                      self.rng.uniform(0.3, 0.55), color, self.rng.uniform(2, 4),
                                      gravity=220.0))

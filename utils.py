# -*- coding: utf-8 -*-
"""Funções auxiliares: matemática, colisão, dificuldade e desenho de estrela."""
from __future__ import annotations

import math
from typing import Tuple

import pygame

from config import *


# =============================================================================
# 2. FUNÇÕES AUXILIARES
# =============================================================================
def clamp(value: float, low: float, high: float) -> float:
    """Limita `value` ao intervalo [low, high]."""
    return max(low, min(high, value))


def lerp(a: float, b: float, t: float) -> float:
    """Interpolação linear entre a e b."""
    return a + (b - a) * t


def lerp_color(c1: Color, c2: Color, t: float) -> Color:
    """Interpola duas cores RGB (t entre 0 e 1)."""
    t = clamp(t, 0.0, 1.0)
    return (int(lerp(c1[0], c2[0], t)),
            int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


def ease_out_cubic(t: float) -> float:
    """Suavização: começa rápido e desacelera no final (usada nas animações)."""
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def circle_rect_collision(cx: float, cy: float, radius: float, rect: Rect4) -> bool:
    """
    Colisão exata entre um círculo e um retângulo.

    Encontra o ponto do retângulo mais próximo do centro do círculo e verifica
    se a distância até ele é menor que o raio. Funciona para todos os casos
    (círculo tocando lado, quina ou totalmente dentro do retângulo).
    """
    x, y, w, h = rect
    nearest_x = clamp(cx, x, x + w)
    nearest_y = clamp(cy, y, y + h)
    dx, dy = cx - nearest_x, cy - nearest_y
    return dx * dx + dy * dy < radius * radius


def rounded_rect(surface, color: Color, rect, radius: int, width: int = 0) -> None:
    """Retângulo com cantos arredondados (com alternativa para Pygame antigo)."""
    try:
        pygame.draw.rect(surface, color, rect, width, border_radius=radius)
    except TypeError:
        pygame.draw.rect(surface, color, rect, width)


def pipe_speed(score: int, difficulty: int = 1) -> float:
    """Velocidade do mundo em função da pontuação (aumenta devagar até o limite)."""
    speed_scale = DIFFICULTIES[difficulty][4]
    return min(MAX_SPEED, BASE_SPEED + score * SPEED_PER_POINT) * speed_scale


def pipe_gap(score: int, difficulty: int = 1) -> float:
    """Tamanho da abertura entre os canos (diminui devagar até o limite)."""
    _, _, initial_gap, min_gap, _, shrink_scale = DIFFICULTIES[difficulty]
    return max(min_gap, initial_gap - score * GAP_SHRINK_PER_POINT * shrink_scale)


def medal_for(score: int):
    """Retorna a medalha correspondente à pontuação, ou None se não houver."""
    for medal in MEDALS:
        if score >= medal[0]:
            return medal
    return None


def draw_star(surface, center: Tuple[float, float], radius: int, rotation: float = 0.0) -> None:
    """Desenha uma estrela de coleta com brilho e contorno."""
    cx, cy = int(center[0]), int(center[1])
    pulse = 1.5 + math.sin(rotation * 2.2) * 1.0
    halo = pygame.Surface((radius * 8 + 16, radius * 8 + 16),
                          pygame.SRCALPHA)
    hc = halo.get_width() // 2
    pygame.draw.circle(halo, (255, 224, 96, 28),
                       (hc, hc), int(radius + 7 + pulse))
    pygame.draw.circle(halo, (255, 247, 170, 70),
                       (hc, hc), int(radius + 3 + pulse), 1)
    surface.blit(halo, (cx - hc, cy - hc))
    points = []
    for i in range(10):
        angle = rotation - math.pi / 2 + i * math.pi / 5
        point_radius = radius if i % 2 == 0 else radius * 0.46
        points.append((int(cx + math.cos(angle) * point_radius),
                       int(cy + math.sin(angle) * point_radius)))
    pygame.draw.polygon(surface, (255, 207, 63), points)
    pygame.draw.polygon(surface, (255, 247, 185), points, 1)

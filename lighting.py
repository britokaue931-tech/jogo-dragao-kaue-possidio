# -*- coding: utf-8 -*-
"""Iluminação 2D barata: brilhos aditivos em cache, sombras suaves, anéis e vinheta.

Nada aqui cria superfícies durante o jogo: tudo é gerado uma vez, guardado em cache
e só copiado para a tela (blit). Isso mantém os efeitos bonitos e leves.
"""
from __future__ import annotations

from typing import Dict, Tuple

import pygame

from config import *

CACHE_LIMIT = 300


class Lighting:
    """Fábrica (com cache) de brilhos, sombras, anéis e vinheta."""

    def __init__(self) -> None:
        self.enabled = True              # desligado na qualidade BAIXA
        self.shadows = True
        self._glows: Dict[tuple, pygame.Surface] = {}
        self._shadows: Dict[tuple, pygame.Surface] = {}
        self._rings: Dict[tuple, pygame.Surface] = {}
        self._vignette = None

    # ------------------------------------------------------------------ brilho aditivo
    def glow(self, radius: int, color: Color, intensity: float = 1.0) -> pygame.Surface:
        """Círculo de luz com borda suave, em fundo preto (para soma de cores)."""
        radius = max(4, int(round(radius / 4.0)) * 4)
        level = max(1, min(10, int(round(intensity * 10))))
        key = (radius, color, level)
        surface = self._glows.get(key)
        if surface is None:
            if len(self._glows) > CACHE_LIMIT:
                self._glows.clear()
            surface = pygame.Surface((radius * 2, radius * 2)).convert()
            surface.fill((0, 0, 0))
            for r in range(radius, 0, -2):
                falloff = (1.0 - r / radius) ** 2 * (level / 10.0)
                pygame.draw.circle(
                    surface, (int(color[0] * falloff), int(color[1] * falloff),
                              int(color[2] * falloff)), (radius, radius), r)
            self._glows[key] = surface
        return surface

    def add_glow(self, target: pygame.Surface, pos: Tuple[float, float], radius: int,
                 color: Color, intensity: float = 1.0) -> None:
        """Soma luz colorida em volta de `pos` (não faz nada se a qualidade for baixa)."""
        if not self.enabled:
            return
        glow = self.glow(radius, color, intensity)
        half = glow.get_width() // 2
        target.blit(glow, (int(pos[0]) - half, int(pos[1]) - half),
                    special_flags=pygame.BLEND_RGB_ADD)

    # ------------------------------------------------------------------ sombras
    def shadow(self, width: int, alpha: int) -> pygame.Surface:
        """Sombra elíptica suave (várias elipses empilhadas), em cache."""
        width = max(8, int(round(width / 4.0)) * 4)
        alpha = max(4, min(120, int(round(alpha / 8.0)) * 8))
        key = (width, alpha)
        surface = self._shadows.get(key)
        if surface is None:
            if len(self._shadows) > CACHE_LIMIT:
                self._shadows.clear()
            height = max(6, width // 3)
            surface = pygame.Surface((width, height), pygame.SRCALPHA)
            for step in range(4):
                shrink = step * 2
                pygame.draw.ellipse(
                    surface, (18, 36, 52, alpha // 4),
                    (shrink, shrink // 2, width - shrink * 2, height - shrink))
            self._shadows[key] = surface
        return surface

    def draw_ground_shadow(self, target: pygame.Surface, x: float, ground_y: float,
                           altitude: float, base_width: int = 40) -> None:
        """Sombra no chão sob um personagem: fica menor e mais clara quanto mais alto ele está."""
        if not self.shadows:
            return
        closeness = max(0.0, min(1.0, 1.0 - altitude / 520.0))
        width = int(base_width * (0.45 + 0.55 * closeness))
        shadow = self.shadow(width, int(30 + 50 * closeness))
        target.blit(shadow, (int(x) - shadow.get_width() // 2, int(ground_y) - shadow.get_height() // 2))

    # ------------------------------------------------------------------ anéis
    def ring(self, radius: int, width: int, color: Color) -> pygame.Surface:
        radius = max(4, int(round(radius / 4.0)) * 4)
        key = (radius, width, color)
        surface = self._rings.get(key)
        if surface is None:
            if len(self._rings) > CACHE_LIMIT:
                self._rings.clear()
            surface = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(surface, (*color, 255), (radius + 2, radius + 2), radius, width)
            self._rings[key] = surface
        return surface

    def draw_ring(self, target: pygame.Surface, pos: Tuple[float, float], radius: int,
                  width: int, color: Color, alpha: int) -> None:
        if alpha <= 4:
            return
        ring = self.ring(radius, width, color)
        ring.set_alpha(alpha)
        target.blit(ring, (int(pos[0]) - ring.get_width() // 2, int(pos[1]) - ring.get_height() // 2))

    # ------------------------------------------------------------------ vinheta
    def vignette(self) -> pygame.Surface:
        """Escurece levemente as bordas da tela (construída uma única vez)."""
        if self._vignette is None:
            surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            for step in range(10):
                inset = step * 9
                alpha = int(2 + (9 - step) * 1.4)
                pygame.draw.rect(surface, (5, 12, 30, alpha),
                                 surface.get_rect().inflate(-inset * 2, -inset * 2), 9, border_radius=22)
            # O retângulo acima desenha só a borda; o miolo fica transparente.
            self._vignette = surface
        return self._vignette


# Instância única usada por todo o jogo (o Game liga/desliga conforme a qualidade).
LIGHT = Lighting()

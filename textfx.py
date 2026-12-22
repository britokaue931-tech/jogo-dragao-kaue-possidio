# -*- coding: utf-8 -*-
"""Renderização de texto com contorno e cache."""
from __future__ import annotations

import pygame

from config import *


# =============================================================================
# 6. TEXTO (com contorno e cache para não renderizar tudo a cada quadro)
# =============================================================================
class TextRenderer:
    def __init__(self) -> None:
        self._cache: Dict[tuple, "pygame.Surface"] = {}

    def render(self, text: str, font, color: Color,
               outline_color: Optional[Color], outline: int):
        key = (text, id(font), color, outline_color, outline)
        surf = self._cache.get(key)
        if surf is None:
            base = font.render(text, True, color)
            if outline_color is not None and outline > 0:
                w, h = base.get_size()
                surf = pygame.Surface((w + 2 * outline, h + 2 * outline), pygame.SRCALPHA)
                border = font.render(text, True, outline_color)
                for dx in range(-outline, outline + 1):
                    for dy in range(-outline, outline + 1):
                        if (dx or dy) and dx * dx + dy * dy <= outline * outline + 1:
                            surf.blit(border, (outline + dx, outline + dy))
                surf.blit(base, (outline, outline))
            else:
                surf = base
            if len(self._cache) > 300:      # evita crescer indefinidamente
                self._cache.clear()
            self._cache[key] = surf
        return surf

    def draw(self, target, text: str, font, pos: Tuple[float, float],
             color: Color = WHITE, outline_color: Optional[Color] = OUTLINE,
             outline: int = 2, anchor: str = "center", max_width: Optional[int] = None,
             alpha: int = 255, scale: float = 1.0):
        """Desenha texto. `max_width` encolhe o texto se ele for largo demais.

        As versões redimensionadas/translúcidas também ficam em cache, então textos que
        aparecem todo quadro (placar, HUD) não criam superfícies novas a cada desenho.
        """
        if not text:
            return pygame.Rect(int(pos[0]), int(pos[1]), 0, 0)      # nada para desenhar (rótulo vazio)
        surf = self.render(text, font, color, outline_color, outline)
        scale_key = round(scale, 2)
        alpha_key = alpha if alpha >= 255 else (alpha // 8) * 8
        if scale_key != 1.0 or alpha_key < 255 or (max_width is not None and surf.get_width() > max_width):
            key = ("variant", text, id(font), color, outline_color, outline, scale_key, max_width, alpha_key)
            variant = self._cache.get(key)
            if variant is None:
                variant = surf
                if scale_key != 1.0:
                    variant = pygame.transform.smoothscale(
                        variant, (max(1, int(variant.get_width() * scale_key)),
                                  max(1, int(variant.get_height() * scale_key))))
                if max_width is not None and variant.get_width() > max_width:
                    ratio = max_width / variant.get_width()
                    variant = pygame.transform.smoothscale(
                        variant, (max(1, int(variant.get_width() * ratio)),
                                  max(1, int(variant.get_height() * ratio))))
                if alpha_key < 255:
                    variant = variant.copy()      # copia para não alterar a imagem em cache
                    variant.set_alpha(alpha_key)
                if len(self._cache) > 400:
                    self._cache.clear()
                self._cache[key] = variant
            surf = variant
        rect = surf.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
        target.blit(surf, rect)
        return rect

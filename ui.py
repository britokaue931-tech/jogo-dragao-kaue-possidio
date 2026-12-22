# -*- coding: utf-8 -*-
"""Componentes de interface: botões animados, sliders, seletores, páginas de menu,
avisos (toasts) e transições de tela.

Os componentes não conhecem o jogo: recebem um `UIContext` (texto, fontes, som e
relógio) e chamam funções (callbacks) quando algo acontece. Assim o mesmo código
serve para o menu, as configurações, a pausa, a vitória e o game over.
"""
from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import pygame

from config import *
from utils import clamp, draw_star, lerp, rounded_rect

NAVY = (10, 18, 38)
GOLD = (255, 214, 90)

BUTTON_STYLES = {
    "primary": {"base": (68, 186, 142), "light": (140, 232, 188), "dark": (32, 112, 90), "text": (8, 46, 40)},
    "secondary": {"base": (76, 128, 216), "light": (140, 186, 250), "dark": (38, 72, 146), "text": WHITE},
    "accent": {"base": (134, 76, 204), "light": (190, 134, 240), "dark": (80, 42, 140), "text": WHITE},
    "danger": {"base": (216, 86, 94), "light": (248, 146, 150), "dark": (138, 44, 56), "text": WHITE},
    "ghost": {"base": (38, 58, 98), "light": (62, 88, 138), "dark": (22, 34, 62), "text": (214, 226, 246)},
}


class UIContext:
    """O que os componentes precisam para desenhar e dar retorno sonoro."""

    def __init__(self, text, fonts, sound) -> None:
        self.text = text
        self.fonts = fonts
        self.sound = sound
        self.time = 0.0


def wrap_text(font, text: str, max_width: int, max_lines: int = 4) -> List[str]:
    """Quebra um texto em linhas que cabem em `max_width` pixels (para descrições longas)."""
    lines: List[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if font.size(trial)[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines[:max_lines]


# =============================================================================
# Desenho de painéis e ícones
# =============================================================================
def draw_panel(surface, rect: pygame.Rect, fill=(24, 40, 72), edge=(120, 160, 214), radius: int = 18) -> None:
    """Painel de desenho animado (sombra, contorno escuro, miolo e friso claro)."""
    rounded_rect(surface, NAVY, rect.move(0, 5), radius)
    rounded_rect(surface, NAVY, rect, radius)
    inner = rect.inflate(-6, -6)
    rounded_rect(surface, fill, inner, max(4, radius - 3))
    rounded_rect(surface, edge, inner, max(4, radius - 3), 1)


def draw_icon(kind: str, surface, center: Tuple[int, int], size: int = 14, t: float = 0.0) -> None:
    """Pequenos ícones desenhados por código (usados em avisos e botões)."""
    x, y = center
    s = size
    if kind == "trophy":
        pygame.draw.rect(surface, NAVY, (x - s // 2 - 2, y - s // 2 - 2, s + 4, s - 1), border_radius=4)
        pygame.draw.rect(surface, GOLD, (x - s // 2, y - s // 2, s, s - 4), border_radius=3)
        pygame.draw.rect(surface, GOLD, (x - 2, y + s // 2 - 5, 4, 5))
        pygame.draw.rect(surface, GOLD, (x - s // 2, y + s // 2, s, 3), border_radius=1)
        pygame.draw.circle(surface, NAVY, (x - s // 2 - 1, y - 2), 4, 2)
        pygame.draw.circle(surface, NAVY, (x + s // 2, y - 2), 4, 2)
    elif kind == "coin":
        pygame.draw.circle(surface, NAVY, (x, y), s // 2 + 2)
        pygame.draw.circle(surface, GOLD, (x, y), s // 2)
        pygame.draw.circle(surface, (255, 238, 160), (x - 2, y - 2), max(2, s // 4))
    elif kind == "star":
        draw_star(surface, (x, y), s // 2 + 1, t)
    elif kind == "boss":
        pygame.draw.circle(surface, NAVY, (x, y), s // 2 + 2)
        pygame.draw.circle(surface, (214, 66, 74), (x, y), s // 2)
        pygame.draw.polygon(surface, (255, 226, 160), [(x - s // 2, y - 2), (x - s // 2 - 2, y - s // 2 - 3), (x - 2, y - s // 2 + 1)])
        pygame.draw.polygon(surface, (255, 226, 160), [(x + s // 2, y - 2), (x + s // 2 + 2, y - s // 2 - 3), (x + 2, y - s // 2 + 1)])
        pygame.draw.circle(surface, (255, 236, 120), (x - 3, y), 2)
        pygame.draw.circle(surface, (255, 236, 120), (x + 3, y), 2)
    elif kind == "unlock":
        pygame.draw.rect(surface, NAVY, (x - s // 2 - 1, y - 2, s + 2, s // 2 + 5), border_radius=3)
        pygame.draw.rect(surface, GOLD, (x - s // 2, y - 1, s, s // 2 + 3), border_radius=3)
        pygame.draw.arc(surface, GOLD, (x - s // 3, y - s // 2 - 3, s * 2 // 3, s), 0, math.pi, 3)
    elif kind == "check":
        pygame.draw.circle(surface, NAVY, (x, y), s // 2 + 2)
        pygame.draw.circle(surface, (76, 200, 140), (x, y), s // 2)
        pygame.draw.lines(surface, WHITE, False, [(x - 4, y), (x - 1, y + 3), (x + 5, y - 4)], 3)
    else:   # "info"
        pygame.draw.circle(surface, NAVY, (x, y), s // 2 + 2)
        pygame.draw.circle(surface, (96, 164, 240), (x, y), s // 2)
        pygame.draw.rect(surface, WHITE, (x - 1, y - 4, 3, 6))
        pygame.draw.circle(surface, WHITE, (x, y + 5), 2)


# =============================================================================
# Componentes
# =============================================================================
class Widget:
    """Base: um retângulo que pode receber foco, mouse/toque e teclas."""

    focusable = True

    def __init__(self, rect) -> None:
        self.rect = pygame.Rect(rect)
        self.enabled = True
        self.visible = True
        self.hover = 0.0        # 0..1 animado (mouse em cima ou foco do teclado)
        self.press = 0.0        # 0..1 animado (apertado)
        self._pressed = False

    # --- animação ---
    def update(self, dt: float, hovered: bool, focused: bool) -> None:
        target = 1.0 if (hovered or focused) and self.enabled else 0.0
        self.hover += (target - self.hover) * min(1.0, 16.0 * dt)
        self.press += ((1.0 if self._pressed else 0.0) - self.press) * min(1.0, 24.0 * dt)

    # --- entrada (devolvem True quando consumiram o evento) ---
    def pointer_down(self, pos, ctx: UIContext) -> bool:
        if self.visible and self.enabled and self.rect.collidepoint(pos):
            self._pressed = True
            return True
        return False

    def pointer_move(self, pos, ctx: UIContext) -> None:
        pass

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        was_pressed, self._pressed = self._pressed, False
        return was_pressed and self.rect.collidepoint(pos)

    def adjust(self, direction: int, ctx: UIContext) -> bool:
        return False

    def activate(self, ctx: UIContext) -> bool:
        return False

    def draw(self, ctx: UIContext, surface, focused: bool) -> None:
        raise NotImplementedError


class Button(Widget):
    """Botão com sombra, brilho, aumento ao passar o mouse e "afundar" ao apertar."""

    def __init__(self, rect, label: str, on_click: Callable[[], None], style: str = "primary",
                 icon: Optional[Callable] = None, font: str = "body", sub: str = "") -> None:
        super().__init__(rect)
        self.label, self.on_click, self.style = label, on_click, style
        self.icon, self.font_name, self.sub = icon, font, sub
        self.sound = "ui_click"

    def activate(self, ctx: UIContext) -> bool:
        if not self.enabled:
            ctx.sound.play("ui_error")
            return True
        ctx.sound.play(self.sound)
        self.press = 1.0
        self.on_click()
        return True

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        if super().pointer_up(pos, ctx):
            return self.activate(ctx)
        return False

    def draw(self, ctx: UIContext, surface, focused: bool) -> None:
        if not self.visible:
            return
        style = BUTTON_STYLES[self.style]
        base, light, dark, text_color = style["base"], style["light"], style["dark"], style["text"]
        if not self.enabled:
            base, light, dark, text_color = (84, 92, 110), (112, 120, 138), (58, 64, 80), (150, 158, 176)
        grow = int(round(self.hover * 3 - self.press * 3))
        rect = self.rect.inflate(grow * 2, grow * 2)
        radius = max(8, min(18, rect.height // 2 - 2))
        lift = 5 - int(self.press * 3)
        rounded_rect(surface, NAVY, rect.move(0, lift + 1), radius)          # sombra
        body = rect.move(0, int(self.press * 3))
        rounded_rect(surface, dark, body, radius)                            # borda inferior
        face = pygame.Rect(body.x, body.y, body.width, body.height - 4)
        rounded_rect(surface, base, face, radius)
        shine = pygame.Rect(face.x + 5, face.y + 3, face.width - 10, max(4, face.height // 3))
        rounded_rect(surface, light, shine, max(4, radius - 5))              # brilho superior
        rounded_rect(surface, NAVY, body, radius, 2)                         # contorno
        if focused and self.enabled:
            pulse = 0.5 + 0.5 * math.sin(ctx.time * 6.0)
            ring_color = (255, 255, int(200 + 55 * pulse))
            rounded_rect(surface, ring_color, body.inflate(6, 6), radius + 3, 3)
        font = getattr(ctx.fonts, self.font_name)
        center_x = face.centerx
        if self.icon is not None:
            self.icon(surface, (face.x + 28, face.centery), text_color)
            center_x += 14
        if self.sub:
            ctx.text.draw(surface, self.label, font, (center_x, face.centery - 8), text_color, None, 1,
                          max_width=face.width - 70)
            ctx.text.draw(surface, self.sub, ctx.fonts.small, (center_x, face.centery + 12), text_color, None, 1,
                          alpha=200, max_width=face.width - 70)
        else:
            ctx.text.draw(surface, self.label, font, (center_x, face.centery), text_color, None, 1,
                          max_width=face.width - 70 if self.icon else face.width - 24)


class Slider(Widget):
    """Controle deslizante de 0 a 1 (volume), com teclado, mouse e toque."""

    def __init__(self, rect, label: str, value: float, on_change: Callable[[float], None],
                 step: float = 0.1) -> None:
        super().__init__(rect)
        self.label, self.value, self.on_change, self.step = label, value, on_change, step
        self._dragging = False
        self._last_tick = value

    def _track(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 8, self.rect.bottom - 20, self.rect.width - 16, 10)

    def _set_from_x(self, x: int, ctx: UIContext) -> None:
        track = self._track()
        self.value = clamp((x - track.x) / max(1, track.width), 0.0, 1.0)
        self.on_change(self.value)
        if abs(self.value - self._last_tick) >= 0.05:        # "tique" sonoro a cada 5%
            self._last_tick = self.value
            ctx.sound.play("ui_tick")

    def pointer_down(self, pos, ctx: UIContext) -> bool:
        if self.visible and self.enabled and self.rect.inflate(0, 8).collidepoint(pos):
            self._dragging = self._pressed = True
            self._set_from_x(pos[0], ctx)
            return True
        return False

    def pointer_move(self, pos, ctx: UIContext) -> None:
        if self._dragging:
            self._set_from_x(pos[0], ctx)

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        self._dragging = self._pressed = False
        return False

    def adjust(self, direction: int, ctx: UIContext) -> bool:
        self.value = clamp(round(self.value / self.step) * self.step + direction * self.step, 0.0, 1.0)
        self.on_change(self.value)
        ctx.sound.play("ui_tick")
        return True

    def draw(self, ctx: UIContext, surface, focused: bool) -> None:
        if focused or self.hover > 0.05:
            rounded_rect(surface, (44, 70, 114), self.rect, 12)
        if focused:
            rounded_rect(surface, (170, 232, 198), self.rect, 12, 2)
        ctx.text.draw(surface, self.label, ctx.fonts.small, (self.rect.x + 12, self.rect.y + 12),
                      (214, 226, 246), None, 1, anchor="midleft")
        ctx.text.draw(surface, f"{int(round(self.value * 100))}%", ctx.fonts.small,
                      (self.rect.right - 12, self.rect.y + 12), GOLD, None, 1, anchor="midright")
        track = self._track()
        rounded_rect(surface, NAVY, track.inflate(4, 4), 7)
        rounded_rect(surface, (30, 46, 80), track, 5)
        fill = track.copy()
        fill.width = max(6, int(track.width * self.value))
        rounded_rect(surface, (68, 186, 142), fill, 5)
        rounded_rect(surface, (140, 232, 188), pygame.Rect(fill.x + 2, fill.y + 1, max(2, fill.width - 4), 3), 2)
        knob = (track.x + int(track.width * self.value), track.centery)
        radius = 11 + int(self.hover * 2)
        pygame.draw.circle(surface, NAVY, knob, radius + 2)
        pygame.draw.circle(surface, WHITE, knob, radius)
        pygame.draw.circle(surface, (68, 186, 142), knob, radius - 4)


class Toggle(Widget):
    """Interruptor ligado/desligado."""

    def __init__(self, rect, label: str, value: bool, on_change: Callable[[bool], None]) -> None:
        super().__init__(rect)
        self.label, self.value, self.on_change = label, value, on_change
        self.anim = 1.0 if value else 0.0

    def activate(self, ctx: UIContext) -> bool:
        self.value = not self.value
        self.on_change(self.value)
        ctx.sound.play("ui_toggle")
        return True

    def adjust(self, direction: int, ctx: UIContext) -> bool:
        if (direction > 0) != self.value:
            return self.activate(ctx)
        return True

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        if super().pointer_up(pos, ctx):
            return self.activate(ctx)
        return False

    def update(self, dt: float, hovered: bool, focused: bool) -> None:
        super().update(dt, hovered, focused)
        self.anim += ((1.0 if self.value else 0.0) - self.anim) * min(1.0, 14.0 * dt)

    def draw(self, ctx: UIContext, surface, focused: bool) -> None:
        if focused or self.hover > 0.05:
            rounded_rect(surface, (44, 70, 114), self.rect, 12)
        if focused:
            rounded_rect(surface, (170, 232, 198), self.rect, 12, 2)
        ctx.text.draw(surface, self.label, ctx.fonts.small, (self.rect.x + 12, self.rect.centery),
                      (214, 226, 246), None, 1, anchor="midleft", max_width=self.rect.width - 90)
        switch = pygame.Rect(0, 0, 50, 26)
        switch.midright = (self.rect.right - 12, self.rect.centery)
        track_color = (68, 186, 142) if self.value else (70, 84, 112)
        rounded_rect(surface, NAVY, switch.inflate(4, 4), 15)
        rounded_rect(surface, tuple(int(lerp(a, b, self.anim)) for a, b in zip((70, 84, 112), (68, 186, 142))),
                     switch, 13)
        knob_x = int(lerp(switch.x + 13, switch.right - 13, self.anim))
        pygame.draw.circle(surface, NAVY, (knob_x, switch.centery), 12)
        pygame.draw.circle(surface, WHITE, (knob_x, switch.centery), 10)
        del track_color


class Selector(Widget):
    """Escolha entre opções com setas: ◀ VALOR ▶ (e uma linha de dica opcional)."""

    def __init__(self, rect, label: str, options: Sequence[str], index: int,
                 on_change: Callable[[int], None], hint: Optional[Callable[[int], str]] = None) -> None:
        super().__init__(rect)
        self.label, self.options, self.index, self.on_change, self.hint = label, list(options), index, on_change, hint

    def set_index(self, index: int, ctx: Optional[UIContext] = None) -> None:
        self.index = index % len(self.options)
        self.on_change(self.index)
        if ctx is not None:
            ctx.sound.play("ui_move")

    def adjust(self, direction: int, ctx: UIContext) -> bool:
        self.set_index(self.index + direction, ctx)
        return True

    def activate(self, ctx: UIContext) -> bool:
        return self.adjust(1, ctx)

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        if super().pointer_up(pos, ctx):
            return self.adjust(-1 if pos[0] < self.rect.centerx - self.rect.width // 6 else 1, ctx)
        return False

    def draw(self, ctx: UIContext, surface, focused: bool) -> None:
        draw_panel(surface, self.rect, fill=(32, 54, 92) if (focused or self.hover > 0.3) else (24, 40, 72),
                   edge=(170, 232, 198) if focused else (96, 126, 178), radius=14)
        has_hint = self.hint is not None and self.rect.height >= 56
        label_y = self.rect.y + (11 if has_hint else 14)
        value_y = self.rect.y + (31 if has_hint else 34)
        ctx.text.draw(surface, self.label, ctx.fonts.small, (self.rect.centerx, label_y),
                      (150, 176, 214), None, 1)
        ctx.text.draw(surface, self.options[self.index], ctx.fonts.body,
                      (self.rect.centerx, value_y), WHITE, None, 1, max_width=self.rect.width - 80)
        if has_hint:
            ctx.text.draw(surface, self.hint(self.index), ctx.fonts.small,
                          (self.rect.centerx, self.rect.bottom - 10), GOLD, None, 1,
                          max_width=self.rect.width - 24)
        wiggle = int(math.sin(ctx.time * 6.0) * 2 * self.hover)
        for sign in (-1, 1):
            cx = self.rect.centerx + sign * (self.rect.width // 2 - 22) + (-sign * wiggle)
            cy = value_y
            pygame.draw.polygon(surface, NAVY, [(cx + sign * 8, cy), (cx - sign * 5, cy - 11), (cx - sign * 5, cy + 11)])
            pygame.draw.polygon(surface, (255, 255, 255), [(cx + sign * 6, cy), (cx - sign * 3, cy - 8), (cx - sign * 3, cy + 8)])


class CustomWidget(Widget):
    """Área livre: o jogo desenha o conteúdo e decide o que fazer ao ajustar/ativar."""

    def __init__(self, rect, draw_fn: Callable, on_adjust: Optional[Callable[[int], None]] = None,
                 on_activate: Optional[Callable[[], None]] = None, focusable: bool = True) -> None:
        super().__init__(rect)
        self.draw_fn, self.on_adjust, self.on_activate = draw_fn, on_adjust, on_activate
        self.focusable = focusable

    def adjust(self, direction: int, ctx: UIContext) -> bool:
        if self.on_adjust is not None:
            self.on_adjust(direction)
            return True
        return False

    def activate(self, ctx: UIContext) -> bool:
        if self.on_activate is not None:
            self.on_activate()
            return True
        return False

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        if super().pointer_up(pos, ctx):
            if self.on_adjust is not None and (pos[0] < self.rect.x + 70 or pos[0] > self.rect.right - 70):
                return self.adjust(-1 if pos[0] < self.rect.centerx else 1, ctx)
            return self.activate(ctx)
        return False

    def draw(self, ctx: UIContext, surface, focused: bool) -> None:
        self.draw_fn(ctx, surface, self, focused)


# =============================================================================
# Página de menu: foco por teclado + mouse/toque
# =============================================================================
class MenuPage:
    """Reúne widgets, controla o foco e repassa teclas e ponteiro."""

    def __init__(self, widgets: List[Widget], on_back: Optional[Callable[[], None]] = None,
                 default_focus: int = 0) -> None:
        self.widgets = widgets
        self.on_back = on_back
        self.focus = default_focus
        self._last_mouse = (-1, -1)

    def _focusables(self) -> List[int]:
        return [i for i, w in enumerate(self.widgets) if w.visible and w.focusable and w.enabled]

    def move_focus(self, step: int, ctx: UIContext) -> None:
        focusables = self._focusables()
        if not focusables:
            return
        if self.focus not in focusables:
            self.focus = focusables[0]
        else:
            self.focus = focusables[(focusables.index(self.focus) + step) % len(focusables)]
        ctx.sound.play("ui_move")

    def update(self, dt: float, mouse_pos: Tuple[int, int], ctx: UIContext) -> None:
        moved = mouse_pos != self._last_mouse
        self._last_mouse = mouse_pos
        for index, widget in enumerate(self.widgets):
            hovered = widget.visible and widget.rect.collidepoint(mouse_pos)
            if hovered and moved and widget.focusable and widget.enabled and index != self.focus:
                self.focus = index           # o mouse "puxa" o foco do teclado
                ctx.sound.play("ui_move")
            widget.update(dt, hovered, index == self.focus)

    def key(self, key: int, ctx: UIContext) -> bool:
        """Trata uma tecla. Devolve True se foi usada."""
        if key in (pygame.K_UP, pygame.K_w):
            self.move_focus(-1, ctx)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.move_focus(1, ctx)
        elif key in (pygame.K_LEFT, pygame.K_a):
            return self._focused_adjust(-1, ctx)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            return self._focused_adjust(1, ctx)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            widget = self._focused()
            return bool(widget and widget.activate(ctx))
        elif key == pygame.K_ESCAPE and self.on_back is not None:
            ctx.sound.play("ui_back")
            self.on_back()
        else:
            return False
        return True

    def _focused(self) -> Optional[Widget]:
        if 0 <= self.focus < len(self.widgets):
            return self.widgets[self.focus]
        return None

    def _focused_adjust(self, direction: int, ctx: UIContext) -> bool:
        widget = self._focused()
        return bool(widget and widget.adjust(direction, ctx))

    def pointer_down(self, pos, ctx: UIContext) -> bool:
        for index, widget in enumerate(self.widgets):
            if widget.pointer_down(pos, ctx):
                if widget.focusable:
                    self.focus = index
                return True
        return False

    def pointer_move(self, pos, ctx: UIContext) -> None:
        for widget in self.widgets:
            widget.pointer_move(pos, ctx)

    def pointer_up(self, pos, ctx: UIContext) -> bool:
        consumed = False
        for widget in self.widgets:
            consumed = widget.pointer_up(pos, ctx) or consumed
        return consumed

    def draw(self, ctx: UIContext, surface) -> None:
        for index, widget in enumerate(self.widgets):
            widget.draw(ctx, surface, index == self.focus)


# =============================================================================
# Avisos (toasts)
# =============================================================================
class ToastQueue:
    """Avisos que descem do topo, um de cada vez (conquistas, missões, desbloqueios...)."""

    SLIDE = 0.28

    def __init__(self) -> None:
        self.items: List[list] = []      # [texto, tipo, tempo restante, tempo total]

    def push(self, text: str, kind: str = "info", seconds: float = 2.8) -> None:
        if self.items and self.items[-1][0] == text:
            return
        self.items.append([text, kind, seconds, seconds])

    def update(self, dt: float) -> None:
        if self.items:
            self.items[0][2] -= dt
            if self.items[0][2] <= 0:
                self.items.pop(0)

    def clear(self) -> None:
        self.items.clear()

    def draw(self, ctx: UIContext, surface) -> None:
        if not self.items:
            return
        text, kind, remaining, total = self.items[0]
        elapsed = total - remaining
        slide = min(1.0, elapsed / self.SLIDE, remaining / self.SLIDE)
        eased = 1 - (1 - slide) ** 3
        width = int(clamp(70 + len(text) * 8.2, 150, WIDTH - 80))
        rect = pygame.Rect(0, 0, width, 40)
        rect.centerx = WIDTH // 2
        rect.y = int(lerp(-52, 10, eased))
        draw_panel(surface, rect, fill=(22, 36, 66), edge=GOLD, radius=16)
        icon = {"achievement": "trophy", "mission": "check", "unlock": "unlock", "coin": "coin",
                "boss": "boss", "star": "star"}.get(kind, "info")
        draw_icon(icon, surface, (rect.x + 24, rect.centery), 16, ctx.time)
        more = len(self.items) - 1
        ctx.text.draw(surface, text, ctx.fonts.small, (rect.centerx + 10, rect.centery), (255, 240, 180),
                      None, 1, max_width=rect.width - (96 if more else 64))
        if more:
            ctx.text.draw(surface, f"+{more}", ctx.fonts.small, (rect.right - 20, rect.centery), GOLD, None, 1)


# =============================================================================
# Transições de tela
# =============================================================================
class Transition:
    """Escurece a tela, troca o conteúdo no escuro e revela de novo (fade ou íris)."""

    def __init__(self) -> None:
        self.phase: Optional[str] = None      # None, "out" ou "in"
        self.t = 0.0
        self.action: Optional[Callable[[], None]] = None
        self.style = "fade"
        self.center = (WIDTH // 2, HEIGHT // 2)
        self._fade = pygame.Surface((WIDTH, HEIGHT))
        self._fade.fill(TRANSITION_COLOR)
        self._iris = pygame.Surface((WIDTH, HEIGHT))
        self._iris.set_colorkey((255, 0, 255))

    @property
    def blocking(self) -> bool:
        """Enquanto escurece, os comandos são ignorados (evita cliques duplos)."""
        return self.phase == "out"

    @property
    def active(self) -> bool:
        return self.phase is not None

    def start(self, action: Callable[[], None], style: str = "fade",
              center: Optional[Tuple[int, int]] = None) -> None:
        if self.phase == "out":
            return
        self.action, self.style = action, style
        self.center = center or (WIDTH // 2, HEIGHT // 2)
        self.phase, self.t = "out", 0.0

    def update(self, dt: float) -> None:
        if self.phase is None:
            return
        self.t += dt
        if self.phase == "out" and self.t >= TRANSITION_OUT:
            if self.action is not None:
                self.action()
                self.action = None
            self.phase, self.t = "in", 0.0
        elif self.phase == "in" and self.t >= TRANSITION_IN:
            self.phase = None

    def draw(self, surface) -> None:
        if self.phase is None:
            return
        progress = clamp(self.t / (TRANSITION_OUT if self.phase == "out" else TRANSITION_IN), 0.0, 1.0)
        cover = progress if self.phase == "out" else 1.0 - progress     # 0 = tela livre, 1 = coberta
        if self.style == "iris":
            radius = int((1.0 - cover) ** 1.4 * math.hypot(WIDTH, HEIGHT))
            self._iris.fill(TRANSITION_COLOR)
            if radius > 0:
                pygame.draw.circle(self._iris, (255, 0, 255), self.center, radius)
            surface.blit(self._iris, (0, 0))
        else:
            self._fade.set_alpha(int(255 * cover))
            surface.blit(self._fade, (0, 0))

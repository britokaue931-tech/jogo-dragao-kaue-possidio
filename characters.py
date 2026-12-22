# -*- coding: utf-8 -*-
"""Sprites dos personagens novos, skins (recoloração) e chapéus.

Todos os desenhos são feitos por código, no mesmo estilo dos três personagens
originais: contorno roxo-escuro, sombreado em duas cores e cinco poses de asa
(mais um quadro de piscada).
"""
from __future__ import annotations

import colorsys
from typing import Callable, Dict, List, Tuple

import pygame

from config import *

SWEEPS = (-6, -3, 0, 3, 6)


def _oval(surf, rect, fill: Color, outline: Color = OUTLINE, width: int = 2) -> None:
    """Elipse com contorno grosso (o contorno é desenhado primeiro, em tamanho maior)."""
    x, y, w, h = rect
    pygame.draw.ellipse(surf, outline, (x, y, w, h))
    pygame.draw.ellipse(surf, fill, (x + width, y + width, w - 2 * width, h - 2 * width))


def _eye(surf, center, radius: int, blink: bool, pupil: Color = (40, 30, 60)) -> None:
    """Olho redondo com brilho; fechado vira um traço quando `blink` é verdadeiro."""
    x, y = center
    if blink:
        pygame.draw.line(surf, OUTLINE, (x - radius, y), (x + radius, y), 2)
        return
    pygame.draw.circle(surf, OUTLINE, (x, y), radius + 2)
    pygame.draw.circle(surf, WHITE, (x, y), radius)
    pygame.draw.circle(surf, pupil, (x + 1, y), max(2, radius - 2))
    pygame.draw.circle(surf, WHITE, (x - 1, y - 2), 1)


# =============================================================================
# Personagens (cada função desenha um quadro de 52x58 pixels)
# =============================================================================
def make_ghost_frame(sweep: int, blink: bool = False):
    """Fantasma: lençol branco-azulado com barra ondulada e bracinhos que batem."""
    surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
    body, light, shade = (236, 244, 255), (255, 255, 255), (186, 206, 238)
    # Bracinhos (ficam atrás do corpo)
    for sign, base_x in ((-1, 10), (1, 42)):
        tip = (base_x + sign * 8, 30 + sweep * sign * -1 - 4)
        pygame.draw.line(surf, OUTLINE, (base_x, 34), tip, 8)
        pygame.draw.line(surf, body, (base_x, 34), tip, 4)
    # Corpo: cúpula + saia ondulada
    pygame.draw.ellipse(surf, OUTLINE, (7, 8, 38, 36))
    pygame.draw.rect(surf, OUTLINE, (7, 26, 38, 24))
    for i in range(4):
        pygame.draw.circle(surf, OUTLINE, (13 + i * 9, 50), 6)
    pygame.draw.ellipse(surf, body, (9, 10, 34, 32))
    pygame.draw.rect(surf, body, (9, 26, 34, 22))
    for i in range(4):
        pygame.draw.circle(surf, body, (13 + i * 9, 49), 4)
    pygame.draw.ellipse(surf, light, (13, 13, 16, 10))
    pygame.draw.rect(surf, shade, (9, 40, 34, 4))
    for i in range(4):
        pygame.draw.circle(surf, shade, (13 + i * 9, 49), 4, 1)
    # Rosto
    _eye(surf, (21, 27), 4, blink)
    _eye(surf, (33, 27), 4, blink)
    pygame.draw.ellipse(surf, (255, 170, 190), (13, 32, 6, 4))
    pygame.draw.ellipse(surf, (255, 170, 190), (35, 32, 6, 4))
    pygame.draw.ellipse(surf, OUTLINE, (24, 33, 6, 5))
    return surf.convert_alpha()


def make_owl_frame(sweep: int, blink: bool = False):
    """Coruja: corpo marrom, olhos enormes, penas no peito e asas largas."""
    surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
    brown, light, dark = (176, 122, 72), (212, 160, 104), (120, 78, 52)
    belly = (244, 222, 176)
    # Cauda
    pygame.draw.polygon(surf, OUTLINE, [(14, 42), (4, 50), (16, 54), (22, 48)])
    pygame.draw.polygon(surf, dark, [(15, 43), (7, 49), (16, 51), (20, 47)])
    # Asas: batem para cima e para baixo (ficam atrás do corpo)
    wings = (
        [(15, 28), (4, 25 + sweep), (2, 40 + sweep), (16, 44)],
        [(37, 28), (48, 25 + sweep), (50, 40 + sweep), (36, 44)],
    )
    for pts in wings:
        pygame.draw.polygon(surf, OUTLINE, pts)
        mid = [(round(x + (1 if x < 26 else -1) * (2 if i in (1, 2) else 0)), y + (1 if i == 1 else -1 if i == 2 else 0))
               for i, (x, y) in enumerate(pts)]
        pygame.draw.polygon(surf, dark, mid)
        pygame.draw.line(surf, light, pts[0], pts[2], 1)
    # Orelhas (tufos) e corpo
    pygame.draw.polygon(surf, OUTLINE, [(10, 20), (12, 5), (22, 14)])
    pygame.draw.polygon(surf, OUTLINE, [(42, 20), (40, 5), (30, 14)])
    pygame.draw.polygon(surf, brown, [(12, 18), (13, 8), (20, 14)])
    pygame.draw.polygon(surf, brown, [(40, 18), (39, 8), (32, 14)])
    _oval(surf, (10, 12, 32, 40), brown)
    pygame.draw.ellipse(surf, light, (15, 14, 22, 9))
    _oval(surf, (16, 30, 20, 20), belly, width=2)
    for y in (34, 40, 45):                       # penas do peito
        pygame.draw.arc(surf, (190, 140, 100), (19, y - 3, 6, 6), 3.4, 6.0, 1)
        pygame.draw.arc(surf, (190, 140, 100), (27, y - 3, 6, 6), 3.4, 6.0, 1)
    # Olhos grandes com aro amarelo
    for x in (19, 33):
        pygame.draw.circle(surf, OUTLINE, (x, 24), 8)
        pygame.draw.circle(surf, (255, 214, 90), (x, 24), 6)
        if blink:
            pygame.draw.line(surf, OUTLINE, (x - 5, 24), (x + 5, 24), 2)
        else:
            pygame.draw.circle(surf, WHITE, (x, 24), 4)
            pygame.draw.circle(surf, (36, 28, 50), (x + 1, 24), 2)
            pygame.draw.circle(surf, WHITE, (x, 22), 1)
    pygame.draw.polygon(surf, OUTLINE, [(23, 28), (29, 28), (26, 35)])
    pygame.draw.polygon(surf, (255, 150, 60), [(24, 29), (28, 29), (26, 33)])
    return surf.convert_alpha()

def make_phoenix_frame(sweep: int, blink: bool = False):
    """Fênix de perfil: corpo vermelho, crista e cauda em chamas, asa grande à frente."""
    surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
    red, orange, yellow = (226, 68, 52), (255, 146, 54), (255, 220, 90)
    # Cauda: três línguas de fogo apontando para trás
    for tip_y, color in ((30, orange), (40, red), (49, orange)):
        pts = [(18, 36), (1, tip_y), (6, tip_y + 5), (20, 44)]
        pygame.draw.polygon(surf, OUTLINE, pts)
        pygame.draw.polygon(surf, color, [(x + (2 if x < 10 else 0), y) for x, y in pts])
    pygame.draw.polygon(surf, yellow, [(15, 38), (6, 41), (15, 43)])
    # Corpo e barriga
    _oval(surf, (10, 20, 36, 32), red)
    pygame.draw.ellipse(surf, (255, 112, 80), (15, 22, 20, 8))
    _oval(surf, (24, 34, 20, 15), yellow)
    # Cabeça com crista em chama
    for dx, h in ((0, 13), (6, 17), (12, 12)):
        pts = [(26 + dx, 22), (29 + dx, 22 - h), (33 + dx, 22)]
        pygame.draw.polygon(surf, OUTLINE, pts)
        pygame.draw.polygon(surf, orange if dx != 6 else yellow,
                            [(28 + dx, 21), (29 + dx, 22 - h + 4), (32 + dx, 21)])
    _eye(surf, (37, 28), 4, blink)
    pygame.draw.polygon(surf, OUTLINE, [(43, 29), (51, 33), (43, 37)])
    pygame.draw.polygon(surf, yellow, [(44, 30), (49, 33), (44, 35)])
    # Asa grande na frente do corpo (bate para cima e para baixo)
    wing = [(32, 31), (20, 22 + sweep), (5, 27 + sweep * 2), (9, 36 + sweep), (22, 42)]
    pygame.draw.polygon(surf, OUTLINE, wing)
    inner = [(30, 31), (20, 25 + sweep), (9, 29 + sweep * 2), (12, 35 + sweep), (22, 40)]
    pygame.draw.polygon(surf, orange, inner)
    pygame.draw.line(surf, yellow, (28, 32), (11, 31 + sweep), 2)
    pygame.draw.line(surf, red, (24, 36), (13, 35 + sweep), 1)
    return surf.convert_alpha()

def make_puffer_frame(sweep: int, blink: bool = False):
    """Baiacu: corpo redondo azul, espinhos laranja, barbatana e beicinho."""
    import math as _m
    surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
    blue, light, dark = (86, 188, 214), (150, 228, 240), (52, 134, 176)
    belly, spike = (255, 236, 160), (244, 156, 60)
    cx, cy, r = 29, 31, 17
    # Cauda
    tail = [(14, 31), (3, 22 + sweep // 2), (3, 40 - sweep // 2)]
    pygame.draw.polygon(surf, OUTLINE, tail)
    pygame.draw.polygon(surf, dark, [(13, 31), (6, 25 + sweep // 2), (6, 37 - sweep // 2)])
    # Espinhos ao redor
    for i in range(12):
        angle = i * _m.tau / 12 + 0.26
        if _m.cos(angle) < -0.7:
            continue
        a = (cx + _m.cos(angle) * (r - 1), cy + _m.sin(angle) * (r - 1))
        b = (cx + _m.cos(angle + 0.22) * (r - 1), cy + _m.sin(angle + 0.22) * (r - 1))
        tip = (cx + _m.cos(angle + 0.11) * (r + 7), cy + _m.sin(angle + 0.11) * (r + 7))
        pygame.draw.polygon(surf, OUTLINE, [a, b, tip])
        pygame.draw.polygon(surf, spike, [a, b, (cx + _m.cos(angle + 0.11) * (r + 4),
                                                  cy + _m.sin(angle + 0.11) * (r + 4))])
    pygame.draw.circle(surf, OUTLINE, (cx, cy), r + 1)
    pygame.draw.circle(surf, blue, (cx, cy), r - 1)
    pygame.draw.ellipse(surf, light, (cx - 11, cy - 14, 17, 9))
    pygame.draw.ellipse(surf, belly, (cx - 8, cy + 2, 22, 12))
    # Barbatana lateral que bate
    fin = [(cx - 4, cy + 1), (cx - 14, cy - 3 + sweep), (cx - 13, cy + 9 + sweep), (cx - 3, cy + 7)]
    pygame.draw.polygon(surf, OUTLINE, fin)
    pygame.draw.polygon(surf, dark, [(cx - 5, cy + 2), (cx - 12, cy - 1 + sweep),
                                      (cx - 11, cy + 8 + sweep), (cx - 4, cy + 6)])
    _eye(surf, (cx + 7, cy - 5), 5, blink)
    pygame.draw.ellipse(surf, OUTLINE, (cx + 10, cy + 3, 9, 7))
    pygame.draw.ellipse(surf, (240, 120, 130), (cx + 12, cy + 4, 6, 4))
    return surf.convert_alpha()

def make_ninja_frame(sweep: int, blink: bool = False):
    """Gato ninja: pelagem escura, faixa vermelha com pontas esvoaçantes."""
    surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
    fur, light = (74, 78, 104), (112, 118, 150)
    red, red_dark = (226, 62, 74), (160, 36, 56)
    # Cauda curva
    pygame.draw.lines(surf, OUTLINE, False, [(14, 44), (5, 42), (3, 32), (8, 26)], 8)
    pygame.draw.lines(surf, fur, False, [(14, 44), (5, 42), (3, 32), (8, 26)], 4)
    # Pontas da faixa (esvoaçam com o bater das "asas")
    for tip, color in (((0, 17 - sweep), red), ((1, 31 + sweep), red_dark)):
        pts = [(12, 23 if color == red else 26), tip, (7, 25 if color == red else 29)]
        pygame.draw.polygon(surf, OUTLINE, [(x + (0 if i == 1 else 0), y) for i, (x, y) in enumerate(pts)], 0)
        pygame.draw.polygon(surf, color, [(12, 24 if color == red else 26), (tip[0] + 2, tip[1] + (2 if color == red else -1)),
                                          (8, 25 if color == red else 28)])
    # Orelhas
    pygame.draw.polygon(surf, OUTLINE, [(12, 22), (13, 6), (24, 16)])
    pygame.draw.polygon(surf, OUTLINE, [(42, 22), (41, 6), (30, 16)])
    pygame.draw.polygon(surf, fur, [(14, 20), (14, 10), (22, 16)])
    pygame.draw.polygon(surf, fur, [(40, 20), (40, 10), (32, 16)])
    pygame.draw.polygon(surf, (255, 150, 170), [(15, 18), (15, 12), (19, 16)])
    pygame.draw.polygon(surf, (255, 150, 170), [(39, 18), (39, 12), (35, 16)])
    # Corpo e barriga
    _oval(surf, (9, 14, 38, 38), fur)
    pygame.draw.ellipse(surf, light, (15, 17, 20, 9))
    _oval(surf, (18, 36, 20, 14), (210, 214, 232))
    # Faixa ninja
    pygame.draw.rect(surf, OUTLINE, (9, 21, 38, 8))
    pygame.draw.rect(surf, red, (10, 22, 36, 6))
    pygame.draw.line(surf, red_dark, (10, 27), (45, 27), 1)
    # Olhos brancos de ninja (fendas)
    for x in (22, 36):
        if blink:
            pygame.draw.line(surf, OUTLINE, (x - 3, 25), (x + 3, 25), 2)
        else:
            pygame.draw.ellipse(surf, WHITE, (x - 4, 22, 8, 6))
            pygame.draw.ellipse(surf, (30, 30, 50), (x - 1, 23, 4, 5))
    pygame.draw.polygon(surf, (255, 140, 160), [(27, 31), (31, 31), (29, 34)])
    for dy in (0, 3):
        pygame.draw.line(surf, (230, 232, 244), (14, 32 + dy), (4, 31 + dy * 2), 1)
        pygame.draw.line(surf, (230, 232, 244), (42, 32 + dy), (50, 31 + dy * 2), 1)
    return surf.convert_alpha()

def make_robot_frame(sweep: int, blink: bool = False):
    """Robô: corpo de metal com visor, antena e propulsores que mudam de tamanho."""
    surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
    steel, light, dark = (170, 182, 204), (214, 224, 240), (100, 112, 140)
    cyan = (96, 226, 244)
    # Chamas dos propulsores
    flame = 7 + (sweep + 6) // 2
    for x in (18, 34):
        pygame.draw.polygon(surf, OUTLINE, [(x - 5, 49), (x + 5, 49), (x, 49 + flame + 3)])
        pygame.draw.polygon(surf, (255, 170, 60), [(x - 3, 49), (x + 3, 49), (x, 49 + flame)])
        pygame.draw.polygon(surf, (255, 235, 140), [(x - 1, 49), (x + 1, 49), (x, 49 + flame - 4)])
    # Braços-propulsores laterais
    for sign, base_x in ((-1, 9), (1, 43)):
        arm = pygame.Rect(0, 0, 8, 16)
        arm.center = (base_x, 36 + sweep // 2)
        pygame.draw.rect(surf, OUTLINE, arm.inflate(4, 4), border_radius=4)
        pygame.draw.rect(surf, dark, arm, border_radius=3)
        pygame.draw.rect(surf, cyan, (arm.x + 2, arm.y + 3, 4, 3))
    # Antena
    pygame.draw.line(surf, OUTLINE, (26, 14), (26, 5), 4)
    pygame.draw.line(surf, dark, (26, 14), (26, 6), 2)
    pygame.draw.circle(surf, OUTLINE, (26, 5), 5)
    pygame.draw.circle(surf, (240, 70, 80), (26, 5), 3)
    pygame.draw.circle(surf, (255, 190, 190), (25, 4), 1)
    # Corpo e cabeça
    pygame.draw.rect(surf, OUTLINE, (10, 12, 32, 38), border_radius=11)
    pygame.draw.rect(surf, steel, (12, 14, 28, 34), border_radius=9)
    pygame.draw.rect(surf, light, (15, 16, 16, 6), border_radius=3)
    pygame.draw.rect(surf, dark, (12, 40, 28, 8), border_radius=5)
    # Visor com olhos
    pygame.draw.rect(surf, OUTLINE, (14, 22, 24, 12), border_radius=6)
    pygame.draw.rect(surf, (28, 40, 70), (16, 24, 20, 8), border_radius=4)
    if blink:
        pygame.draw.line(surf, cyan, (18, 28), (23, 28), 2)
        pygame.draw.line(surf, cyan, (29, 28), (34, 28), 2)
    else:
        pygame.draw.circle(surf, cyan, (21, 28), 3)
        pygame.draw.circle(surf, cyan, (31, 28), 3)
        pygame.draw.circle(surf, WHITE, (20, 27), 1)
        pygame.draw.circle(surf, WHITE, (30, 27), 1)
    for x in (15, 37):                           # parafusos
        pygame.draw.circle(surf, dark, (x, 44), 1)
    pygame.draw.rect(surf, cyan, (22, 40, 8, 3), border_radius=1)
    return surf.convert_alpha()


FRAME_BUILDERS: Dict[str, Callable] = {
    "ghost": make_ghost_frame,
    "owl": make_owl_frame,
    "phoenix": make_phoenix_frame,
    "puffer": make_puffer_frame,
    "ninja": make_ninja_frame,
    "robot": make_robot_frame,
}


def build_frames(builder: Callable) -> List[pygame.Surface]:
    """Cinco poses de asa + um quadro de piscada (mesmo formato dos originais)."""
    frames = [builder(sweep) for sweep in SWEEPS]
    frames.append(builder(0, blink=True))
    return frames


# =============================================================================
# Skins (recoloração por pixel) e chapéus
# =============================================================================
def _recolor_pixel(r: int, g: int, b: int, skin: str) -> Tuple[int, int, int]:
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if skin == "ROSA":
        h, s = (h + 0.80) % 1.0, min(1.0, s * 1.05)
        l = min(0.92, l * 1.04)
    elif skin == "GELO":
        h, s = 0.54 + (h - 0.54) * 0.05, s * 0.85
        l = min(0.95, l * 1.12 + 0.03)
    elif skin == "DOURADO":
        h, s = 0.12, min(1.0, 0.55 + s * 0.5)
        l = min(0.92, 0.18 + l * 0.82)
    elif skin == "SOMBRIO":
        h, s = 0.74, s * 0.35
        l = l * 0.62
    nr, ng, nb = colorsys.hls_to_rgb(h, l, s)
    return int(nr * 255), int(ng * 255), int(nb * 255)


def apply_skin(frames: List[pygame.Surface], skin: str) -> List[pygame.Surface]:
    """Devolve cópias recoloridas dos quadros (o contorno roxo é preservado)."""
    if skin == "NORMAL":
        return [frame.copy() for frame in frames]
    outline = OUTLINE
    result = []
    for frame in frames:
        copy_ = frame.copy()
        width, height = copy_.get_size()
        for x in range(width):
            for y in range(height):
                r, g, b, a = copy_.get_at((x, y))
                if a == 0 or (abs(r - outline[0]) < 6 and abs(g - outline[1]) < 6
                              and abs(b - outline[2]) < 6):
                    continue
                if r > 245 and g > 245 and b > 245:      # brilhos e olhos continuam brancos
                    continue
                copy_.set_at((x, y), (*_recolor_pixel(r, g, b, skin), a))
        result.append(copy_)
    return result


# Posição do topo da cabeça em cada personagem (coordenadas do sprite 52x58).
HAT_ANCHORS = {
    "dragon": (35, 14), "frog": (28, 10), "bird": (30, 15), "ghost": (26, 9),
    "owl": (26, 10), "phoenix": (28, 12), "puffer": (27, 12), "ninja": (27, 11),
    "robot": (26, 11),
}


def polish(frames: List[pygame.Surface]) -> List[pygame.Surface]:
    """Dá volume (luz em cima, sombra embaixo) e contorno escuro a cada quadro."""
    result = []
    for frame in frames:
        w, h = frame.get_size()
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        light = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            t = y / max(1, h - 1)
            dark = max(0.0, t - 0.45) / 0.55
            shade.fill((int(255 - 80 * dark), int(255 - 90 * dark), int(255 - 55 * dark), 255), (0, y, w, 1))
            glow = int(55 * max(0.0, 1.0 - t / 0.45))
            light.fill((glow, glow, glow, 0), (0, y, w, 1))
        body = frame.copy()
        body.blit(shade, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        body.blit(light, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        mask = pygame.mask.from_surface(frame, 40)
        outline = pygame.mask.Mask((w + 4, h + 4))
        for offset in ((0, 2), (4, 2), (2, 0), (2, 4), (1, 1), (3, 1), (1, 3), (3, 3)):
            outline.draw(mask, offset)
        outline.erase(mask, (2, 2))          # só a borda: não escurece o Fantasma translúcido
        final = outline.to_surface(setcolor=(36, 22, 52, 235), unsetcolor=(0, 0, 0, 0))
        final.blit(body, (2, 2))
        result.append(final)
    return result


def draw_hat(frame: pygame.Surface, hat: str, anchor: Tuple[int, int]) -> None:
    """Desenha o chapéu direto no quadro, com a base centrada em `anchor`."""
    x, y = anchor
    if hat == "COROA":
        pts = [(x - 9, y + 1), (x - 9, y - 9), (x - 4, y - 4), (x, y - 11),
               (x + 4, y - 4), (x + 9, y - 9), (x + 9, y + 1)]
        pygame.draw.polygon(frame, OUTLINE, pts)
        inner = [(x - 7, y), (x - 7, y - 6), (x - 3, y - 3), (x, y - 8),
                 (x + 3, y - 3), (x + 7, y - 6), (x + 7, y)]
        pygame.draw.polygon(frame, (255, 214, 70), inner)
        for gx, color in ((x - 5, (230, 60, 90)), (x, (80, 190, 255)), (x + 5, (230, 60, 90))):
            pygame.draw.circle(frame, color, (gx, y - 2), 1)
    elif hat == "CARTOLA":
        pygame.draw.rect(frame, OUTLINE, (x - 11, y - 2, 22, 5), border_radius=2)
        pygame.draw.rect(frame, (36, 34, 52), (x - 9, y - 1, 18, 3))
        pygame.draw.rect(frame, OUTLINE, (x - 7, y - 13, 14, 13), border_radius=2)
        pygame.draw.rect(frame, (52, 50, 74), (x - 5, y - 12, 10, 11))
        pygame.draw.rect(frame, (226, 62, 74), (x - 5, y - 5, 10, 3))
    elif hat == "FESTA":
        pts = [(x - 7, y + 1), (x, y - 15), (x + 7, y + 1)]
        pygame.draw.polygon(frame, OUTLINE, pts)
        pygame.draw.polygon(frame, (255, 120, 190), [(x - 5, y), (x, y - 12), (x + 5, y)])
        for dx, dy in ((-2, -2), (1, -6), (0, -1)):
            pygame.draw.circle(frame, (255, 232, 90), (x + dx, y + dy), 1)
        pygame.draw.circle(frame, OUTLINE, (x, y - 15), 3)
        pygame.draw.circle(frame, (110, 220, 255), (x, y - 15), 2)


def apply_hat(frames: List[pygame.Surface], hat: str, character_id: str) -> List[pygame.Surface]:
    """Devolve cópias dos quadros com o chapéu desenhado por cima."""
    if hat == "NENHUM":
        return frames
    anchor = HAT_ANCHORS.get(character_id, (27, 11))
    result = []
    for frame in frames:
        copy_ = frame.copy()
        draw_hat(copy_, hat, anchor)
        result.append(copy_)
    return result

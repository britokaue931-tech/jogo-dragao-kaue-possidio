# -*- coding: utf-8 -*-
"""Recursos gráficos: todos os sprites são desenhados por código."""
from __future__ import annotations

import math
import random

import pygame

from characters import FRAME_BUILDERS, apply_hat, apply_skin, build_frames, polish
from config import *
from utils import *


# =============================================================================
# 5. RECURSOS GRÁFICOS (todos os sprites são desenhados por código)
# =============================================================================
class Fonts:
    """Carrega as fontes do jogo (usa a fonte padrão se as do sistema faltarem)."""

    FAMILY = "comicsansms,arialroundedmtbold,arialblack,verdana,dejavusans,arial"

    def __init__(self) -> None:
        self.title = self._load(54)
        self.score = self._load(54)
        self.heading = self._load(30)
        self.body = self._load(22)
        self.small = self._load(16)

    @staticmethod
    def _load(size: int):
        try:
            return pygame.font.SysFont(Fonts.FAMILY, size)
        except (pygame.error, OSError):
            return pygame.font.Font(None, int(size * 1.2))


class Assets:
    """Cria uma única vez todas as imagens do jogo (evita desenhar a cada quadro)."""

    def __init__(self) -> None:
        self.fonts = Fonts()
        self.sky = self._make_sky()
        self.city = self._make_city()
        self.hills = self._make_hills()
        self.ground = self._make_ground()
        self.clouds = [self._make_cloud(w, h) for w, h in ((92, 38), (128, 50), (70, 30))]
        self.bird_frames = [self._make_bird_frame(sway) for sway in (-6, -3, 0, 3, 6)]
        self.bird_frames.append(self._make_bird_frame(0, blink=True))
        self.frog_frames = [self._make_frog_frame(pose) for pose in (-2, -1, 0, 1, 2)]
        self.frog_frames.append(self._make_frog_frame(0, blink=True))
        self.classic_bird_frames = [
            self._make_classic_bird_frame(sway) for sway in (-6, -3, 0, 3, 6)
        ]
        self.classic_bird_frames.append(self._make_classic_bird_frame(0, blink=True))
        self.pipe_body, self.pipe_cap_up, self.pipe_cap_down = self._make_pipe_sprites()
        self.pipe_body_hc, self.pipe_cap_up_hc, self.pipe_cap_down_hc = self._make_pipe_sprites_hc()
        # Camadas extras de paralaxe e sombras (melhoria visual)
        self.mountains = self._make_mountains()
        self.trees = self._make_trees()
        self.bushes = self._make_bushes()
        self.pipe_shadow_body, self.pipe_shadow_cap = self._make_pipe_shadows()
        # Todos os personagens, por id. Os três primeiros já existiam; os outros vêm de characters.py.
        self.base_frames = {
            "dragon": self.bird_frames,
            "frog": self.frog_frames,
            "bird": self.classic_bird_frames,
        }
        for character_id, builder in FRAME_BUILDERS.items():
            self.base_frames[character_id] = build_frames(builder)
        self._styled_frames: dict = {}

    def character_frames(self, character_index: int, skin: str = "NORMAL",
                         hat: str = "NENHUM"):
        """Quadros de animação do personagem já com a skin e o chapéu escolhidos."""
        character_id = CHARACTER_IDS[character_index]
        key = (character_id, skin, hat)
        if key not in self._styled_frames:
            frames = apply_skin(self.base_frames[character_id], skin)
            self._styled_frames[key] = polish(apply_hat(frames, hat, character_id))
        return self._styled_frames[key]

    # --- céu ---------------------------------------------------------------
    @staticmethod
    def _make_sky():
        surf = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            color = lerp_color(SKY_TOP, SKY_BOTTOM, y / GROUND_Y)
            pygame.draw.line(surf, color, (0, y), (WIDTH, y))
        # Luz baixa no horizonte e montes de poeira dão profundidade ao céu.
        horizon = pygame.Surface((WIDTH, 210), pygame.SRCALPHA)
        for y in range(210):
            alpha = int(34 * (1.0 - y / 210))
            pygame.draw.line(horizon, (255, 244, 218, alpha),
                             (0, y), (WIDTH, y))
        surf.blit(horizon, (0, GROUND_Y - 210))
        rng = random.Random(24)
        sparkles = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for _ in range(28):
            x = rng.randint(8, WIDTH - 8)
            y = rng.randint(24, GROUND_Y - 180)
            radius = 1 if rng.random() < 0.72 else 2
            pygame.draw.circle(sparkles, (255, 255, 255, rng.randint(70, 125)),
                               (x, y), radius)
        surf.blit(sparkles, (0, 0))
        # Sol com halos assimétricos, mantendo contraste suficiente para o HUD.
        glow = pygame.Surface((220, 220), pygame.SRCALPHA)
        for radius in range(96, 28, -8):
            alpha = int(5 + 34 * (1 - radius / 96))
            pygame.draw.circle(glow, (255, 250, 205, alpha), (110, 110), radius)
        surf.blit(glow, (300 - 110, 105 - 110))
        pygame.draw.circle(surf, (255, 235, 176), (300, 105), 28)
        pygame.draw.circle(surf, (255, 248, 210), (294, 99), 18)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            start = (300 + math.cos(rad) * 34, 105 + math.sin(rad) * 34)
            end = (300 + math.cos(rad) * 43, 105 + math.sin(rad) * 43)
            pygame.draw.line(surf, (255, 239, 181), start, end, 2)
        return surf.convert()

    # --- camadas de paralaxe (cidade e colinas) ------------------------------
    @staticmethod
    def _make_city():
        height = 170
        surf = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        rng = random.Random(11)           # semente fixa: a cidade é sempre igual
        window = (222, 211, 176)
        x = 0
        while x < WIDTH - 24:
            w = min(rng.randint(30, 56), WIDTH - 6 - x)   # deixa folga no fim (laço perfeito)
            if w < 20:
                break
            h = rng.randint(50, 150)
            top = height - h
            tint = rng.choice(((117, 151, 171), (139, 147, 166),
                               (119, 158, 150), (169, 151, 128)))
            pygame.draw.rect(surf, tint, (x, top, w, h), border_top_left_radius=14,
                             border_top_right_radius=14)
            pygame.draw.rect(surf, tuple(max(0, c - 28) for c in tint),
                             (x + w - 7, top + 5, 7, h - 5),
                             border_top_right_radius=7)
            if h > 95:
                pygame.draw.rect(surf, (184, 166, 132),
                                 (x + w // 2 - 7, top - 10, 14, 12),
                                 border_top_left_radius=5, border_top_right_radius=5)
            for wy in range(top + 8, height - 8, 14):     # janelinhas
                for wx in range(x + 6, x + w - 8, 12):
                    pygame.draw.rect(surf, window, (wx, wy, 4, 5))
            x += w + rng.randint(0, 4)
        return surf.convert_alpha()

    @staticmethod
    def _make_hills():
        height = 110
        surf = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        points = [(0, height)]
        for x in range(0, WIDTH + 1, 4):
            # Duas senoides com períodos inteiros: o fim da imagem encaixa no começo
            y = (52 + 16 * math.sin(2 * math.pi * 2 * x / WIDTH + 0.6)
                 + 7 * math.sin(2 * math.pi * 5 * x / WIDTH + 2.0))
            points.append((x, y))
        points.append((WIDTH, height))
        pygame.draw.polygon(surf, (133, 166, 123), points)
        return surf.convert_alpha()

    # --- chão ------------------------------------------------------------------
    @staticmethod
    def _make_ground():
        width = WIDTH + GROUND_PERIOD * 2          # sobra para a rolagem
        surf = pygame.Surface((width, GROUND_HEIGHT))
        for y in range(GROUND_HEIGHT):             # terra com degradê
            pygame.draw.line(surf, lerp_color(DIRT_TOP, DIRT_BOTTOM, y / GROUND_HEIGHT),
                             (0, y), (width, y))
        pygame.draw.rect(surf, OUTLINE, (0, 0, width, 4))
        pygame.draw.rect(surf, GRASS_DARK, (0, 4, width, 18))
        pygame.draw.rect(surf, GRASS_A, (0, 5, width, 12))
        for x in range(-GROUND_PERIOD, width, GROUND_PERIOD):
            pygame.draw.polygon(surf, GRASS_B,
                                [(x, 17), (x + 5, 3), (x + 9, 17)])
            pygame.draw.polygon(surf, (168, 198, 137),
                                [(x + 9, 17), (x + 15, 6), (x + 18, 17)])
            pygame.draw.line(surf, (72, 112, 82), (x + 3, 16), (x + 3, 8), 1)
        pygame.draw.rect(surf, (94, 125, 91), (0, 18, width, 4))
        # Pedras em trilha repetível: enriquece o terreno sem criar peso visual.
        for y in range(34, GROUND_HEIGHT, 24):
            offset = 6 if (y // 24) % 2 else 18
            for x in range(offset, width, 38):
                pygame.draw.ellipse(surf, (163, 143, 115),
                                   (x, y, 19, 10))
                pygame.draw.arc(surf, (210, 190, 153),
                                (x + 2, y + 1, 15, 8), 3.1, 5.8, 1)
        for x in range(4, width, 67):
            pygame.draw.circle(surf, (108, 94, 82), (x, 58), 3)
            pygame.draw.circle(surf, (178, 153, 123), (x - 1, 57), 1)
        return surf.convert()

    # --- nuvens -----------------------------------------------------------------
    @staticmethod
    def _make_cloud(w: int, h: int):
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        color = (244, 246, 240, 175)
        pygame.draw.ellipse(surf, color, (0, int(h * 0.45), w, int(h * 0.55)))
        pygame.draw.circle(surf, color, (int(w * 0.30), int(h * 0.55)), int(h * 0.36))
        pygame.draw.circle(surf, color, (int(w * 0.52), int(h * 0.42)), int(h * 0.42))
        pygame.draw.circle(surf, color, (int(w * 0.74), int(h * 0.57)), int(h * 0.32))
        return surf.convert_alpha()

    # --- dragão -----------------------------------------------------------------
    @staticmethod
    def _make_bird_frame(wing_sweep: int, blink: bool = False):
        """Desenha um quadro do dragão; as asas batem durante o voo."""
        w, h = BIRD_SIZE
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        outline = OUTLINE
        scales = (140, 85, 230)
        light_scales = (175, 125, 255)
        dark_scales = (105, 60, 180)
        belly = (255, 235, 150)
        wing_color = (60, 215, 215)
        wing_light = (190, 255, 245)
        wing_sweep = max(-6, min(6, wing_sweep))

        # Curled tail and a tiny flame-shaped tip.
        pygame.draw.lines(surf, outline, False, [(14, 39), (7, 43), (3, 39)], 7)
        pygame.draw.lines(surf, scales, False, [(14, 39), (7, 43), (3, 39)], 4)
        pygame.draw.polygon(surf, outline, [(3, 39), (0, 34), (5, 37), (9, 34), (7, 41)])
        pygame.draw.polygon(surf, (255, 174, 72), [(4, 38), (2, 35), (6, 38),
                                                   (8, 36), (7, 40)])

        # Membrane wings fan out and fold with each flap.
        left_wing = [(20, 31), (11, 25), (4, 17 + wing_sweep),
                     (5, 31 + wing_sweep), (15, 39)]
        right_wing = [(34, 30), (41, 23), (49, 14 - wing_sweep),
                      (48, 30 - wing_sweep), (40, 38)]
        for points in (left_wing, right_wing):
            pygame.draw.polygon(surf, outline, points)
            inset = [(round(x * 0.82 + 7), round(y * 0.82 + 4)) for x, y in points]
            pygame.draw.polygon(surf, wing_color, inset)
            root = points[0]
            for tip in points[1:4]:
                pygame.draw.line(surf, wing_light, root, tip, 1)
            pygame.draw.line(surf, (255, 194, 139), points[1], points[2], 1)

        # Little horns and back spikes.
        pygame.draw.polygon(surf, outline, [(27, 20), (24, 11), (32, 17)])
        pygame.draw.polygon(surf, (255, 193, 91), [(27, 18), (25, 13), (31, 18)])
        pygame.draw.polygon(surf, outline, [(39, 20), (44, 12), (45, 23)])
        pygame.draw.polygon(surf, (255, 193, 91), [(40, 19), (44, 14), (43, 21)])
        for x, y in ((12, 25), (9, 31), (10, 36)):
            pygame.draw.polygon(surf, (255, 174, 72),
                                [(x, y + 5), (x - 3, y - 1), (x + 3, y + 1)])

        # Body, golden belly and tiny feet/claws.
        pygame.draw.ellipse(surf, outline, (8, 22, 38, 29))
        pygame.draw.ellipse(surf, scales, (10, 23, 34, 25))
        pygame.draw.ellipse(surf, light_scales, (13, 25, 20, 12))
        pygame.draw.ellipse(surf, belly, (17, 34, 22, 14))
        for plate_y in (38, 42, 46):
            pygame.draw.arc(surf, (220, 145, 75), (20, plate_y - 4, 17, 7),
                            0.15, 2.95, 1)
        pygame.draw.arc(surf, (255, 225, 160), (19, 35, 17, 9), 0.1, 2.8, 2)
        for foot_x in (18, 38):
            pygame.draw.ellipse(surf, outline, (foot_x - 5, 46, 12, 7))
            pygame.draw.ellipse(surf, scales, (foot_x - 4, 46, 10, 5))
            for claw in (-2, 2):
                pygame.draw.line(surf, (255, 232, 183), (foot_x + claw, 50),
                                 (foot_x + claw + 1, 53), 1)

        # Friendly dragon face with bright eyes and a rounded snout.
        pygame.draw.ellipse(surf, outline, (23, 17, 27, 29))
        pygame.draw.ellipse(surf, light_scales, (25, 19, 23, 25))
        pygame.draw.ellipse(surf, scales, (37, 29, 14, 11))
        pygame.draw.ellipse(surf, (200, 160, 255), (39, 30, 10, 6))
        pygame.draw.circle(surf, (255, 212, 137), (46, 35), 2)
        pygame.draw.circle(surf, (54, 61, 58), (48, 33), 1)
        eye_x, eye_y = 38, 27
        if blink:
            pygame.draw.arc(surf, outline, (eye_x - 4, eye_y - 2, 9, 7),
                            0.15, 2.95, 2)
        else:
            pygame.draw.ellipse(surf, outline, (eye_x - 6, eye_y - 7, 13, 15))
            pygame.draw.ellipse(surf, WHITE, (eye_x - 4, eye_y - 6, 10, 13))
            pygame.draw.ellipse(surf, (45, 49, 57), (eye_x - 1, eye_y - 3, 7, 9))
            pygame.draw.circle(surf, WHITE, (eye_x + 1, eye_y - 1), 2)
        pygame.draw.arc(surf, dark_scales, (34, 22, 10, 7), 0.2, 2.6, 2)
        pygame.draw.arc(surf, outline, (40, 36, 9, 6), 0.1, 2.5, 1)
        pygame.draw.circle(surf, (255, 207, 151), (45, 39), 1)

        pygame.draw.circle(surf, (255, 120, 170), (33, 37), 3)

        # Cheek scales and a few bright spots catch the light.
        for x, y in ((30, 36), (34, 39), (30, 42), (17, 31), (20, 28)):
            pygame.draw.circle(surf, dark_scales, (x, y), 1)
        for x, y in ((29, 24), (17, 27), (22, 33), (28, 38)):
            pygame.draw.circle(surf, (255, 157, 125), (x, y), 1)
        return surf.convert_alpha()

    @staticmethod
    def _make_frog_frame(pose: int = 0, blink: bool = False):
        """Desenha Sapo, com pele verde, barriga dourada e uma folha-coroa."""
        surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
        outline = OUTLINE
        skin = (119, 211, 79)
        light_skin = (164, 235, 107)
        dark_skin = (67, 145, 75)
        belly = (250, 225, 133)
        leg_y = max(-2, min(2, pose))

        # Pernas e dedos palmados.
        for foot_x, direction in ((14, -1), (39, 1)):
            pygame.draw.line(surf, outline, (foot_x, 42), (foot_x + direction * 5, 48 + leg_y), 7)
            pygame.draw.line(surf, skin, (foot_x, 42), (foot_x + direction * 5, 48 + leg_y), 4)
            pygame.draw.ellipse(surf, outline, (foot_x + direction * 2 - 5, 46 + leg_y, 13, 7))
            pygame.draw.ellipse(surf, skin, (foot_x + direction * 2 - 4, 47 + leg_y, 11, 5))

        pygame.draw.ellipse(surf, outline, (7, 23, 40, 30))
        pygame.draw.ellipse(surf, skin, (10, 25, 34, 25))
        pygame.draw.ellipse(surf, light_skin, (13, 27, 21, 12))
        pygame.draw.ellipse(surf, outline, (18, 35, 22, 14))
        pygame.draw.ellipse(surf, belly, (20, 36, 18, 11))

        # Olhos salientes e folha em forma de pequena coroa.
        for eye_x in (20, 36):
            pygame.draw.circle(surf, outline, (eye_x, 22), 8)
            pygame.draw.circle(surf, light_skin, (eye_x, 22), 6)
            if blink:
                pygame.draw.line(surf, dark_skin, (eye_x - 4, 22), (eye_x + 4, 22), 2)
            else:
                pygame.draw.circle(surf, WHITE, (eye_x, 22), 4)
                pygame.draw.circle(surf, (42, 55, 47), (eye_x + 1, 22), 2)
                pygame.draw.circle(surf, WHITE, (eye_x, 20), 1)
        leaf = [(24, 16), (25, 7), (30, 13), (37, 5), (35, 17)]
        pygame.draw.polygon(surf, outline, leaf)
        pygame.draw.polygon(surf, (89, 190, 94), [(25, 15), (26, 9), (30, 14), (36, 7), (34, 16)])
        pygame.draw.line(surf, (190, 245, 139), (27, 14), (34, 8), 1)

        # Sorriso, pintas e pequenas mãos.
        pygame.draw.arc(surf, outline, (27, 29, 13, 8), 0.1, 2.8, 1)
        for x, y in ((14, 33), (18, 30), (39, 34), (34, 31)):
            pygame.draw.circle(surf, dark_skin, (x, y), 1)
        for hand_x in (10, 43):
            pygame.draw.circle(surf, outline, (hand_x, 39), 5)
            pygame.draw.circle(surf, skin, (hand_x, 39), 3)
        return surf.convert_alpha()

    @staticmethod
    def _make_classic_bird_frame(wing_sweep: int = 0, blink: bool = False):
        """Desenha um passarinho amarelo com bico, crista e asas animadas."""
        surf = pygame.Surface(BIRD_SIZE, pygame.SRCALPHA)
        outline = OUTLINE
        body = (255, 202, 66)
        body_light = (255, 226, 112)
        wing = (239, 145, 54)
        belly = (255, 243, 197)
        wing_sweep = max(-6, min(6, wing_sweep))

        # Cauda em penas separadas.
        tail = [(14, 34), (5, 29), (7, 38), (2, 42), (15, 42)]
        pygame.draw.polygon(surf, outline, tail)
        pygame.draw.polygon(surf, wing, [(13, 35), (7, 32), (9, 38), (5, 41), (15, 40)])
        pygame.draw.line(surf, (255, 181, 86), (12, 35), (7, 38), 2)

        # Corpo com contorno grosso, barriga clara e leve sombreado lateral.
        pygame.draw.ellipse(surf, outline, (7, 19, 42, 34))
        pygame.draw.ellipse(surf, body, (9, 21, 38, 30))
        pygame.draw.ellipse(surf, (245, 165, 48), (36, 24, 9, 23))
        pygame.draw.ellipse(surf, body_light, (13, 23, 23, 13))
        pygame.draw.ellipse(surf, belly, (19, 34, 22, 15))
        pygame.draw.arc(surf, (255, 188, 74), (18, 36, 19, 10), 0.15, 2.8, 1)

        wing_points = [
            (22, 35), (14, 30 + wing_sweep), (18, 22 + wing_sweep),
            (29, 27), (35, 36),
        ]
        pygame.draw.polygon(surf, outline, wing_points)
        pygame.draw.polygon(surf, wing, [(x + 1, y + 1) for x, y in wing_points])
        pygame.draw.line(surf, (255, 204, 115), (18, 31 + wing_sweep),
                         (29, 32), 2)
        pygame.draw.arc(surf, (198, 96, 42), (16, 27, 18, 12),
                        0.3, 2.4, 1)

        # Crista e bico em camadas ganham volume.
        pygame.draw.polygon(surf, outline, [(27, 21), (24, 12), (31, 19)])
        pygame.draw.polygon(surf, (255, 145, 70), [(28, 19), (26, 14), (31, 19)])
        pygame.draw.polygon(surf, outline, [(31, 20), (34, 11), (36, 21)])
        pygame.draw.polygon(surf, (255, 170, 76), [(32, 19), (34, 14), (35, 20)])
        pygame.draw.polygon(surf, outline, [(43, 30), (53, 35), (43, 40)])
        pygame.draw.polygon(surf, (245, 112, 52), [(44, 32), (50, 35), (44, 38)])
        pygame.draw.line(surf, (255, 198, 91), (44, 35), (49, 35), 1)

        if blink:
            pygame.draw.line(surf, outline, (36, 29), (42, 29), 2)
        else:
            pygame.draw.ellipse(surf, outline, (33, 23, 12, 14))
            pygame.draw.ellipse(surf, WHITE, (34, 24, 9, 12))
            pygame.draw.ellipse(surf, (43, 47, 54), (38, 27, 5, 8))
            pygame.draw.circle(surf, WHITE, (40, 27), 2)
            pygame.draw.circle(surf, (245, 255, 255), (38, 25), 1)
        pygame.draw.circle(surf, (255, 153, 115), (32, 38), 2)
        for foot_x in (24, 37):
            pygame.draw.line(surf, outline, (foot_x, 48), (foot_x, 52), 2)
            pygame.draw.line(surf, (230, 116, 48), (foot_x, 48), (foot_x, 52), 1)
            pygame.draw.line(surf, (230, 116, 48), (foot_x, 52), (foot_x - 3, 54), 1)
            pygame.draw.line(surf, (230, 116, 48), (foot_x, 52), (foot_x + 3, 54), 1)
        return surf.convert_alpha()

    # --- canos ------------------------------------------------------------------
    @staticmethod
    def _pipe_shade(t: float) -> Color:
        """Cor de uma coluna do cano (t=0 esquerda ... t=1 direita): metal antigo."""
        light, highlight, dark = (83, 168, 154), (172, 226, 205), (43, 112, 112)
        if t < 0.25:
            return lerp_color(light, highlight, t / 0.25)
        return lerp_color(highlight, dark, (t - 0.25) / 0.75)

    @classmethod
    def _make_pipe_sprites(cls):
        body = pygame.Surface((PIPE_WIDTH, GROUND_Y))
        body.fill((228, 224, 201))
        for x in range(0, PIPE_WIDTH, 12):
            t = x / (PIPE_WIDTH - 1)
            pygame.draw.rect(body, cls._pipe_shade(t),
                             (x, 0, 13, GROUND_Y))
        # Marcas verticais e musgo quebrado deixam o cenário menos "canônico".
        for y in range(18, GROUND_Y, 74):
            pygame.draw.line(body, (62, 122, 112), (18, y), (18, y + 24), 3)
            pygame.draw.line(body, (132, 190, 160), (21, y + 3), (21, y + 18), 1)
            pygame.draw.ellipse(body, (87, 139, 92), (2, y + 28, 16, 7))
            pygame.draw.ellipse(body, (111, 166, 112), (50, y + 10, 19, 8))
        pygame.draw.line(body, (214, 244, 220), (8, 0), (8, GROUND_Y), 3)
        pygame.draw.line(body, (31, 82, 91), (PIPE_WIDTH - 10, 0),
                         (PIPE_WIDTH - 10, GROUND_Y), 3)
        pygame.draw.rect(body, OUTLINE, (0, 0, 4, GROUND_Y))
        pygame.draw.rect(body, OUTLINE, (PIPE_WIDTH - 4, 0, 4, GROUND_Y))

        cap = pygame.Surface((PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT))
        cap.fill((51, 125, 125))
        for x in range(5, PIPE_CAP_WIDTH, 10):
            t = x / (PIPE_CAP_WIDTH - 1)
            pygame.draw.rect(cap, cls._pipe_shade(t),
                             (x, 4, 10, PIPE_CAP_HEIGHT - 8))
        pygame.draw.line(cap, (219, 247, 217), (8, 7), (PIPE_CAP_WIDTH - 8, 7), 2)
        pygame.draw.line(cap, (35, 79, 88), (8, PIPE_CAP_HEIGHT - 7),
                         (PIPE_CAP_WIDTH - 8, PIPE_CAP_HEIGHT - 7), 3)
        for x in range(18, PIPE_CAP_WIDTH - 8, 24):
            pygame.draw.polygon(cap, (100, 153, 98),
                                [(x - 6, 25), (x - 2, 16), (x + 4, 25)])
            pygame.draw.circle(cap, YELLOW, (x, 9), 3)
            pygame.draw.circle(cap, (255, 244, 170), (x - 1, 8), 1)
        pygame.draw.rect(cap, OUTLINE, (0, 0, PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT), 4)
        cap_down = pygame.transform.flip(cap, False, True)   # versão para o cano de cima
        return body.convert(), cap.convert(), cap_down.convert()

    @staticmethod
    def _make_pipe_sprites_hc():
        """Canos de alto contraste: laranja vivo com borda preta e faixa branca."""
        body = pygame.Surface((PIPE_WIDTH, GROUND_Y))
        body.fill((255, 168, 0))
        pygame.draw.rect(body, (255, 214, 90), (10, 0, 14, GROUND_Y))
        pygame.draw.rect(body, (200, 110, 0), (PIPE_WIDTH - 22, 0, 16, GROUND_Y))
        pygame.draw.rect(body, (0, 0, 0), (0, 0, 6, GROUND_Y))
        pygame.draw.rect(body, (0, 0, 0), (PIPE_WIDTH - 6, 0, 6, GROUND_Y))
        pygame.draw.rect(body, WHITE, (6, 0, 2, GROUND_Y))
        pygame.draw.rect(body, WHITE, (PIPE_WIDTH - 8, 0, 2, GROUND_Y))
        cap = pygame.Surface((PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT))
        cap.fill((255, 140, 0))
        pygame.draw.rect(cap, (255, 214, 90), (10, 6, 18, PIPE_CAP_HEIGHT - 12))
        pygame.draw.rect(cap, WHITE, (4, 4, PIPE_CAP_WIDTH - 8, PIPE_CAP_HEIGHT - 8), 2)
        pygame.draw.rect(cap, (0, 0, 0), (0, 0, PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT), 4)
        return body.convert(), cap.convert(), pygame.transform.flip(cap, False, True).convert()

    # --- camadas novas de paralaxe ---------------------------------------------
    @staticmethod
    def _make_mountains():
        """Montanhas azuladas com picos nevados; períodos inteiros para a emenda ficar invisível."""
        height = 250
        surf = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        ridge = []
        for x in range(0, WIDTH + 1, 4):
            y = (118 + 66 * math.sin(2 * math.pi * 2 * x / WIDTH + 1.0)
                 + 38 * math.sin(2 * math.pi * 3 * x / WIDTH + 2.2)
                 + 14 * math.sin(2 * math.pi * 7 * x / WIDTH))
            ridge.append((x, max(10.0, y)))
        pygame.draw.polygon(surf, (150, 168, 204), [(0, height)] + ridge + [(WIDTH, height)])
        for index in range(len(ridge) - 1):      # encosta virada para a sombra (descendo para a direita)
            x, y = ridge[index]
            if ridge[index + 1][1] > y:
                pygame.draw.line(surf, (128, 146, 188), (x, int(y)), (x, int(y) + 34), 4)
        for x, y in ridge:                       # neve nos picos mais altos
            if y < 72:
                depth = int((72 - y) * 0.5)
                pygame.draw.line(surf, (242, 247, 252), (x, int(y)), (x, int(y) + depth), 4)
        return surf.convert_alpha()

    @staticmethod
    def _make_trees():
        """Fileira de árvores redondas (copas em três tons) com emenda perfeita."""
        height = 76
        surf = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        rng = random.Random(7)
        count = 16
        slot = WIDTH / count
        for index in range(count):
            cx = int(index * slot + slot / 2 + rng.uniform(-8, 8))
            radius = rng.randint(15, 24)
            top = height - radius * 2 - rng.randint(6, 24)
            for dx in (-WIDTH, 0, WIDTH):        # desenha também nas bordas para a rolagem emendar
                x = cx + dx
                pygame.draw.rect(surf, (92, 74, 64), (x - 3, top + radius * 2 - 8, 6, height))
                pygame.draw.circle(surf, (64, 106, 82), (x, top + radius), radius)
                pygame.draw.circle(surf, (92, 140, 102), (x - 3, top + radius - 3), radius - 3)
                pygame.draw.circle(surf, (132, 180, 122), (x - radius // 3 - 2, top + radius - radius // 3 - 3),
                                   max(3, radius // 4))
        pygame.draw.rect(surf, (78, 120, 92), (0, height - 10, WIDTH, 10))
        return surf.convert_alpha()

    @staticmethod
    def _make_bushes():
        """Arbustos baixos e tufos de grama, a camada mais próxima do chão."""
        height = 32
        surf = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        rng = random.Random(11)
        count = 18
        slot = WIDTH / count
        for index in range(count):
            cx = int(index * slot + slot / 2 + rng.uniform(-6, 6))
            radius = rng.randint(9, 15)
            for dx in (-WIDTH, 0, WIDTH):
                x = cx + dx
                pygame.draw.circle(surf, (66, 112, 80), (x, height - radius + 2), radius)
                pygame.draw.circle(surf, (96, 146, 94), (x - 2, height - radius), radius - 3)
                pygame.draw.circle(surf, (150, 196, 120), (x - radius // 3, height - radius - radius // 4),
                                   max(2, radius // 5))
        pygame.draw.rect(surf, (84, 128, 90), (0, height - 6, WIDTH, 6))
        return surf.convert_alpha()

    @staticmethod
    def _make_pipe_shadows():
        """Sombras suaves dos canos (desenhadas um pouco abaixo e à direita deles)."""
        body = pygame.Surface((PIPE_WIDTH, GROUND_Y), pygame.SRCALPHA)
        body.fill((8, 22, 38, 46))
        cap = pygame.Surface((PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(cap, (8, 22, 38, 46), cap.get_rect(), border_radius=6)
        return body.convert_alpha(), cap.convert_alpha()

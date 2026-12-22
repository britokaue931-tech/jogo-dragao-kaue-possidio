# -*- coding: utf-8 -*-
"""Power-ups, obstáculos extras e o chefe.

Tudo aqui é independente do `Game`: cada entidade sabe se atualizar, se desenhar
e testar colisão com o círculo do personagem. O `HazardManager` decide quando
cada coisa nasce, usando um gerador aleatório próprio (`rng`) — assim a mesma
semente reproduz a mesma fase (modos Diário e Fantasma).
"""
from __future__ import annotations

import math
import random
from typing import List, Optional, Tuple

import pygame

from config import *
from lighting import LIGHT
from utils import clamp, circle_rect_collision, lerp


def circle_hit(ax: float, ay: float, ar: float, bx: float, by: float, br: float) -> bool:
    """Colisão círculo x círculo."""
    dx, dy = ax - bx, ay - by
    return dx * dx + dy * dy < (ar + br) ** 2


def segment_distance(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    """Distância do ponto (px, py) ao segmento A-B (usada pelas hélices)."""
    abx, aby = bx - ax, by - ay
    length_sq = abx * abx + aby * aby
    t = 0.0 if length_sq == 0 else clamp(((px - ax) * abx + (py - ay) * aby) / length_sq, 0.0, 1.0)
    return math.hypot(px - (ax + abx * t), py - (ay + aby * t))


# =============================================================================
# Power-ups
# =============================================================================
class PowerUp:
    """Item coletável flutuando entre dois pares de canos."""

    RADIUS = 13

    def __init__(self, x: float, y: float, kind: str) -> None:
        self.x, self.y, self.kind = float(x), float(y), kind
        self.collected = False
        self.phase = random.uniform(0, math.tau)

    def draw(self, surface, t: float, high_contrast: bool = False) -> None:
        name, _, color = POWERUP_INFO[self.kind]
        bob = math.sin(t * 3.2 + self.phase) * 4.0
        cx, cy = int(self.x), int(self.y + bob)
        LIGHT.add_glow(surface, (cx, cy), 30, color, 0.7)
        LIGHT.draw_ring(surface, (cx, cy), 20, 2, color, 120)
        pygame.draw.circle(surface, OUTLINE, (cx, cy), self.RADIUS + 2)
        pygame.draw.circle(surface, color, (cx, cy), self.RADIUS)
        pygame.draw.circle(surface, WHITE, (cx - 4, cy - 5), 3)
        self._draw_icon(surface, cx, cy, t)
        if high_contrast:
            pygame.draw.circle(surface, WHITE, (cx, cy), self.RADIUS + 5, 2)

    def _draw_icon(self, surface, cx: int, cy: int, t: float) -> None:
        if self.kind == "magnet":
            pygame.draw.arc(surface, WHITE, (cx - 7, cy - 7, 14, 14), math.pi, math.tau, 3)
            pygame.draw.line(surface, WHITE, (cx - 7, cy), (cx - 7, cy + 5), 3)
            pygame.draw.line(surface, WHITE, (cx + 6, cy), (cx + 6, cy + 5), 3)
            pygame.draw.line(surface, (60, 40, 70), (cx - 7, cy + 3), (cx - 7, cy + 6), 3)
            pygame.draw.line(surface, (60, 40, 70), (cx + 6, cy + 3), (cx + 6, cy + 6), 3)
        elif self.kind == "mini":
            pygame.draw.circle(surface, WHITE, (cx, cy), 3)
            for dx, dy in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
                pygame.draw.line(surface, WHITE, (cx + dx // 2, cy + dy // 2),
                                 (cx + dx, cy + dy), 2)
        elif self.kind == "slow":
            pygame.draw.circle(surface, WHITE, (cx, cy), 7, 2)
            pygame.draw.line(surface, WHITE, (cx, cy), (cx, cy - 5), 2)
            pygame.draw.line(surface, WHITE, (cx, cy), (cx + 4, cy + 2), 2)
        elif self.kind == "heart":
            pygame.draw.circle(surface, WHITE, (cx - 3, cy - 2), 4)
            pygame.draw.circle(surface, WHITE, (cx + 3, cy - 2), 4)
            pygame.draw.polygon(surface, WHITE, [(cx - 7, cy), (cx + 7, cy), (cx, cy + 8)])
        elif self.kind == "gold":                # símbolo "x2"
            pygame.draw.line(surface, WHITE, (cx - 8, cy - 4), (cx - 3, cy + 4), 2)
            pygame.draw.line(surface, WHITE, (cx - 3, cy - 4), (cx - 8, cy + 4), 2)
            pygame.draw.lines(surface, WHITE, False, [(cx + 1, cy - 4), (cx + 6, cy - 4),
                                                       (cx + 6, cy), (cx + 1, cy + 4),
                                                       (cx + 7, cy + 4)], 2)


# =============================================================================
# Obstáculos
# =============================================================================
class Bat:
    """Morcego que cruza a tela voando em onda."""

    def __init__(self, x: float, y: float, speed: float, rng: random.Random) -> None:
        self.x, self.base_y = float(x), float(y)
        self.y = float(y)
        self.speed = speed
        self.phase = rng.uniform(0, math.tau)
        self.amp = rng.uniform(22, 48)
        self.clock = 0.0
        self.dead = False
        self.radius = BAT_RADIUS

    def update(self, dt: float, world_speed: float) -> None:
        self.clock += dt
        self.x -= (world_speed + self.speed) * dt
        self.y = self.base_y + math.sin(self.clock * 3.0 + self.phase) * self.amp

    def draw(self, surface, high_contrast: bool = False) -> None:
        flap = math.sin(self.clock * 18.0)
        cx, cy = int(self.x), int(self.y)
        for sign in (-1, 1):
            pts = [(cx + sign * 4, cy - 2), (cx + sign * 17, cy - 10 - flap * 6),
                   (cx + sign * 22, cy + 1 - flap * 4), (cx + sign * 14, cy + 2),
                   (cx + sign * 10, cy + 7), (cx + sign * 5, cy + 3)]
            pygame.draw.polygon(surface, OUTLINE, pts)
            pygame.draw.polygon(surface, (96, 70, 130), [
                (cx + sign * 5, cy - 1), (cx + sign * 16, cy - 8 - flap * 6),
                (cx + sign * 19, cy), (cx + sign * 12, cy + 1), (cx + sign * 8, cy + 5)])
        pygame.draw.circle(surface, OUTLINE, (cx, cy), 10)
        pygame.draw.circle(surface, (76, 54, 104), (cx, cy), 8)
        pygame.draw.polygon(surface, OUTLINE, [(cx - 8, cy - 5), (cx - 6, cy - 14), (cx - 2, cy - 7)])
        pygame.draw.polygon(surface, OUTLINE, [(cx + 8, cy - 5), (cx + 6, cy - 14), (cx + 2, cy - 7)])
        for ex in (-3, 3):
            pygame.draw.circle(surface, (255, 236, 120), (cx + ex, cy - 1), 2)
        pygame.draw.polygon(surface, WHITE, [(cx - 3, cy + 3), (cx - 2, cy + 6), (cx - 1, cy + 3)])
        pygame.draw.polygon(surface, WHITE, [(cx + 1, cy + 3), (cx + 2, cy + 6), (cx + 3, cy + 3)])
        if high_contrast:
            pygame.draw.circle(surface, (255, 80, 80), (cx, cy), 24, 2)


class Diver:
    """Gavião mergulhador: avisa onde vai passar (linha + alerta) e depois cruza a tela em linha reta."""

    def __init__(self, target_y: float) -> None:
        self.y = float(target_y)
        self.x = WIDTH + 40.0
        self.timer = 0.0
        self.state = "warn"
        self.dead = False
        self.radius = 10.0
        self.speed = 430.0

    def update(self, dt: float, world_speed: float, bird_y: float = 0.0) -> None:
        self.timer += dt
        if self.state == "warn":
            if self.timer < DIVER_WARN * 0.65:          # acompanha o personagem e depois trava a altura
                self.y += (clamp(bird_y, 70, GROUND_Y - 70) - self.y) * min(1.0, 5.0 * dt)
            if self.timer >= DIVER_WARN:
                self.state = "dive"
        else:
            self.x -= (self.speed + world_speed) * dt
            if self.x < -60:
                self.dead = True

    def draw_warning(self, surface) -> None:
        if self.state != "warn":
            return
        blink = int(self.timer * 12) % 2 == 0
        fade = 80 if blink else 40
        line = pygame.Surface((WIDTH, 4), pygame.SRCALPHA)
        line.fill((255, 90, 80, fade))
        surface.blit(line, (0, int(self.y) - 2))
        cx, cy = WIDTH - 24, int(self.y)
        pygame.draw.polygon(surface, OUTLINE, [(cx, cy - 15), (cx - 15, cy + 11), (cx + 15, cy + 11)])
        pygame.draw.polygon(surface, (255, 214, 70) if blink else (255, 120, 80),
                            [(cx, cy - 11), (cx - 11, cy + 8), (cx + 11, cy + 8)])
        pygame.draw.rect(surface, OUTLINE, (cx - 1, cy - 5, 3, 8))
        pygame.draw.circle(surface, OUTLINE, (cx, cy + 6), 2)

    def draw(self, surface, high_contrast: bool = False) -> None:
        if self.state == "warn":
            return
        cx, cy = int(self.x), int(self.y)
        for i in range(1, 6):                                 # linhas de velocidade
            pygame.draw.line(surface, (255, 255, 255), (cx + 16 + i * 14, cy - 5 + i % 3 * 5),
                             (cx + 30 + i * 14, cy - 5 + i % 3 * 5), 2)
        LIGHT.add_glow(surface, (cx, cy), 34, (255, 120, 90), 0.5)
        pygame.draw.polygon(surface, OUTLINE, [(cx - 18, cy), (cx + 10, cy - 14), (cx + 20, cy - 3), (cx + 20, cy + 3), (cx + 10, cy + 14)])
        pygame.draw.polygon(surface, (214, 96, 76), [(cx - 14, cy), (cx + 9, cy - 10), (cx + 16, cy - 2), (cx + 16, cy + 2), (cx + 9, cy + 10)])
        pygame.draw.polygon(surface, (255, 200, 120), [(cx - 6, cy), (cx + 6, cy - 5), (cx + 6, cy + 5)])
        pygame.draw.circle(surface, (255, 240, 150), (cx - 6, cy - 1), 3)
        pygame.draw.circle(surface, OUTLINE, (cx - 7, cy - 1), 1)
        if high_contrast:
            pygame.draw.circle(surface, (255, 80, 80), (cx, cy), 26, 2)


class Wisp:
    """Fogo-fátuo: orbe lento que persegue a altura do personagem por alguns segundos."""

    def __init__(self, y: float, rng: random.Random) -> None:
        self.x, self.y = WIDTH + 30.0, float(y)
        self.clock = 0.0
        self.dead = False
        self.radius = 11.0
        self.phase = rng.uniform(0, math.tau)

    def update(self, dt: float, world_speed: float, bird_y: float = 0.0) -> None:
        self.clock += dt
        self.x -= (world_speed * 0.7 + 38.0) * dt
        step = clamp(bird_y - self.y, -62.0 * dt, 62.0 * dt)       # sobe/desce devagar até o personagem
        self.y += step
        if self.clock > WISP_LIFETIME or self.x < -40:
            self.dead = True

    def draw(self, surface, high_contrast: bool = False) -> None:
        cx = int(self.x)
        cy = int(self.y + math.sin(self.clock * 5.0 + self.phase) * 3)
        fade = clamp((WISP_LIFETIME - self.clock) / 1.0, 0.25, 1.0)
        for i in range(1, 5):                                      # rastro de brilhos
            LIGHT.add_glow(surface, (cx + i * 9, cy), 12 - i * 2, (130, 230, 255), 0.5 * fade)
        LIGHT.add_glow(surface, (cx, cy), 34, (140, 230, 255), 0.8 * fade)
        pygame.draw.circle(surface, OUTLINE, (cx, cy), 13)
        pygame.draw.circle(surface, (190, 244, 255), (cx, cy), 11)
        pygame.draw.circle(surface, WHITE, (cx - 3, cy - 3), 5)
        pygame.draw.circle(surface, OUTLINE, (cx - 3, cy + 1), 2)
        pygame.draw.circle(surface, OUTLINE, (cx + 3, cy + 1), 2)
        if high_contrast:
            pygame.draw.circle(surface, (255, 80, 80), (cx, cy), 26, 2)


class Blade:
    """Hélice giratória entre dois pares de canos."""

    def __init__(self, x: float, y: float, rng: random.Random) -> None:
        self.x, self.y = float(x), float(y)
        self.angle = rng.uniform(0, math.tau)
        self.spin = rng.choice((-1, 1)) * rng.uniform(2.2, 3.0)
        self.half = BLADE_LENGTH / 2

    def update(self, dt: float, world_speed: float) -> None:
        self.x -= world_speed * dt
        self.angle += self.spin * dt

    def ends(self) -> Tuple[float, float, float, float]:
        dx, dy = math.cos(self.angle) * self.half, math.sin(self.angle) * self.half
        return self.x - dx, self.y - dy, self.x + dx, self.y + dy

    def hits(self, px: float, py: float, radius: float) -> bool:
        ax, ay, bx, by = self.ends()
        return segment_distance(px, py, ax, ay, bx, by) < radius + 3

    def draw(self, surface, high_contrast: bool = False) -> None:
        ax, ay, bx, by = self.ends()
        pygame.draw.line(surface, OUTLINE, (ax, ay), (bx, by), 11)
        pygame.draw.line(surface, (200, 208, 224), (ax, ay), (bx, by), 7)
        pygame.draw.line(surface, WHITE, (ax, ay), (bx, by), 2)
        pygame.draw.circle(surface, OUTLINE, (int(self.x), int(self.y)), 8)
        pygame.draw.circle(surface, (240, 90, 80), (int(self.x), int(self.y)), 5)
        if high_contrast:
            pygame.draw.circle(surface, (255, 80, 80), (int(self.x), int(self.y)),
                               int(self.half) + 6, 2)


class LavaBubble:
    """Bolha de lava que sobe do chão e estoura."""

    def __init__(self, x: float, rng: random.Random) -> None:
        self.x = float(x)
        self.y = float(GROUND_Y)
        self.vy = -rng.uniform(150, 230)
        self.radius = rng.uniform(9, 13)
        self.top = rng.uniform(200, 380)
        self.dead = False
        self.clock = 0.0

    def update(self, dt: float, world_speed: float) -> None:
        self.clock += dt
        self.x -= world_speed * dt
        self.y += self.vy * dt
        if self.y < self.top:
            self.dead = True

    def draw(self, surface, high_contrast: bool = False) -> None:
        cx, cy, r = int(self.x), int(self.y), int(self.radius)
        LIGHT.add_glow(surface, (cx, cy), 28, (255, 120, 50), 0.5)
        pygame.draw.circle(surface, OUTLINE, (cx, cy), r + 2)
        pygame.draw.circle(surface, (236, 90, 40), (cx, cy), r)
        pygame.draw.circle(surface, (255, 176, 60), (cx, cy), max(3, r - 4))
        pygame.draw.circle(surface, (255, 236, 150), (cx - r // 3, cy - r // 3), max(2, r // 3))
        if high_contrast:
            pygame.draw.circle(surface, WHITE, (cx, cy), r + 6, 2)


class LightningStrike:
    """Raio: avisa por um instante e depois cai em uma coluna da tela."""

    HALF_WIDTH = 13

    def __init__(self, x: float, rng: random.Random) -> None:
        self.x = float(x)
        self.timer = 0.0
        self.dead = False
        self.points = self._zigzag(rng)

    def _zigzag(self, rng: random.Random) -> List[Tuple[float, float]]:
        points, y = [], 0.0
        while y < GROUND_Y:
            points.append((self.x + rng.uniform(-9, 9), y))
            y += rng.uniform(34, 56)
        points.append((self.x, GROUND_Y))
        return points

    @property
    def striking(self) -> bool:
        return LIGHTNING_WARN <= self.timer < LIGHTNING_WARN + LIGHTNING_STRIKE

    def update(self, dt: float, world_speed: float) -> None:
        self.timer += dt
        if self.timer >= LIGHTNING_WARN + LIGHTNING_STRIKE:
            self.dead = True

    def hits(self, px: float, py: float, radius: float) -> bool:
        return self.striking and abs(px - self.x) < self.HALF_WIDTH + radius

    def draw(self, surface, high_contrast: bool = False) -> None:
        if self.timer < LIGHTNING_WARN:
            blink = int(self.timer * 10) % 2 == 0
            alpha = 90 if blink else 40
            warn = pygame.Surface((self.HALF_WIDTH * 2, GROUND_Y), pygame.SRCALPHA)
            warn.fill((255, 240, 150, alpha))
            surface.blit(warn, (self.x - self.HALF_WIDTH, 0))
            pygame.draw.polygon(surface, (255, 220, 80),
                                [(self.x, 18), (self.x - 9, 4), (self.x + 9, 4)])
        elif self.striking:
            pygame.draw.lines(surface, (255, 255, 220), False, self.points, 9)
            pygame.draw.lines(surface, (120, 200, 255), False, self.points, 3)


class Fireball:
    """Bola de fogo lançada pelo chefe."""

    RADIUS = 10

    def __init__(self, x: float, y: float, vx: float, vy: float) -> None:
        self.x, self.y, self.vx, self.vy = float(x), float(y), vx, vy
        self.dead = False
        self.clock = 0.0

    def update(self, dt: float, world_speed: float) -> None:
        self.clock += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < -30 or self.y < -30 or self.y > GROUND_Y + 10:
            self.dead = True

    def draw(self, surface, high_contrast: bool = False) -> None:
        cx, cy = int(self.x), int(self.y)
        LIGHT.add_glow(surface, (cx, cy), 30, (255, 130, 60), 0.6)
        flicker = 1.0 + 0.15 * math.sin(self.clock * 30)
        for i in range(4):                       # rastro
            r = int((self.RADIUS - i * 2) * flicker)
            if r > 1:
                pygame.draw.circle(surface, (240, 90 + i * 30, 40), (cx + i * 9, cy), r)
        pygame.draw.circle(surface, OUTLINE, (cx, cy), self.RADIUS + 2)
        pygame.draw.circle(surface, (255, 120, 50), (cx, cy), self.RADIUS)
        pygame.draw.circle(surface, (255, 220, 110), (cx - 1, cy), self.RADIUS - 4)
        if high_contrast:
            pygame.draw.circle(surface, WHITE, (cx, cy), self.RADIUS + 6, 2)


# =============================================================================
# Chefe
# =============================================================================
BOSS_PALETTES = (
    # (corpo, brilho, sombra, asa) por fase da campanha
    ((205, 62, 70), (240, 108, 96), (150, 40, 60), (120, 36, 70)),
    ((142, 74, 204), (190, 130, 236), (92, 44, 142), (70, 36, 120)),
    ((60, 66, 96), (112, 122, 160), (34, 38, 62), (120, 96, 40)),
)


class Boss:
    """Dragão chefe: paira no lado direito lançando bolas de fogo até se cansar.

    Cada fase da campanha muda a cor e os ataques: a 1ª mira no personagem, a 2ª atira
    em dupla e em leque, a 3ª acrescenta chuva de meteoros.
    """

    WIDTH, HEIGHT = 92, 84

    def __init__(self, rng: random.Random, tier: int = 0) -> None:
        self.rng = rng
        self.tier = min(tier, len(BOSS_PALETTES) - 1)
        self.x = float(WIDTH + 80)              # entra deslizando pela direita
        self.target_x = float(WIDTH - 62)
        self.y = 260.0
        self.health = 1.0                       # 1.0 = cheio, 0.0 = derrotado
        self.duration = BOSS_DURATION * (1.0 + 0.12 * self.tier)
        self.clock = 0.0
        self.shoot_timer = 1.4
        self.meteor_timer = 3.0
        self.hurt_flash = 0.0
        self.defeated = False
        self.shot_count = 0

    @property
    def active(self) -> bool:
        return not self.defeated

    def hurt(self, fraction: float) -> None:
        self.health = max(0.0, self.health - fraction)
        self.hurt_flash = 0.25

    def update(self, dt: float, bird_y: float, fireballs: List[Fireball]) -> None:
        self.clock += dt
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.x += (self.target_x - self.x) * min(1.0, 2.5 * dt)
        center = (GROUND_Y - 30) / 2 + 20
        self.y = center + math.sin(self.clock * (1.15 + 0.2 * self.tier)) * 150 * (0.55 + 0.45 * math.sin(self.clock * 0.37))
        self.health = max(0.0, self.health - dt / self.duration)
        if self.x < self.target_x + 30:
            self.shoot_timer -= dt
            if self.shoot_timer <= 0:
                self._shoot(bird_y, fireballs)
                # Fica mais agressivo conforme perde vida (e a cada fase da campanha)
                self.shoot_timer = lerp(0.85, 1.35, self.health) * (1.0 - 0.1 * self.tier)
            if self.tier >= 2:
                self.meteor_timer -= dt
                if self.meteor_timer <= 0:
                    self.meteor_timer = lerp(1.8, 2.8, self.health)
                    for _ in range(2):
                        fireballs.append(Fireball(self.rng.uniform(WIDTH * 0.35, WIDTH - 40), -14.0,
                                                  -70.0, 230.0))
        if self.health <= 0.0:
            self.defeated = True

    def _shoot(self, bird_y: float, fireballs: List[Fireball]) -> None:
        self.shot_count += 1
        mouth_x, mouth_y = self.x - 40, self.y + 6
        speed = 230.0 + 20.0 * self.tier
        fan = 2 if self.tier >= 1 else 3                      # de quantos em quantos tiros sai um leque
        if self.shot_count % fan == 0:
            spreads = (-0.4, -0.2, 0.0, 0.2, 0.4) if self.tier >= 2 else (-0.28, 0.0, 0.28)
            for spread in spreads:
                fireballs.append(Fireball(mouth_x, mouth_y, -speed * math.cos(spread), speed * math.sin(spread)))
            return
        dx = max(60.0, mouth_x - BIRD_X)
        vy = clamp((bird_y - mouth_y) / dx * speed, -150.0, 150.0)
        fireballs.append(Fireball(mouth_x, mouth_y, -speed, vy))
        if self.tier >= 1:                                    # tiro duplo, um pouco mais baixo
            fireballs.append(Fireball(mouth_x, mouth_y + 22, -speed * 0.92, vy * 0.8 + 18))

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.WIDTH // 2 + 6), int(self.y - self.HEIGHT // 2 + 8),
                           self.WIDTH - 12, self.HEIGHT - 16)

    def draw(self, surface, font_small=None, high_contrast: bool = False) -> None:
        cx, cy = int(self.x), int(self.y)
        flash = self.hurt_flash > 0
        base, light_c, dark, wing_c = BOSS_PALETTES[self.tier]
        body = (255, 255, 255) if flash else base
        light = (255, 235, 235) if flash else light_c
        LIGHT.add_glow(surface, (cx - 38, cy + 6), 54, (255, 130, 60), 0.35 + 0.15 * math.sin(self.clock * 6))
        wing_flap = math.sin(self.clock * 7.0) * 9
        for wing in (
            [(cx + 6, cy - 8), (cx + 30, cy - 42 - wing_flap), (cx + 40, cy - 12 - wing_flap), (cx + 14, cy + 4)],
            [(cx - 6, cy - 8), (cx - 22, cy - 38 + wing_flap), (cx - 34, cy - 10 + wing_flap), (cx - 12, cy + 4)],
        ):                                        # asas
            pygame.draw.polygon(surface, OUTLINE, wing)
            pygame.draw.polygon(surface, wing_c, [(x * 0.97 + cx * 0.03, y) for x, y in wing])
        pygame.draw.ellipse(surface, OUTLINE, (cx - 42, cy - 36, 84, 72))
        pygame.draw.ellipse(surface, body, (cx - 39, cy - 33, 78, 66))
        pygame.draw.ellipse(surface, light, (cx - 30, cy - 28, 44, 20))
        pygame.draw.ellipse(surface, (255, 220, 150), (cx - 24, cy + 2, 40, 26))
        for hx, sgn in ((-20, -1), (14, 1)):      # chifres
            pygame.draw.polygon(surface, OUTLINE, [(cx + hx, cy - 28), (cx + hx + sgn * 6, cy - 50), (cx + hx + 12, cy - 28)])
            pygame.draw.polygon(surface, (255, 226, 160), [(cx + hx + 2, cy - 29), (cx + hx + sgn * 5, cy - 45), (cx + hx + 10, cy - 29)])
        pygame.draw.circle(surface, OUTLINE, (cx - 22, cy - 6), 10)         # olho
        pygame.draw.circle(surface, (255, 236, 120), (cx - 22, cy - 6), 7)
        pygame.draw.circle(surface, (40, 20, 40), (cx - 24, cy - 6), 3)
        pygame.draw.polygon(surface, OUTLINE, [(cx - 34, cy - 15), (cx - 12, cy - 11), (cx - 14, cy - 17)])
        pygame.draw.polygon(surface, dark, [(cx - 30, cy + 8), (cx - 40, cy + 12), (cx - 30, cy + 14)])  # focinho
        open_mouth = math.sin(self.clock * 4) > 0.6 or self.shoot_timer < 0.25
        if open_mouth:
            pygame.draw.circle(surface, (255, 150, 60), (cx - 40, cy + 6), 7)
        # Barra de vida
        bar = pygame.Rect(WIDTH // 2 - 90, 206, 180, 12)
        pygame.draw.rect(surface, OUTLINE, bar.inflate(6, 6), border_radius=6)
        pygame.draw.rect(surface, (60, 40, 70), bar, border_radius=5)
        fill = bar.copy()
        fill.width = max(0, int(bar.width * self.health))
        if fill.width > 0:
            pygame.draw.rect(surface, (240, 70, 70), fill, border_radius=5)
            pygame.draw.rect(surface, (255, 170, 150), (fill.x, fill.y, fill.width, 4), border_radius=3)


# =============================================================================
# Gerenciador
# =============================================================================
class HazardManager:
    """Cria, atualiza, desenha e testa colisão de tudo que não é cano."""

    def __init__(self) -> None:
        self.rng = random.Random()
        self.enabled = False                    # obstáculos extras (modo Aventura/Diário)
        self.powerups_enabled = True
        self.reset(0)

    def reset(self, seed: Optional[int]) -> None:
        self.rng = random.Random(seed)
        self.powerups: List[PowerUp] = []
        self.bats: List[Bat] = []
        self.divers: List[Diver] = []
        self.wisps: List[Wisp] = []
        self.blades: List[Blade] = []
        self.bubbles: List[LavaBubble] = []
        self.strikes: List[LightningStrike] = []
        self.fireballs: List[Fireball] = []
        self.boss: Optional[Boss] = None
        self.next_boss_score = BOSS_EVERY
        self.boss_count = 0                       # quantos chefes já apareceram (define a fase do chefe)
        self.diver_timer = self.rng.uniform(*DIVER_INTERVAL)
        self.wisp_timer = self.rng.uniform(*WISP_INTERVAL)
        self.bat_timer = self.rng.uniform(*BAT_INTERVAL)
        self.strike_timer = self.rng.uniform(*LIGHTNING_INTERVAL)
        self.bubble_timer = self.rng.uniform(*LAVA_BUBBLE_INTERVAL)
        self.pair_count = 0

    # ------------------------------------------------------------ geração junto dos canos
    def on_pipe_spawn(self, x: float, center_y: float, previous_center: float, score: int) -> None:
        """Chamado quando um par de canos nasce; coloca itens e hélices entre eles."""
        self.pair_count += 1
        # Sorteios sempre na mesma quantidade e ordem (a fase fica igual para a mesma semente).
        kind = self.rng.choice(POWERUP_KINDS)
        blade_roll = self.rng.random()
        blade_seed = self.rng.randrange(1 << 30)
        mid_x = x - PIPE_SPACING / 2 + PIPE_CAP_WIDTH / 2
        mid_y = clamp((center_y + previous_center) / 2, 90, GROUND_Y - 90)
        if self.powerups_enabled and self.pair_count % POWERUP_PAIR_INTERVAL == 0:
            self.powerups.append(PowerUp(mid_x, mid_y, kind))
        elif (self.enabled and self.pair_count >= BLADE_MIN_PAIRS
              and blade_roll < BLADE_CHANCE and not self.boss):
            self.blades.append(Blade(mid_x, mid_y, random.Random(blade_seed)))

    # ------------------------------------------------------------ atualização
    def update(self, dt: float, world_speed: float, score: int, weather_stage: int,
               bird_x: float, bird_y: float) -> None:
        for powerup in self.powerups:
            powerup.x -= world_speed * dt
        self.powerups = [p for p in self.powerups if not p.collected and p.x > -30]

        if self.enabled:
            self._spawn_timed(dt, score, weather_stage, bird_x)
            for group in (self.bats, self.blades, self.bubbles, self.strikes, self.fireballs):
                for item in group:
                    item.update(dt, world_speed)
            for chaser in self.divers + self.wisps:
                chaser.update(dt, world_speed, bird_y)
            self.divers = [d for d in self.divers if not d.dead]
            self.wisps = [w for w in self.wisps if not w.dead]
            self.bats = [b for b in self.bats if not b.dead and b.x > -40]
            self.blades = [b for b in self.blades if b.x > -50]
            self.bubbles = [b for b in self.bubbles if not b.dead and b.x > -30]
            self.strikes = [s for s in self.strikes if not s.dead]
            self.fireballs = [f for f in self.fireballs if not f.dead]
            if self.boss is not None:
                self.boss.update(dt, bird_y, self.fireballs)

    def _spawn_timed(self, dt: float, score: int, weather_stage: int, bird_x: float) -> None:
        if score >= BAT_MIN_SCORE and self.boss is None:
            self.bat_timer -= dt
            if self.bat_timer <= 0:
                self.bat_timer = self.rng.uniform(*BAT_INTERVAL)
                self.bats.append(Bat(WIDTH + 30, self.rng.uniform(110, GROUND_Y - 110),
                                     self.rng.uniform(70, 120), self.rng))
        if score >= DIVER_MIN_SCORE and self.boss is None:
            self.diver_timer -= dt
            if self.diver_timer <= 0:
                self.diver_timer = self.rng.uniform(*DIVER_INTERVAL) * max(0.6, 1.0 - score / 200.0)
                self.divers.append(Diver(self.rng.uniform(110, GROUND_Y - 110)))
        if score >= WISP_MIN_SCORE and self.boss is None:
            self.wisp_timer -= dt
            if self.wisp_timer <= 0:
                self.wisp_timer = self.rng.uniform(*WISP_INTERVAL)
                self.wisps.append(Wisp(self.rng.uniform(120, GROUND_Y - 120), self.rng))
        if weather_stage == WEATHER_THUNDER and self.boss is None:
            self.strike_timer -= dt
            if self.strike_timer <= 0:
                self.strike_timer = self.rng.uniform(*LIGHTNING_INTERVAL)
                self.strikes.append(LightningStrike(
                    self.rng.uniform(bird_x + 150, WIDTH - 30), self.rng))
        if weather_stage == WEATHER_LAVA and self.boss is None:
            self.bubble_timer -= dt
            if self.bubble_timer <= 0:
                self.bubble_timer = self.rng.uniform(*LAVA_BUBBLE_INTERVAL)
                self.bubbles.append(LavaBubble(self.rng.uniform(bird_x + 120, WIDTH + 20), self.rng))

    # ------------------------------------------------------------ chefe
    def boss_due(self, score: int) -> bool:
        return self.enabled and self.boss is None and score >= self.next_boss_score

    def start_boss(self) -> None:
        self.boss = Boss(self.rng, self.boss_count)
        self.boss_count += 1
        self.bats.clear()
        self.divers.clear()
        self.wisps.clear()
        self.blades.clear()
        self.next_boss_score += BOSS_EVERY

    def clear_boss(self) -> None:
        self.boss = None
        self.fireballs.clear()

    # ------------------------------------------------------------ colisão
    def first_hit(self, px: float, py: float, radius: float, ignore: tuple = ()):
        """Devolve (tipo, objeto) do primeiro obstáculo tocado, ou None.

        `ignore` lista tipos que não contam (ex.: a hélice, enquanto o Fantasma atravessa).
        """
        for bat in self.bats:
            if circle_hit(px, py, radius, bat.x, bat.y, bat.radius):
                return "bat", bat
        for diver in self.divers:
            if diver.state == "dive" and circle_hit(px, py, radius, diver.x, diver.y, diver.radius):
                return "diver", diver
        for wisp in self.wisps:
            if circle_hit(px, py, radius, wisp.x, wisp.y, wisp.radius):
                return "wisp", wisp
        for blade in self.blades:
            if "blade" not in ignore and blade.hits(px, py, radius):
                return "blade", blade
        for bubble in self.bubbles:
            if circle_hit(px, py, radius, bubble.x, bubble.y, bubble.radius):
                return "lava", bubble
        for strike in self.strikes:
            if strike.hits(px, py, radius):
                return "lightning", strike
        for fireball in self.fireballs:
            if circle_hit(px, py, radius, fireball.x, fireball.y, Fireball.RADIUS - 2):
                return "fireball", fireball
        if self.boss is not None and self.boss.active:
            if circle_rect_collision(px, py, radius, tuple(self.boss.rect())):
                return "boss", self.boss
        return None

    def collect_powerup(self, px: float, py: float, radius: float) -> Optional[PowerUp]:
        for powerup in self.powerups:
            if not powerup.collected and circle_hit(px, py, radius, powerup.x, powerup.y,
                                                    PowerUp.RADIUS):
                powerup.collected = True
                return powerup
        return None

    def kill_in_rect(self, rect: pygame.Rect) -> int:
        """Elimina morcegos e bolas de fogo dentro do retângulo; devolve quantos morcegos."""
        killed = 0
        for enemy in self.bats + self.divers + self.wisps:
            if not enemy.dead and rect.collidepoint(enemy.x, enemy.y):
                enemy.dead = True
                killed += 1
        for fireball in self.fireballs:
            if rect.collidepoint(fireball.x, fireball.y):
                fireball.dead = True
        return killed

    def kill_in_radius(self, cx: float, cy: float, radius: float) -> int:
        killed = 0
        for enemy in self.bats + self.divers + self.wisps:
            if not enemy.dead and math.hypot(enemy.x - cx, enemy.y - cy) <= radius:
                enemy.dead = True
                killed += 1
        for fireball in self.fireballs:
            if math.hypot(fireball.x - cx, fireball.y - cy) <= radius:
                fireball.dead = True
        for bubble in self.bubbles:
            if math.hypot(bubble.x - cx, bubble.y - cy) <= radius:
                bubble.dead = True
        return killed

    # ------------------------------------------------------------ desenho
    def draw_back(self, surface, t: float, high_contrast: bool = False, font=None) -> None:
        """Itens e obstáculos que ficam atrás do personagem."""
        for strike in self.strikes:
            strike.draw(surface, high_contrast)
        for powerup in self.powerups:
            powerup.draw(surface, t, high_contrast)
        for blade in self.blades:
            blade.draw(surface, high_contrast)
        for bubble in self.bubbles:
            bubble.draw(surface, high_contrast)
        if self.boss is not None:
            self.boss.draw(surface, font, high_contrast)

    def draw_front(self, surface, high_contrast: bool = False) -> None:
        for diver in self.divers:
            diver.draw_warning(surface)
            diver.draw(surface, high_contrast)
        for wisp in self.wisps:
            wisp.draw(surface, high_contrast)
        for bat in self.bats:
            bat.draw(surface, high_contrast)
        for fireball in self.fireballs:
            fireball.draw(surface, high_contrast)

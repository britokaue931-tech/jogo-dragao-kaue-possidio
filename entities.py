# -*- coding: utf-8 -*-
"""Entidades: Pássaro, Cano, Partículas, Chão e Fundo."""
from __future__ import annotations

import math
import random
from typing import List, Tuple

import pygame

from assets import Assets
from config import *
from lighting import LIGHT
from utils import *


# =============================================================================
# 7. ENTIDADES
# =============================================================================
class NinjaShuriken:
    """Projétil horizontal lançado pelo Gato-Ninja."""

    def __init__(self, x: float, y: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.angle = 0.0
        self.life = SHURIKEN_LIFETIME
        self.dead = False

    def update(self, dt: float) -> None:
        self.x += SHURIKEN_SPEED * dt
        self.angle += 720.0 * dt
        self.life -= dt
        if self.life <= 0 or self.x > WIDTH + 40:
            self.dead = True

    def draw(self, surface) -> None:
        cx, cy = int(self.x), int(self.y)
        LIGHT.add_glow(surface, (cx, cy), 26, (210, 216, 232), 0.45)
        points = []
        for index in range(8):
            angle = math.radians(self.angle) + index * math.pi / 4
            radius = 12 if index % 2 == 0 else 5
            points.append((cx + math.cos(angle) * radius,
                           cy + math.sin(angle) * radius))
        pygame.draw.polygon(surface, OUTLINE, points)
        pygame.draw.polygon(surface, (210, 216, 232), [
            (cx + math.cos(math.radians(self.angle)) * 9,
             cy + math.sin(math.radians(self.angle)) * 9),
            (cx + math.cos(math.radians(self.angle + 135)) * 8,
             cy + math.sin(math.radians(self.angle + 135)) * 8),
            (cx + math.cos(math.radians(self.angle + 270)) * 8,
             cy + math.sin(math.radians(self.angle + 270)) * 8),
        ])
        pygame.draw.circle(surface, (70, 74, 100), (cx, cy), 3)
        pygame.draw.circle(surface, WHITE, (cx - 1, cy - 1), 1)


def _wave(x0: float, y0: float, reach: float, amplitude: float, phase: float,
          steps: int = 10) -> List[Tuple[float, float]]:
    """Linha ondulada que sai de (x0, y0): ondula no meio e volta ao eixo nas pontas."""
    points = []
    for index in range(steps + 1):
        along = index / steps
        wave = math.sin(phase - along * 7.0) * amplitude * math.sin(math.pi * along)
        points.append((x0 + reach * along, y0 + wave))
    return points


def _ribbon(surface, points, widths, color) -> None:
    """Faixa preenchida ao longo de uma linha, com a largura de cada ponto."""
    left, right = [], []
    last = len(points) - 1
    for index, (x, y) in enumerate(points):
        ax, ay = points[max(0, index - 1)]
        bx, by = points[min(last, index + 1)]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * widths[index] / 2, dx / length * widths[index] / 2
        left.append((round(x + nx), round(y + ny)))
        right.append((round(x - nx), round(y - ny)))
    pygame.draw.polygon(surface, color, left + right[::-1])


class StrikeBeam:
    """Golpe em linha reta (língua, espectro, garra ou laser): estica até o alcance e some aos poucos."""

    GROW_TIME = 0.09

    __slots__ = ("kind", "x", "y", "length", "half_height", "age", "life")

    def __init__(self, kind: str, x: float, y: float, length: float, half_height: float,
                 life: float) -> None:
        self.kind = kind
        self.x, self.y = x, y
        self.length, self.half_height = length, half_height
        self.age = 0.0
        self.life = life

    def update(self, dt: float) -> bool:
        self.age += dt
        return self.age < self.life

    def draw(self, surface, t: float) -> None:
        grow = ease_out_cubic(clamp(self.age / self.GROW_TIME, 0.0, 1.0))
        fade = clamp(1.0 - self.age / self.life, 0.0, 1.0)
        reach = self.length * grow
        if reach < 2:
            return
        if self.kind == "frog":
            self._draw_tongue(surface, reach, fade, t)
        elif self.kind == "ghost":
            self._draw_spectral(surface, reach, fade, t)
        elif self.kind == "owl":
            self._draw_claws(surface, reach, fade, t)
        else:
            self._draw_laser(surface, reach, fade, t)

    def _draw_tongue(self, surface, reach: float, fade: float, t: float) -> None:
        """Língua rosa que ondula, afina até a ponta e termina numa ponta pegajosa."""
        points = _wave(self.x, self.y, reach, 7.0 * fade + 2.0, t * 22.0)
        steps = len(points) - 1
        widths = [10.0 - 5.0 * index / steps for index in range(len(points))]
        _ribbon(surface, points, [w + 3 for w in widths], (113, 37, 74))
        _ribbon(surface, points, widths, (239, 91, 143))
        highlight = [(round(x), round(y - 2)) for x, y in points[:-2]]
        if len(highlight) > 1:
            pygame.draw.lines(surface, (255, 183, 207), False, highlight, 2)
        tip = (round(points[-1][0]), round(points[-1][1]))
        pygame.draw.circle(surface, (113, 37, 74), tip, 8)
        pygame.draw.circle(surface, (255, 127, 170), tip, 6)
        pygame.draw.circle(surface, (255, 224, 235), (tip[0] - 2, tip[1] - 2), 2)
        LIGHT.add_glow(surface, tip, 30, (255, 127, 170), 0.7 * fade)

    def _draw_spectral(self, surface, reach: float, fade: float, t: float) -> None:
        """Três fios de energia fantasmagórica que serpenteiam e brilham na ponta."""
        palette = ((120, 170, 255), (190, 220, 255), WHITE)
        tip = None
        for index, color in enumerate(palette):
            points = _wave(self.x, self.y, reach, 9.0 + 3.0 * index, t * 9.0 + index * 2.1, steps=14)
            pygame.draw.lines(surface, color, False,
                              [(round(x), round(y)) for x, y in points], 4 - index)
            if index == 0:
                tip = points[-1]
            for j in range(2, len(points), 4):          # faíscas soltas ao longo do fio
                x, y = points[j]
                pygame.draw.circle(surface, WHITE, (round(x), round(y + math.sin(t * 20 + j) * 3)), 1)
        LIGHT.add_glow(surface, (self.x, self.y), 26, (190, 220, 255), 0.6 * fade)
        LIGHT.add_glow(surface, tip, 34, (190, 220, 255), 0.8 * fade)

    def _draw_claws(self, surface, reach: float, fade: float, t: float) -> None:
        """Três cortes de garra paralelos, dourados, que se afinam no fim."""
        steps = 8
        for offset in (-14.0, 0.0, 14.0):
            start = (self.x + 4.0, self.y + offset - 8.0)
            end = (self.x + reach, self.y + offset + 6.0)
            points = [(start[0] + (end[0] - start[0]) * i / steps,
                       start[1] + (end[1] - start[1]) * i / steps) for i in range(steps + 1)]
            widths = [8.0 - 6.0 * i / steps for i in range(steps + 1)]
            _ribbon(surface, points, [w + 3 for w in widths], (140, 90, 20))
            _ribbon(surface, points, widths, (255, 214, 90))
        tip = (self.x + reach, self.y + 6.0)
        LIGHT.add_glow(surface, tip, 32, (255, 214, 90), 0.8 * fade)

    def _draw_laser(self, surface, reach: float, fade: float, t: float) -> None:
        """Feixe vermelho com núcleo branco que pisca, brilho na saída e na ponta."""
        flicker = 1.0 + 0.12 * math.sin(t * 60.0)

        def band(height: float) -> pygame.Rect:
            height = max(2, int(height * fade * flicker))
            return pygame.Rect(int(self.x), int(self.y - height / 2), int(reach), height)

        pygame.draw.rect(surface, (140, 20, 40), band(24))
        pygame.draw.rect(surface, (255, 90, 90), band(14))
        pygame.draw.rect(surface, WHITE, band(5))
        LIGHT.add_glow(surface, (self.x, self.y), 34, (255, 90, 90), 0.9 * fade)
        tip = (self.x + reach, self.y)
        LIGHT.add_glow(surface, tip, 30, (255, 90, 90), 0.9 * fade)
        for index in range(3):                          # faíscas que pulam na ponta
            angle = t * 40.0 + index * 2.1
            spark = (tip[0] + math.cos(angle) * 6, tip[1] + math.sin(angle) * 9)
            pygame.draw.line(surface, (255, 220, 200), tip, spark, 1)


class Bird:
    """O dragão: física (gravidade + pulo), animação e desenho."""

    FLAP_SEQUENCE = (2, 1, 0, 1, 2, 3, 4, 3)
    FLAP_FRAME_TIME = 0.055

    def __init__(self, frames) -> None:
        self._frames = frames
        self._cache: dict = {}            # (quadro, ângulo, escala...) -> imagem já transformada
        self.glow_color = (255, 244, 205)
        self.reset()

    @property
    def frames(self):
        return self._frames

    @frames.setter
    def frames(self, value) -> None:
        self._frames = value
        self._cache = {}                  # skin/chapéu novos: as imagens guardadas ficam inválidas

    def _transformed(self, frame_id: int, angle: float, scale_x: float, scale_y: float):
        """Gira e estica o quadro, reaproveitando o resultado de quadros anteriores."""
        key = (frame_id, round(angle / 3.0), round(scale_x * 40), round(scale_y * 40), round(self.scale * 20))
        image = self._cache.get(key)
        if image is None:
            if len(self._cache) > 500:
                self._cache.clear()
            image = pygame.transform.rotozoom(self._frames[frame_id], round(angle / 3.0) * 3.0, 1.0)
            image = pygame.transform.smoothscale(
                image,
                (max(1, int(image.get_width() * scale_x * self.scale)),
                 max(1, int(image.get_height() * scale_y * self.scale))))
            self._cache[key] = image
        return image

    def reset(self) -> None:
        self.x = float(BIRD_X)
        self.y = float(BIRD_START_Y)
        self.vy = 0.0                # velocidade vertical (px/s)
        self.angle = 0.0             # inclinação em graus (+ = bico para cima)
        self.anim_clock = 0.0
        self.blink_wait = random.uniform(1.8, 3.8)
        self.blink_time = 0.0
        self.scale = 1.0             # 1.0 = tamanho normal (Baiacu/mini encolhem)
        self.alpha = 255             # < 255 = translúcido (fase do Fantasma, invulnerável)

    def _update_blink(self, dt: float) -> None:
        if self.blink_time > 0:
            self.blink_time = max(0.0, self.blink_time - dt)
        else:
            self.blink_wait -= dt
            if self.blink_wait <= 0:
                self.blink_time = 0.13
                self.blink_wait = random.uniform(1.8, 3.8)

    def flap(self, scale: float = 1.0) -> None:
        """Pulo: define a velocidade para cima (não soma, para o controle ser previsível)."""
        self.vy = FLAP_VELOCITY * scale

    def idle(self, dt: float, t: float) -> None:
        """Flutuação suave usada no menu (sem gravidade)."""
        self.anim_clock += dt
        self._update_blink(dt)
        self.y = BIRD_START_Y + math.sin(t * 5.0) * 7.0
        self.vy = 0.0
        self.angle = math.sin(t * 5.0 + 1.2) * 6.0

    def update(self, dt: float, gravity_scale: float = 1.0) -> None:
        """Física durante a partida (integração de Euler semi-implícita)."""
        self.anim_clock += dt
        self._update_blink(dt)
        self.vy = min(self.vy + GRAVITY * gravity_scale * dt, MAX_FALL_SPEED)
        self.y += self.vy * dt
        if self.y - BIRD_RADIUS < 0:         # teto: não deixa sair da tela
            self.y = float(BIRD_RADIUS)
            self.vy = max(self.vy, 0.0)
        # Inclinação suave: bico sobe ao pular e desce conforme acelera na queda
        target = 28.0 if self.vy < 0 else -min(85.0, self.vy * 0.13)
        self.angle += (target - self.angle) * min(1.0, 14.0 * dt)

    def fall(self, dt: float) -> bool:
        """Queda depois de bater num cano. Retorna True quando toca o chão."""
        self.anim_clock += dt
        self._update_blink(dt)
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
        self.y += self.vy * dt
        self.angle = max(-90.0, self.angle - 420.0 * dt)
        if self.y + BIRD_RADIUS >= GROUND_Y:
            self.land()
            return True
        return False

    def land(self) -> None:
        """Coloca o pássaro parado em cima do chão, de bico para baixo."""
        self.y = float(GROUND_Y - BIRD_RADIUS)
        self.vy = 0.0
        self.angle = -90.0

    def draw(self, surface) -> None:
        index = int(self.anim_clock / self.FLAP_FRAME_TIME) % len(self.FLAP_SEQUENCE)
        frame_id = self.FLAP_SEQUENCE[index]
        if self.angle < -55.0:
            frame_id = 4
        if self.blink_time > 0:
            frame_id = len(self.frames) - 1
        center = (round(self.x), round(self.y))
        # Compressão do corpo ao subir e alongamento ao cair.
        velocity_scale = clamp(abs(self.vy) / MAX_FALL_SPEED, 0.0, 1.0)
        if self.vy < 0:
            scale_x = 1.04 - velocity_scale * 0.06
            scale_y = 0.96 + velocity_scale * 0.06
        else:
            scale_x = 1.03 - velocity_scale * 0.03
            scale_y = 1.01 + velocity_scale * 0.05
        image = self._transformed(frame_id, self.angle, scale_x, scale_y)
        if self.alpha < 255:
            image = image.copy()
            image.set_alpha(self.alpha)
        # Iluminação 2D: sombra projetada no chão + brilho suave que separa o personagem do fundo.
        LIGHT.draw_ground_shadow(surface, self.x, GROUND_Y - 4, GROUND_Y - self.y, int(46 * self.scale) + 8)
        pulse = 0.82 + 0.18 * math.sin(self.anim_clock * 7.0)
        LIGHT.add_glow(surface, center, int(40 * max(0.7, self.scale)), self.glow_color, 0.22 * pulse)
        surface.blit(image, image.get_rect(center=center))


class Pipe:
    """Um par de canos (cima + baixo) com uma abertura no meio."""

    def __init__(self, x: float, center_y: float, gap: float, has_star: bool = False) -> None:
        self.x = float(x)                       # borda esquerda da boca do cano
        self.gap_top = center_y - gap / 2       # onde termina o cano de cima
        self.gap_bottom = center_y + gap / 2    # onde começa o cano de baixo
        self.scored = False                     # já deu ponto?
        self.broken = False
        self.has_star = has_star
        self.star_collected = False
        self.star_pulled = False
        self.star_x = self.center_x
        self.star_y = center_y + random.uniform(-gap * 0.18, gap * 0.18)
        # Canos móveis (modo Aventura): a abertura sobe e desce em torno de base_center
        self.base_center = center_y
        self.amp = 0.0
        self.osc_speed = 0.0
        self.phase = 0.0
        self.sway_clock = 0.0

    @property
    def center_x(self) -> float:
        return self.x + PIPE_CAP_WIDTH / 2

    @property
    def center_y(self) -> float:
        return (self.gap_top + self.gap_bottom) / 2

    @property
    def moving(self) -> bool:
        return self.amp > 0

    def sway(self, dt: float) -> None:
        """Move a abertura (e a estrela que está nela) quando o cano é móvel."""
        if self.amp <= 0:
            return
        self.sway_clock += dt
        target = self.base_center + math.sin(self.sway_clock * self.osc_speed + self.phase) * self.amp
        delta = target - self.center_y
        self.gap_top += delta
        self.gap_bottom += delta
        if not self.star_collected and not self.star_pulled:
            self.star_y += delta

    def rects(self) -> List[Rect4]:
        """Retângulos de colisão: corpo + boca de cada um dos dois canos."""
        if self.broken:
            return []
        x = int(self.x)
        gap_top, gap_bottom = int(self.gap_top), int(self.gap_bottom)
        body_x = x + PIPE_CAP_OVERHANG
        return [
            (body_x, 0, PIPE_WIDTH, gap_top - PIPE_CAP_HEIGHT),                 # corpo de cima
            (x, gap_top - PIPE_CAP_HEIGHT, PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT),    # boca de cima
            (x, gap_bottom, PIPE_CAP_WIDTH, PIPE_CAP_HEIGHT),                   # boca de baixo
            (body_x, gap_bottom + PIPE_CAP_HEIGHT, PIPE_WIDTH,
             GROUND_Y - gap_bottom - PIPE_CAP_HEIGHT),                          # corpo de baixo
        ]


class PipeManager:
    """Gera (proceduralmente), move, remove e desenha os canos."""

    def __init__(self) -> None:
        self.pipes: List[Pipe] = []
        self.rng = random.Random()
        self.last_center = float(BIRD_START_Y)
        self.last_amp = 0.0
        self.spawn_count = 0
        self.paused = False              # true durante o chefe: ninguém novo nasce
        self.moving_enabled = False      # canos móveis só no modo Aventura/Diário
        self.on_spawn = None             # função(x, centro, centro_anterior, pontuação)

    def reset(self, seed=None) -> None:
        self.pipes.clear()
        self.rng = random.Random(seed)
        self.last_center = float(BIRD_START_Y)
        self.last_amp = 0.0
        self.spawn_count = 0
        self.paused = False

    def spawn(self, x: float, gap: float, score: int = 0, chance_scale: float = 1.0) -> None:
        """
        Cria um novo par de canos.

        A altura da abertura é aleatória, mas limitada a PIPE_MAX_SHIFT de
        distância da anterior: assim a passagem é SEMPRE alcançável. Quando o
        cano é móvel, a oscilação (amp) é descontada dos limites para que a
        abertura continue alcançável em qualquer ponto do movimento.
        """
        # Sempre sorteia os mesmos números, na mesma ordem: assim duas partidas com a
        # mesma semente (Diário, Fantasma, Duplo) recebem a mesma sequência de canos.
        roll = self.rng.random()
        amp_roll = self.rng.uniform(12.0, MOVING_PIPE_MAX_AMP)
        speed_roll = self.rng.uniform(1.2, 2.0)
        phase_roll = self.rng.uniform(0.0, math.tau)
        center_roll = self.rng.random()
        amp = 0.0
        if (self.moving_enabled and self.spawn_count >= MOVING_PIPE_MIN_PIPES
                and roll < MOVING_PIPE_CHANCE * chance_scale):
            amp = amp_roll
        lowest = PIPE_MIN_MARGIN + gap / 2 + amp                  # limite superior do centro
        highest = GROUND_Y - PIPE_MIN_MARGIN - gap / 2 - amp      # limite inferior do centro
        shift = max(20.0, PIPE_MAX_SHIFT - self.last_amp - amp)
        low = max(lowest, self.last_center - shift)
        high = min(highest, self.last_center + shift)
        if low > high:
            low = high = clamp((low + high) / 2, lowest, highest)
        center = low + (high - low) * center_roll
        previous = self.last_center
        self.last_center = center
        self.last_amp = amp
        has_star = self.spawn_count % STAR_PIPE_INTERVAL == STAR_PIPE_INTERVAL - 1
        pipe = Pipe(x, center, gap, has_star)
        if amp > 0:
            pipe.amp = amp
            pipe.osc_speed = speed_roll
            pipe.phase = phase_roll
        self.pipes.append(pipe)
        self.spawn_count += 1
        if self.on_spawn is not None:
            self.on_spawn(x, center, previous, score)

    def update(self, dt: float, speed: float, score: int, difficulty: int = 1) -> None:
        for pipe in self.pipes:
            pipe.x -= speed * dt
            pipe.star_x -= speed * dt
            pipe.sway(dt)
        # Remove canos que já saíram totalmente pela esquerda
        self.pipes = [p for p in self.pipes if p.x + PIPE_CAP_WIDTH > 0]
        if self.paused:
            return
        # Cria o próximo cano um pouco fora da tela (sem "aparecer do nada")
        if not self.pipes:
            self.spawn(FIRST_PIPE_X, pipe_gap(score, difficulty), score)
        elif self.pipes[-1].x + PIPE_SPACING <= WIDTH + 20:
            # Depois de uma pausa (chefe) o último cano já ficou para trás:
            # o próximo nasce fora da tela, nunca "do nada" no meio dela.
            next_x = max(self.pipes[-1].x + PIPE_SPACING, WIDTH + 20)
            self.spawn(next_x, pipe_gap(score, difficulty), score)

    def draw(self, surface, assets: Assets, t: float = 0.0, high_contrast: bool = False) -> None:
        body_sprite = assets.pipe_body_hc if high_contrast else assets.pipe_body
        cap_up = assets.pipe_cap_up_hc if high_contrast else assets.pipe_cap_up
        cap_down = assets.pipe_cap_down_hc if high_contrast else assets.pipe_cap_down
        for pipe in self.pipes:
            if not pipe.broken:
                x = int(pipe.x)
                gap_top, gap_bottom = int(pipe.gap_top), int(pipe.gap_bottom)
                body_x = x + PIPE_CAP_OVERHANG
                top_body_h = gap_top - PIPE_CAP_HEIGHT
                if LIGHT.shadows:
                    if top_body_h > 0:
                        surface.blit(assets.pipe_shadow_body, (body_x + 9, 7), (0, 0, PIPE_WIDTH, top_body_h))
                    surface.blit(assets.pipe_shadow_cap, (x + 9, top_body_h + 7))
                    surface.blit(assets.pipe_shadow_cap, (x + 9, gap_bottom + 7))
                    shadow_body_y = gap_bottom + PIPE_CAP_HEIGHT + 7
                    if GROUND_Y - shadow_body_y > 0:
                        surface.blit(assets.pipe_shadow_body, (body_x + 9, shadow_body_y),
                                     (0, 0, PIPE_WIDTH, GROUND_Y - shadow_body_y))
                if top_body_h > 0:
                    surface.blit(body_sprite, (body_x, 0),
                                 (0, 0, PIPE_WIDTH, top_body_h))
                surface.blit(cap_down, (x, top_body_h))
                surface.blit(cap_up, (x, gap_bottom))
                body_y = gap_bottom + PIPE_CAP_HEIGHT
                bottom_body_h = GROUND_Y - body_y
                if bottom_body_h > 0:
                    surface.blit(body_sprite, (body_x, body_y),
                                 (0, 0, PIPE_WIDTH, bottom_body_h))
                if pipe.moving:        # setinhas indicam que este cano se mexe
                    bob = int(math.sin(t * 5.0) * 2)
                    for ay in (gap_top - PIPE_CAP_HEIGHT - 12, gap_bottom + PIPE_CAP_HEIGHT + 4):
                        pygame.draw.polygon(surface, YELLOW, [
                            (x + PIPE_CAP_WIDTH // 2, ay + bob - 5),
                            (x + PIPE_CAP_WIDTH // 2 - 6, ay + bob + 3),
                            (x + PIPE_CAP_WIDTH // 2 + 6, ay + bob + 3)])
            if pipe.has_star and not pipe.star_collected:
                bob = math.sin(t * 4.0 + pipe.x * 0.025) * 3.0
                draw_star(surface, (pipe.star_x, pipe.star_y + bob),
                          10 if high_contrast else 8, t * 1.4)
                if high_contrast:
                    pygame.draw.circle(surface, WHITE, (int(pipe.star_x), int(pipe.star_y + bob)), 17, 2)


class Particle:
    """Partícula simples (penas ao bater, fumacinha ao pular)."""

    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity")

    def __init__(self, x: float, y: float, vx: float, vy: float, life: float,
                 color: Color, size: float, gravity: float = 900.0) -> None:
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.gravity = color, size, gravity

    def update(self, dt: float) -> bool:
        """Atualiza a partícula. Retorna False quando ela deve desaparecer."""
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface) -> None:
        progress = max(0.0, self.life / self.max_life)
        radius = max(1, int(self.size * (0.45 + 0.55 * progress)))
        # Brilho aditivo vindo do cache (antes: uma superfície nova por partícula, por quadro)
        LIGHT.add_glow(surface, (self.x, self.y), radius * 3 + 4, self.color, 0.55 * progress)
        pygame.draw.circle(surface, self.color,
                           (int(self.x), int(self.y)), radius)
        if progress > 0.45:
            pygame.draw.circle(surface, (255, 255, 225),
                               (int(self.x - radius * 0.25),
                                int(self.y - radius * 0.25)),
                               max(1, radius // 3))


class Ring:
    """Onda de choque: um anel que cresce e some (impactos, coletas, habilidades)."""

    __slots__ = ("x", "y", "radius", "max_radius", "life", "max_life", "color", "width")

    def __init__(self, x: float, y: float, max_radius: float, life: float, color: Color,
                 width: int = 3) -> None:
        self.x, self.y = x, y
        self.radius, self.max_radius = 6.0, max_radius
        self.life = self.max_life = life
        self.color, self.width = color, width

    def update(self, dt: float) -> bool:
        self.life -= dt
        progress = 1.0 - max(0.0, self.life / self.max_life)
        self.radius = 6.0 + (self.max_radius - 6.0) * ease_out_cubic(progress)
        return self.life > 0

    def draw(self, surface) -> None:
        fade = max(0.0, self.life / self.max_life)
        LIGHT.draw_ring(surface, (self.x, self.y), int(self.radius), max(1, int(self.width * fade) + 1),
                        self.color, int(230 * fade))


class ConfettiPiece:
    """Pedacinho de confete que gira enquanto cai (vitória e novo recorde)."""

    __slots__ = ("x", "y", "vx", "vy", "angle", "spin", "life", "color", "size")

    COLORS = ((255, 214, 90), (255, 110, 130), (110, 214, 255), (150, 232, 160), (190, 150, 255), (255, 160, 80))

    def __init__(self, x: float, y: float, power: float = 1.0) -> None:
        self.x, self.y = x, y
        self.vx = random.uniform(-190, 190) * power
        self.vy = random.uniform(-420, -140) * power
        self.angle = random.uniform(0, math.tau)
        self.spin = random.uniform(-9, 9)
        self.life = random.uniform(2.0, 3.4)
        self.color = random.choice(self.COLORS)
        self.size = random.uniform(3.5, 6.5)

    def update(self, dt: float) -> bool:
        self.vy += 520 * dt
        self.vx *= 1.0 - 0.9 * dt              # o ar freia o movimento lateral
        self.vy = min(self.vy, 190)
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        self.life -= dt
        return self.life > 0 and self.y < HEIGHT + 20

    def draw(self, surface) -> None:
        c, s = math.cos(self.angle) * self.size, math.sin(self.angle) * self.size
        flat = abs(math.sin(self.angle * 1.7)) * 0.8 + 0.2      # "vira" o confete para parecer 3D
        pygame.draw.polygon(surface, self.color, [
            (self.x - c, self.y - s * flat), (self.x + s, self.y - c * flat),
            (self.x + c, self.y + s * flat), (self.x - s, self.y + c * flat)])


class FireParticle:
    """Língua de fogo que se alonga, tremula e desaparece."""

    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "phase")

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 life: float, size: float) -> None:
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.size = size
        self.phase = random.uniform(0.0, math.tau)

    def update(self, dt: float) -> bool:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= 16.0 * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface) -> None:
        progress = max(0.0, self.life / self.max_life)
        flicker = 1.0 + 0.18 * math.sin(self.phase + self.life * 42.0)
        radius = max(1.0, self.size * progress * flicker)
        if progress > 0.15:
            LIGHT.add_glow(surface, (self.x, self.y), int(radius * 3.2), (255, 105, 35), 0.8 * progress)
        points_top, points_bottom = [], []
        for index in range(7):
            along = index / 6
            width = radius * math.sin(math.pi * along) ** 0.72 * flicker
            center_y = self.y + math.sin(self.phase + along * 4.0) * radius * 0.12
            point_x = self.x - radius * 0.75 + along * radius * 3.0
            points_top.append((round(point_x), round(center_y - width)))
            points_bottom.append((round(point_x), round(center_y + width)))
        pygame.draw.polygon(surface, (224, 55, 37), points_top + points_bottom[::-1])

        core_top, core_bottom = [], []
        for index in range(6):
            along = index / 5
            width = radius * 0.48 * math.sin(math.pi * along) ** 0.8
            center_y = self.y + math.sin(self.phase + along * 4.0) * radius * 0.07
            point_x = self.x - radius * 0.28 + along * radius * 2.15
            core_top.append((round(point_x), round(center_y - width)))
            core_bottom.append((round(point_x), round(center_y + width)))
        pygame.draw.polygon(surface, (255, 151, 43), core_top + core_bottom[::-1])
        pygame.draw.ellipse(
            surface, (255, 231, 125),
            (round(self.x - radius * 0.05), round(self.y - radius * 0.22),
             max(2, round(radius * 0.82)), max(2, round(radius * 0.44))),
        )


class Ground:
    """Chão com rolagem infinita."""

    def __init__(self, sprite) -> None:
        self.sprite = sprite
        self.offset = 0.0

    def update(self, dt: float, speed: float) -> None:
        self.offset = (self.offset + speed * dt) % GROUND_PERIOD

    def draw(self, surface) -> None:
        surface.blit(self.sprite, (-int(self.offset), GROUND_Y))


class Cloud:
    def __init__(self, surf, x: float, y: float, speed: float) -> None:
        self.surf, self.x, self.y, self.speed = surf, x, y, speed
        self.base_y = y
        self.phase = random.uniform(0.0, math.tau)


class Background:
    """Céu + nuvens + cidade + colinas, com paralaxe (camadas distantes andam mais devagar)."""

    def __init__(self, assets: Assets) -> None:
        self.assets = assets
        self.offsets = {name: 0.0 for name in PARALLAX_FACTORS}   # rolagem de cada camada
        self.layer_count = 4            # quantas camadas desenhar (qualidade: 2, 3 ou 4)
        self.decor = True               # pássaros ao longe, vaga-lumes, folhas
        self.weather_density = 1.0      # fração das gotas/flocos/brasas desenhadas
        self._tint_cache: dict = {}
        self.flocks: list = []
        self.flock_timer = 4.0
        self.leaves = [[random.uniform(0, WIDTH), random.uniform(120, 460), random.uniform(0, math.tau),
                        random.uniform(0.6, 1.2)] for _ in range(9)]
        self.fireflies = [[random.uniform(0, WIDTH), random.uniform(380, 520), random.uniform(0, math.tau)]
                          for _ in range(14)]
        self.time = 0.0
        self.weather_mix = 0.0
        self.weather_stage = 0
        self.previous_stage = 0
        self.transition = 1.0
        self.reduce_effects = False
        self.wind_strength = 0.0
        self.weather_skies = [assets.sky]
        self.weather_skies.extend(
            self._build_weather_sky(top, bottom)
            for _, top, bottom, _, _, _ in WEATHER_STAGES[1:]
        )
        # Gotas de chuva pré-desenhadas (uma por comprimento) em vez de uma tela inteira com alfa
        self.rain_streaks = []
        for length in range(3, 8):
            streak = pygame.Surface((10, length + 2), pygame.SRCALPHA)
            pygame.draw.line(streak, (151, 174, 186, 255), (8, 0), (1, length), 1)
            self.rain_streaks.append(streak.convert_alpha())
        self.lightning_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.lightning_surface.fill((255, 255, 220, 180))
        self.snowbank = pygame.Surface((WIDTH, 34), pygame.SRCALPHA)
        pygame.draw.ellipse(self.snowbank, (211, 222, 225, 160),
                            (-24, 5, WIDTH + 48, 38))
        self.storm_cloud = pygame.Surface((160, 58), pygame.SRCALPHA)
        pygame.draw.ellipse(self.storm_cloud, (70, 82, 104, 210), (0, 20, 160, 38))
        pygame.draw.circle(self.storm_cloud, (82, 94, 116, 210), (45, 30), 26)
        pygame.draw.circle(self.storm_cloud, (92, 104, 126, 210), (82, 20), 34)
        pygame.draw.circle(self.storm_cloud, (78, 90, 112, 210), (125, 32), 25)
        self.rain = [
            (random.uniform(-40, WIDTH), random.uniform(0, GROUND_Y),
             random.uniform(170, 260), random.uniform(3, 7))
            for _ in range(80)
        ]
        self.snowflakes = [
            (random.uniform(0, WIDTH), random.uniform(0, GROUND_Y),
             random.uniform(22, 65), random.uniform(1.5, 4.0),
             random.uniform(0.7, 1.8))
            for _ in range(65)
        ]
        self.embers = [
            (random.uniform(0, WIDTH), random.uniform(0, GROUND_Y),
             random.uniform(55, 145), random.uniform(2.0, 5.0))
            for _ in range(45)
        ]
        self.lightning = 0.0
        self.clouds = [
            Cloud(random.choice(assets.clouds), random.uniform(-40, WIDTH),
                  random.uniform(40, 300), random.uniform(6, 16))
            for _ in range(6)
        ]

    @staticmethod
    def _build_weather_sky(top: Color, bottom: Color):
        sky = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            color = lerp_color(top, bottom, min(1.0, y / GROUND_Y))
            pygame.draw.line(sky, color, (0, y), (WIDTH, y))
        return sky.convert()

    def apply_quality(self, preset: dict) -> None:
        """Liga/desliga camadas, decoração e densidade do clima conforme a qualidade escolhida."""
        self.layer_count = preset["layers"]
        self.decor = preset["decor"]
        self.weather_density = preset["weather"]

    def wind_speed(self) -> float:
        return math.sin(self.time * 1.25) * self.wind_strength

    def update(self, dt: float, world_speed: float, score: int = 0) -> None:
        self.time += dt
        stage = min(len(WEATHER_STAGES) - 1, score // 10)
        if stage != self.weather_stage:
            self.previous_stage = self.weather_stage
            self.weather_stage = stage
            self.transition = 0.0
        self.transition = min(1.0, self.transition + dt * 0.18)
        self.weather_mix = ease_out_cubic(self.transition)
        _, _, _, intensity, precipitation, wind = WEATHER_STAGES[self.weather_stage]
        old_wind = WEATHER_STAGES[self.previous_stage][5]
        self.wind_strength = lerp(old_wind, wind, self.weather_mix)

        if precipitation == "rain":
            wind = 35 + intensity * 45
            for i, (x, y, speed, length) in enumerate(self.rain):
                y += speed * dt
                x -= wind * dt
                if y > GROUND_Y or x < -40:
                    x = random.uniform(0, WIDTH + 40)
                    y = random.uniform(-120, 0)
                self.rain[i] = (x, y, speed, length)

        if precipitation == "snow":
            for i, (x, y, speed, sway, size) in enumerate(self.snowflakes):
                y += speed * dt
                x += math.sin(self.time * 1.4 + i) * sway * dt
                if y > GROUND_Y:
                    x = random.uniform(0, WIDTH)
                    y = random.uniform(-30, 0)
                self.snowflakes[i] = (x, y, speed, sway, size)

        if precipitation == "embers":
            for i, (x, y, speed, size) in enumerate(self.embers):
                y += speed * dt
                x += math.sin(self.time * 2.2 + i * 0.7) * 24 * dt
                if y > GROUND_Y:
                    x = random.uniform(0, WIDTH)
                    y = random.uniform(-60, 0)
                self.embers[i] = (x, y, speed, size)

        if precipitation == "rain" and intensity >= 1.0:
            self.lightning = max(0.0, self.lightning - dt)
            if not self.reduce_effects and random.random() < dt * 0.08:
                self.lightning = 0.16

        for name, factor in PARALLAX_FACTORS.items():
            self.offsets[name] = (self.offsets[name] + world_speed * factor * dt) % WIDTH
        if self.decor:
            self._update_decor(dt, world_speed)
        for cloud in self.clouds:
            cloud.x -= (cloud.speed + world_speed * 0.04) * dt
            if cloud.x + cloud.surf.get_width() < 0:      # saiu pela esquerda: reaparece à direita
                cloud.surf = random.choice(self.assets.clouds)
                cloud.x = WIDTH + random.uniform(10, 90)
                cloud.y = random.uniform(40, 300)
                cloud.base_y = cloud.y
                cloud.phase = random.uniform(0.0, math.tau)
                cloud.speed = random.uniform(6, 16)

    @staticmethod
    def _draw_layer(surface, layer, offset: float) -> None:
        """Desenha uma camada duas vezes lado a lado para a rolagem nunca ter falhas."""
        x = -(int(offset) % WIDTH)
        y = GROUND_Y - layer.get_height()
        surface.blit(layer, (x, y))
        surface.blit(layer, (x + WIDTH, y))

    def draw(self, surface) -> None:
        old_sky = self.weather_skies[self.previous_stage]
        current_sky = self.weather_skies[self.weather_stage]
        if self.previous_stage == self.weather_stage or self.weather_mix >= 1.0:
            surface.blit(current_sky, (0, 0))
        else:
            surface.blit(old_sky, (0, 0))
            current_sky.set_alpha(int(255 * self.weather_mix))
            surface.blit(current_sky, (0, 0))
            current_sky.set_alpha(255)
        _, _, _, intensity, precipitation, _ = WEATHER_STAGES[self.weather_stage]

        if precipitation == "rain":
            alpha = int(170 * intensity)
            for streak in self.rain_streaks:
                streak.set_alpha(alpha)
            for x, y, _, length in self.rain[:int(len(self.rain) * self.weather_density)]:
                surface.blit(self.rain_streaks[max(0, min(4, int(length) - 3))], (int(x) - 8, int(y)))

        if precipitation == "rain" and intensity >= 0.75:
            for x in range(-80, WIDTH + 80, 48):
                cloud_y = 72 + int(8 * math.sin(self.time * 0.8 + x))
                surface.blit(self.storm_cloud,
                             (x - int(self.time * 12) % 48, cloud_y))

        if precipitation == "snow":
            for x, y, _, _, size in self.snowflakes[:int(len(self.snowflakes) * self.weather_density)]:
                drift = math.sin(self.time * 1.4 + x * 0.03) * 5
                radius = max(1, int(size))
                pygame.draw.circle(surface, (218, 228, 232),
                                   (int(x + drift), int(y)), radius)
                if radius > 2:
                    pygame.draw.circle(surface, (239, 242, 240),
                                       (int(x + drift - 1), int(y - 1)), 1)

        if precipitation == "embers":
            for x in range(-60, WIDTH + 80, 100):
                ridge = 370 + int(28 * math.sin(x * 0.025 + self.time * 0.18))
                pygame.draw.polygon(surface, (62, 39, 55),
                                    [(x - 55, GROUND_Y), (x, ridge - 55),
                                     (x + 55, GROUND_Y)])
                pygame.draw.polygon(surface, (91, 48, 48),
                                    [(x - 28, ridge - 31), (x, ridge - 55),
                                     (x + 27, ridge - 30), (x + 8, ridge - 37),
                                     (x - 8, ridge - 35)])
                pygame.draw.line(surface, (122, 68, 58),
                                 (x - 25, ridge - 28), (x + 13, ridge - 38), 3)
            for x, y, _, size in self.embers[:int(len(self.embers) * self.weather_density)]:
                LIGHT.add_glow(surface, (x, y), 10 + int(size * 2), (255, 120, 50), 0.35)
                radius = max(1, int(size))
                pygame.draw.line(surface, (139, 74, 54),
                                 (int(x), int(y + radius * 2)),
                                 (int(x), int(y + radius)), 2)
                pygame.draw.circle(surface, (213, 127, 70),
                                   (int(x), int(y)), radius)
                pygame.draw.circle(surface, (234, 188, 117),
                                   (int(x), int(y)), max(1, radius // 2))

        if self.lightning > 0 and not self.reduce_effects:
            self.lightning_surface.set_alpha(
                int(255 * self.lightning / 0.16))
            surface.blit(self.lightning_surface, (0, 0))
            self.lightning_surface.set_alpha(255)

        self._draw_sun_glow(surface)
        tint = self._current_tint()
        if self.layer_count >= 3:
            self._draw_layer(surface, self._tinted("mountains", tint), self.offsets["mountains"])
        if self.decor:
            self._draw_flocks(surface)
        for cloud in self.clouds:
            bob = math.sin(self.time * 0.7 + cloud.phase) * 3.0
            surface.blit(cloud.surf, (int(cloud.x), int(cloud.base_y + bob)))
        self._draw_layer(surface, self._tinted("city", tint), self.offsets["city"])
        self._draw_layer(surface, self._tinted("hills", tint), self.offsets["hills"])
        if self.layer_count >= 4:
            self._draw_layer(surface, self._tinted("trees", tint), self.offsets["trees"])
            self._draw_layer(surface, self._tinted("bushes", tint), self.offsets["bushes"])
        if self.decor:
            self._draw_ground_life(surface)
        if precipitation == "snow":
            surface.blit(self.snowbank, (0, GROUND_Y - 36))

    # ------------------------------------------------------------------ tintas por clima
    def _current_tint(self) -> Color:
        old = STAGE_TINTS[min(self.previous_stage, len(STAGE_TINTS) - 1)]
        new = STAGE_TINTS[min(self.weather_stage, len(STAGE_TINTS) - 1)]
        mix = self.weather_mix
        # Quantiza em degraus de 8 para o cache reaproveitar as imagens tingidas
        return tuple(int(round(lerp(a, b, mix) / 8.0)) * 8 if lerp(a, b, mix) < 248 else 255
                     for a, b in zip(old, new))

    def _tinted(self, name: str, tint: Color) -> pygame.Surface:
        """Camada do cenário "pintada" com a cor do clima (cada combinação é gerada uma vez)."""
        layer = getattr(self.assets, name)
        if tint == (255, 255, 255):
            return layer
        key = (name, tint)
        cached = self._tint_cache.get(key)
        if cached is None:
            if len(self._tint_cache) > 120:
                self._tint_cache.clear()
            cached = layer.copy()
            cached.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self._tint_cache[key] = cached
        return cached

    # ------------------------------------------------------------------ decoração viva
    def _update_decor(self, dt: float, world_speed: float) -> None:
        stage = self.weather_stage
        self.flock_timer -= dt
        if self.flock_timer <= 0 and stage in (0, 1, 2, 5, 6):
            self.flock_timer = random.uniform(14.0, 26.0)
            y = random.uniform(70, 230)
            self.flocks.append({"x": WIDTH + 30.0, "y": y, "speed": random.uniform(34.0, 52.0),
                                "phase": random.uniform(0, math.tau),
                                "birds": [(i * 17, (i % 2) * 9 + random.uniform(-3, 3)) for i in range(random.randint(3, 6))]})
        for flock in self.flocks:
            flock["x"] -= (flock["speed"] + world_speed * 0.05) * dt
        self.flocks = [f for f in self.flocks if f["x"] > -140]
        wind = 20.0 + abs(self.wind_strength) * 3.0
        for leaf in self.leaves:
            leaf[0] -= wind * leaf[3] * dt
            leaf[1] += (12.0 + 9.0 * math.sin(self.time * 1.7 + leaf[2])) * dt
            leaf[2] += dt * 3.0
            if leaf[0] < -10 or leaf[1] > GROUND_Y - 20:
                leaf[0], leaf[1] = WIDTH + random.uniform(0, 80), random.uniform(80, 360)

    def _draw_flocks(self, surface) -> None:
        for flock in self.flocks:
            for dx, dy in flock["birds"]:
                flap = math.sin(self.time * 9.0 + flock["phase"] + dx) * 3.0
                x, y = int(flock["x"] + dx), int(flock["y"] + dy)
                pygame.draw.lines(surface, (74, 92, 120), False,
                                  [(x - 5, y + int(flap)), (x, y), (x + 5, y + int(flap))], 2)

    def _draw_sun_glow(self, surface) -> None:
        """Brilho pulsante em volta do sol (só no céu limpo, que é o único com sol)."""
        if self.weather_stage == 0 or self.previous_stage == 0:
            strength = 1.0 if self.weather_stage == 0 else 1.0 - self.weather_mix
            LIGHT.add_glow(surface, (300, 105), 108, (255, 236, 160),
                           0.30 * strength * (1.0 + 0.1 * math.sin(self.time * 1.3)))

    def _draw_ground_life(self, surface) -> None:
        stage = self.weather_stage
        if stage in (1, 2):                                   # folhas levadas pelo vento
            for x, y, angle, size in self.leaves:
                c, s = math.cos(angle) * 4 * size, math.sin(angle) * 4 * size
                pygame.draw.polygon(surface, (126, 172, 98),
                                    [(x - c, y - s), (x + s, y - c), (x + c, y + s), (x - s, y + c)])
        elif stage == 5:                                      # vaga-lumes no pôr do sol
            for index, (x, y, phase) in enumerate(self.fireflies):
                fx = x + math.sin(self.time * 0.6 + phase) * 14
                fy = y + math.cos(self.time * 0.8 + phase) * 9
                blink = 0.5 + 0.5 * math.sin(self.time * 2.4 + phase * 3)
                LIGHT.add_glow(surface, (fx, fy), 16, (255, 238, 140), 0.9 * blink)
                pygame.draw.circle(surface, (255, 248, 190), (int(fx), int(fy)), 1)

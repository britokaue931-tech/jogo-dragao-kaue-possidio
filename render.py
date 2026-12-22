# -*- coding: utf-8 -*-
"""Desenho do mundo, dos efeitos e da tela de preparação."""
from __future__ import annotations

import asyncio
import math
import random
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

import pygame

from assets import Assets
from audio import SoundManager
from config import *
from entities import *
from gamepad import GamepadInput
from hazards import HazardManager
from lighting import LIGHT
from progress import Progress
from screens import PAGE_STATES
from storage import HighScore
from textfx import TextRenderer
from utils import *


class RenderMixin:
    def _draw_tongue(self, surface, target: Tuple[float, float],
                     width: int, sticky_tip: bool = True) -> None:
        start = (self.bird.x + 13, self.bird.y + 7)
        dx, dy = target[0] - start[0], target[1] - start[1]
        distance = math.hypot(dx, dy)
        if distance < 1:
            return

        # Aura de alcance: mostra claramente até onde a língua pode alcançar.
        progress = clamp(1.0 - distance / STAR_PULL_RANGE, 0.15, 1.0)
        glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        normal = (-dy / distance, dx / distance)
        glow_color = (255, 127, 170, int(45 * progress))
        pygame.draw.line(glow, glow_color,
                         (int(start[0]), int(start[1])),
                         (int(target[0]), int(target[1])), width + 8)
        pygame.draw.line(glow, (255, 230, 158, int(100 * progress)),
                         (int(start[0]), int(start[1])),
                         (int(target[0]), int(target[1])), 1)
        surface.blit(glow, (0, 0))

        normal = (-dy / distance, dx / distance)
        centerline = []
        for i in range(13):
            progress = i / 12
            wave = (math.sin(self.clock_time * 19 - progress * 10)
                    * math.sin(math.pi * progress) * min(8.0, distance * 0.035))
            centerline.append((
                start[0] + dx * progress + normal[0] * wave,
                start[1] + dy * progress + normal[1] * wave,
            ))

        def ribbon_points(thickness: float):
            left, right = [], []
            for i, point in enumerate(centerline):
                progress = i / (len(centerline) - 1)
                half_width = thickness * (0.22 + 0.78 * progress) / 2
                left.append((round(point[0] + normal[0] * half_width),
                             round(point[1] + normal[1] * half_width)))
                right.append((round(point[0] - normal[0] * half_width),
                              round(point[1] - normal[1] * half_width)))
            return left + list(reversed(right))

        pygame.draw.polygon(surface, (113, 37, 74), ribbon_points(width + 2))
        pygame.draw.polygon(surface, (239, 91, 143), ribbon_points(width))
        highlight = [
            (round(point[0] + normal[0]), round(point[1] + normal[1]))
            for point in centerline[:-2]
        ]
        if len(highlight) > 1:
            pygame.draw.lines(surface, (255, 183, 207), False, highlight, 1)
        if sticky_tip:
            tip = (round(target[0]), round(target[1]))
            pygame.draw.circle(surface, (113, 37, 74), tip, 7)
            pygame.draw.circle(surface, (255, 127, 170), tip, 5)
            pygame.draw.circle(surface, (255, 224, 235),
                               (tip[0] - 1, tip[1] - 2), 2)

    def _draw_star_tongues(self, surface) -> None:
        targets = [
            pipe for pipe in self.pipes.pipes
            if pipe.star_pulled and not pipe.star_collected
        ]
        targets.sort(key=lambda pipe: math.hypot(
            pipe.star_x - self.bird.x, pipe.star_y - self.bird.y))
        for index, pipe in enumerate(targets):
            self._draw_tongue(
                surface, (pipe.star_x, pipe.star_y),
                9 if index == 0 else 6,
            )

        if self.star_pull_timer > 0:
            pulse = int(22 + 5 * math.sin(self.clock_time * 24))
            range_pulse = int(8 * math.sin(self.clock_time * 18))
            pygame.draw.circle(surface, (255, 226, 115),
                               (int(self.bird.x), int(self.bird.y)), pulse, 2)
            pygame.draw.circle(surface, (255, 127, 170, 120),
                               (int(self.bird.x), int(self.bird.y)),
                               STAR_PULL_RANGE, 2)
            pygame.draw.circle(surface, (183, 255, 183),
                               (int(self.bird.x), int(self.bird.y)),
                               13 + range_pulse, 2)
            if not targets:
                flick = STAR_PULL_RANGE * (0.82 + 0.18 * math.sin(self.clock_time * 24))
                tip = (self.bird.x + flick,
                       self.bird.y + 8 + 14 * math.sin(self.clock_time * 29))
                self._draw_tongue(surface, tip, 8, sticky_tip=False)

    def _draw_fire_breath(self, surface) -> None:
        duration = (DRAGON_BREATH_DURATION
                    if self.dragon_breath_active else FIRE_BREATH_TIME)
        progress = 1.0 - self.fire_breath_timer / duration
        pulse = math.sin(self.clock_time * 31.0)
        if self.dragon_breath_active:
            length = DRAGON_BREATH_RANGE * (0.72 + 0.28 * math.sin(math.pi * progress) ** 0.5)
            width = 20.0 + 8.0 * (0.5 + 0.5 * pulse)
        else:
            length = 58.0 + 24.0 * math.sin(math.pi * progress) + 6.0 * pulse
            width = 8.0 + 3.0 * (0.5 + 0.5 * pulse)
        start_x = self.bird.x + 23.0
        start_y = self.bird.y + 6.0
        x, y = round(start_x), round(start_y)

        pygame.draw.ellipse(
            surface, (190, 63, 35),
            (x - 3, y - 10, round(length * 0.52), 20),
        )

        def flame_points(layer_length: float, layer_width: float,
                         phase_offset: float):
            upper, lower = [], []
            for index in range(9):
                along = index / 8
                envelope = math.sin(math.pi * along) ** 0.72
                wave = math.sin(self.clock_time * 43.0 + along * 8.0
                                + phase_offset) * layer_width * 0.12
                center_y = start_y + wave
                half_width = layer_width * envelope
                point_x = start_x + layer_length * along
                upper.append((round(point_x), round(center_y - half_width)))
                lower.append((round(point_x), round(center_y + half_width)))
            return upper + lower[::-1]

        pygame.draw.polygon(
            surface, (255, 91, 35),
            flame_points(length, width, 0.0),
        )
        pygame.draw.polygon(
            surface, (255, 187, 56),
            flame_points(length * 0.72, width * 0.56, 1.7),
        )
        pygame.draw.polygon(
            surface, (255, 239, 157),
            flame_points(length * 0.40, width * 0.25, 3.1),
        )

    # ------------------------------------------------------------------ desenho
    def _world_visible(self) -> bool:
        """True quando o personagem, os canos e os inimigos aparecem (partida em andamento ou recém-terminada)."""
        state = self.state
        if state in (State.READY, State.PLAYING, State.PAUSED, State.DYING, State.GAME_OVER,
                     State.TURN, State.VICTORY):
            return True
        return state is State.SETTINGS and self.settings_return is State.PAUSED

    def _draw_world(self, canvas) -> None:
        """Cenário e tudo que existe dentro dele (sem interface)."""
        world = self._world_visible()
        self.background.draw(canvas)
        self.pipes.draw(canvas, self.assets, self.clock_time, self.high_contrast)
        if world:
            self.hazards.draw_back(canvas, self.clock_time, self.high_contrast, self.assets.fonts.small)
        self.ground.draw(canvas)
        if not world:
            return
        if self.is_frog:
            self._draw_star_tongues(canvas)
        record = max(self.score, self.highscore.best)
        self._draw_effects_back(canvas)
        if not self.reduce_effects and self.state is not State.READY:
            self.fx.draw(canvas, self.character_index)
        self._draw_ghost_replay(canvas)
        center = (int(self.bird.x), int(self.bird.y))
        if record >= 20:
            pulse = int(25 + 4 * math.sin(self.clock_time * 4.0))
            pygame.draw.circle(canvas, (255, 190, 83), center, 25 + pulse // 4, 1)
            pygame.draw.circle(canvas, (255, 130, 73), center, 31 + pulse // 3, 1)
        if self.is_dragon and (self.dragon_shields > 0 or self.dragon_shield_flash_timer > 0):
            pulse = int(2 * math.sin(self.clock_time * 14))
            radius = BIRD_RADIUS + 11 + pulse
            LIGHT.add_glow(canvas, center, radius + 14, (92, 199, 255), 0.4)
            pygame.draw.circle(canvas, (92, 199, 255), center, radius, 2)
            pygame.draw.circle(canvas, (205, 244, 255), center, radius + 4, 1)
            if self.dragon_shield_flash_timer > 0:
                pygame.draw.circle(canvas, (255, 226, 130), center, radius + 8, 2)
        for particle in self.particles:
            particle.draw(canvas)
        for shuriken in self.ninja_shurikens:
            shuriken.draw(canvas)
        if self.is_bird and self.bird_dash_timer > 0:
            elapsed = BIRD_DASH_DURATION - self.bird_dash_timer
            progress = clamp(elapsed / BIRD_DASH_DURATION, 0.0, 1.0)
            pulse = int(3 * math.sin(progress * math.pi * 8))
            pygame.draw.circle(canvas, (137, 222, 255), center, BIRD_RADIUS + 10 + pulse, 2)
            pygame.draw.circle(canvas, (255, 241, 161), center, BIRD_RADIUS + 5 + pulse, 1)
            for index in range(7):
                offset = (index - 3) * 6
                length = 34 + index * 5
                start = (int(self.bird.x - 20 - length), int(self.bird.y + offset))
                end = (int(self.bird.x - 8), int(self.bird.y + offset - 3))
                pygame.draw.line(canvas, (255, 241, 161) if index % 2 == 0 else (137, 222, 255), start, end, 2)
            for index in range(3):      # rastro luminoso da silhueta (brilho em cache, sem alocar superfícies)
                LIGHT.add_glow(canvas, (self.bird.x - 30 - index * 22, self.bird.y + index * 2), 30,
                               (137, 222, 255), 0.5 - index * 0.13)
        self.bird.draw(canvas)
        self.fx.draw_casts(canvas, self.bird.x, self.bird.y)
        self.hazards.draw_front(canvas, self.high_contrast)
        for ring in self.rings:
            ring.draw(canvas)
        self._draw_effects_front(canvas)
        if record >= 30:
            for i in range(2):
                angle = self.clock_time * 2.5 + i * math.pi
                draw_star(canvas, (self.bird.x + math.cos(angle) * 34, self.bird.y + math.sin(angle) * 26), 3, angle)
        if self.is_dragon and self.fire_breath_timer > 0:
            self._draw_fire_breath(canvas)
        if self.is_dragon:
            for flame in self.breath_particles:
                flame.draw(canvas)

    def draw(self) -> None:
        canvas = self.canvas
        state = self.state
        self._draw_world(canvas)
        if state is State.MENU:
            self._draw_title_menu(canvas)
        elif state is State.SELECT:
            self._draw_select(canvas)
        elif state is State.SETTINGS:
            self._draw_settings(canvas)
        elif state is State.HELP:
            self._draw_help(canvas)
        elif state is State.HUB:
            self._draw_hub(canvas)
        elif state is State.GAME_OVER:
            self._draw_game_over(canvas)
        elif state is State.TURN:
            self._draw_turn(canvas)
        elif state is State.VICTORY:
            self._draw_victory(canvas)
        else:
            self._draw_hud(canvas)
            if state is State.PAUSED:
                self._draw_pause(canvas)
            elif state is State.READY:
                self._draw_ready(canvas)
            elif state is State.PLAYING and self.resume_timer > 0:
                self._draw_countdown(canvas)

        if state is State.PLAYING and self.tutorial_time > 0:
            hint = ("TOQUE OU ESPAÇO PARA VOAR" if self.tutorial_time > 11 else
                    "PASSE NO MEIO: PONTOS EXTRAS" if self.tutorial_time > 6 else
                    "PEGUE ESTRELAS E USE E (OU O BOTÃO)")
            self.text.draw(canvas, hint, self.assets.fonts.body, (WIDTH // 2, GROUND_Y - 40),
                           WHITE, OUTLINE, 3, max_width=WIDTH - 24)
        if state in (State.PLAYING, State.DYING):
            for label, x, y, life in self.popups:
                fade = clamp(life * 3.0, 0.0, 1.0)
                scale = 0.82 + 0.18 * fade
                self.text.draw(canvas, label, self.assets.fonts.body, (x, y), YELLOW,
                               OUTLINE, 3, alpha=int(255 * fade), scale=scale)
        if state not in (State.HUB, State.SETTINGS, State.VICTORY, State.TURN):
            self._draw_buttons(canvas)
        for piece in self.confetti:
            piece.draw(canvas)
        self.toasts.draw(self.ui, canvas)

        # Vinheta (construída uma única vez) dá acabamento cinematográfico.
        if self.vignette_on and not self.reduce_effects:
            canvas.blit(LIGHT.vignette(), (0, 0))

        # Tremor de tela ao bater
        offset = (0, 0)
        if self.shake_timer > 0 and not self.reduce_effects and self.screen_shake_on:
            magnitude = max(1, int(7 * self.shake_timer / SHAKE_TIME))
            offset = (random.randint(-magnitude, magnitude), random.randint(-magnitude, magnitude))
        self.screen.fill((0, 0, 0))
        self.screen.blit(canvas, offset)

        # Clarão branco ao bater
        if self.flash > 0 and not self.reduce_effects:
            self.flash_surface.set_alpha(int(255 * self.flash))
            self.screen.blit(self.flash_surface, (0, 0))
        if self.fade > 0:
            self.dim.set_alpha(int(255 * self.fade))
            self.screen.blit(self.dim, (0, 0))
            self.dim.set_alpha(255)
        self.transition.draw(self.screen)
        pygame.display.flip()

    def _draw_ghost_replay(self, canvas) -> None:
        """Modo Fantasma: mostra por onde passou a sua melhor corrida."""
        if (self.mode_id != "ghost" or self.ghost_sprite is None
                or self.state not in (State.PLAYING, State.DYING)):
            return
        y = self._ghost_replay_y()
        if y is None:
            return
        rect = self.ghost_sprite.get_rect(center=(BIRD_X, int(y)))
        canvas.blit(self.ghost_sprite, rect)
        self.text.draw(canvas, "SEU RECORDE", self.assets.fonts.small, (BIRD_X, int(y) - 34),
                       (200, 225, 255), None, 1, alpha=170)

    def _draw_countdown(self, surface) -> None:
        number = max(1, int(math.ceil(self.resume_timer / (RESUME_COUNTDOWN / 3))))
        fraction = (self.resume_timer * 3.0 / RESUME_COUNTDOWN) % 1.0
        scale = 0.75 + 0.45 * fraction
        self.text.draw(surface, str(number), self.assets.fonts.title,
                       (WIDTH // 2, 270), WHITE, OUTLINE, 4, scale=scale)

    def _draw_ready(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        if not self.tutorial_done:
            panel = pygame.Rect(28, 250, WIDTH - 56, 270)
            rounded_rect(surface, (20, 35, 62, 235), panel, 18)
            rounded_rect(surface, (157, 213, 235), panel, 18, 2)
            text.draw(surface, "COMO JOGAR", fonts.heading, (WIDTH // 2, panel.y + 28),
                      (255, 230, 120), OUTLINE, 2)
            lines = (
                "TOQUE / ESPAÇO  •  PULAR",
                "SEGURE O PULO  •  O PÁSSARO PLANA",
                "PASSE NO MEIO DO CANO  •  PERFEITO = BÔNUS",
                "COLETE ESTRELAS  •  CARREGAM A HABILIDADE",
                "E / BOTÃO ROXO  •  USA A HABILIDADE",
                "POWER-UPS COLORIDOS  •  AJUDAM NO VOO",
            )
            for index, line in enumerate(lines):
                text.draw(surface, line, fonts.small, (WIDTH // 2, panel.y + 66 + index * 24),
                          WHITE, OUTLINE, 2, max_width=panel.width - 24)
            text.draw(surface, "TOQUE / ESPAÇO PARA COMEÇAR", fonts.small, (WIDTH // 2, panel.bottom - 22),
                      (255, 230, 120), OUTLINE, 2)
            return
        panel = pygame.Rect(55, 390, WIDTH - 110, 82)
        rounded_rect(surface, (20, 35, 62, 220), panel, 16)
        rounded_rect(surface, (157, 213, 235), panel, 16, 2)
        title = "PRONTO?"
        if self.mode_id == "duo":
            title = f"JOGADOR {self.duo_turn + 1}"
        text.draw(surface, title, fonts.heading, (WIDTH // 2, 414), (255, 230, 120), OUTLINE, 2)
        if self.ai_enabled:
            ready_hint = "IA PREPARADA"
        elif self.mode_id == "ghost" and self.ghost_replay:
            ready_hint = f"CORRA CONTRA SEU FANTASMA ({self.ghost_replay.get('score', 0)} PTS)"
        elif self.mode_id == "daily":
            ready_hint = "FASE DO DIA  •  TOQUE PARA VOAR"
        elif self.mode_id == "zen":
            ready_hint = "MODO ZEN  •  TOQUE PARA VOAR"
        else:
            ready_hint = ("ESPAÇO, TOQUE OU BOTÃO A PARA VOAR" if self.gamepad.connected
                          else "TOQUE / ESPAÇO PARA VOAR")
        text.draw(surface, ready_hint, fonts.small, (WIDTH // 2, 445),
                  WHITE, OUTLINE, 2, max_width=WIDTH - 70)

    def _draw_medal(self, surface, center: Tuple[int, int], radius: int) -> None:
        medal = medal_for(self.score)
        if medal is None:       # sem medalha: encaixe vazio
            pygame.draw.circle(surface, (196, 186, 132), center, radius)
            pygame.draw.circle(surface, OUTLINE, center, radius, 3)
            return
        _, _, base, light = medal
        pygame.draw.circle(surface, OUTLINE, center, radius)
        pygame.draw.circle(surface, base, center, radius - 3)
        pygame.draw.circle(surface, light, center, radius - 11, 3)
        pygame.draw.circle(surface, light, (center[0] - radius // 3, center[1] - radius // 3), 5)

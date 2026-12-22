# -*- coding: utf-8 -*-
"""Ativação e atualização das habilidades dos personagens."""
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


class PowersMixin:
    def _activate_star_pull(self) -> None:
        if (self.state is not State.PLAYING or not self.is_frog
                or self.resume_timer > 0 or self.star_pull_cooldown > 0):
            return
        self.star_pull_timer = STAR_PULL_DURATION
        self.star_pull_cooldown = STAR_PULL_COOLDOWN * self.progress.cooldown_scale()
        for _ in range(18):
            angle = random.uniform(0.0, math.tau)
            speed = random.uniform(45, 180)
            self.particles.append(Particle(
                self.bird.x + 12,
                self.bird.y + 7,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                random.uniform(0.25, 0.55),
                random.choice(((255, 127, 170), (255, 226, 115), (183, 255, 183))),
                random.uniform(2, 5),
                gravity=-20.0,
            ))
        self.sound.play("star")
        self.popups.append(["LINGUA ESTELAR!", self.bird.x + 45, self.bird.y - 28, 0.8])
        self._boss_strike("frog")
        self._ability_used()

    def _activate_bird_dash(self) -> None:
        if (self.state is not State.PLAYING or not self.is_bird
                or self.resume_timer > 0 or self.bird_dash_charges <= 0
                or self.bird_dash_timer > 0):
            return
        self.bird_dash_charges -= 1
        self.bird_dash_timer = BIRD_DASH_DURATION
        self._dash_hit_boss = False
        self.bird.vy *= 0.35
        if not self.reduce_effects:
            self.shake_timer = max(self.shake_timer, 0.08)
            self.flash = max(self.flash, 0.10)
        for _ in range(10):
            self.particles.append(Particle(
                self.bird.x - random.uniform(8, 24),
                self.bird.y + random.uniform(-16, 16),
                random.uniform(-220, -90),
                random.uniform(-90, 90),
                random.uniform(0.18, 0.38),
                random.choice(((255, 244, 161), (137, 222, 255), (255, 255, 220))),
                random.uniform(2, 4),
                gravity=0.0,
            ))
        self.sound.play("dash")
        self.popups.append(["ULTRA-DASH!", self.bird.x + 45, self.bird.y - 28, 0.8])
        self._ability_used()

    def _activate_dragon_breath(self) -> None:
        if (self.state is not State.PLAYING or not self.is_dragon
                or self.resume_timer > 0 or self.dragon_breath_charges <= 0
                or self.dragon_breath_active):
            return
        self.dragon_breath_charges -= 1
        self.fire_breath_timer = DRAGON_BREATH_DURATION
        self.fire_emit_accum = FIRE_EMIT_INTERVAL
        self.fire_breath_burned = False
        self.dragon_breath_active = True
        self.bird.vy = min(self.bird.vy, FLAP_VELOCITY * 0.55)
        if not self.reduce_effects:
            self.shake_timer = max(self.shake_timer, 0.14)
            self.flash = max(self.flash, 0.16)
        self.sound.play("fire")
        self.popups.append(["SOPRO EXPLOSIVO!", self.bird.x + 60,
                            self.bird.y - 34, 1.0])
        self._breath_hit_boss = False
        self._ability_used()

    def _activate_character_ability(self) -> None:
        if self.is_frog:
            self._activate_star_pull()
        elif self.is_bird:
            self._activate_bird_dash()
        elif self.is_dragon:
            self._activate_dragon_breath()
        else:
            self._activate_generic_ability()

    def _update_fire_breath(self, dt: float) -> None:
        if not self.is_dragon or self.fire_breath_timer <= 0:
            return
        self.fire_breath_timer = max(0.0, self.fire_breath_timer - dt)
        if self.dragon_breath_active:
            self._burn_pipes_in_breath_range()
        self.fire_emit_accum += dt
        while self.fire_emit_accum >= FIRE_EMIT_INTERVAL:
            self.fire_emit_accum -= FIRE_EMIT_INTERVAL
            for _ in range(4):
                self.breath_particles.append(FireParticle(
                    self.bird.x + 25,
                    self.bird.y + random.uniform(1, 9),
                    random.uniform(230, 340),
                    random.uniform(-48, 40),
                    random.uniform(0.24, 0.46),
                    random.uniform(4.0, 8.0),
                ))
        if self.fire_breath_timer <= 0:
            self.dragon_breath_active = False

    def _burn_pipes_in_breath_range(self) -> None:
        flame = pygame.Rect(
            int(self.bird.x + 14),
            int(self.bird.y - 34),
            int(DRAGON_BREATH_RANGE),
            68,
        )
        burned = False
        self._count_bats(self.hazards.kill_in_rect(flame))
        boss = self.hazards.boss
        if (boss is not None and boss.active and not self._breath_hit_boss
                and flame.colliderect(boss.rect())):
            self._breath_hit_boss = True
            boss.hurt(BOSS_DAMAGE_BREATH)
        for pipe in self.pipes.pipes:
            if pipe.broken:
                continue
            if any(flame.colliderect(pygame.Rect(rect)) for rect in pipe.rects()):
                pipe.broken = True
                burned = True
                for _ in range(12):
                    self.particles.append(Particle(
                        pipe.center_x,
                        self.bird.y + random.uniform(-24, 24),
                        random.uniform(-180, 180),
                        random.uniform(-210, 50),
                        random.uniform(0.35, 0.7),
                        random.choice(((255, 104, 45), (255, 183, 70),
                                       (255, 231, 139))),
                        random.uniform(2, 5),
                    ))
        if burned:
            self.fire_breath_burned = True

    def _update_bird_dash(self, dt: float) -> bool:
        if not self.is_bird or self.bird_dash_timer <= 0:
            return False
        elapsed = BIRD_DASH_DURATION - self.bird_dash_timer
        progress = clamp(elapsed / BIRD_DASH_DURATION, 0.0, 1.0)
        if progress < 0.72:
            launch = progress / 0.72
            launch = launch * launch * (3.0 - 2.0 * launch)
            displacement = BIRD_DASH_DISTANCE * launch
        else:
            return_progress = (progress - 0.72) / 0.28
            return_progress = ease_out_cubic(return_progress)
            displacement = BIRD_DASH_DISTANCE * (1.0 - return_progress)
        self.bird.x = BIRD_X + displacement
        self.bird.vy *= max(0.82, 1.0 - dt * 4.0)

        if not self.reduce_effects:
            for _ in range(2):
                self.particles.append(Particle(
                    self.bird.x - random.uniform(12, 38),
                    self.bird.y + random.uniform(-18, 18),
                    random.uniform(-260, -150),
                    random.uniform(-55, 55),
                    random.uniform(0.12, 0.28),
                    random.choice(((255, 235, 120), (118, 210, 250), (255, 255, 235))),
                    random.uniform(1.5, 3.5),
                    gravity=0.0,
                ))
        self.bird_dash_timer = max(0.0, self.bird_dash_timer - dt)
        if self.bird_dash_timer == 0:
            self.bird.x = float(BIRD_X)
        return True

    def _break_dash_obstacles(self, previous_position: Tuple[float, float]) -> None:
        previous_x, previous_y = previous_position
        left = math.floor(min(previous_x, self.bird.x) - BIRD_RADIUS)
        top = math.floor(min(previous_y, self.bird.y) - BIRD_RADIUS)
        right = math.ceil(max(previous_x, self.bird.x) + BIRD_RADIUS)
        bottom = math.ceil(max(previous_y, self.bird.y) + BIRD_RADIUS)
        sweep = pygame.Rect(left, top, max(1, right - left), max(1, bottom - top))
        self._count_bats(self.hazards.kill_in_rect(sweep))
        boss = self.hazards.boss
        if (boss is not None and boss.active and not self._dash_hit_boss
                and sweep.colliderect(boss.rect())):
            self._dash_hit_boss = True
            boss.hurt(BOSS_DAMAGE_DASH)
        broken_pipes = []
        for pipe in self.pipes.pipes:
            if pipe.broken:
                continue
            if any(sweep.colliderect(pygame.Rect(rect)) for rect in pipe.rects()):
                pipe.broken = True
                broken_pipes.append(pipe)

        if not broken_pipes:
            return
        for pipe in broken_pipes:
            impact_x = pipe.center_x
            impact_y = clamp(self.bird.y, 0, GROUND_Y)
            for _ in range(12):
                self.particles.append(Particle(
                    impact_x, impact_y,
                    random.uniform(-190, 190), random.uniform(-210, 80),
                    random.uniform(0.35, 0.65),
                    random.choice(((108, 213, 250), (185, 238, 255), YELLOW)),
                    random.uniform(2, 5),
                ))
        self.sound.play("dash")
        self.popups.append(["OBSTÁCULO QUEBRADO!", self.bird.x + 45,
                            self.bird.y - 28, 0.9])

    def _update_star_pull(self, dt: float) -> None:
        magnet = self.magnet_timer > 0
        if not self.is_frog and not magnet:
            return
        frog_active = self.is_frog and self.star_pull_timer > 0
        skill_active = frog_active or magnet
        pull_range = MAGNET_RANGE if magnet else STAR_PULL_RANGE
        if self.is_frog and self.star_pull_timer > 0:
            self.star_pull_timer = max(0.0, self.star_pull_timer - dt)
        for pipe in self.pipes.pipes:
            if not pipe.has_star or pipe.star_collected:
                continue
            in_view = 0 <= pipe.star_x < WIDTH and 0 <= pipe.star_y < GROUND_Y
            distance_to_frog = math.hypot(
                pipe.star_x - self.bird.x,
                pipe.star_y - self.bird.y,
            )
            if skill_active and in_view and distance_to_frog <= pull_range:
                pipe.star_pulled = True
            if not pipe.star_pulled:
                continue
            dx = self.bird.x - pipe.star_x
            dy = self.bird.y - pipe.star_y
            distance = math.hypot(dx, dy)
            if distance <= BIRD_RADIUS + 8:
                self._collect_star(pipe)
                continue
            travel = min(1.0, STAR_PULL_SPEED * dt / distance)
            pipe.star_x += dx * travel
            pipe.star_y += dy * travel
            if math.hypot(self.bird.x - pipe.star_x, self.bird.y - pipe.star_y) <= BIRD_RADIUS + 8:
                self._collect_star(pipe)

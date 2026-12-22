# -*- coding: utf-8 -*-
"""Pontuação, estrelas, desafios, recordes e fechamento da partida."""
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


class ScoringMixin:
    # ------------------------------------------------------------------ transições
    def save_record(self) -> None:
        """Salva o recorde, inclusive de uma partida abandonada."""
        self.highscore.submit(self.score, self.difficulty_index,
                              self.character_index, self.mode_id)

    def _finish_run(self) -> None:
        """Fecha a partida: recordes, moedas, estatísticas, missões e conquistas (uma vez só)."""
        if self.run_finished:
            return
        self.run_finished = True
        mode = self.mode_id
        self.new_record = self.highscore.submit(
            self.score, self.difficulty_index, self.character_index, mode)
        if mode == "daily":
            if self.progress.submit_daily(self.score):
                self.new_record = True
            self.progress.record("daily_played")
        if mode == "ghost" and self.ghost_samples:
            self.progress.store_ghost(self._ghost_key(), GHOST_TRACK_SEED,
                                      self.score, self.ghost_samples)
        messages = list(self.progress.record("games"))
        self.progress.record_time(self.run_time)
        messages += self.progress.record_score(self.score)
        self.progress.record_combo(self.best_combo_run)
        coins = self.stars_collected * COINS_PER_STAR
        if mode != "zen":
            coins += self.score // COINS_PER_SCORE
            if self.challenge_complete:
                coins += 5
        self.run_coins = coins + self.victory_bonus
        self.progress.add_coins(coins)
        messages += self.progress.refresh()
        self.highscore.save()
        self._notify_all(messages)

    def _update_score(self) -> None:
        """Dá 1 ponto quando o pássaro ultrapassa o centro de um cano."""
        for pipe in self.pipes.pipes:
            if not pipe.scored and pipe.center_x < self.bird.x:
                pipe.scored = True
                self.pipes_cleared += 1
                self._award_score(1)
                self.sound.play("point")
                self._notify_all_quiet(self.progress.record("pipes"))
                center = (pipe.gap_top + pipe.gap_bottom) / 2
                if abs(self.bird.y - center) <= PERFECT_MARGIN:
                    self.combo += 1
                    if not self.reduce_effects:
                        self.fx.burst(self.particles, self.rings, self.bird.x, self.bird.y,
                                      (130, 255, 220), min(20, 8 + self.combo * 2))
                    bonus = min(COMBO_MAX_BONUS, 1 + self.combo // COMBO_STEP)
                    self._award_score(bonus)
                    self.perfects_run += 1
                    self.best_combo_run = max(self.best_combo_run, self.combo)
                    self._notify_all_quiet(self.progress.record("perfect"))
                    label = (f"PERFEITO x{self.combo}  +{bonus}" if self.combo > 1
                             else f"PERFEITO! +{bonus}")
                    self.popups.append([label, self.bird.x + 40, self.bird.y - 35, 0.9])
                else:
                    self.combo = 0
                    clearance = min(self.bird.y - self.radius - pipe.gap_top,
                                    pipe.gap_bottom - self.bird.y - self.radius)
                    if 0 <= clearance <= 7:          # passou raspando
                        self.popups.append(["POR UM TRIZ!", self.bird.x + 40, self.bird.y - 35, 0.8])
                self._advance_challenge("pipes", 1)

    def _award_score(self, points: int, track_score_challenge: bool = True) -> None:
        if self.gold_timer > 0:
            points *= 2                                  # power-up PONTO DUPLO
        self.score += points
        self.score_pop = SCORE_POP_TIME
        if not self.record_announced and 0 < self.record_to_beat < self.score:
            self.record_announced = True             # avisa durante o voo, uma vez
            self.popups.append(["NOVO RECORDE!", self.bird.x + 60, self.bird.y - 65, 1.6])
            self.sound.play("fanfare")
        if track_score_challenge:
            self._advance_challenge("score", self.score)

    def _advance_challenge(self, event: str, amount: int) -> None:
        if self.challenge_complete:
            return
        kind, _, goal, _ = CHALLENGES[self.challenge_index]
        if event != kind:
            return
        if kind == "score":
            self.challenge_progress = min(goal, amount)
        else:
            self.challenge_progress += amount
        if self.challenge_progress >= goal:
            self._complete_challenge()

    def _complete_challenge(self) -> None:
        _, _, _, reward = CHALLENGES[self.challenge_index]
        self.challenge_complete = True
        self.challenge_reward_timer = 2.5
        self._notify_all_quiet(self.progress.record("challenges"))
        self.sound.play("challenge")
        for _ in range(14):
            self.particles.append(Particle(
                self.bird.x, self.bird.y,
                random.uniform(-130, 130), random.uniform(-180, 30),
                random.uniform(0.5, 0.9),
                random.choice(((255, 214, 70), (255, 245, 160), WHITE)),
                random.uniform(2, 5),
            ))
        self._award_score(reward, track_score_challenge=False)

    def _collect_stars(self) -> None:
        for pipe in self.pipes.pipes:
            if not pipe.has_star or pipe.star_collected:
                continue
            dx = pipe.star_x - self.bird.x
            dy = pipe.star_y - self.bird.y
            if dx * dx + dy * dy > (self.radius + 8) ** 2:
                continue
            self._collect_star(pipe)

    def _collect_star(self, pipe: Pipe) -> None:
        pipe.star_collected = True
        if not self.reduce_effects:
            self.fx.burst(self.particles, self.rings, self.bird.x, self.bird.y, (255, 215, 80), 12)
        self.stars_collected += 1
        if self.is_dragon:
            if self.dragon_shields < self.max_charges:
                self.dragon_shield_star_charge += 1
                if self.dragon_shield_star_charge >= DRAGON_SHIELD_STAR_COST:
                    self.dragon_shield_star_charge -= DRAGON_SHIELD_STAR_COST
                    self.dragon_shields = min(
                        self.max_charges, self.dragon_shields + 1)
                    self.sound.play("shield")
                    self.popups.append(["ESCUDO CARREGADO!", self.bird.x,
                                        self.bird.y - 28, 1.0])
            if self.dragon_breath_charges < self.max_charges:
                self.dragon_breath_star_charge += 1
                if self.dragon_breath_star_charge >= DRAGON_BREATH_STAR_COST:
                    self.dragon_breath_star_charge -= DRAGON_BREATH_STAR_COST
                    self.dragon_breath_charges = min(
                        self.max_charges, self.dragon_breath_charges + 1)
                    self.popups.append(["SOPRO EXPLOSIVO PRONTO!", self.bird.x,
                                        self.bird.y - 28, 1.0])
        elif self.is_bird and self.bird_dash_charges < self.max_charges:
            self.bird_dash_star_charge += 1
            if self.bird_dash_star_charge >= BIRD_DASH_STAR_COST:
                self.bird_dash_star_charge -= BIRD_DASH_STAR_COST
                self.bird_dash_charges = min(
                    self.max_charges, self.bird_dash_charges + 1)
                self.sound.play("dash")
                self.popups.append(["DASH PRONTO!", self.bird.x + 45,
                                    self.bird.y - 28, 1.0])
        elif self.uses_generic_charges and self.gen_charges < self.max_charges:
            self.gen_star_charge += 1
            if self.gen_star_charge >= ABILITY_STAR_COST:
                self.gen_star_charge -= ABILITY_STAR_COST
                self.gen_charges = min(self.max_charges, self.gen_charges + 1)
                self.sound.play("dash")
                self.popups.append(["HABILIDADE PRONTA!", self.bird.x + 50,
                                    self.bird.y - 28, 1.0])
        self.sound.play("star")
        for _ in range(8):
            self.particles.append(Particle(
                pipe.star_x, pipe.star_y,
                random.uniform(-90, 90), random.uniform(-120, 20),
                random.uniform(0.3, 0.65),
                random.choice(((255, 214, 70), (255, 245, 160), WHITE)),
                random.uniform(2, 4),
            ))
        self._award_score(self.progress.star_bonus())
        self._advance_challenge("stars", 1)
        self._notify_all_quiet(self.progress.record("stars"))

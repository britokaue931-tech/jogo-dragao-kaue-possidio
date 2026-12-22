# -*- coding: utf-8 -*-
"""Habilidades dos personagens novos, power-ups, golpes, chefe e efeitos visuais.

`AbilityMixin` é herdada pela classe `Game` (em game.py). Ela usa os atributos do
jogo (`self.bird`, `self.pipes`, `self.hazards`, `self.particles`...), por isso não
funciona sozinha: serve só para manter o `game.py` num tamanho legível.
"""
from __future__ import annotations

import colorsys
import math
import random
from typing import List, Tuple

import pygame

from config import *
from entities import NinjaShuriken, Particle, StrikeBeam
from hazards import PowerUp
from lighting import LIGHT
from utils import circle_rect_collision, clamp, ease_out_cubic, lerp

GENERIC_CHARACTERS = ("ghost", "owl", "phoenix", "puffer", "robot")

# Faíscas que saem do ponto em que um golpe acerta o chefe
STRIKE_SPARKS = ((255, 231, 139), WHITE, (255, 170, 90))

# Timers de efeitos que apenas contam para zero a cada quadro.
EFFECT_TIMERS = ("magnet_timer", "mini_timer", "slow_timer", "gold_timer",
                 "ghost_phase_timer", "owl_vision_timer", "puffer_mini_timer",
                 "robot_slow_timer", "invuln_timer", "pulse_timer", "ninja_cooldown",
                 "freeze_timer")


class AbilityMixin:
    # ------------------------------------------------------------------ identidade
    def _is(self, character_id: str) -> bool:
        return CHARACTER_IDS[self.character_index] == character_id

    @property
    def is_ghost(self) -> bool:
        return self._is("ghost")

    @property
    def is_owl(self) -> bool:
        return self._is("owl")

    @property
    def is_phoenix(self) -> bool:
        return self._is("phoenix")

    @property
    def is_puffer(self) -> bool:
        return self._is("puffer")

    @property
    def is_ninja(self) -> bool:
        return self._is("ninja")

    @property
    def is_robot(self) -> bool:
        return self._is("robot")

    @property
    def uses_generic_charges(self) -> bool:
        """Personagens cuja habilidade gasta cargas ganhas com estrelas."""
        return CHARACTER_IDS[self.character_index] in GENERIC_CHARACTERS

    # ------------------------------------------------------------------ valores derivados
    @property
    def max_charges(self) -> int:
        return self.progress.max_charges()

    @property
    def radius(self) -> float:
        """Raio da hitbox neste instante (encolhe com mini/Baiacu)."""
        radius = float(BIRD_RADIUS)
        if self.mini_timer > 0:
            radius = min(radius, MINI_RADIUS)
        if self.puffer_mini_timer > 0:
            radius = min(radius, PUFFER_MINI_RADIUS)
        if self.is_ghost:
            radius -= 1.0
        return radius

    @property
    def world_scale(self) -> float:
        """Fator de velocidade do mundo (relógio e câmera lenta do Robô)."""
        if self.freeze_timer > 0:
            return 0.0
        scale = 1.0
        if self.slow_timer > 0:
            scale = min(scale, SLOW_FACTOR)
        if self.robot_slow_timer > 0:
            scale = min(scale, ROBOT_SLOW_FACTOR)
        return scale

    # ------------------------------------------------------------------ estado da partida
    def _reset_ability_state(self) -> None:
        """Zera tudo que pertence a uma única partida (chamado em `_reset_run`)."""
        for name in EFFECT_TIMERS:
            setattr(self, name, 0.0)
        self.hearts = 0
        self.gen_charges = 0
        self.gen_star_charge = 0
        self.phoenix_revive = True
        self.frog_bubbles = FROG_BUBBLE_ABSORBS
        self.glide_stamina = BIRD_GLIDE_TIME
        self.trail_timer = 0.0
        self.pulse_origin = (0.0, 0.0)
        self.pulse_style = "solar"      # "solar" (Fênix) ou "spike" (espinhos do Baiacu)
        self.victory_given = False
        self.victory_bonus = 0
        self.powerups_run = 0
        self.abilities_run = 0
        self.bats_run = 0
        self.bosses_run = 0
        self.perfects_run = 0
        self.best_combo_run = 0
        self._breath_hit_boss = False
        self._dash_hit_boss = False
        self.beams: List[list] = []     # [retângulo, cor, tempo restante] dos golpes em linha
        self.bird.scale = 1.0
        self.bird.alpha = 255

    def _apply_start_charges(self) -> None:
        """Upgrade ENERGIA INICIAL: começa a partida com cargas prontas."""
        start = min(self.progress.start_charges(), self.max_charges)
        if start <= 0:
            return
        if self.is_dragon:
            self.dragon_shields = start
            self.dragon_breath_charges = start
        elif self.is_bird:
            self.bird_dash_charges = start
        elif self.uses_generic_charges:
            self.gen_charges = start
        elif self.is_frog:
            self.star_pull_cooldown = 0.0

    def _notify(self, text: str, seconds: float = 2.8) -> None:
        """Aviso (toast) no topo da tela: missões, conquistas, desbloqueios."""
        if text.startswith("CONQUISTA"):
            kind = "achievement"
        elif text.startswith("MISSÃO"):
            kind = "mission"
        elif "DESBLOQUEADO" in text:
            kind = "unlock"
        elif text.startswith("CHEFE"):
            kind = "boss"
        else:
            kind = "info"
        self.toasts.push(text, kind, seconds)

    def _notify_all(self, messages: List[str]) -> None:
        for message in messages:
            self._notify(message)
            self.sound.play("fanfare")

    def _burst(self, x: float, y: float, colors, count: int = 12, speed: float = 190.0,
               life: Tuple[float, float] = (0.35, 0.7), size: Tuple[float, float] = (2, 5),
               gravity: float = 900.0) -> None:
        if self.reduce_effects:
            count = max(2, count // 3)
        for _ in range(count):
            self.particles.append(Particle(
                x, y, random.uniform(-speed, speed), random.uniform(-speed * 1.1, speed * 0.4),
                random.uniform(*life), random.choice(colors), random.uniform(*size),
                gravity=gravity))

    def _ability_used(self) -> None:
        if not self.reduce_effects:
            self.fx.cast(9 if self.is_dragon and self.freeze_timer > 0 else self.character_index)
        self.abilities_run += 1
        self._notify_all_quiet(self.progress.record("abilities"))

    def _notify_all_quiet(self, messages: List[str]) -> None:
        for message in messages:
            self._notify(message)

    # ------------------------------------------------------------------ atualização
    def _tick_effects(self, dt: float) -> None:
        for name in EFFECT_TIMERS:
            value = getattr(self, name)
            if value > 0:
                setattr(self, name, max(0.0, value - dt))
        target_scale = self.radius / BIRD_RADIUS
        self.bird.scale += (target_scale - self.bird.scale) * min(1.0, 14.0 * dt)
        if self.ghost_phase_timer > 0:
            self.bird.alpha = 120
        elif self.invuln_timer > 0:
            self.bird.alpha = 110 if int(self.clock_time * 18) % 2 else 255
        else:
            self.bird.alpha = 255

    def _emit_trail(self, dt: float) -> None:
        """Rastro cosmético escolhido na loja."""
        if self.trail == "NENHUM" or self.reduce_effects:
            return
        self.trail_timer -= dt
        if self.trail_timer > 0:
            return
        self.trail_timer = 0.035
        x, y = self.bird.x - 16, self.bird.y + random.uniform(-3, 6)
        if self.trail == "ARCO-ÍRIS":
            r, g, b = colorsys.hsv_to_rgb((self.clock_time * 0.9) % 1.0, 0.75, 1.0)
            particle = Particle(x, y, -60, random.uniform(-10, 10), 0.55,
                                (int(r * 255), int(g * 255), int(b * 255)), 4.5, gravity=0.0)
        elif self.trail == "FOGO":
            particle = Particle(x, y, -random.uniform(40, 90), random.uniform(-30, 10), 0.45,
                                random.choice(((255, 120, 50), (255, 190, 70), (255, 230, 130))),
                                random.uniform(3, 5.5), gravity=-80.0)
        elif self.trail == "ESTRELAS":
            particle = Particle(x, y, -random.uniform(30, 80), random.uniform(-25, 25), 0.6,
                                random.choice(((255, 224, 96), (255, 250, 200))),
                                random.uniform(2, 3.5), gravity=0.0)
        else:                                   # BOLHAS
            particle = Particle(x, y, -random.uniform(20, 50), random.uniform(-10, 10), 0.8,
                                (190, 236, 255), random.uniform(3, 6), gravity=-70.0)
        self.particles.append(particle)

    def _radial_burst(self, x: float, y: float, colors, count: int, speed: float,
                      life: Tuple[float, float], size: Tuple[float, float], gravity: float = 0.0) -> None:
        """Partículas que saem em todas as direções (anel de faíscas)."""
        if self.reduce_effects:
            count = max(3, count // 3)
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            push = random.uniform(0.6, 1.0) * speed
            self.particles.append(Particle(
                x, y, math.cos(angle) * push, math.sin(angle) * push,
                random.uniform(*life), random.choice(colors), random.uniform(*size), gravity=gravity))

    def _emit_phase_wisps(self, dt: float) -> None:
        """Na fase do Fantasma, solta fiapos de névoa ao redor do corpo."""
        if self.ghost_phase_timer <= 0 or self.reduce_effects:
            return
        if random.random() > dt * 30.0:
            return
        self.particles.append(Particle(
            self.bird.x + random.uniform(-14, 14), self.bird.y + random.uniform(-14, 14),
            random.uniform(-30, 30), random.uniform(-40, -10), random.uniform(0.4, 0.7),
            random.choice(((190, 220, 255), (230, 240, 255))), random.uniform(2.5, 4.0), gravity=-30.0))

    # ------------------------------------------------------------------ habilidades novas
    def _activate_generic_ability(self) -> None:
        """Ativa a habilidade do Fantasma, Coruja, Fênix, Baiacu, Gato Ninja ou Robô."""
        if self.state is not State.PLAYING or self.resume_timer > 0:
            return
        if self.is_ninja:
            self._activate_ninja()
            return
        if self.gen_charges <= 0:
            return
        x, y = self.bird.x, self.bird.y
        if self.is_ghost and self.ghost_phase_timer <= 0:
            self.ghost_phase_timer = GHOST_PHASE_DURATION
            self.sound.play("phase")
            self._popup("ATRAVESSANDO!", x + 50, y - 30)
            self._burst(x, y, ((220, 235, 255), WHITE, (180, 200, 245)), 14, 140, gravity=-30.0)
            self._boss_strike("ghost")
        elif self.is_owl and self.owl_vision_timer <= 0:
            self.owl_vision_timer = OWL_VISION_DURATION
            self.sound.play("vision")
            self._popup("VISÃO NOTURNA!", x + 55, y - 30)
            self._burst(x, y, ((255, 224, 96), (255, 250, 190)), 12, 120, gravity=-20.0)
            self._boss_strike("owl")
        elif self.is_phoenix and self.pulse_timer <= 0:
            self._trigger_pulse(PHOENIX_PULSE_RADIUS)
            self._popup("PULSO SOLAR!", x + 55, y - 30)
        elif self.is_puffer and self.puffer_mini_timer <= 0:
            self.puffer_mini_timer = PUFFER_MINI_DURATION
            self.sound.play("slow")
            self._popup("MODO MINI!", x + 45, y - 30)
            self._burst(x, y, ((150, 228, 240), WHITE), 14, 140, gravity=-30.0)
            self._trigger_pulse(PUFFER_SPIKE_RADIUS, style="spike")
        elif self.is_robot and self.robot_slow_timer <= 0:
            self.robot_slow_timer = ROBOT_SLOW_DURATION
            self.sound.play("slow")
            self._popup("CÂMERA LENTA!", x + 55, y - 30)
            self._boss_strike("robot")
        else:
            return
        self.gen_charges -= 1
        self._ability_used()

    def _activate_dragon_freeze(self) -> None:
        """Ultimate do Dragão (tecla Q): gasta 2 cargas de sopro e congela o mundo."""
        if (self.state is not State.PLAYING or not self.is_dragon or self.resume_timer > 0
                or self.freeze_timer > 0 or self.dragon_breath_active
                or self.dragon_breath_charges < DRAGON_FREEZE_COST):
            return
        self.dragon_breath_charges -= DRAGON_FREEZE_COST
        self.freeze_timer = DRAGON_FREEZE_DURATION
        self._hurt_boss(BOSS_DAMAGE_FREEZE)
        self.sound.play("slow")
        self._popup("SOPRO GÉLIDO!", self.bird.x + 55, self.bird.y - 30, 1.2)
        self._burst(self.bird.x + 20, self.bird.y, ((190, 235, 255), WHITE, (140, 205, 250)),
                    26, 260, (0.5, 1.0), (2, 5), gravity=40.0)
        self._spawn_ring(self.bird.x, self.bird.y, 230, (190, 235, 255), 0.6, 6)
        self._radial_burst(self.bird.x, self.bird.y, ((190, 235, 255), WHITE, (140, 205, 250)),
                           22, 300, (0.5, 0.9), (2, 5), gravity=60.0)
        if not self.reduce_effects:
            self.flash = max(self.flash, 0.3)
        self._ability_used()

    def _activate_ninja(self) -> None:
        if self.ninja_cooldown > 0:
            return
        smoke = ((70, 74, 100), (120, 126, 160), (226, 62, 74))
        self._burst(self.bird.x + 18, self.bird.y, smoke, 10, 100, gravity=-10.0)
        self.ninja_shurikens.append(NinjaShuriken(self.bird.x + 24, self.bird.y))
        self.ninja_cooldown = NINJA_COOLDOWN * self.progress.cooldown_scale()
        self.sound.play("fire")
        self._popup("SHURIKEN!", self.bird.x + 55, self.bird.y - 30)
        self._ability_used()

    def _emit_shuriken_trail(self, shuriken: NinjaShuriken, dt: float) -> None:
        """Rastro de faíscas atrás do shuriken em voo."""
        if self.reduce_effects or len(self.particles) > self.particle_cap:
            return
        if random.random() > dt * 50.0:
            return
        self.particles.append(Particle(
            shuriken.x - 10, shuriken.y + random.uniform(-4, 4),
            -random.uniform(40, 80), random.uniform(-12, 12), random.uniform(0.18, 0.3),
            random.choice(((226, 62, 74), (210, 216, 232))), random.uniform(2.0, 3.2), gravity=0.0))

    def _update_ninja_shurikens(self, dt: float) -> None:
        if not self.ninja_shurikens:
            return
        for shuriken in self.ninja_shurikens:
            shuriken.update(dt)
            if shuriken.dead:
                continue
            self._emit_shuriken_trail(shuriken, dt)

            for pipe in self.pipes.pipes:
                if pipe.broken:
                    continue
                if any(circle_rect_collision(shuriken.x, shuriken.y, SHURIKEN_RADIUS, rect)
                       for rect in pipe.rects()):
                    pipe.broken = True
                    shuriken.dead = True
                    self._burst(shuriken.x, shuriken.y,
                                ((226, 62, 74), (210, 216, 232), WHITE),
                                12, 150)
                    self._popup("CANO QUEBRADO!", shuriken.x + 20, shuriken.y - 30)
                    break
            if shuriken.dead:
                continue

            killed = self.hazards.kill_in_radius(
                shuriken.x, shuriken.y, SHURIKEN_RADIUS)
            if killed > 0:
                self._count_bats(killed)

            for blade in self.hazards.blades:
                if blade.hits(shuriken.x, shuriken.y, SHURIKEN_RADIUS):
                    blade.x = -100.0
                    shuriken.dead = True
                    self._burst(shuriken.x, shuriken.y,
                                ((210, 216, 232), (226, 62, 74), WHITE),
                                8, 130)
                    break
            if shuriken.dead:
                continue

            boss = self.hazards.boss
            if (boss is not None and boss.active
                    and circle_rect_collision(shuriken.x, shuriken.y, SHURIKEN_RADIUS,
                                              tuple(boss.rect()))):
                shuriken.dead = True
                self._hurt_boss(SHURIKEN_BOSS_DAMAGE)
                self._popup("ACERTOU! -22%", shuriken.x + 20, shuriken.y - 30)
        self.ninja_shurikens = [shuriken for shuriken in self.ninja_shurikens
                                if not shuriken.dead]

    def _popup(self, text: str, x: float, y: float, life: float = 0.9) -> None:
        self.popups.append([text, x, y, life])

    def _trigger_pulse(self, radius: float, boss_damage: float = BOSS_DAMAGE_PULSE,
                       style: str = "solar") -> None:
        """Onda de choque: quebra canos próximos, elimina inimigos e fere o chefe."""
        cx, cy = self.bird.x, self.bird.y
        broken = 0
        for pipe in self.pipes.pipes:
            if pipe.broken:
                continue
            if any(circle_rect_collision(cx, cy, radius, rect) for rect in pipe.rects()):
                pipe.broken = True
                broken += 1
                self._burst(pipe.center_x, clamp(cy, 40, GROUND_Y - 40),
                            ((255, 104, 45), (255, 183, 70), (255, 231, 139)), 10, 170)
        self._count_bats(self.hazards.kill_in_radius(cx, cy, radius))
        boss = self.hazards.boss
        if boss is not None and boss.active:
            if math.hypot(boss.x - cx, boss.y - cy) <= radius + 50:
                self._hurt_boss(boss_damage)
        self.pulse_timer = PHOENIX_PULSE_TIME
        self.pulse_origin = (cx, cy)
        self.pulse_style = style
        if style == "spike":
            sparks = ((150, 228, 240), WHITE, (120, 200, 230))
        else:
            sparks = ((255, 190, 90), (255, 231, 139), WHITE)
        self._radial_burst(cx, cy, sparks, 18, 260, (0.3, 0.5), (2, 4))
        self._spawn_ring(cx, cy, radius, (255, 190, 90), 0.55, 6)
        self._impact(0.05)
        if not self.reduce_effects:
            self.shake_timer = max(self.shake_timer, 0.16)
            self.flash = max(self.flash, 0.22)
        self.sound.play("pulse")

    def _boss_strike(self, character_id: str) -> None:
        """Golpe em linha reta à frente do personagem: destrói inimigos no caminho e fere o chefe."""
        lane_x, lane_y = self.bird.x + 12, self.bird.y
        lane = pygame.Rect(int(lane_x), int(lane_y - BOSS_STRIKE_HALF_HEIGHT),
                           int(BOSS_STRIKE_RANGE), int(BOSS_STRIKE_HALF_HEIGHT * 2))
        self._count_bats(self.hazards.kill_in_rect(lane))
        boss = self.hazards.boss
        if boss is not None and boss.active and lane.colliderect(boss.rect()):
            self._hurt_boss(BOSS_DAMAGE_STRIKE)
            self._popup("ACERTOU O CHEFE!", self.bird.x + 60, self.bird.y - 34)
            self._radial_burst(boss.rect().left, lane_y, STRIKE_SPARKS, 14, 230, (0.25, 0.45), (2, 4))
        self.beams.append(StrikeBeam(character_id, lane_x, lane_y, BOSS_STRIKE_RANGE,
                                     BOSS_STRIKE_HALF_HEIGHT, BOSS_BEAM_TIME))

    def _tick_beams(self, dt: float) -> None:
        self.beams = [beam for beam in self.beams if beam.update(dt)]

    def _count_bats(self, killed: int) -> None:
        if killed <= 0:
            return
        self.bats_run += killed
        self._award_score(2 * killed)
        self._notify_all_quiet(self.progress.record("bats", killed))
        self._popup(f"INIMIGO! +{2 * killed}", self.bird.x + 50, self.bird.y - 40)
        self.sound.play("bat")

    # ------------------------------------------------------------------ power-ups
    def _collect_power_ups(self) -> None:
        powerup = self.hazards.collect_powerup(self.bird.x, self.bird.y, self.radius + 2)
        if powerup is not None:
            self._collect_powerup(powerup)

    def _collect_powerup(self, powerup: PowerUp) -> None:
        name, duration, color = POWERUP_INFO[powerup.kind]
        if powerup.kind == "heart":
            self.hearts = min(MAX_HEARTS, self.hearts + 1)
            self.sound.play("heart")
        else:
            timer = {"magnet": "magnet_timer", "mini": "mini_timer",
                     "slow": "slow_timer", "gold": "gold_timer"}[powerup.kind]
            setattr(self, timer, duration)
            self.sound.play("powerup")
        self._burst(powerup.x, powerup.y, (color, WHITE, (255, 245, 180)), 12, 150, gravity=200.0)
        self._spawn_ring(powerup.x, powerup.y, 46, color, 0.4, 4)
        self._popup(name + "!", self.bird.x + 45, self.bird.y - 32, 1.0)
        self.powerups_run += 1
        self._notify_all_quiet(self.progress.record("powerups"))

    # ------------------------------------------------------------------ golpes
    def _handle_hit(self, cause: str, source) -> bool:
        """Decide o que acontece num golpe. Devolve True se a partida continua."""
        if self.invuln_timer > 0:
            if cause == "ground":                   # protegido, mas nunca atravessa o chão
                self.bird.y = float(GROUND_Y - self.radius - 1)
                self.bird.vy = min(self.bird.vy, FLAP_VELOCITY * 0.6)
            return True
        if self.mode_id == "zen":
            self._absorb_hit(cause, source, "TUDO BEM!", quiet=True)
            return True
        if self.is_dragon and self.dragon_shields > 0:
            self.dragon_shields -= 1
            self.dragon_shield_flash_timer = DRAGON_SHIELD_FLASH_TIME
            self._absorb_hit(cause, source, "ESCUDO ABSORVEU O IMPACTO!")
            return True
        if self.hearts > 0:
            self.hearts -= 1
            self._absorb_hit(cause, source, "CORAÇÃO PROTEGEU!")
            return True
        if cause == "ground" and self.is_frog and self.frog_bubbles > 0:
            self.frog_bubbles -= 1
            self._absorb_hit(cause, source, "BOLHA DE LAGOA!")
            return True
        if self.is_phoenix and self.phoenix_revive:
            self.phoenix_revive = False
            self._phoenix_rebirth(cause, source)
            return True
        self.die(cause)
        return False

    def _absorb_hit(self, cause: str, source, label: str, quiet: bool = False) -> None:
        """O personagem sobrevive: some com o que o atingiu e ganha proteção curta."""
        self.invuln_timer = HIT_INVULN_TIME
        if not self.reduce_effects and not quiet:
            self.shake_timer = max(self.shake_timer, 0.16)
            self.flash = max(self.flash, 0.28)
        if cause == "ground":
            self.bird.y = float(GROUND_Y - self.radius - 1)
            self.bird.vy = FLAP_VELOCITY * 0.8
        elif cause == "pipe":
            if source is not None:
                source.broken = True
            self.bird.vy = min(self.bird.vy, FLAP_VELOCITY * 0.7)
        elif cause == "boss":
            self.bird.vy = min(self.bird.vy, FLAP_VELOCITY * 0.7)
        else:                                       # morcego, hélice, raio, lava, bola de fogo
            if source is not None:
                if hasattr(source, "dead"):
                    source.dead = True
                else:
                    source.x = -999.0
            self.bird.vy = min(self.bird.vy, FLAP_VELOCITY * 0.5)
        self.sound.play("shield")
        self._burst(self.bird.x, self.bird.y, ((117, 220, 255), (194, 242, 255), YELLOW, WHITE), 16)
        self._spawn_ring(self.bird.x, self.bird.y, 70, (150, 226, 255), 0.45, 5)
        self._impact()
        self._popup(label, self.bird.x, self.bird.y - 34)

    def _phoenix_rebirth(self, cause: str, source) -> None:
        """A Fênix renasce das cinzas uma vez por partida e queima tudo em volta."""
        self.invuln_timer = PHOENIX_REVIVE_INVULN
        if cause == "ground":
            self.bird.y = float(GROUND_Y - self.radius - 40)
        self.bird.vy = FLAP_VELOCITY * 0.9
        self._trigger_pulse(PHOENIX_PULSE_RADIUS * 0.85)
        if cause == "pipe" and source is not None:
            source.broken = True
        elif source is not None and cause not in ("ground",):
            if hasattr(source, "dead"):
                source.dead = True
        self.sound.play("revive")
        self._burst(self.bird.x, self.bird.y, ((255, 104, 45), (255, 183, 70), (255, 231, 139)), 26, 240)
        self._popup("RENASCEU!", self.bird.x + 20, self.bird.y - 40, 1.3)

    # ------------------------------------------------------------------ chefe
    def _update_boss_flow(self) -> None:
        hazards = self.hazards
        if hazards.boss_due(self.score):
            self.pipes.paused = True
            hazards.start_boss()
            self._notify("CHEFE APARECEU! SOBREVIVA!", 2.4)
            self.sound.play("boss")
            if not self.reduce_effects:
                self.shake_timer = max(self.shake_timer, 0.4)
        elif hazards.boss is not None and hazards.boss.defeated:
            self._defeat_boss()

    def _defeat_boss(self) -> None:
        boss = self.hazards.boss
        if boss is not None:
            self._spawn_ring(boss.x, boss.y, 150, (255, 210, 120), 0.7, 8)
            self._spawn_confetti(boss.x, boss.y, 26, 0.8)
            self._burst(boss.x, boss.y, ((255, 104, 45), (255, 183, 70), (255, 231, 139), WHITE),
                        40, 280, (0.5, 1.1), (3, 8))
            self.hazards.powerups.append(PowerUp(WIDTH - 40, clamp(self.bird.y, 100, GROUND_Y - 100),
                                                 "heart"))
        self.hazards.clear_boss()
        self.pipes.paused = False
        self._award_score(BOSS_REWARD)
        self.bosses_run += 1
        self._notify_all_quiet(self.progress.record("bosses"))
        self._notify(f"CHEFE DERROTADO! +{BOSS_REWARD}", 2.4)
        self.sound.play("fanfare")
        if not self.reduce_effects:
            self.flash = max(self.flash, 0.5)
        # Campanha: derrotar o último chefe do modo Aventura leva à tela de VITÓRIA
        if (self.mode_id == "adventure" and not self.victory_given
                and self.bosses_run >= BOSS_TIERS):
            self._enter_victory()

    def _hurt_boss(self, fraction: float) -> None:
        boss = self.hazards.boss
        if boss is not None and boss.active:
            boss.hurt(fraction)
            self._spawn_ring(boss.x - 30, boss.y, 60, (255, 240, 200), 0.35, 4)
            self._impact(0.045)

    # ------------------------------------------------------------------ desenho de efeitos
    def _draw_effects_back(self, canvas) -> None:
        """Efeitos desenhados atrás do personagem."""
        bx, by = int(self.bird.x), int(self.bird.y)
        if self.owl_vision_timer > 0:
            self._draw_owl_vision(canvas)
            self._draw_owl_eye(canvas, bx, by)
        if self.magnet_timer > 0:
            pulse = 2 * math.sin(self.clock_time * 9)
            pygame.draw.circle(canvas, (235, 90, 90), (bx, by), int(self.radius + 14 + pulse), 2)
            pygame.draw.circle(canvas, WHITE, (bx, by), int(self.radius + 19 + pulse), 1)
        if self.gold_timer > 0:
            pygame.draw.circle(canvas, (255, 214, 70), (bx, by), int(self.radius + 9), 2)
        if self.ghost_phase_timer > 0:
            LIGHT.add_glow(canvas, (bx, by), 30, (190, 220, 255), 0.45 + 0.1 * math.sin(self.clock_time * 10))
        if self.puffer_mini_timer > 0:
            self._draw_puffer_bubble(canvas, bx, by)
        if self.robot_slow_timer > 0:
            self._draw_robot_clock(canvas, bx, by)
        if self.pulse_timer > 0:
            self._draw_pulse(canvas)

    def _draw_pulse(self, canvas) -> None:
        """Onda de choque: a Fênix solta um anel de fogo duplo; o Baiacu, uma onda de espinhos."""
        progress = 1.0 - self.pulse_timer / PHOENIX_PULSE_TIME
        ox, oy = (int(v) for v in self.pulse_origin)
        if self.pulse_style == "spike":
            self._draw_spike_pulse(canvas, ox, oy, progress)
            return
        radius = int(PHOENIX_PULSE_RADIUS * ease_out_cubic(progress))
        ring = pygame.Surface((radius * 2 + 12, radius * 2 + 12), pygame.SRCALPHA)
        alpha = int(200 * (1.0 - progress))
        center = (radius + 6, radius + 6)
        pygame.draw.circle(ring, (255, 150, 60, alpha // 3), center, radius)
        pygame.draw.circle(ring, (255, 214, 90, alpha), center, radius, 5)
        pygame.draw.circle(ring, (255, 120, 50, alpha), center, max(1, radius - 8), 2)
        trail = progress - 0.14                         # segunda onda, um pouco atrasada e mais fina
        if trail > 0:
            trail_radius = int(PHOENIX_PULSE_RADIUS * ease_out_cubic(trail))
            pygame.draw.circle(ring, (255, 250, 220, alpha), center, trail_radius, 2)
        canvas.blit(ring, (ox - radius - 6, oy - radius - 6))
        LIGHT.add_glow(canvas, (ox, oy), int(radius * 0.5) + 8, (255, 160, 70), 0.9 * (1.0 - progress))

    def _draw_spike_pulse(self, canvas, ox: int, oy: int, progress: float) -> None:
        """Espinhos que se espalham a partir do Baiacu e encolhem ao sumir."""
        radius = PUFFER_SPIKE_RADIUS * ease_out_cubic(progress)
        fade = 1.0 - progress
        count = 14
        spin = progress * 1.2
        for index in range(count):
            angle = spin + index * math.tau / count
            base = radius * 0.7
            length = 16.0 + 14.0 * fade
            tip = (ox + math.cos(angle) * (base + length), oy + math.sin(angle) * (base + length))
            side = (-math.sin(angle) * 5, math.cos(angle) * 5)
            points = [
                (round(ox + math.cos(angle) * base + side[0]), round(oy + math.sin(angle) * base + side[1])),
                (round(tip[0]), round(tip[1])),
                (round(ox + math.cos(angle) * base - side[0]), round(oy + math.sin(angle) * base - side[1])),
            ]
            pygame.draw.polygon(canvas, (150, 228, 240), points)
            pygame.draw.polygon(canvas, (40, 90, 120), points, 1)
        pygame.draw.circle(canvas, (150, 228, 240), (ox, oy), int(radius), max(1, int(4 * fade)))

    def _draw_puffer_bubble(self, canvas, bx: int, by: int) -> None:
        """Bolha protetora do modo mini do Baiacu."""
        radius = int(self.radius + 12)
        LIGHT.add_glow(canvas, (bx, by), radius + 8, (150, 228, 240), 0.35)
        pygame.draw.circle(canvas, (150, 228, 240), (bx, by), radius, 2)
        rect = pygame.Rect(bx - radius + 3, by - radius + 3, (radius - 3) * 2, (radius - 3) * 2)
        pygame.draw.arc(canvas, WHITE, rect, 2.2, 3.0, 2)

    def _draw_robot_clock(self, canvas, bx: int, by: int) -> None:
        """Relógio em volta do Robô: o arco mostra quanto tempo de câmera lenta resta."""
        center = (bx, by)
        LIGHT.add_glow(canvas, center, 44, (120, 220, 255), 0.4)
        for index in range(12):
            angle = index * math.tau / 12 + self.clock_time * 0.9
            outer = 42 if index % 3 == 0 else 38
            start = (bx + math.cos(angle) * 33, by + math.sin(angle) * 33)
            end = (bx + math.cos(angle) * outer, by + math.sin(angle) * outer)
            pygame.draw.line(canvas, (170, 235, 255), start, end, 3)
        fraction = clamp(self.robot_slow_timer / ROBOT_SLOW_DURATION, 0.0, 1.0)
        rect = pygame.Rect(bx - 30, by - 30, 60, 60)
        pygame.draw.arc(canvas, (255, 255, 255), rect, -math.pi / 2,
                        -math.pi / 2 + math.tau * fraction, 4)

    def _draw_owl_eye(self, canvas, bx: int, by: int) -> None:
        """Olho dourado girando em volta da Coruja enquanto ela enxerga."""
        radius = int(self.radius + 16)
        fade = clamp(self.owl_vision_timer / 0.6, 0.0, 1.0)
        LIGHT.add_glow(canvas, (bx, by), radius + 10, (255, 214, 90), 0.4 * fade)
        rect = pygame.Rect(bx - radius, by - radius, radius * 2, radius * 2)
        for index in range(3):
            start = self.clock_time * 3.0 + index * math.tau / 3
            pygame.draw.arc(canvas, (255, 214, 90), rect, start, start + 1.1, 2)

    def _draw_owl_vision(self, canvas) -> None:
        """Mostra a rota ideal pelas próximas aberturas (usa o centro de cada passagem)."""
        upcoming = [p for p in self.pipes.pipes
                    if not p.broken and p.center_x >= self.bird.x - 20][:3]
        if not upcoming:
            return
        fade = clamp(self.owl_vision_timer / 0.6, 0.0, 1.0)
        points = [(self.bird.x, self.bird.y)] + [(p.center_x, p.center_y) for p in upcoming]
        for pipe in upcoming:
            glow = pygame.Surface((PIPE_CAP_WIDTH, int(pipe.gap_bottom - pipe.gap_top)), pygame.SRCALPHA)
            glow.fill((255, 230, 120, int(55 * fade)))
            canvas.blit(glow, (int(pipe.x), int(pipe.gap_top)))
        flow = self.clock_time * 14.0                   # os pontos da rota "correm" em direção à próxima abertura
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            steps = max(2, int(abs(x1 - x0) // 14))
            for i in range(steps):
                t = i / steps
                eased = t * t * (3.0 - 2.0 * t)
                x, y = lerp(x0, x1, t), lerp(y0, y1, eased)
                moving = (i - flow) % 4 < 1
                pygame.draw.circle(canvas, WHITE if moving else (255, 238, 150),
                                   (int(x), int(y)), 4 if moving else 2)
        for x, y in points[1:]:
            pulse = 9 + 2 * math.sin(self.clock_time * 6.0)
            LIGHT.add_glow(canvas, (x, y), 24, (255, 214, 90), 0.6 * fade)
            pygame.draw.circle(canvas, (255, 214, 90), (int(x), int(y)), int(pulse), 2)
            pygame.draw.circle(canvas, WHITE, (int(x), int(y)), 3)

    def _draw_effects_front(self, canvas) -> None:
        """Golpes em linha reta e efeitos de tela cheia (tinta azulada na câmera lenta)."""
        for beam in self.beams:
            beam.draw(canvas, self.clock_time)
        if self.freeze_timer > 0 and not self.reduce_effects:
            canvas.blit(self.ice_surface, (0, 0))
        elif self.world_scale < 1.0 and not self.reduce_effects:
            canvas.blit(self.tint_surface, (0, 0))

    def _active_effects(self):
        """Lista (rótulo, tempo restante, duração total, cor) dos efeitos ligados."""
        effects = []
        if self.magnet_timer > 0:
            effects.append(("ÍMÃ", self.magnet_timer, POWERUP_INFO["magnet"][1], POWERUP_INFO["magnet"][2]))
        mini = max(self.mini_timer, self.puffer_mini_timer)
        if mini > 0:
            total = POWERUP_INFO["mini"][1] if self.mini_timer >= self.puffer_mini_timer else PUFFER_MINI_DURATION
            effects.append(("MINI", mini, total, POWERUP_INFO["mini"][2]))
        if self.slow_timer > 0 or self.robot_slow_timer > 0:
            remaining = max(self.slow_timer, self.robot_slow_timer)
            total = POWERUP_INFO["slow"][1] if self.slow_timer >= self.robot_slow_timer else ROBOT_SLOW_DURATION
            effects.append(("LENTO", remaining, total, POWERUP_INFO["slow"][2]))
        if self.gold_timer > 0:
            effects.append(("x2", self.gold_timer, POWERUP_INFO["gold"][1], POWERUP_INFO["gold"][2]))
        if self.freeze_timer > 0:
            effects.append(("GELO", self.freeze_timer, DRAGON_FREEZE_DURATION, (170, 225, 255)))
        if self.ghost_phase_timer > 0:
            effects.append(("FASE", self.ghost_phase_timer, GHOST_PHASE_DURATION, (190, 220, 255)))
        if self.owl_vision_timer > 0:
            effects.append(("VISÃO", self.owl_vision_timer, OWL_VISION_DURATION, (255, 214, 90)))
        return effects

    def _draw_effect_pills(self, surface) -> None:
        effects = self._active_effects()
        if not effects:
            return
        pill_w, gap = 62, 6
        total = len(effects) * pill_w + (len(effects) - 1) * gap
        x = WIDTH // 2 - total // 2
        for label, remaining, duration, color in effects:
            rect = pygame.Rect(x, 118, pill_w, 20)
            pygame.draw.rect(surface, OUTLINE, rect.inflate(4, 4), border_radius=9)
            pygame.draw.rect(surface, (40, 36, 60), rect, border_radius=8)
            fill = rect.copy()
            fill.width = max(2, int(rect.width * clamp(remaining / duration, 0.0, 1.0)))
            pygame.draw.rect(surface, color, fill, border_radius=8)
            self.text.draw(surface, label, self.assets.fonts.small, rect.center, WHITE, OUTLINE, 2)
            x += pill_w + gap

    def _new_character_status(self) -> str:
        """Texto da linha de status para os personagens novos."""
        if self.uses_generic_charges:
            name = {"ghost": "FASE", "owl": "VISÃO", "phoenix": "PULSO",
                    "puffer": "MINI", "robot": "LENTO"}[CHARACTER_IDS[self.character_index]]
            text = (f"{name} x{self.gen_charges}" if self.gen_charges
                    else f"{name} {self.gen_star_charge}/{ABILITY_STAR_COST}")
            if self.is_phoenix:
                text += "   |   RENASCE" + (" ✓" if self.phoenix_revive else " ✗")
            return text
        if self.is_ninja:
            return ("SHURIKEN PRONTO" if self.ninja_cooldown <= 0
                    else f"SHURIKEN {self.ninja_cooldown:0.1f}s")
        if self.is_frog:
            return "BOLHA ✓" if self.frog_bubbles > 0 else "BOLHA ✗"
        if self.is_bird:
            return f"PLANAR {int(100 * self.glide_stamina / BIRD_GLIDE_TIME)}%"
        return ""

    def _draw_new_ability_icon(self, surface, center, character_id: str) -> None:
        """Ícone do botão de habilidade dos personagens novos (desenhado em `center`)."""
        cx, cy = center
        accent = CHARACTER_INFO[character_id][1]
        if character_id == "ghost":
            pygame.draw.circle(surface, WHITE, (cx, cy - 3), 10)
            pygame.draw.rect(surface, WHITE, (cx - 10, cy - 3, 20, 11))
            for i in range(3):
                pygame.draw.circle(surface, accent, (cx - 6 + i * 6, cy + 9), 3)
            pygame.draw.circle(surface, (60, 40, 110), (cx - 4, cy - 4), 2)
            pygame.draw.circle(surface, (60, 40, 110), (cx + 4, cy - 4), 2)
        elif character_id == "owl":
            pygame.draw.circle(surface, WHITE, (cx, cy), 12)
            pygame.draw.circle(surface, (255, 214, 90), (cx, cy), 8)
            pygame.draw.circle(surface, OUTLINE, (cx, cy), 4)
        elif character_id == "phoenix":
            pygame.draw.circle(surface, (255, 220, 90), (cx, cy), 8)
            for i in range(8):
                a = i * math.tau / 8
                pygame.draw.line(surface, (255, 150, 60), (cx + math.cos(a) * 10, cy + math.sin(a) * 10),
                                 (cx + math.cos(a) * 16, cy + math.sin(a) * 16), 3)
        elif character_id == "puffer":
            pygame.draw.circle(surface, WHITE, (cx, cy), 7)
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                pygame.draw.line(surface, WHITE, (cx + dx * 14, cy + dy * 14), (cx + dx * 8, cy + dy * 8), 3)
        elif character_id == "ninja":
            angle = self.clock_time * 3
            points = []
            for i in range(8):
                a = angle + i * math.pi / 4
                radius = 14 if i % 2 == 0 else 6
                points.append((cx + math.cos(a) * radius,
                               cy + math.sin(a) * radius))
            pygame.draw.polygon(surface, OUTLINE, points)
            pygame.draw.polygon(surface, WHITE, points)
        elif character_id == "robot":
            pygame.draw.circle(surface, WHITE, (cx, cy), 11, 3)
            pygame.draw.line(surface, WHITE, (cx, cy), (cx, cy - 7), 3)
            pygame.draw.line(surface, WHITE, (cx, cy), (cx + 6, cy + 2), 3)

    def _ability_ready(self) -> bool:
        """Se o botão de habilidade deve aparecer 'aceso'."""
        if self.is_frog:
            return self.star_pull_cooldown <= 0
        if self.is_bird:
            return self.bird_dash_charges > 0
        if self.is_dragon:
            return self.dragon_breath_charges > 0
        if self.is_ninja:
            return self.ninja_cooldown <= 0
        return self.gen_charges > 0

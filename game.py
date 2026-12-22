# -*- coding: utf-8 -*-
"""Jogo: máquina de estados e laço principal."""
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

from abilities import AbilityMixin
from assets import Assets
from audio import SoundManager
from config import *
from entities import *
from fx import VisualFX
from gamepad import GamepadInput
from hazards import HazardManager
from hub import HubMixin
from input_control import InputMixin
from lighting import LIGHT
from powers import PowersMixin
from progress import Progress
from render import RenderMixin
from scoring import ScoringMixin
from screens import PAGE_STATES, ScreensMixin
from storage import HighScore
from textfx import TextRenderer
from utils import *


# =============================================================================
# 8. JOGO (máquina de estados + laço principal)
# =============================================================================
TUTORIAL_SECONDS = 16.0


class Game(InputMixin, ScoringMixin, PowersMixin, RenderMixin,
           AbilityMixin, HubMixin, ScreensMixin):
    FLAP_KEYS = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)

    def __init__(self) -> None:
        self.fx = VisualFX()
        # O mixer precisa ser configurado ANTES do pygame.init()
        pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, AUDIO_BUFFER)
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = self._create_window()
        self.canvas = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.clock = pygame.time.Clock()
        self._last_action_ms = -1000

        self.assets = Assets()
        try:
            pygame.display.set_icon(self.assets.bird_frames[1])
        except pygame.error:
            pass
        self.text = TextRenderer()
        self.sound = SoundManager()
        self.highscore = HighScore()
        self.progress = Progress(self.highscore)
        settings = self.highscore.settings
        self.sound.muted = bool(settings["muted"])
        self.music_on = bool(settings["music"])
        self.sound.music_on = self.music_on
        self.sound.set_music_volume(float(settings["music_volume"]))
        self.sound.set_sfx_volume(float(settings["sfx_volume"]))
        self.show_fps = bool(settings["show_fps"])
        self.screen_shake_on = bool(settings["screen_shake"])
        self.quality = int(settings["quality"])

        self.character_index = int(self.highscore.settings["character"])
        self.bird = Bird(self.assets.bird_frames)
        self.pipes = PipeManager()
        self.hazards = HazardManager()
        self.pipes.on_spawn = self._on_pipe_spawn
        self.mode_index = int(self.highscore.settings["mode"])
        self.skin = str(self.highscore.settings["skin"])
        self.hat = str(self.highscore.settings["hat"])
        self.trail = str(self.highscore.settings["trail"])
        self.high_contrast = bool(self.highscore.settings["high_contrast"])
        self.tutorial_done = bool(self.highscore.settings["tutorial_done"])
        self.hold_input = False              # botão de pulo está pressionado? (planeio do Pássaro)
        self.slowmo_timer = 0.0              # câmera lenta dramática ao morrer
        self.run_time = 0.0
        self.run_finished = False
        self.run_coins = 0
        self.duo_turn = 0
        self.duo_scores: List[Optional[int]] = [None, None]
        self.duo_characters: List[int] = [0, 0]     # personagem de cada jogador no Duplo
        self.duo_seed = 1
        self.ghost_samples: List[int] = []
        self.ghost_timer = 0.0
        self.ghost_replay: dict = {}
        self.ghost_sprite = None
        self.hub_tab = 0
        self.hub_cursor = 0
        self.hub_message = ["", 0.0]
        self.ground = Ground(self.assets.ground)
        self.background = Background(self.assets)
        self.reduce_effects = bool(self.highscore.settings["reduce_effects"])
        self.background.reduce_effects = self.reduce_effects
        self.particles: List[Particle] = []
        self.breath_particles: List[FireParticle] = []
        self.ninja_shurikens: List[NinjaShuriken] = []

        # Camadas de efeito reutilizáveis
        self.dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.dim.fill((0, 0, 0, 140))
        self.flash_surface = pygame.Surface((WIDTH, HEIGHT))
        self.flash_surface.fill(WHITE)
        self.menu_panel_surface = pygame.Surface((360, 480), pygame.SRCALPHA)
        self.tint_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.tint_surface.fill((90, 120, 255, 34))
        self.ice_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.ice_surface.fill((190, 230, 255, 58))

        self.running = True
        self.gamepad = GamepadInput()
        self.state = State.MENU
        self.difficulty_index = int(self.highscore.settings["difficulty"])
        self.challenge_index = int(self.highscore.settings["challenge"])
        self.score = 0
        self.stars_collected = 0
        self.pipes_cleared = 0
        self.challenge_progress = 0
        self.challenge_complete = False
        self.challenge_reward_timer = 0.0
        self.new_record = False
        self.clock_time = 0.0        # tempo total (usado em animações de interface)
        self.over_timer = 0.0        # tempo desde o game over
        self.resume_timer = 0.0      # contagem regressiva ao sair da pausa
        self.shake_timer = 0.0
        self.flash = 0.0
        self.score_pop = 0.0
        self.flap_buffer = 0.0
        self.fire_breath_timer = 0.0
        self.fire_emit_accum = 0.0
        self.fire_breath_burned = False
        self.star_pull_timer = 0.0
        self.star_pull_cooldown = 0.0
        self.ai_flap_cooldown = 0.0
        self.bird_dash_star_charge = 0
        self.bird_dash_charges = 0
        self.bird_dash_timer = 0.0
        self.dragon_shield_star_charge = 0
        self.dragon_shields = 0
        self.dragon_shield_flash_timer = 0.0
        self.dragon_breath_star_charge = 0
        self.dragon_breath_charges = 0
        self.dragon_breath_active = False
        self.die_sound_delay = 0.0
        self.combo = 0
        self.popups: List[list] = []     # [texto, x, y, vida]
        self.fade = 1.0
        self.ai_enabled = bool(self.highscore.settings["ai_enabled"])
        self.ai_flap_cooldown = 0.0
        self._reset_ability_state()
        self._refresh_frames()
        self._apply_quality(self.quality)
        self._init_screens()
        if not WEB and settings["fullscreen"]:
            self._set_fullscreen(True)

    def _refresh_frames(self) -> None:
        """Aplica personagem + skin + chapéu escolhidos aos quadros do personagem."""
        self.bird.frames = self.assets.character_frames(
            self.character_index, self.skin, self.hat)
        try:
            pygame.display.set_icon(self.bird.frames[2])
        except pygame.error:
            pass

    @property
    def mode_id(self) -> str:
        return MODES[self.mode_index][0]

    @property
    def hazards_on(self) -> bool:
        """Obstáculos extras (morcegos, hélices, clima, chefe, canos móveis)."""
        return self.mode_id in ("adventure", "daily")

    def _reset_effects(self) -> None:
        self.combo = 0
        self.popups.clear()
        self.fade = 1.0

    @property
    def is_frog(self) -> bool:
        return self.character_index == 1

    @property
    def is_bird(self) -> bool:
        return self.character_index == 2

    @property
    def is_dragon(self) -> bool:
        return self.character_index == 0

    def _cycle_character(self, direction: int = 1) -> None:
        self.character_index = (
            self.character_index + direction
        ) % len(CHARACTER_NAMES)
        self._refresh_frames()
        self.highscore.save_settings(character=self.character_index)
        self.bird_dash_timer = 0.0
        self.bird.x = float(BIRD_X)
        if not self.is_dragon:
            self.fire_breath_timer = 0.0
            self.fire_emit_accum = 0.0
            self.fire_breath_burned = False
            self.breath_particles.clear()

    def _set_active_character(self, index: int) -> None:
        """Troca o personagem em uso sem gravar a preferência (o Duplo usa um personagem por jogador)."""
        self.character_index = index
        self._refresh_frames()

    def cycle_duo_character(self, direction: int = 1) -> None:
        """Jogador 2 escolhe o próprio personagem na sua vez."""
        self.duo_characters[1] = (self.duo_characters[1] + direction) % len(CHARACTER_NAMES)
        self._set_active_character(self.duo_characters[1])

    @staticmethod
    def _create_window():
        """Janela com resolução lógica fixa; o pygame.SCALED cuida da escala."""
        if WEB:
            flags = pygame.SCALED
        elif hasattr(sys, "getandroidapilevel"):
            flags = pygame.SCALED | pygame.FULLSCREEN
        else:
            flags = pygame.SCALED | pygame.RESIZABLE
        try:
            screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        except (pygame.error, AttributeError):
            screen = pygame.display.set_mode((WIDTH, HEIGHT))
        if WEB:
            Game._configure_mobile_viewport()
        return screen

    @staticmethod
    def _configure_mobile_viewport() -> None:
        """Mantém a proporção do jogo preenchendo o viewport móvel sem distorção."""
        try:
            import platform
            platform.window.eval("""
                (function () {
                  var fit = function () {
                    var canvas = document.getElementById("canvas");
                    if (!canvas) return;
                    var viewport = window.visualViewport || window;
                    var vw = viewport.width || window.innerWidth;
                    var vh = viewport.height || window.innerHeight;
                    var scale = Math.min(vw / 400, vh / 640);
                    var cw = Math.max(1, Math.floor(400 * scale));
                    var ch = Math.max(1, Math.floor(640 * scale));
                    var visualLeft = window.visualViewport ? window.visualViewport.offsetLeft : 0;
                    var visualTop = window.visualViewport ? window.visualViewport.offsetTop : 0;
                    var left = Math.floor(visualLeft + (vw - cw) / 2);
                    var top = Math.floor(visualTop + (vh - ch) / 2);

                    canvas.style.position = "fixed";
                    canvas.style.width = cw + "px";
                    canvas.style.height = ch + "px";
                    canvas.style.left = left + "px";
                    canvas.style.top = top + "px";
                    canvas.style.right = "auto";
                    canvas.style.bottom = "auto";
                    canvas.style.margin = "0";
                    canvas.style.objectFit = "contain";
                    canvas.style.imageRendering = "auto";

                    document.documentElement.style.width = "100%";
                    document.documentElement.style.height = "100%";
                    document.documentElement.style.overflow = "hidden";
                    document.documentElement.style.touchAction = "none";
                    document.body.style.width = "100%";
                    document.body.style.height = "100%";
                    document.body.style.margin = "0";
                    document.body.style.overflow = "hidden";
                    document.body.style.touchAction = "none";
                    document.body.style.background = "#7f7f7f";
                  };
                  fit();
                  window.addEventListener("resize", fit, { passive: true });
                  window.addEventListener("orientationchange", function () {
                    setTimeout(fit, 100);
                    setTimeout(fit, 500);
                  });
                  if (window.visualViewport) {
                    window.visualViewport.addEventListener("resize", fit, { passive: true });
                  }
                })();
            """)
        except Exception:
            pass

    def go_to_menu(self) -> None:
        if self.state in (State.PLAYING, State.PAUSED):
            self._finish_run()          # conta moedas e estatísticas de uma partida abandonada
        self.save_record()
        if self.mode_id == "duo" and self.duo_turn == 1:
            self._set_active_character(self.duo_characters[0])   # volta ao personagem do jogador 1
        self.duo_turn = 0
        self.duo_scores = [None, None]
        self._reset_run()
        self.state = State.MENU

    def _reset_run(self) -> None:
        """Limpa o estado mutável de uma rodada sem alterar as seleções do menu."""
        self.bird.reset()
        self.fx.reset()
        self.tutorial_time = 0.0
        self.particles.clear()
        self.breath_particles.clear()
        self.ninja_shurikens.clear()
        self.score = 0
        self.stars_collected = 0
        self.pipes_cleared = 0
        self.challenge_progress = 0
        self.challenge_complete = False
        self.challenge_reward_timer = 0.0
        self.new_record = False
        self.resume_timer = 0.0
        self.flap_buffer = 0.0
        self.fire_breath_timer = 0.0
        self.fire_emit_accum = 0.0
        self.star_pull_timer = 0.0
        self.star_pull_cooldown = 0.0
        self.bird_dash_star_charge = 0
        self.bird_dash_charges = 0
        self.bird_dash_timer = 0.0
        self.dragon_shield_star_charge = 0
        self.dragon_shields = 0
        self.dragon_shield_flash_timer = 0.0
        self.dragon_breath_star_charge = 0
        self.dragon_breath_charges = 0
        self.dragon_breath_active = False
        self.die_sound_delay = 0.0
        self.over_timer = 0.0
        self.shake_timer = 0.0
        self.flash = 0.0
        self.score_pop = 0.0
        self.run_time = 0.0
        self.run_finished = False
        self.run_coins = 0
        self.slowmo_timer = 0.0
        self.ghost_samples = []
        self.ghost_timer = 0.0
        self.hold_input = False
        self.last_stage = 0
        self.stage_banner = ["", 0.0]
        self.hit_stop = 0.0
        self.record_confetti_done = False
        self.record_announced = False
        self.record_to_beat = (self.progress.daily_best() if self.mode_id == "daily" else
                               self.highscore.best_for(self.difficulty_index,
                                                       self.character_index, self.mode_id))
        self._reset_ability_state()
        self._configure_world()
        self._apply_start_charges()
        self._reset_effects()

    def _world_seed(self):
        """Semente da fase: fixa nos modos Diário, Fantasma e Duplo; aleatória nos outros."""
        if self.mode_id == "daily":
            return self.progress.daily_seed()
        if self.mode_id == "ghost":
            return GHOST_TRACK_SEED
        if self.mode_id == "duo":
            return self.duo_seed
        return None

    def _ghost_key(self) -> str:
        return f"{self.character_index}:{self.difficulty_index}"

    def _configure_world(self) -> None:
        """Prepara canos, obstáculos e (no modo Fantasma) a corrida gravada."""
        seed = self._world_seed()
        self.pipes.reset(seed)
        self.hazards.reset(seed)
        self.hazards.enabled = self.hazards_on
        self.pipes.moving_enabled = self.hazards_on
        self.ghost_replay = {}
        self.ghost_sprite = None
        if self.mode_id == "ghost":
            data = self.progress.ghost_for(self._ghost_key())
            if data:
                self.ghost_replay = data
                sprite = self.bird.frames[2].copy()
                sprite.set_alpha(105)
                self.ghost_sprite = sprite

    def _on_pipe_spawn(self, x: float, center: float, previous: float, score: int) -> None:
        self.hazards.on_pipe_spawn(x, center, previous, score)

    def _refresh_select_page(self) -> None:
        """Reconstrói a tela de seleção (mantendo o foco) depois de mudar algo por atalho de teclado."""
        if self.state is State.SELECT:
            focus = self.pages[State.SELECT].focus
            self._build_select_page()
            self.pages[State.SELECT].focus = focus

    def select_difficulty(self, direction: int) -> None:
        self.difficulty_index = (
            self.difficulty_index + direction
        ) % len(DIFFICULTIES)
        self.highscore.save_settings(difficulty=self.difficulty_index)
        self._refresh_select_page()

    def select_challenge(self, direction: int = 1) -> None:
        self.challenge_index = (
            self.challenge_index + direction
        ) % len(CHALLENGES)
        self.highscore.save_settings(challenge=self.challenge_index)
        self._refresh_select_page()

    def start_game(self) -> None:
        """Prepara uma partida; o primeiro comando inicia o voo."""
        if not self._check_character_unlocked():
            return
        if self.mode_id == "duo":
            self.duo_turn = 0
            self.duo_scores = [None, None]
            self.duo_seed = random.randrange(1, 2 ** 31)
            self.duo_characters = [self.character_index, self.character_index]
        self._reset_run()
        self.state = State.READY

    def _check_character_unlocked(self) -> bool:
        """Mostra o aviso de bloqueio e devolve False se o personagem em uso ainda está trancado."""
        if self.progress.is_unlocked(self.character_index):
            return True
        current, goal = self.progress.unlock_progress(self.character_index)
        hint = CHARACTER_UNLOCKS[CHARACTER_IDS[self.character_index]][2]
        self.toasts.push(f"BLOQUEADO: {hint} ({current}/{goal})", "unlock", 3.2)
        return False

    def _start_duo_turn(self) -> None:
        """Jogador 2 joga a mesma fase do jogador 1, com o personagem que escolheu."""
        if not self._check_character_unlocked():
            return
        self._reset_run()
        self.state = State.READY

    def _begin_flight(self) -> None:
        self.state = State.PLAYING
        if not self.tutorial_done:
            self.tutorial_time = TUTORIAL_SECONDS
            self.tutorial_done = True
            self.highscore.save_settings(tutorial_done=True)
        self.flap()

    def toggle_music(self) -> None:
        self.music_on = not self.music_on
        self.sound.set_music(self.music_on)
        self.highscore.save_settings(music=self.music_on)

    def toggle_contrast(self) -> None:
        self.high_contrast = not self.high_contrast
        self.highscore.save_settings(high_contrast=self.high_contrast)

    def cycle_mode(self, direction: int = 1) -> None:
        self.mode_index = (self.mode_index + direction) % len(MODES)
        self.highscore.save_settings(mode=self.mode_index)
        self._refresh_select_page()

    def toggle_sound(self) -> None:
        self.sound.toggle_mute()
        self.highscore.save_settings(muted=self.sound.muted)

    def toggle_reduce_effects(self) -> None:
        self.reduce_effects = not self.reduce_effects
        self.background.reduce_effects = self.reduce_effects
        self.highscore.save_settings(reduce_effects=self.reduce_effects)

    def toggle_ai(self) -> None:
        self.ai_enabled = not self.ai_enabled
        self.ai_flap_cooldown = 0.0
        self.flap_buffer = 0.0
        self.highscore.save_settings(ai_enabled=self.ai_enabled)
        if self.state in (State.READY, State.PLAYING, State.PAUSED):
            self.popups.append([
                "IA ATIVADA" if self.ai_enabled else "IA DESATIVADA",
                self.bird.x + 45,
                self.bird.y - 28,
                0.9,
            ])

    def flap(self) -> None:
        icy = self.hazards_on and self.background.weather_stage == WEATHER_SNOW
        self.bird.flap(SNOW_FLAP_SCALE if icy else 1.0)
        self.sound.play("flap")
        if not self.reduce_effects:
            self.fx.puff(self.particles, self.bird.x, self.bird.y)
        if self.is_dragon:
            for _ in range(3):
                self.particles.append(Particle(
                    self.bird.x - 12, self.bird.y + 6,
                    random.uniform(-90, -40), random.uniform(0, 50),
                    0.28, random.choice(((255, 174, 72), (255, 220, 123), (239, 229, 215))),
                    random.uniform(3.0, 5.0), gravity=-25.0))

    def pause(self) -> None:
        if self.state is State.PLAYING:
            self.state = State.PAUSED
            self.flap_buffer = 0.0
            self.hold_input = False      # o "soltar" pode se perder fora da janela

    def resume(self) -> None:
        if self.state is State.PAUSED:
            self.resume_timer = RESUME_COUNTDOWN      # dá tempo de se preparar
            self.state = State.PLAYING

    def die(self, cause: str) -> None:
        """Chamado no instante da colisão. `cause` é "ground" ou "pipe"."""
        if self.state is not State.PLAYING:
            return
        self.state = State.DYING
        self.progress.stats["deaths"] += 1
        self._finish_run()
        self.slowmo_timer = 0.0 if self.reduce_effects else 0.55
        self.sound.play("hit")
        if not self.reduce_effects:
            self.gamepad.rumble(0.6, 0.9, 260)
        self.shake_timer = 0.0 if self.reduce_effects else SHAKE_TIME
        self.flash = 0.0 if self.reduce_effects else 0.85
        for _ in range(14):   # escamas e fagulhas ao cair
            self.particles.append(Particle(
                self.bird.x, self.bird.y,
                random.uniform(-180, 180), random.uniform(-260, 40),
                random.uniform(0.4, 0.8),
                random.choice(((193, 48, 61), (239, 91, 77), (255, 174, 72))),
                random.uniform(3, 6)))
        if cause == "ground":
            self.bird.land()
            self._enter_game_over()
        else:
            self.bird.vy = max(self.bird.vy, 0.0)     # cancela a subida e começa a cair
            self.die_sound_delay = 0.2

    def _enter_game_over(self) -> None:
        self.over_timer = 0.0
        self.sound.play("lose")
        self.sound.duck(0.5, 1.8)
        if self.new_record and not self.record_confetti_done:
            self.record_confetti_done = True
            self._spawn_confetti(WIDTH // 2, 280, 70, 1.1)
            self.sound.play("fanfare")
        if self.mode_id == "duo":
            self.duo_scores[self.duo_turn] = self.score
            if self.duo_turn == 0:          # vez do jogador 2
                self.duo_turn = 1
                self._set_active_character(self.duo_characters[1])
                self.state = State.TURN
                return
            self._set_active_character(self.duo_characters[0])   # fim do Duplo: volta ao jogador 1
        self.state = State.GAME_OVER

    # ------------------------------------------------------------------ atualização
    def update(self, dt: float) -> None:
        self.clock_time += dt
        self.ui.time = self.clock_time
        self.fade = max(0.0, self.fade - dt * 4.0)
        self.transition.update(dt)
        self.toasts.update(dt)
        self.hub_message[1] = max(0.0, self.hub_message[1] - dt)
        self._ui_update(dt)
        self.sound.update(dt)
        self._sync_music()
        self._update_screen_fx(dt)
        state = self.state
        if state in (State.PAUSED, State.VICTORY) or (
                state is State.SETTINGS and self.settings_return is State.PAUSED):
            return
        if self.hit_stop > 0:               # congelamento de impacto: o mundo espera um instante
            self.hit_stop = max(0.0, self.hit_stop - dt)
            return

        self.fx.tick_casts(dt)
        if state is State.PLAYING and self.resume_timer <= 0:
            self.tutorial_time = max(0.0, self.tutorial_time - dt)
        self.shake_timer = max(0.0, self.shake_timer - dt)
        self.flash = max(0.0, self.flash - dt / FLASH_TIME)
        self.score_pop = max(0.0, self.score_pop - dt)
        self.dragon_shield_flash_timer = max(0.0, self.dragon_shield_flash_timer - dt)
        self.challenge_reward_timer = max(0.0, self.challenge_reward_timer - dt)
        self.flap_buffer = max(0.0, self.flap_buffer - dt)
        self.particles = [p for p in self.particles if p.update(dt)]
        for popup in self.popups:
            popup[2] -= 45 * dt
            popup[3] -= dt
        self.popups = [p for p in self.popups if p[3] > 0]
        self.breath_particles = [p for p in self.breath_particles if p.update(dt)]
        if state is State.PLAYING and self.is_dragon:
            self._update_fire_breath(dt)

        if state in (State.MENU, State.HUB, State.SELECT, State.SETTINGS, State.READY, State.HELP):
            self.background.update(dt, BASE_SPEED, 0)
            self.ground.update(dt, BASE_SPEED)
            self.bird.idle(dt, self.clock_time)
        elif state is State.PLAYING:
            self._update_playing(dt)
            stage = self.background.weather_stage
            if stage != self.last_stage:        # o clima mudou: mostra o nome na tela
                self.last_stage = stage
                if stage > 0:
                    self.stage_banner = [WEATHER_STAGES[stage][0], 2.6]
                    self.sound.play("swoosh")
        elif state is State.DYING:
            self._update_dying(dt)
        elif state in (State.GAME_OVER, State.TURN):
            self.over_timer += dt

    def _update_ai(self, dt: float) -> None:
        """Controle estável que sobe quando o pássaro cai abaixo da abertura."""
        self.ai_flap_cooldown = max(0.0, self.ai_flap_cooldown - dt)

        pipe = next((
            candidate for candidate in self.pipes.pipes
            if not candidate.broken
            and candidate.x + PIPE_CAP_WIDTH >= self.bird.x - BIRD_RADIUS
        ), None)
        is_legendary = self.difficulty_index == len(DIFFICULTIES) - 1
        target_y = (
            (pipe.gap_top + pipe.gap_bottom) / 2.0
            if pipe is not None else float(BIRD_START_Y)
        )

        # A tolerância está calibrada para a abertura mínima dos modos.
        should_flap = self.bird.y > target_y + 42.0
        if self.bird.y - BIRD_RADIUS <= 18.0:
            should_flap = False
        elif self.bird.y + BIRD_RADIUS >= GROUND_Y - 32.0:
            should_flap = True

        if should_flap and self.ai_flap_cooldown <= 0:
            self.flap_buffer = FLAP_BUFFER_TIME
            self.ai_flap_cooldown = 0.13 if is_legendary else 0.16

    def _gravity_scale(self, dt: float) -> float:
        """Gravidade do quadro: neve deixa o voo flutuante e o Pássaro pode planar."""
        scale = 1.0
        if self.hazards_on and self.background.weather_stage == WEATHER_SNOW:
            scale *= SNOW_GRAVITY_SCALE
        if self.is_bird and not self.ai_enabled:
            if self.hold_input and self.bird.vy > 0 and self.glide_stamina > 0:
                self.glide_stamina = max(0.0, self.glide_stamina - dt)
                scale *= BIRD_GLIDE_GRAVITY
            elif not self.hold_input:
                self.glide_stamina = min(BIRD_GLIDE_TIME, self.glide_stamina + dt * 0.7)
        return scale

    def _record_ghost(self, dt: float) -> None:
        """No modo Fantasma, grava a altura do personagem a cada 0,1 s."""
        if self.mode_id != "ghost":
            return
        self.ghost_timer += dt
        while self.ghost_timer >= GHOST_SAMPLE_INTERVAL:
            self.ghost_timer -= GHOST_SAMPLE_INTERVAL
            if len(self.ghost_samples) < 3000:
                self.ghost_samples.append(int(self.bird.y))

    def _ghost_replay_y(self):
        """Altura do fantasma da melhor corrida neste instante (ou None se ele já caiu)."""
        samples = self.ghost_replay.get("samples") if self.ghost_replay else None
        if not samples:
            return None
        position = self.run_time / GHOST_SAMPLE_INTERVAL
        index = int(position)
        if index >= len(samples) - 1:
            return None
        return lerp(samples[index], samples[index + 1], position - index)

    def _update_playing(self, dt: float) -> None:
        if self.resume_timer > 0:           # contagem após a pausa: mundo congelado
            self.resume_timer -= dt
            return

        self.run_time += dt
        self._tick_effects(dt)
        self._tick_beams(dt)
        self.star_pull_cooldown = max(0.0, self.star_pull_cooldown - dt)
        if self.ai_enabled:
            self._update_ai(dt)
        if self.flap_buffer > 0:
            self.flap()
            self.flap_buffer = 0.0

        base_speed = pipe_speed(self.score, self.difficulty_index)
        if self.mode_id == "zen":
            base_speed *= ZEN_SPEED_SCALE
        base_speed *= self.world_scale
        self.background.update(dt, base_speed, self.score)
        speed = max(0.0, base_speed + self.background.wind_speed())
        world_dt = dt
        if self.freeze_timer > 0:            # sopro gélido: canos e inimigos param
            speed, world_dt = 0.0, 0.0
        self.ground.update(world_dt, speed)
        dash_previous_position = (self.bird.x, self.bird.y)
        dash_active = self._update_bird_dash(dt)
        if dash_active:
            self.invuln_timer = max(self.invuln_timer, 0.08)   # o dash é invulnerável
        self.bird.update(dt, self._gravity_scale(dt))
        self.pipes.update(world_dt, speed, self.score, self.difficulty_index)
        self.hazards.update(world_dt, speed, self.score, self.background.weather_stage,
                            self.bird.x, self.bird.y)
        self._update_ninja_shurikens(world_dt)
        if dash_active:
            self._break_dash_obstacles(dash_previous_position)
        self._update_star_pull(dt)
        self._update_boss_flow()
        self._record_ghost(dt)
        self._emit_trail(dt)
        if not self.reduce_effects:
            self.fx.update(dt, self.bird.x, self.bird.y, speed, self.score)
        self._emit_phase_wisps(dt)

        hit = self._check_hits()
        if hit is not None and not self._handle_hit(*hit):
            return
        self._collect_stars()
        self._collect_power_ups()
        self._update_score()

    def _update_dying(self, dt: float) -> None:
        if self.die_sound_delay > 0:
            self.die_sound_delay -= dt
            if self.die_sound_delay <= 0:
                self.sound.play("die")
        if self.bird.fall(dt):
            self._enter_game_over()

    def _check_hits(self):
        """Retorna (tipo, objeto) do que atingiu o personagem, ou None.

        Tipos: "ground", "pipe", "bat", "blade", "lava", "lightning", "fireball", "boss".
        """
        radius = self.radius
        if self.bird.y + radius >= GROUND_Y:
            return "ground", None
        phasing = self.ghost_phase_timer > 0
        if not phasing:
            for pipe in self.pipes.pipes:
                # Só vale a pena testar canos que estão perto do pássaro
                if (pipe.x > self.bird.x + radius
                        or pipe.x + PIPE_CAP_WIDTH < self.bird.x - radius):
                    continue
                for rect in pipe.rects():
                    if circle_rect_collision(self.bird.x, self.bird.y, radius, rect):
                        return "pipe", pipe
        return self.hazards.first_hit(self.bird.x, self.bird.y, radius,
                                      ignore=("blade",) if phasing else ())

    # ------------------------------------------------------------------ laço principal
    async def run(self) -> None:
        accumulator = 0.0
        while self.running:
            # O limite evita o "efeito bola de neve": depois de uma travada (ex.: arrastar a janela)
            # o jogo não tenta recuperar segundos inteiros de simulação de uma vez.
            frame_dt = min(self.clock.tick(FPS) / 1000.0, MAX_FRAME_TIME)
            self.fps_value = self.clock.get_fps()
            self.handle_events()
            if self.slowmo_timer > 0:        # câmera lenta dramática ao morrer
                self.slowmo_timer = max(0.0, self.slowmo_timer - frame_dt)
                frame_dt *= 0.35
            accumulator += frame_dt
            while accumulator >= SIMULATION_STEP:
                self.update(SIMULATION_STEP)
                accumulator -= SIMULATION_STEP
            self.draw()
            self.sound.warm_one()           # um som pendente por quadro (não por passo de simulação)
            await asyncio.sleep(0)


def _enable_high_dpi() -> None:
    """No Windows, evita a janela "borrada" em telas com escala (125%, 150%...)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:       # qualquer falha aqui só significa que a janela fica na escala padrão
        pass


def _write_crash_log() -> None:
    """Guarda o traceback de uma falha inesperada em ~/.flappy_py_crash.log, para relatar o erro."""
    try:
        path = Path.home() / ".flappy_py_crash.log"
        with path.open("a", encoding="utf-8") as log:
            log.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {TITLE} v3\n")
            log.write(traceback.format_exc())
    except (OSError, RuntimeError):      # sem pasta pessoal (ex.: navegador): não há onde gravar
        pass


async def main() -> None:
    _enable_high_dpi()
    game = None
    try:
        game = Game()
        await game.run()
    except Exception:
        _write_crash_log()
        raise
    finally:
        if game is not None:
            if game.state in (State.PLAYING, State.PAUSED):
                game._finish_run()       # fechar a janela não perde moedas nem missões
            game.save_record()
            game.highscore.save()
        pygame.quit()

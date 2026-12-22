# -*- coding: utf-8 -*-
"""Entrada: teclado, mouse, toque e controle."""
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


class InputMixin:
    # ------------------------------------------------------------------ entrada
    def _event_pos(self, event) -> Tuple[int, int]:
        return (int(event.x * self.screen.get_width()), int(event.y * self.screen.get_height()))

    def handle_events(self) -> None:
        events = self.gamepad.process(pygame.event.get(), self._menu_input_active())
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                continue
            if self.transition.blocking and event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, FINGERDOWN):
                continue                      # durante a transição os comandos são ignorados
            if event.type == pygame.KEYDOWN:
                if event.key in self.FLAP_KEYS:
                    self.hold_input = True
                self._on_key(event.key)
            elif event.type == pygame.KEYUP:
                if event.key in self.FLAP_KEYS:
                    self.hold_input = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Ignora o clique "falso" que alguns sistemas geram junto com o toque
                if event.button == 1 and not getattr(event, "touch", False):
                    self.hold_input = True
                    if not self._handle_menu_pointer(event.pos):
                        self._trigger_action()
            elif event.type == pygame.MOUSEMOTION:
                if not getattr(event, "touch", False):
                    self._ui_pointer_move(event.pos)
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    self.hold_input = False
                    self._ui_pointer_up(event.pos)
            elif event.type == pygame.MOUSEWHEEL:
                self.hub_wheel(event.y)
            elif event.type == FINGERDOWN:
                pos = self._event_pos(event)
                self.hold_input = True
                if not self._handle_menu_pointer(pos):
                    self._trigger_action()
            elif event.type == FINGERMOTION:
                self._ui_pointer_move(self._event_pos(event))
            elif event.type == FINGERUP:
                self.hold_input = False
                self._ui_pointer_up(self._event_pos(event))
            elif event.type == WINDOWFOCUSLOST:
                self.pause()    # perdeu o foco da janela: pausa sozinho

        app_will_enter_background = getattr(pygame, "APP_WILLENTERBACKGROUND", None)
        if app_will_enter_background is not None:
            for event in pygame.event.get(app_will_enter_background):
                self.pause()

    def _menu_input_active(self) -> bool:
        """Durante a partida o D-pad e o analógico não navegam: só o botão A pula."""
        return self.state not in (State.READY, State.PLAYING, State.DYING)

    def _trigger_action(self) -> None:
        """Evita dois pulos quando toque gera eventos de toque e mouse juntos."""
        now = pygame.time.get_ticks()
        if now - self._last_action_ms >= 50:
            self._last_action_ms = now
            self._on_action()

    def _handle_menu_pointer(self, pos: Tuple[int, int]) -> bool:
        state = self.state
        if state is State.HUB:
            return self._hub_pointer(pos)
        sound_visible = state not in (State.SETTINGS, State.VICTORY, State.TURN)
        if sound_visible and SOUND_BUTTON.collidepoint(pos):
            self.toggle_sound()
            return True
        if state is State.TURN:
            if DUO_PREV_BUTTON.collidepoint(pos) or DUO_NEXT_BUTTON.collidepoint(pos):
                self.cycle_duo_character(-1 if DUO_PREV_BUTTON.collidepoint(pos) else 1)
                self.sound.play("ui_move")
                return True
            return False                # demais toques seguem para o início da vez
        if state in PAGE_STATES:
            consumed = self._ui_pointer_down(pos)
            return consumed if state is State.GAME_OVER else True   # no game over, tocar em qualquer lugar reinicia
        if state is State.PLAYING and PAUSE_BUTTON.collidepoint(pos):
            self.pause()
            return True
        if state is State.PLAYING and ABILITY_BUTTON.collidepoint(pos):
            self._activate_character_ability()
            return True
        return False

    def _on_key(self, key: int) -> None:
        state = self.state
        if key == pygame.K_F11:
            self._set_fullscreen(not bool(self.highscore.settings["fullscreen"]))
            self.highscore.save()
            return
        if state is State.HUB and self._hub_key(key):
            return
        if state in PAGE_STATES and self._ui_key(key):
            return
        if key == pygame.K_m:
            self.toggle_sound()
        elif key == pygame.K_n:
            self.toggle_music()
        elif key == pygame.K_q:
            self._activate_dragon_freeze()
        elif key == pygame.K_h:
            self.toggle_contrast()
        elif key == pygame.K_o:
            self.toggle_reduce_effects()
        elif key == pygame.K_i:
            self.toggle_ai()
        elif state is State.SELECT and key == pygame.K_g:
            self.cycle_mode(1)
        elif state is State.SELECT and key == pygame.K_c:
            self.select_challenge()
        elif state is State.SELECT and key == pygame.K_v:
            self._cycle_character()
            self.sound.play("ui_move")
        elif state is State.SELECT and key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.select_difficulty(-1 if key == pygame.K_LEFT else 1)
            self.sound.play("ui_move")
        elif state is State.TURN and key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.cycle_duo_character(-1 if key == pygame.K_LEFT else 1)
            self.sound.play("ui_move")
        elif state in (State.MENU, State.SELECT) and key in (pygame.K_b, pygame.K_TAB):
            self.goto(self.open_hub)
        elif key == pygame.K_e:
            self._activate_character_ability()
        elif key in self.FLAP_KEYS:
            self._trigger_action()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if state in (State.READY, State.TURN):
                self._trigger_action()
        elif key == pygame.K_r:
            if state is State.GAME_OVER:
                self._trigger_action()
        elif key == pygame.K_p:
            if state is State.PLAYING:
                self.pause()
            elif state is State.PAUSED:
                self.resume()
        elif key == pygame.K_ESCAPE:
            if state is State.PLAYING:
                self.pause()
            elif state is State.TURN:
                self.goto(self.go_to_menu)

    def _on_action(self) -> None:
        """Ação principal (espaço / clique / toque): depende do estado atual."""
        state = self.state
        if state is State.READY:
            self._begin_flight()
        elif state is State.PLAYING:
            self.flap_buffer = FLAP_BUFFER_TIME
        elif state is State.GAME_OVER:
            if self.over_timer >= RESTART_DELAY:
                self._play_again()
        elif state is State.TURN:
            if self.over_timer >= RESTART_DELAY:
                self._start_duo_turn()

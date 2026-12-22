# -*- coding: utf-8 -*-
"""Telas do jogo: menu principal, seleção, configurações, pausa, vitória, game over e HUD.

`ScreensMixin` é herdada pela classe `Game`. Cada tela é uma `MenuPage` (lista de
componentes da ui.py) mais uma função de desenho com o cenário da tela.
"""
from __future__ import annotations

import math
import random
import sys
from typing import List

import pygame

from config import *
from entities import Bird, ConfettiPiece, Ring
from lighting import LIGHT
from ui import (Button, CustomWidget, MenuPage, Selector, Slider, Toggle, ToastQueue, Transition,
                UIContext, draw_icon, draw_panel, wrap_text, NAVY, GOLD)
from utils import clamp, draw_star, ease_out_cubic, lerp, medal_for, rounded_rect

WEB_HIDDEN_HELP = ("Tela cheia",)   # no navegador do celular a tela já ocupa o aparelho
PAGE_STATES = (State.MENU, State.SELECT, State.SETTINGS, State.PAUSED, State.GAME_OVER, State.VICTORY,
               State.HELP)

# Tabela da tela "Como jogar": (ação, teclado, controle)
HELP_CONTROLS = (
    ("Pular / confirmar", "Espaço, Cima, W", "Botão A"),
    ("Habilidade", "E", "Botão X"),
    ("Pausar / voltar", "P, Esc", "Start, B"),
    ("Navegar menus", "Setas, Enter", "Direcional, A"),
    ("Loja", "B", "Botão Y"),
    ("Som / música", "M, N", "—"),
    ("Tela cheia", "F11", "—"),
)
HELP_TIPS = (
    "Segure o pulo para planar com o Pássaro.",
    "Cada 3 estrelas coletadas carregam uma habilidade.",
    "Passe no meio do cano para ganhar o bônus PERFEITO.",
    "Derrote chefes para liberar novos personagens.",
)


# =============================================================================
# Ícones de botão (desenhados por código)
# =============================================================================
def coin_icon(surface, center, color) -> None:
    draw_icon("coin", surface, center, 18)


def gear_icon(surface, center, color) -> None:
    x, y = center
    for i in range(8):
        a = i * math.tau / 8
        pygame.draw.line(surface, color, (x + math.cos(a) * 7, y + math.sin(a) * 7),
                         (x + math.cos(a) * 12, y + math.sin(a) * 12), 4)
    pygame.draw.circle(surface, color, (x, y), 9)
    pygame.draw.circle(surface, BUTTON_HOLE, (x, y), 4)


def back_icon(surface, center, color) -> None:
    x, y = center
    pygame.draw.polygon(surface, color, [(x + 6, y - 9), (x - 6, y), (x + 6, y + 9)])


def play_icon(surface, center, color) -> None:
    x, y = center
    pygame.draw.polygon(surface, color, [(x - 6, y - 10), (x + 10, y), (x - 6, y + 10)])


def home_icon(surface, center, color) -> None:
    x, y = center
    pygame.draw.polygon(surface, color, [(x - 11, y), (x, y - 10), (x + 11, y)])
    pygame.draw.rect(surface, color, (x - 8, y, 16, 10))
    pygame.draw.rect(surface, BUTTON_HOLE, (x - 2, y + 3, 4, 7))


def retry_icon(surface, center, color) -> None:
    x, y = center
    pygame.draw.arc(surface, color, (x - 9, y - 9, 18, 18), 0.6, 5.4, 3)
    pygame.draw.polygon(surface, color, [(x + 9, y - 10), (x + 10, y + 1), (x - 1, y - 3)])


BUTTON_HOLE = (24, 40, 72)


class ScreensMixin:
    # ------------------------------------------------------------------ inicialização
    def _init_screens(self) -> None:
        self.ui = UIContext(self.text, self.assets.fonts, self.sound)
        self.toasts = ToastQueue()
        self.transition = Transition()
        self.pages: dict = {}
        self.settings_return = State.MENU
        self.hub_return = State.MENU
        self.confetti: List[ConfettiPiece] = []
        self.rings: List[Ring] = []
        self.hero_cache: dict = {}
        self.hit_stop = 0.0
        self.stage_banner = ["", 0.0]
        self.last_stage = 0
        self.victory_timer = 0.0
        self.victory_given = False
        self.victory_bonus = 0
        self.record_confetti_done = False
        self.fps_value = 0.0
        self.fps_accum = [0.0, 0]
        self.particle_cap = 360
        self.vignette_on = True
        self.dim_soft = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.dim_soft.fill((6, 12, 30, 70))
        self.hud_plate = pygame.Surface((176, 64), pygame.SRCALPHA)
        rounded_rect(self.hud_plate, (8, 16, 36, 150), self.hud_plate.get_rect(), 22)
        rounded_rect(self.hud_plate, (150, 190, 236, 120), self.hud_plate.get_rect(), 22, 2)
        self._build_title_page()
        self._build_select_page()
        self._build_settings_page()
        self._build_help_page()
        self._build_pause_page()
        self._build_gameover_page()
        self._build_victory_page()

    def _apply_quality(self, level: int) -> None:
        """Liga/desliga brilhos, sombras, decoração e limite de partículas conforme a qualidade."""
        self.quality = int(clamp(level, 0, len(QUALITY_PRESETS) - 1))
        preset = QUALITY_PRESETS[self.quality]
        LIGHT.enabled = preset["glow"]
        LIGHT.shadows = preset["shadows"]
        self.background.apply_quality(preset)
        self.particle_cap = preset["particles"]
        self.vignette_on = preset["vignette"]

    # ------------------------------------------------------------------ navegação
    def goto(self, action, style: str = "fade", center=None) -> None:
        """Troca de tela com transição (a ação roda quando a tela está toda escura)."""
        self.sound.play("swoosh")
        self.transition.start(action, style, center)

    def open_select(self) -> None:
        self._build_select_page()
        self.state = State.SELECT

    def open_settings(self, return_to) -> None:
        self.settings_return = return_to
        self._build_settings_page()
        self.state = State.SETTINGS

    def close_settings(self) -> None:
        self.highscore.save()
        self.goto(lambda: setattr(self, "state", self.settings_return))

    def open_help(self) -> None:
        self.state = State.HELP

    def _quit(self) -> None:
        self.running = False

    def _spawn_confetti(self, x: float, y: float, count: int = 40, power: float = 1.0) -> None:
        count = max(6, int(count * (0.4 if self.reduce_effects else 1.0)))
        self.confetti.extend(ConfettiPiece(x, y, power) for _ in range(count))

    def _spawn_ring(self, x: float, y: float, radius: float, color, life: float = 0.45, width: int = 4) -> None:
        if not self.reduce_effects:
            self.rings.append(Ring(x, y, radius, life, color, width))

    def _impact(self, hit_stop: float = HIT_STOP_TIME) -> None:
        """Congelamento curtíssimo de tela: dá "peso" aos impactos."""
        if self.screen_shake_on and not self.reduce_effects:
            self.hit_stop = max(self.hit_stop, hit_stop)

    # ------------------------------------------------------------------ páginas
    def _build_title_page(self) -> None:
        buttons = [
            Button((60, 346, 280, 60), "JOGAR", lambda: self.goto(self.open_select), "primary",
                   icon=play_icon, font="heading"),
            Button((60, 418, 280, 48), "LOJA E MAIS", lambda: self.goto(self.open_hub), "secondary", icon=coin_icon),
            Button((60, 476, 280, 48), "CONFIGURAÇÕES",
                   lambda: self.goto(lambda: self.open_settings(State.MENU)), "ghost", icon=gear_icon),
        ]
        if WEB:
            buttons.append(Button((60, 534, 280, 44), "AJUDA", lambda: self.goto(self.open_help), "ghost"))
        else:
            buttons.append(Button((60, 534, 136, 44), "AJUDA", lambda: self.goto(self.open_help), "ghost"))
            buttons.append(Button((204, 534, 136, 44), "SAIR", self._quit, "danger"))
        self.pages[State.MENU] = MenuPage(buttons)

    def _build_select_page(self) -> None:
        def on_mode(index: int) -> None:
            self.mode_index = index
            self.highscore.save_settings(mode=index)

        def on_difficulty(index: int) -> None:
            self.difficulty_index = index
            self.highscore.save_settings(difficulty=index)

        def on_challenge(index: int) -> None:
            self.challenge_index = index
            self.highscore.save_settings(challenge=index)

        difficulty_hints = ("Mais espaço para aprender", "Equilíbrio original", "Rápido e estreito")
        widgets = [
            Button((14, 14, 46, 42), "", lambda: self.goto(self._back_to_title), "ghost", icon=back_icon),
            CustomWidget((24, 70, 352, 184), self._draw_character_card,
                         on_adjust=lambda d: (self._cycle_character(d), self.sound.play("ui_move")),
                         on_activate=lambda: (self._cycle_character(1), self.sound.play("ui_move"))),
            Selector((24, 260, 352, 64), "MODO DE JOGO", [m[1] for m in MODES], self.mode_index,
                     on_mode, hint=lambda i: MODES[i][2]),
            Selector((24, 330, 352, 64), "DIFICULDADE", [d[0] for d in DIFFICULTIES], self.difficulty_index,
                     on_difficulty, hint=lambda i: difficulty_hints[i]),
            Selector((24, 400, 352, 64), "DESAFIO DA PARTIDA", [c[1] for c in CHALLENGES],
                     self.challenge_index, on_challenge, hint=lambda i: f"+{CHALLENGES[i][3]} PONTOS DE BÔNUS"),
            Button((40, 524, 320, 60), "JOGAR AGORA", self._start_from_select, "primary", icon=play_icon,
                   font="heading"),
        ]
        self.select_play_index = len(widgets) - 1
        self.pages[State.SELECT] = MenuPage(widgets, on_back=lambda: self.goto(self._back_to_title),
                                            default_focus=self.select_play_index)

    def _back_to_title(self) -> None:
        self.state = State.MENU

    def _start_from_select(self) -> None:
        if not self.progress.is_unlocked(self.character_index):
            self.start_game()                       # mostra o motivo do bloqueio e não inicia
            self.sound.play("ui_error")
            return
        self.goto(self.start_game, "iris", (WIDTH // 2, 554))

    def _build_settings_page(self) -> None:
        settings = self.highscore.settings

        def music(value: float) -> None:
            self.sound.set_music_volume(value)
            settings["music_volume"] = value

        def sfx(value: float) -> None:
            self.sound.set_sfx_volume(value)
            settings["sfx_volume"] = value

        def quality(index: int) -> None:
            settings["quality"] = index
            self._apply_quality(index)

        def fullscreen(value: bool) -> None:
            self._set_fullscreen(value)

        def fps(value: bool) -> None:
            self.show_fps = value
            settings["show_fps"] = value

        def shake(value: bool) -> None:
            self.screen_shake_on = value
            settings["screen_shake"] = value

        def reduce(value: bool) -> None:
            self.reduce_effects = value
            self.background.reduce_effects = value
            settings["reduce_effects"] = value

        def contrast(value: bool) -> None:
            self.high_contrast = value
            settings["high_contrast"] = value

        rows = [
            Slider((28, 78, 344, 50), "MÚSICA", self.sound.music_volume, music),
            Slider((28, 132, 344, 50), "EFEITOS SONOROS", self.sound.sfx_volume, sfx),
            Selector((28, 190, 344, 60), "QUALIDADE GRÁFICA", list(QUALITY_NAMES), self.quality, quality,
                     hint=lambda i: ("Para computadores mais fracos", "Equilibrada", "Todos os efeitos")[i]),
        ]
        y = 258
        if not WEB:
            rows.append(Toggle((28, y, 344, 42), "TELA CHEIA  (F11)", bool(settings["fullscreen"]), fullscreen))
            y += 46
        rows += [
            Toggle((28, y, 344, 42), "MOSTRAR FPS", self.show_fps, fps),
            Toggle((28, y + 46, 344, 42), "TREMOR E IMPACTO NA TELA", self.screen_shake_on, shake),
            Toggle((28, y + 92, 344, 42), "EFEITOS REDUZIDOS", self.reduce_effects, reduce),
            Toggle((28, y + 138, 344, 42), "ALTO CONTRASTE", self.high_contrast, contrast),
        ]
        back = Button((60, 560, 280, 52), "VOLTAR", self.close_settings, "primary", icon=back_icon)
        self.pages[State.SETTINGS] = MenuPage(rows + [back], on_back=self.close_settings,
                                              default_focus=len(rows))

    def _build_help_page(self) -> None:
        back = Button((60, 560, 280, 52), "VOLTAR", lambda: self.goto(self._back_to_title), "primary",
                      icon=back_icon)
        self.pages[State.HELP] = MenuPage([back], on_back=lambda: self.goto(self._back_to_title))

    def _set_fullscreen(self, value: bool) -> None:
        self.highscore.settings["fullscreen"] = value
        is_full = bool(pygame.display.get_surface().get_flags() & pygame.FULLSCREEN)
        if value != is_full:
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                pass

    def _build_pause_page(self) -> None:
        buttons = [
            Button((70, 262, 260, 54), "CONTINUAR", self.resume, "primary", icon=play_icon),
            Button((70, 326, 260, 46), "REINICIAR", self._restart_from_pause, "secondary", icon=retry_icon),
            Button((70, 382, 260, 46), "CONFIGURAÇÕES",
                   lambda: self.open_settings(State.PAUSED), "ghost", icon=gear_icon),
            Button((70, 438, 260, 46), "MENU PRINCIPAL", lambda: self.goto(self.go_to_menu), "danger",
                   icon=home_icon),
        ]
        self.pages[State.PAUSED] = MenuPage(buttons, on_back=self.resume)

    def _restart_from_pause(self) -> None:
        self._finish_run()
        self.goto(self.start_game, "iris", (WIDTH // 2, 340))

    def _build_gameover_page(self) -> None:
        buttons = [
            Button((52, 428, 296, 56), "JOGAR DE NOVO", self._play_again, "primary", icon=retry_icon,
                   font="heading"),
            Button((52, 494, 142, 46), "MENU", lambda: self.goto(self.go_to_menu), "ghost", icon=home_icon),
            Button((206, 494, 142, 46), "LOJA", self._open_hub_from_game_over, "secondary", icon=coin_icon),
        ]
        self.pages[State.GAME_OVER] = MenuPage(buttons, on_back=lambda: self.goto(self.go_to_menu))

    def _open_hub_from_game_over(self) -> None:
        self.hub_return = State.GAME_OVER
        self.goto(self._enter_hub)

    def _play_again(self) -> None:
        self.goto(self.start_game, "iris", (WIDTH // 2, 456))

    def _build_victory_page(self) -> None:
        buttons = [
            Button((52, 484, 296, 54), "CONTINUAR VOANDO", self._continue_after_victory, "primary",
                   icon=play_icon),
            Button((52, 546, 296, 44), "MENU PRINCIPAL", lambda: self.goto(self.go_to_menu), "ghost",
                   icon=home_icon),
        ]
        self.pages[State.VICTORY] = MenuPage(buttons)

    def _continue_after_victory(self) -> None:
        self.state = State.PLAYING
        self.resume_timer = RESUME_COUNTDOWN
        self.sound.duck(1.0)

    def _enter_victory(self) -> None:
        """Campanha concluída: derrotou o último chefe da Aventura."""
        self.victory_given = True
        self.victory_bonus = VICTORY_COINS
        self.progress.add_coins(VICTORY_COINS)
        self.progress.stats["campaigns"] += 1
        self.state = State.VICTORY
        self.victory_timer = 0.0
        self.flap_buffer = 0.0
        self.sound.play("win")
        self.sound.duck(0.3, 4.0)
        self.toasts.push("CAMPANHA CONCLUÍDA!", "achievement", 3.2)
        self._spawn_confetti(WIDTH // 2, 260, 90, 1.3)
        for message in self.progress.refresh():
            self.toasts.push(message, "achievement")

    # ------------------------------------------------------------------ entrada
    def _page(self):
        return self.pages.get(self.state)

    def _ui_update(self, dt: float) -> None:
        page = self._page()
        if page is None:
            return
        if self.state is State.GAME_OVER:           # bloqueio curto para não reiniciar sem querer
            for widget in page.widgets:
                widget.enabled = self.over_timer >= RESTART_DELAY
        page.update(dt, pygame.mouse.get_pos(), self.ui)

    def _ui_key(self, key: int) -> bool:
        page = self._page()
        return bool(page and page.key(key, self.ui))

    def _ui_pointer_down(self, pos) -> bool:
        page = self._page()
        return bool(page and page.pointer_down(pos, self.ui))

    def _ui_pointer_move(self, pos) -> None:
        page = self._page()
        if page:
            page.pointer_move(pos, self.ui)

    def _ui_pointer_up(self, pos) -> None:
        page = self._page()
        if page:
            page.pointer_up(pos, self.ui)

    # ------------------------------------------------------------------ utilidades de desenho
    def _hero_frame(self, scale: float, locked: bool = False):
        """Quadro animado do personagem escolhido, ampliado (guardado em cache)."""
        sequence = Bird.FLAP_SEQUENCE
        frame_id = sequence[int(self.clock_time / 0.09) % len(sequence)]
        key = (self.character_index, self.skin, self.hat, frame_id, round(scale * 10), locked)
        image = self.hero_cache.get(key)
        if image is None:
            if len(self.hero_cache) > 80:
                self.hero_cache.clear()
            frame = self.bird.frames[frame_id]
            image = pygame.transform.smoothscale(
                frame, (int(frame.get_width() * scale), int(frame.get_height() * scale)))
            if locked:
                image = image.copy()
                image.fill((22, 30, 52), special_flags=pygame.BLEND_RGB_MULT)
                image.fill((40, 52, 86), special_flags=pygame.BLEND_RGB_ADD)
            self.hero_cache[key] = image
        return image

    def _draw_character_card(self, ctx, surface, widget, focused: bool) -> None:
        rect = widget.rect
        character_id = CHARACTER_IDS[self.character_index]
        hint, accent = CHARACTER_INFO[character_id]
        unlocked = self.progress.is_unlocked(self.character_index)
        draw_panel(surface, rect, fill=(26, 44, 80), edge=accent if focused else (96, 126, 178), radius=20)
        fonts, text = ctx.fonts, ctx.text
        # retrato com brilho da cor do personagem
        portrait = (rect.x + 84, rect.centery - 6)
        LIGHT.add_glow(surface, portrait, 74, accent, 0.5 if unlocked else 0.15)
        pygame.draw.circle(surface, NAVY, portrait, 62)
        pygame.draw.circle(surface, (30, 50, 90), portrait, 58)
        pygame.draw.circle(surface, accent if unlocked else (84, 96, 126), portrait, 58, 2)
        bob = int(math.sin(self.clock_time * 3.0) * 3) if unlocked else 0
        hero = self._hero_frame(1.55, not unlocked)
        surface.blit(hero, hero.get_rect(center=(portrait[0], portrait[1] + bob)))
        if not unlocked:
            lx, ly = portrait
            pygame.draw.rect(surface, NAVY, (lx - 15, ly - 4, 30, 24), border_radius=6)
            pygame.draw.rect(surface, (232, 238, 248), (lx - 13, ly - 2, 26, 20), border_radius=5)
            pygame.draw.arc(surface, (232, 238, 248), (lx - 10, ly - 20, 20, 24), 0, math.pi, 4)
            pygame.draw.circle(surface, (40, 50, 80), (lx, ly + 8), 3)
        # textos
        tx = rect.x + 160
        text.draw(surface, CHARACTER_NAMES[self.character_index], fonts.heading, (tx, rect.y + 38),
                  accent, NAVY, 3, anchor="midleft", max_width=rect.width - 200)
        pill = pygame.Rect(tx, rect.y + 60, rect.width - 196, 22)
        rounded_rect(surface, (14, 26, 52), pill, 11)
        text.draw(surface, hint if unlocked else "BLOQUEADO", fonts.small, pill.center, (235, 240, 248), None, 1,
                  max_width=pill.width - 8)
        if unlocked:
            lines = wrap_text(fonts.small, " ".join(CHARACTER_DESC[character_id]), rect.width - 190, 4)
            for index, line in enumerate(lines):
                text.draw(surface, line, fonts.small, (tx, rect.y + 102 + index * 17), (190, 206, 232), None, 1,
                          anchor="midleft")
        else:
            current, goal = self.progress.unlock_progress(self.character_index)
            requirement = CHARACTER_UNLOCKS[character_id][2]
            text.draw(surface, requirement, fonts.small, (tx, rect.y + 100), (255, 226, 150), None, 1,
                      anchor="midleft", max_width=rect.width - 186)
            bar = pygame.Rect(tx, rect.y + 116, rect.width - 196, 10)
            rounded_rect(surface, NAVY, bar.inflate(4, 4), 7)
            rounded_rect(surface, (30, 46, 80), bar, 5)
            fill = bar.copy()
            fill.width = max(4, int(bar.width * current / max(1, goal)))
            rounded_rect(surface, GOLD, fill, 5)
            text.draw(surface, f"{current}/{goal}", fonts.small, (bar.right, bar.bottom + 12), (190, 206, 232),
                      None, 1, anchor="midright")
        # setas laterais e pontinhos de posição
        wiggle = int(math.sin(self.clock_time * 6.0) * 2) if focused else 0
        for sign, x in ((-1, rect.x + 14), (1, rect.right - 14)):
            cx = x + sign * wiggle * -1
            pygame.draw.polygon(surface, NAVY, [(cx - sign * 8, rect.centery), (cx + sign * 5, rect.centery - 11),
                                                 (cx + sign * 5, rect.centery + 11)])
            pygame.draw.polygon(surface, WHITE, [(cx - sign * 6, rect.centery), (cx + sign * 3, rect.centery - 8),
                                                  (cx + sign * 3, rect.centery + 8)])
        total = len(CHARACTER_NAMES)
        for index in range(total):
            dot_x = rect.centerx - (total - 1) * 7 + index * 14
            color = accent if index == self.character_index else (
                (96, 126, 178) if self.progress.is_unlocked(index) else (52, 64, 94))
            pygame.draw.circle(surface, color, (dot_x, rect.bottom - 14), 4 if index == self.character_index else 3)

    # ------------------------------------------------------------------ MENU PRINCIPAL
    def _draw_title_menu(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        t = self.clock_time
        surface.blit(self.dim_soft, (0, 0))
        _, accent = CHARACTER_INFO[CHARACTER_IDS[self.character_index]]
        # herói animado com brilho
        hero_y = 238 + int(math.sin(t * 2.2) * 6)
        LIGHT.add_glow(surface, (WIDTH // 2, hero_y), 110, accent, 0.55)
        hero = self._hero_frame(2.3)
        shadow_scale = 1.0 - 0.1 * math.sin(t * 2.2)
        LIGHT.draw_ground_shadow(surface, WIDTH // 2, 322, 160 + 18 * math.sin(t * 2.2), int(88 * shadow_scale))
        surface.blit(hero, hero.get_rect(center=(WIDTH // 2, hero_y)))
        # logotipo
        bob = int(math.sin(t * 2.0) * 3)
        text.draw(surface, "DRAGÃO", fonts.title, (WIDTH // 2, 62 + bob), WHITE, (84, 44, 140), 5, scale=1.15)
        text.draw(surface, "PY", fonts.title, (WIDTH // 2, 118 + bob), GOLD, (140, 70, 20), 5, scale=1.1)
        for side in (-1, 1):
            draw_star(surface, (WIDTH // 2 + side * 78, 118 + bob), 9, t * 1.3 * side)
        ribbon = pygame.Rect(0, 0, 190, 26)
        ribbon.center = (WIDTH // 2, 156)
        rounded_rect(surface, NAVY, ribbon.inflate(4, 4), 14)
        rounded_rect(surface, (84, 44, 140), ribbon, 12)
        text.draw(surface, "AVENTURA AÉREA", fonts.small, ribbon.center, (236, 226, 255), None, 1)
        # moedas e recorde
        badge = pygame.Rect(14, 14, 108, 32)
        draw_panel(surface, badge, radius=14)
        draw_icon("coin", surface, (badge.x + 20, badge.centery), 16)
        text.draw(surface, str(self.progress.coins), fonts.small, (badge.x + 62, badge.centery), WHITE, None, 1,
                  max_width=60)
        text.draw(surface, f"RECORDE  {self.highscore.best}", fonts.small, (WIDTH // 2, 606),
                  (214, 226, 246), NAVY, 2)
        text.draw(surface, f"{TITLE} v3" if WEB else f"{TITLE} v3  •  M som  •  N música  •  F11 tela cheia",
                  fonts.small, (WIDTH // 2, 624), (150, 176, 214), None, 1, max_width=WIDTH - 20)
        self.pages[State.MENU].draw(self.ui, surface)

    # ------------------------------------------------------------------ SELEÇÃO
    def _draw_select(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        surface.blit(self.dim_soft, (0, 0))
        surface.blit(self.dim_soft, (0, 0))
        text.draw(surface, "PREPARAR VOO", fonts.heading, (WIDTH // 2, 34), WHITE, (60, 40, 120), 4)
        self.pages[State.SELECT].draw(self.ui, surface)
        # painel de recorde
        record_rect = pygame.Rect(24, 470, 352, 48)
        draw_panel(surface, record_rect, radius=14)
        mode_id = self.mode_id
        if mode_id == "daily":
            record = self.progress.daily_best()
        else:
            record = self.highscore.best_for(self.difficulty_index, self.character_index, mode_id)
        shown = "-" if mode_id in ("zen", "duo") else str(record)
        text.draw(surface, "RECORDE", fonts.small, (record_rect.x + 18, record_rect.y + 14), (150, 176, 214),
                  None, 1, anchor="midleft")
        text.draw(surface, shown, fonts.heading, (record_rect.x + 18, record_rect.y + 34), GOLD, None, 1,
                  anchor="midleft")
        text.draw(surface, "GERAL", fonts.small, (record_rect.centerx, record_rect.y + 14), (150, 176, 214), None, 1)
        text.draw(surface, str(self.highscore.best), fonts.heading, (record_rect.centerx, record_rect.y + 34),
                  WHITE, None, 1)
        text.draw(surface, "MOEDAS", fonts.small, (record_rect.right - 18, record_rect.y + 14),
                  (150, 176, 214), None, 1, anchor="midright")
        draw_icon("coin", surface, (record_rect.right - 92, record_rect.y + 34), 16)
        text.draw(surface, str(self.progress.coins), fonts.heading,
                  (record_rect.right - 18, record_rect.y + 34), GOLD, None, 1, anchor="midright", max_width=70)
        text.draw(surface, "← → ajusta  •  V personagem  •  G modo  •  C desafio  •  B loja", fonts.small,
                  (WIDTH // 2, 604), (170, 190, 220), NAVY, 2, max_width=WIDTH - 20)
        text.draw(surface, "Esc volta", fonts.small, (WIDTH // 2, 624), (140, 160, 190), None, 1)

    # ------------------------------------------------------------------ CONFIGURAÇÕES
    def _draw_settings(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        if not self._world_visible():
            surface.blit(self.dim_soft, (0, 0))
        else:
            surface.blit(self.dim, (0, 0))
        text.draw(surface, "CONFIGURAÇÕES", fonts.heading, (WIDTH // 2, 36), WHITE, (60, 40, 120), 4)
        draw_panel(surface, pygame.Rect(16, 62, WIDTH - 32, 490), fill=(20, 34, 64), radius=22)
        self.pages[State.SETTINGS].draw(self.ui, surface)

    # ------------------------------------------------------------------ COMO JOGAR
    def _draw_help(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        surface.blit(self.dim_soft, (0, 0))
        text.draw(surface, "COMO JOGAR", fonts.heading, (WIDTH // 2, 36), WHITE, (60, 40, 120), 4)
        draw_panel(surface, pygame.Rect(16, 62, WIDTH - 32, 490), fill=(20, 34, 64), radius=22)
        for label, x in (("AÇÃO", 34), ("TECLADO", 160), ("CONTROLE", 272)):
            text.draw(surface, label, fonts.small, (x, 84), GOLD, None, 1, anchor="midleft")
        rows = [row for row in HELP_CONTROLS if not (WEB and row[0] in WEB_HIDDEN_HELP)]
        for index, (action, keyboard, pad) in enumerate(rows):
            y = 110 + index * 30
            text.draw(surface, action, fonts.small, (34, y), WHITE, None, 1, anchor="midleft", max_width=118)
            text.draw(surface, keyboard, fonts.small, (160, y), (200, 216, 240), None, 1,
                      anchor="midleft", max_width=104)
            text.draw(surface, pad, fonts.small, (272, y), (200, 216, 240), None, 1,
                      anchor="midleft", max_width=98)
        text.draw(surface, "Na tela, toque para pular; os botões redondos pausam e usam a habilidade.",
                  fonts.small, (WIDTH // 2, 326), (170, 190, 220), None, 1, max_width=336)
        text.draw(surface, "DICAS", fonts.small, (34, 360), GOLD, None, 1, anchor="midleft")
        for index, tip in enumerate(HELP_TIPS):
            text.draw(surface, f"•  {tip}", fonts.small, (34, 386 + index * 30), WHITE, None, 1,
                      anchor="midleft", max_width=336)
        self.pages[State.HELP].draw(self.ui, surface)

    # ------------------------------------------------------------------ PAUSA
    def _draw_pause(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        surface.blit(self.dim, (0, 0))
        panel = pygame.Rect(46, 164, WIDTH - 92, 340)
        draw_panel(surface, panel, fill=(22, 38, 70), radius=24)
        text.draw(surface, "PAUSADO", fonts.title, (WIDTH // 2, 208), GOLD, (140, 70, 20), 5, scale=0.9)
        minutes, seconds = divmod(int(self.run_time), 60)
        text.draw(surface, f"{self.score} pontos  •  {minutes:02d}:{seconds:02d}", fonts.small,
                  (WIDTH // 2, 244), (200, 216, 240), None, 1)
        self.pages[State.PAUSED].draw(self.ui, surface)

    # ------------------------------------------------------------------ VITÓRIA
    def _draw_trophy(self, surface, cx: int, cy: int, scale: float, t: float) -> None:
        s = scale
        LIGHT.add_glow(surface, (cx, cy), int(120 * s), (255, 220, 110), 0.7)
        # base e haste
        pygame.draw.rect(surface, NAVY, (cx - 34 * s, cy + 46 * s, 68 * s, 16 * s), border_radius=int(5 * s))
        pygame.draw.rect(surface, (214, 150, 40), (cx - 31 * s, cy + 48 * s, 62 * s, 11 * s), border_radius=int(4 * s))
        pygame.draw.rect(surface, NAVY, (cx - 10 * s, cy + 26 * s, 20 * s, 24 * s))
        pygame.draw.rect(surface, (240, 180, 60), (cx - 7 * s, cy + 26 * s, 14 * s, 24 * s))
        # alças
        for sign in (-1, 1):
            pygame.draw.circle(surface, NAVY, (int(cx + sign * 40 * s), int(cy - 4 * s)), int(17 * s), int(7 * s))
            pygame.draw.circle(surface, (255, 214, 90), (int(cx + sign * 40 * s), int(cy - 4 * s)), int(15 * s), int(4 * s))
        # taça
        cup = [(cx - 40 * s, cy - 36 * s), (cx + 40 * s, cy - 36 * s), (cx + 30 * s, cy + 18 * s), (cx + 12 * s, cy + 32 * s),
               (cx - 12 * s, cy + 32 * s), (cx - 30 * s, cy + 18 * s)]
        pygame.draw.polygon(surface, NAVY, cup)
        inner = [(cx - 36 * s, cy - 32 * s), (cx + 36 * s, cy - 32 * s), (cx + 27 * s, cy + 16 * s),
                 (cx + 10 * s, cy + 28 * s), (cx - 10 * s, cy + 28 * s), (cx - 27 * s, cy + 16 * s)]
        pygame.draw.polygon(surface, (255, 204, 70), inner)
        pygame.draw.polygon(surface, (255, 238, 150), [(cx - 30 * s, cy - 28 * s), (cx - 14 * s, cy - 28 * s),
                                                       (cx - 10 * s, cy + 10 * s), (cx - 22 * s, cy + 6 * s)])
        draw_star(surface, (cx, cy - 6 * s), int(14 * s), t * 1.5)

    def _draw_victory(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        surface.blit(self.dim, (0, 0))
        ease = ease_out_cubic(clamp(self.victory_timer / 0.7, 0.0, 1.0))
        bounce = 1.0 + 0.06 * math.sin(self.clock_time * 4.0)
        self._draw_trophy(surface, WIDTH // 2, int(lerp(-90, 118, ease)), 0.95 * bounce, self.clock_time)
        text.draw(surface, "VITÓRIA!", fonts.title, (WIDTH // 2, int(lerp(-40, 232, ease))), GOLD,
                  (140, 70, 20), 6, scale=1.0 + 0.05 * math.sin(self.clock_time * 5.0))
        text.draw(surface, "Campanha da Aventura concluída", fonts.small, (WIDTH // 2, 286), WHITE, NAVY, 2)
        panel = pygame.Rect(48, 308, WIDTH - 96, 124)
        draw_panel(surface, panel, fill=(22, 38, 70), radius=18)
        minutes, seconds = divmod(int(self.run_time), 60)
        rows = (("PONTOS", str(self.score)), ("CHEFES DERROTADOS", str(self.bosses_run)),
                ("ESTRELAS", str(self.stars_collected)), ("TEMPO", f"{minutes:02d}:{seconds:02d}"))
        for index, (label, value) in enumerate(rows):
            y = panel.y + 20 + index * 28
            text.draw(surface, label, fonts.small, (panel.x + 20, y), (170, 192, 226), None, 1, anchor="midleft")
            text.draw(surface, value, fonts.body, (panel.right - 20, y), WHITE, None, 1, anchor="midright")
        pulse = 0.8 + 0.2 * math.sin(self.clock_time * 6.0)
        text.draw(surface, f"+{self.victory_bonus} MOEDAS DE BÔNUS", fonts.body, (WIDTH // 2, 456),
                  GOLD, NAVY, 3, scale=pulse + 0.2)
        self.pages[State.VICTORY].draw(self.ui, surface)

    # ------------------------------------------------------------------ GAME OVER
    def _draw_game_over(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        timer = self.over_timer
        ease = ease_out_cubic(timer / PANEL_SLIDE_TIME)
        text.draw(surface, "FIM DE JOGO", fonts.title, (WIDTH // 2, int(100 - (1 - ease) * 220)),
                  YELLOW, OUTLINE, 4, max_width=WIDTH - 40)
        duo_done = self.mode_id == "duo" and None not in self.duo_scores
        if not duo_done:
            text.draw(surface,
                      f"{CHARACTER_NAMES[self.character_index]}  |  {MODES[self.mode_index][1]}  |  "
                      f"{DIFFICULTIES[self.difficulty_index][0]}  |  ESTRELAS {self.stars_collected}",
                      fonts.small, (WIDTH // 2, 144), WHITE, OUTLINE, 2, max_width=WIDTH - 24)
        panel_w, panel_h = 320, 220
        px = (WIDTH - panel_w) // 2
        py = int(172 + (1 - ease) * 460)
        draw_panel(surface, pygame.Rect(px, py, panel_w, panel_h), fill=PANEL_BG, edge=(255, 255, 255), radius=18)
        # medalha com "pop" e brilho
        medal_k = clamp((timer - 0.55) / 0.45, 0.0, 1.0)
        radius = int(38 * (ease_out_cubic(medal_k) + 0.18 * math.sin(medal_k * math.pi)))
        medal = medal_for(self.score)
        if radius > 4:
            self._draw_medal(surface, (px + 72, py + 100), radius)
            if medal and medal_k >= 1.0:
                draw_star(surface, (px + 72 + 30, py + 100 - 30), 6, self.clock_time * 2.0)
        text.draw(surface, medal[1] if medal else "Sem medalha", fonts.small, (px + 72, py + 160),
                  OUTLINE, None, max_width=130)
        # contagem da pontuação
        counted = int(self.score * clamp((timer - 0.25) / 0.8, 0.0, 1.0))
        col_x = px + 222
        text.draw(surface, "PONTOS", fonts.small, (col_x, py + 36), ORANGE, None)
        text.draw(surface, str(counted), fonts.heading, (col_x, py + 72), WHITE, OUTLINE, 3,
                  scale=1.0 + (0.2 * math.sin(timer * 30) if counted < self.score else 0.0))
        text.draw(surface, "RECORDE", fonts.small, (col_x, py + 118), ORANGE, None)
        if self.mode_id == "daily":
            record = str(self.progress.daily_best())
        elif self.mode_id in ("zen", "duo"):
            record = "-"
        else:
            record = str(self.highscore.best_for(self.difficulty_index, self.character_index, self.mode_id))
        text.draw(surface, record, fonts.heading, (col_x, py + 152), WHITE, OUTLINE, 3)
        if self.new_record and timer > 0.7:
            badge = pygame.Rect(0, 0, 100, 26)
            badge.center = (px + panel_w - 74, py + 188)
            pulse = 1.0 + 0.08 * math.sin(self.clock_time * 9.0)
            badge = badge.inflate(int(badge.width * (pulse - 1)), int(badge.height * (pulse - 1)))
            rounded_rect(surface, OUTLINE, badge.inflate(4, 4), 12)
            rounded_rect(surface, RED, badge, 10)
            text.draw(surface, "NOVO RECORDE!", fonts.small, badge.center, WHITE, None, 1, max_width=badge.width - 6)
        if self.run_coins > 0 and timer > 0.9:
            draw_icon("coin", surface, (px + 22, py + panel_h - 22), 14)
            text.draw(surface, f"+{self.run_coins}", fonts.small, (px + 38, py + panel_h - 22), (120, 78, 18),
                      None, 1, anchor="midleft")
        if self.mode_id == "duo" and duo_done:
            first, second = self.duo_scores
            result = "EMPATE!" if first == second else f"JOGADOR {1 if first > second else 2} VENCEU!"
            banner = pygame.Rect(0, 0, WIDTH - 60, 32)
            banner.center = (WIDTH // 2, 146)
            rounded_rect(surface, OUTLINE, banner, 14)
            rounded_rect(surface, (255, 214, 90), banner.inflate(-6, -6), 11)
            text.draw(surface, f"J1 {first}  x  J2 {second}   {result}", fonts.small, banner.center, OUTLINE,
                      None, 1, max_width=banner.width - 12)
        if timer >= 0.3:
            self.pages[State.GAME_OVER].draw(self.ui, surface)

    # ------------------------------------------------------------------ HUD
    def _draw_hud(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        # --- placar
        surface.blit(self.hud_plate, (WIDTH // 2 - 88, 20))
        scale = 1.0 + 0.35 * (self.score_pop / SCORE_POP_TIME)
        text.draw(surface, str(self.score), fonts.score, (WIDTH // 2, 52), WHITE, OUTLINE, 4, scale=scale)
        # --- desafio da partida
        kind, label, goal, reward = CHALLENGES[self.challenge_index]
        chip = pygame.Rect(0, 0, 196, 24)
        chip.center = (WIDTH // 2, 100)
        rounded_rect(surface, NAVY, chip.inflate(4, 4), 13)
        rounded_rect(surface, (26, 42, 76), chip, 11)
        fraction = 1.0 if self.challenge_complete else clamp(self.challenge_progress / max(1, goal), 0.0, 1.0)
        if fraction > 0:
            fill = chip.copy()
            fill.width = max(12, int(chip.width * fraction))
            rounded_rect(surface, (68, 186, 142) if self.challenge_complete else (200, 150, 40), fill, 11)
        caption = (f"COMPLETO!  +{reward}" if self.challenge_complete
                   else f"{label}  {min(self.challenge_progress, goal)}/{goal}")
        text.draw(surface, caption, fonts.small, chip.center, WHITE, NAVY, 2, max_width=chip.width - 12)
        if self.challenge_reward_timer > 0:
            pulse = 1.0 + 0.25 * math.sin(self.clock_time * 14)
            LIGHT.draw_ring(surface, chip.center, 100, 3, (255, 232, 120), int(180 * min(1.0, self.challenge_reward_timer)))
            del pulse
        # --- vida, escudos, vento, modo
        self._draw_lives(surface)
        self._draw_wind_chip(surface)
        self._draw_mode_badge(surface)
        self._draw_effect_pills(surface)
        if self.combo >= 2:
            bonus = min(COMBO_MAX_BONUS, 1 + self.combo // COMBO_STEP)
            pulse = 1.0 + 0.06 * math.sin(self.clock_time * 10)
            text.draw(surface, f"COMBO x{self.combo}  +{bonus}", fonts.small, (WIDTH // 2, 154 if self._active_effects() else 128),
                      (255, 224, 144), OUTLINE, 3, scale=pulse)
        # --- aviso de clima
        if self.stage_banner[1] > 0:
            remaining = self.stage_banner[1]
            alpha = int(255 * clamp(min(remaining / 0.5, (2.6 - remaining) / 0.35), 0.0, 1.0))
            text.draw(surface, self.stage_banner[0], fonts.heading, (WIDTH // 2, 232), WHITE, (50, 70, 110), 4,
                      alpha=alpha, scale=1.0 + 0.1 * (1 - alpha / 255))
        if self.show_fps:
            text.draw(surface, f"{self.fps_value:0.0f} FPS", fonts.small, (8, HEIGHT - 12), (190, 255, 190),
                      NAVY, 2, anchor="midleft")

    def _draw_lives(self, surface) -> None:
        """Corações (vida extra) e escudos do Dragão numa fileira, canto superior esquerdo."""
        x = 22
        for _ in range(self.hearts):
            cx, cy = x, 78
            pygame.draw.circle(surface, OUTLINE, (cx - 4, cy - 2), 7)
            pygame.draw.circle(surface, OUTLINE, (cx + 4, cy - 2), 7)
            pygame.draw.polygon(surface, OUTLINE, [(cx - 11, cy), (cx + 11, cy), (cx, cy + 13)])
            pygame.draw.circle(surface, (255, 100, 140), (cx - 4, cy - 2), 5)
            pygame.draw.circle(surface, (255, 100, 140), (cx + 4, cy - 2), 5)
            pygame.draw.polygon(surface, (255, 100, 140), [(cx - 8, cy), (cx + 8, cy), (cx, cy + 10)])
            pygame.draw.circle(surface, WHITE, (cx - 5, cy - 4), 1)
            x += 26
        shields = self.dragon_shields if self.is_dragon else 0
        for _ in range(shields):
            cx, cy = x, 78
            body = [(cx - 10, cy - 9), (cx + 10, cy - 9), (cx + 10, cy + 2), (cx, cy + 12), (cx - 10, cy + 2)]
            pygame.draw.polygon(surface, OUTLINE, [(px - (1 if px < cx else -1), py) for px, py in body])
            pygame.draw.polygon(surface, (92, 199, 255), body)
            pygame.draw.polygon(surface, (205, 244, 255), [(cx - 6, cy - 6), (cx + 1, cy - 6), (cx - 1, cy + 3), (cx - 6, cy)])
            x += 26

    def _draw_wind_chip(self, surface) -> None:
        wind = self.background.wind_speed()
        if abs(wind) < 4.0:
            return
        chip = pygame.Rect(12, 100, 66, 22)
        rounded_rect(surface, NAVY, chip.inflate(4, 4), 12)
        rounded_rect(surface, (30, 52, 90), chip, 10)
        direction = 1 if wind > 0 else -1
        ax, ay = chip.x + 16, chip.centery
        pygame.draw.polygon(surface, (190, 224, 250),
                            [(ax - direction * 7, ay - 5), (ax + direction * 4, ay - 5), (ax + direction * 4, ay - 9),
                             (ax + direction * 10, ay), (ax + direction * 4, ay + 9), (ax + direction * 4, ay + 5),
                             (ax - direction * 7, ay + 5)])
        self.text.draw(surface, f"{int(abs(wind))}", self.assets.fonts.small, (chip.x + 46, chip.centery),
                       (210, 232, 250), None, 1)

    def _draw_mode_badge(self, surface) -> None:
        mode_id = self.mode_id
        if mode_id == "classic":
            return
        label = f"JOGADOR {self.duo_turn + 1}" if mode_id == "duo" else MODES[self.mode_index][1]
        badge = pygame.Rect(0, 0, 96, 22)
        badge.topright = (WIDTH - 10, 62)
        rounded_rect(surface, NAVY, badge.inflate(4, 4), 12)
        rounded_rect(surface, (84, 44, 140), badge, 10)
        self.text.draw(surface, label, self.assets.fonts.small, badge.center, (236, 226, 255), None, 1,
                       max_width=badge.width - 8)

    # ------------------------------------------------------------------ botões de jogo
    def _ability_info(self) -> dict:
        """Estado do botão de habilidade: cargas, progresso de estrelas e recarga."""
        info = {"charges": 0, "max": self.max_charges, "progress": 0.0, "cooldown": None,
                "ready": self._ability_ready(), "accent": CHARACTER_INFO[CHARACTER_IDS[self.character_index]][1]}
        if self.is_frog:
            info.update(charges=None, cooldown=1.0 - self.star_pull_cooldown / max(0.01, STAR_PULL_COOLDOWN * self.progress.cooldown_scale()))
        elif self.is_ninja:
            info.update(charges=None, cooldown=1.0 - self.ninja_cooldown / max(0.01, NINJA_COOLDOWN * self.progress.cooldown_scale()))
        elif self.is_bird:
            info.update(charges=self.bird_dash_charges, progress=self.bird_dash_star_charge / BIRD_DASH_STAR_COST)
        elif self.is_dragon:
            info.update(charges=self.dragon_breath_charges, progress=self.dragon_breath_star_charge / DRAGON_BREATH_STAR_COST)
        else:
            info.update(charges=self.gen_charges, progress=self.gen_star_charge / ABILITY_STAR_COST)
        return info

    def _draw_round_button(self, surface, rect: pygame.Rect, base, light, dark, pressed: bool = False) -> None:
        center = rect.center
        radius = rect.width // 2
        pygame.draw.circle(surface, NAVY, (center[0], center[1] + 4), radius + 1)
        pygame.draw.circle(surface, NAVY, center, radius + 1)
        pygame.draw.circle(surface, dark, center, radius - 1)
        pygame.draw.circle(surface, base, (center[0], center[1] - 2), radius - 3)
        pygame.draw.circle(surface, light, (center[0] - radius // 3, center[1] - radius // 2), max(3, radius // 4))

    def _draw_buttons(self, surface) -> None:
        playing = self.state is State.PLAYING
        # --- som (sempre) e pausa (durante o voo)
        self._draw_round_button(surface, SOUND_BUTTON, (132, 70, 200), (190, 140, 240), (80, 40, 140))
        x, y = SOUND_BUTTON.center
        pygame.draw.polygon(surface, WHITE, [(x - 11, y - 5), (x - 5, y - 5), (x + 3, y - 12),
                                             (x + 3, y + 12), (x - 5, y + 5), (x - 11, y + 5)])
        if self.sound.muted:
            pygame.draw.line(surface, RED, (x - 13, y + 13), (x + 13, y - 13), 4)
        else:
            pygame.draw.arc(surface, WHITE, (x - 5, y - 10, 18, 20), -1.0, 1.0, 3)
        if playing:
            self._draw_round_button(surface, PAUSE_BUTTON, (132, 70, 200), (190, 140, 240), (80, 40, 140))
            for dx in (-8, 3):
                pygame.draw.rect(surface, WHITE, (PAUSE_BUTTON.centerx + dx, PAUSE_BUTTON.centery - 10, 6, 20),
                                 border_radius=2)
            if self.ai_enabled:
                ai_badge = pygame.Rect(WIDTH // 2 - 34, HEIGHT - 28, 68, 22)
                rounded_rect(surface, (34, 74, 99), ai_badge, 11)
                rounded_rect(surface, (137, 231, 180), ai_badge, 11, 2)
                self.text.draw(surface, "IA ATIVA", self.assets.fonts.small, ai_badge.center, WHITE, OUTLINE, 1)
            self._draw_ability_button(surface)

    def _draw_ability_button(self, surface) -> None:
        info = self._ability_info()
        rect = ABILITY_BUTTON
        center = rect.center
        accent = info["accent"]
        ready = info["ready"]
        pulse = 0.5 + 0.5 * math.sin(self.clock_time * 6.0)
        if ready:
            LIGHT.add_glow(surface, center, 46, accent, 0.35 + 0.25 * pulse)
            base, light, dark = accent, tuple(min(255, c + 60) for c in accent), tuple(c // 2 for c in accent)
        else:
            base, light, dark = (88, 98, 128), (132, 142, 172), (52, 58, 84)
        self._draw_round_button(surface, rect, base, light, dark)
        # anel de energia (progresso das estrelas até a próxima carga) ou recarga
        ring = rect.inflate(14, 14)
        pygame.draw.circle(surface, (22, 34, 62), center, ring.width // 2, 5)
        fraction = info["cooldown"] if info["cooldown"] is not None else info["progress"]
        if info["cooldown"] is None and info["charges"] and info["charges"] >= info["max"]:
            fraction = 1.0
        if fraction and fraction > 0.01:
            color = YELLOW if info["cooldown"] is not None else (255, 214, 90)
            pygame.draw.arc(surface, color, ring, -math.pi / 2, -math.pi / 2 + math.tau * clamp(fraction, 0.0, 1.0), 5)
        self._draw_ability_icon(surface, center, CHARACTER_IDS[self.character_index], ready)
        # cargas (bolinhas) abaixo do botão e número no canto
        charges, maximum = info["charges"], info["max"]
        if charges is not None:
            for index in range(maximum):
                px = center[0] - (maximum - 1) * 8 + index * 16
                pygame.draw.circle(surface, NAVY, (px, rect.bottom + 14), 7)
                pygame.draw.circle(surface, GOLD if index < charges else (50, 62, 92), (px, rect.bottom + 14), 5)
            if charges > 0:
                badge = (rect.right - 2, rect.y + 2)
                pygame.draw.circle(surface, NAVY, badge, 11)
                pygame.draw.circle(surface, (255, 100, 100), badge, 9)
                self.text.draw(surface, str(charges), self.assets.fonts.small, badge, WHITE, None, 1)

    def _draw_ability_icon(self, surface, center, character_id: str, ready: bool) -> None:
        cx, cy = center
        color = WHITE if ready else (200, 206, 224)
        if character_id == "frog":
            draw_star(surface, center, 11, self.clock_time)
        elif character_id == "bird":
            pygame.draw.polygon(surface, YELLOW if ready else color,
                                [(cx - 13, cy - 4), (cx + 1, cy - 4), (cx + 1, cy - 10), (cx + 13, cy),
                                 (cx + 1, cy + 10), (cx + 1, cy + 4), (cx - 13, cy + 4)])
        elif character_id == "dragon":
            pygame.draw.polygon(surface, (255, 126, 55),
                                [(cx - 13, cy - 8), (cx - 2, cy - 13), (cx + 13, cy), (cx - 2, cy + 13), (cx - 13, cy + 8)])
            pygame.draw.polygon(surface, YELLOW,
                                [(cx - 7, cy - 4), (cx + 1, cy - 7), (cx + 9, cy), (cx + 1, cy + 7), (cx - 7, cy + 4)])
        else:
            self._draw_new_ability_icon(surface, center, character_id)

    # ------------------------------------------------------------------ atualização de efeitos de tela
    def _update_screen_fx(self, dt: float) -> None:
        self.rings = [r for r in self.rings if r.update(dt)]
        self.confetti = [c for c in self.confetti if c.update(dt)]
        if self.stage_banner[1] > 0:
            self.stage_banner[1] = max(0.0, self.stage_banner[1] - dt)
        if len(self.particles) > self.particle_cap:           # limite de partículas conforme a qualidade
            del self.particles[:len(self.particles) - self.particle_cap]
        if self.state is State.VICTORY:
            self.victory_timer += dt
            if self.victory_timer < 3.0 and random.random() < dt * 3.0:
                self._spawn_confetti(random.uniform(60, WIDTH - 60), 200, 16, 0.9)

    def _sync_music(self) -> None:
        """Escolhe a trilha conforme a tela (menu, jogo ou chefe) e abaixa o volume na pausa."""
        state = self.state
        gameplay = state in (State.READY, State.PLAYING, State.DYING, State.PAUSED) or (
            state is State.SETTINGS and self.settings_return is State.PAUSED)
        if gameplay:
            track = "boss" if self.hazards.boss is not None else "game"
        else:
            track = "menu"
        self.sound.play_music(track, 1.2 if track == "menu" else 0.8)
        if state is State.PAUSED or (state is State.SETTINGS and self.settings_return is State.PAUSED):
            self.sound.duck(0.35)
        elif self.sound._duck_target < 1.0 and self.sound._duck_hold <= 0:
            self.sound.duck(1.0)

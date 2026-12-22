# -*- coding: utf-8 -*-
"""Telas extras: loja, missões, conquistas, personagens e estatísticas.

`HubMixin` é herdada pela classe `Game`. Toda lista é montada como uma sequência
de "linhas" (dicionários) que a mesma rotina de desenho e de navegação sabe
percorrer — assim cada aba só precisa dizer o que mostrar.
"""
from __future__ import annotations

import math
from typing import Callable, Dict, List

import pygame

from config import *
from utils import clamp, rounded_rect

TAB_NAMES = ("LOJA", "MISSÕES", "CONQUISTAS", "PERSONAGENS", "ESTATÍSTICAS")
LIST_TOP = 138
LIST_BOTTOM = 548
BACK_BUTTON = pygame.Rect(14, 14, 44, 38)
SCROLL_UP = pygame.Rect(WIDTH - 52, LIST_TOP - 2, 40, 30)
SCROLL_DOWN = pygame.Rect(WIDTH - 52, LIST_BOTTOM - 28, 40, 30)

GOLD = (255, 214, 90)
MUTED = (150, 172, 204)


def tab_rect(index: int) -> pygame.Rect:
    width, gap = 70, 3
    total = len(TAB_NAMES) * width + (len(TAB_NAMES) - 1) * gap
    return pygame.Rect((WIDTH - total) // 2 + index * (width + gap), 92, width, 32)


class HubMixin:
    # ------------------------------------------------------------------ abrir / fechar
    def open_hub(self) -> None:
        """Abre a loja a partir do menu ou da seleção (e volta para onde estava)."""
        self.hub_return = self.state if self.state in (State.MENU, State.SELECT) else State.MENU
        self._enter_hub()

    def _enter_hub(self) -> None:
        self.state = State.HUB
        self.hub_scroll = 0
        self.hub_cursor = 0
        self._hub_rebuild()
        self._hub_snap_cursor(1)

    def close_hub(self) -> None:
        self.highscore.save()
        self.goto(lambda: setattr(self, "state", self.hub_return))

    def _hub_rebuild(self) -> None:
        builders = (self._rows_shop, self._rows_missions, self._rows_achievements,
                    self._rows_characters, self._rows_stats)
        self.hub_rows: List[Dict] = builders[self.hub_tab]()
        self.hub_cursor = int(clamp(self.hub_cursor, 0, max(0, len(self.hub_rows) - 1)))

    def _hub_set_tab(self, index: int) -> None:
        self.hub_tab = index % len(TAB_NAMES)
        self.hub_cursor = 0
        self.hub_scroll = 0
        self._hub_rebuild()
        self._hub_snap_cursor(1)

    # ------------------------------------------------------------------ linhas de cada aba
    @staticmethod
    def _row(kind: str = "item", label: str = "", sub: str = "", right: str = "",
             color=(232, 238, 248), right_color=GOLD, action: Callable | None = None,
             progress: float | None = None, height: int = 34) -> Dict:
        return {"kind": kind, "label": label, "sub": sub, "right": right, "color": color,
                "right_color": right_color, "action": action, "progress": progress,
                "height": height}

    def _rows_shop(self) -> List[Dict]:
        progress, settings = self.progress, self.highscore.settings
        rows: List[Dict] = []

        def cosmetics(title: str, kind: str, catalog, setting: str) -> None:
            rows.append(self._row("header", title))
            for name, price in catalog:
                owned = progress.owns(kind, name)
                equipped = settings[setting] == name
                if equipped:
                    right, color = "EQUIPADO", (140, 223, 142)
                elif owned:
                    right, color = "EQUIPAR", WHITE
                else:
                    right = f"{price} moedas"
                    color = GOLD if progress.coins >= price else (230, 110, 110)
                rows.append(self._row(label=name, right=right, right_color=color,
                                      action=lambda k=kind, n=name, p=price, s=setting:
                                      self._hub_cosmetic(k, n, p, s)))

        cosmetics("SKINS", "skins", SKINS, "skin")
        cosmetics("CHAPÉUS", "hats", HATS, "hat")
        cosmetics("RASTROS", "trails", TRAILS, "trail")
        rows.append(self._row("header", "MELHORIAS"))
        for upgrade_id, name, description, prices in UPGRADES:
            level = progress.upgrade_level(upgrade_id)
            price = progress.upgrade_price(upgrade_id)
            if price is None:
                right, color = "MÁXIMO", (140, 223, 142)
            else:
                right = f"{price} moedas"
                color = GOLD if progress.coins >= price else (230, 110, 110)
            rows.append(self._row(label=f"{name}  {level}/{len(prices)}", sub=description,
                                  right=right, right_color=color, height=44,
                                  action=lambda u=upgrade_id: self._hub_upgrade(u)))
        return rows

    def _rows_missions(self) -> List[Dict]:
        rows = [self._row("header", "MISSÕES DE HOJE")]
        for text, current, goal, reward, done in self.progress.missions():
            rows.append(self._row(
                "info", text, f"{current}/{goal}",
                "CONCLUÍDA" if done else f"+{reward} moedas",
                color=(140, 223, 142) if done else WHITE,
                right_color=(140, 223, 142) if done else GOLD,
                progress=current / goal, height=60))
        daily = self.progress.daily_best()
        rows.append(self._row("header", "MODO DIÁRIO"))
        rows.append(self._row("info", "Seu melhor hoje", right=str(daily), height=34))
        rows.append(self._row("info", "As missões mudam todo dia.", color=MUTED, height=30))
        return rows

    def _rows_achievements(self) -> List[Dict]:
        done = set(self.progress.profile["achievements"])
        rows = [self._row("header", f"CONQUISTAS  {len(done)}/{len(ACHIEVEMENTS)}")]
        for achievement_id, name, description, stat, goal in ACHIEVEMENTS:
            unlocked = achievement_id in done
            value = min(goal, int(self.progress.stat_value(stat)))
            rows.append(self._row(
                "info", name, description,
                "OK" if unlocked else f"{value}/{goal}",
                color=GOLD if unlocked else (170, 186, 210),
                right_color=(140, 223, 142) if unlocked else MUTED,
                progress=None if unlocked else value / goal, height=54))
        return rows

    def _rows_characters(self) -> List[Dict]:
        rows = [self._row("header", "PERSONAGENS")]
        for index, name in enumerate(CHARACTER_NAMES):
            unlocked = self.progress.is_unlocked(index)
            kind, goal, text = CHARACTER_UNLOCKS[CHARACTER_IDS[index]]
            current, _ = self.progress.unlock_progress(index)
            accent = CHARACTER_INFO[CHARACTER_IDS[index]][1]
            rows.append(self._row(
                "info", name, CHARACTER_INFO[CHARACTER_IDS[index]][0] if unlocked else text,
                "LIVRE" if unlocked else f"{current}/{goal}",
                color=accent if unlocked else (150, 160, 180),
                right_color=(140, 223, 142) if unlocked else MUTED,
                progress=None if unlocked else current / goal, height=54))
        return rows

    def _rows_stats(self) -> List[Dict]:
        stats = self.progress.stats
        seconds = int(stats["time"])
        entries = (
            ("Partidas jogadas", stats["games"]),
            ("Maior pontuação", stats["best_score"]),
            ("Canos ultrapassados", stats["pipes"]),
            ("Estrelas coletadas", stats["stars"]),
            ("Passagens perfeitas", stats["perfects"]),
            ("Melhor combo", stats["best_combo"]),
            ("Power-ups coletados", stats["powerups"]),
            ("Habilidades usadas", stats["abilities"]),
            ("Inimigos derrotados", stats["bats"]),
            ("Chefes derrotados", stats["bosses"]),
            ("Campanhas concluídas", stats["campaigns"]),
            ("Desafios concluídos", stats["challenges"]),
            ("Tempo de voo", f"{seconds // 3600}h {seconds % 3600 // 60:02d}m {seconds % 60:02d}s"
             if seconds >= 3600 else f"{seconds // 60}m {seconds % 60:02d}s"),
            ("Moedas ganhas (total)", self.progress.profile["lifetime_coins"]),
        )
        rows = [self._row("header", "ESTATÍSTICAS")]
        for label, value in entries:
            rows.append(self._row("info", label, right=str(value), right_color=WHITE, height=30))
        return rows

    # ------------------------------------------------------------------ ações da loja
    def _hub_message_set(self, text: str) -> None:
        self.hub_message = [text, 2.2]

    def _hub_cosmetic(self, kind: str, name: str, price: int, setting: str) -> None:
        if not self.progress.owns(kind, name):
            ok, message = self.progress.buy_cosmetic(kind, name, price)
            self._hub_message_set(f"{name}: {message}")
            if not ok:
                self.sound.play("hit")
                return
            self.sound.play("powerup")
        self.highscore.save_settings(**{setting: name})
        if setting == "skin":
            self.skin = name
        elif setting == "hat":
            self.hat = name
        else:
            self.trail = name
        self._refresh_frames()
        self.highscore.save()
        self._hub_rebuild()

    def _hub_upgrade(self, upgrade_id: str) -> None:
        ok, message = self.progress.buy_upgrade(upgrade_id)
        self._hub_message_set(message)
        self.sound.play("powerup" if ok else "hit")
        if ok:
            self.highscore.save()
        self._hub_rebuild()

    # ------------------------------------------------------------------ navegação
    def _hub_snap_cursor(self, step: int) -> None:
        """Move o cursor para a próxima linha que tenha ação (ou para a primeira)."""
        rows = self.hub_rows
        selectable = [i for i, row in enumerate(rows) if row["action"] is not None]
        if not selectable:
            self.hub_cursor = -1
            return
        if self.hub_cursor in selectable:
            return
        ahead = [i for i in selectable if (i - self.hub_cursor) * step > 0]
        self.hub_cursor = (ahead[0] if step > 0 else ahead[-1]) if ahead else selectable[0]
        self._hub_scroll_to_cursor()

    def _hub_move(self, step: int) -> None:
        rows = self.hub_rows
        selectable = [i for i, row in enumerate(rows) if row["action"] is not None]
        if not selectable:
            self._hub_scroll_by(step * 34)
            return
        if self.hub_cursor not in selectable:
            self.hub_cursor = selectable[0]
        else:
            position = selectable.index(self.hub_cursor)
            self.hub_cursor = selectable[(position + step) % len(selectable)]
        self._hub_scroll_to_cursor()

    def _row_top(self, index: int) -> int:
        return sum(row["height"] for row in self.hub_rows[:index])

    def _hub_scroll_to_cursor(self) -> None:
        if not 0 <= self.hub_cursor < len(self.hub_rows):
            return
        top = self._row_top(self.hub_cursor)
        bottom = top + self.hub_rows[self.hub_cursor]["height"]
        view = LIST_BOTTOM - LIST_TOP
        if top < self.hub_scroll:
            self.hub_scroll = top
        elif bottom > self.hub_scroll + view:
            self.hub_scroll = bottom - view
        self._hub_clamp_scroll()

    def _hub_scroll_by(self, pixels: int) -> None:
        self.hub_scroll += pixels
        self._hub_clamp_scroll()

    def _hub_clamp_scroll(self) -> None:
        total = sum(row["height"] for row in self.hub_rows)
        self.hub_scroll = int(clamp(self.hub_scroll, 0, max(0, total - (LIST_BOTTOM - LIST_TOP))))

    def _hub_activate(self) -> None:
        if 0 <= self.hub_cursor < len(self.hub_rows):
            action = self.hub_rows[self.hub_cursor]["action"]
            if action is not None:
                action()

    def _hub_key(self, key: int) -> bool:
        """Trata uma tecla na tela de extras. Devolve True se a tecla foi usada."""
        if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_TAB):
            self.close_hub()
        elif key == pygame.K_LEFT:
            self._hub_set_tab(self.hub_tab - 1)
        elif key == pygame.K_RIGHT:
            self._hub_set_tab(self.hub_tab + 1)
        elif key in (pygame.K_UP, pygame.K_w):
            self._hub_move(-1)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._hub_move(1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._hub_activate()
        else:
            return False
        return True

    def _hub_row_at(self, pos) -> int:
        x, y = pos
        if not (LIST_TOP <= y <= LIST_BOTTOM) or x > WIDTH - 56:
            return -1
        offset = y - LIST_TOP + self.hub_scroll
        top = 0
        for index, row in enumerate(self.hub_rows):
            if top <= offset < top + row["height"]:
                return index
            top += row["height"]
        return -1

    def _hub_pointer(self, pos) -> bool:
        if BACK_BUTTON.collidepoint(pos):
            self.close_hub()
            return True
        for index in range(len(TAB_NAMES)):
            if tab_rect(index).collidepoint(pos):
                self._hub_set_tab(index)
                return True
        if SCROLL_UP.collidepoint(pos):
            self._hub_scroll_by(-68)
            return True
        if SCROLL_DOWN.collidepoint(pos):
            self._hub_scroll_by(68)
            return True
        index = self._hub_row_at(pos)
        if index >= 0 and self.hub_rows[index]["action"] is not None:
            self.hub_cursor = index
            self._hub_activate()
        return True

    def hub_wheel(self, dy: int) -> None:
        if self.state is State.HUB:
            self._hub_scroll_by(-dy * 34)

    # ------------------------------------------------------------------ desenho do hub
    def _draw_hub(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((7, 15, 35, 150))
        pygame.draw.rect(shade, (12, 24, 48, 200), (10, 8, 380, 624), border_radius=26)
        pygame.draw.rect(shade, (156, 178, 210, 90), (10, 8, 380, 624), 1, border_radius=26)
        surface.blit(shade, (0, 0))

        # Cabeçalho: voltar, título e moedas
        rounded_rect(surface, (31, 49, 82), BACK_BUTTON, 12)
        pygame.draw.polygon(surface, WHITE, [(BACK_BUTTON.centerx + 6, BACK_BUTTON.centery - 9),
                                             (BACK_BUTTON.centerx - 6, BACK_BUTTON.centery),
                                             (BACK_BUTTON.centerx + 6, BACK_BUTTON.centery + 9)])
        text.draw(surface, "EXTRAS", fonts.heading, (WIDTH // 2, 36), (244, 247, 255), None, 1)
        coin_rect = pygame.Rect(WIDTH - 118, 16, 98, 32)
        rounded_rect(surface, (31, 49, 82), coin_rect, 14)
        pygame.draw.circle(surface, OUTLINE, (coin_rect.x + 16, coin_rect.centery), 9)
        pygame.draw.circle(surface, GOLD, (coin_rect.x + 16, coin_rect.centery), 7)
        text.draw(surface, str(self.progress.coins), fonts.body,
                  (coin_rect.x + 58, coin_rect.centery), WHITE, None, 1, max_width=60)

        # Abas
        for index, name in enumerate(TAB_NAMES):
            rect = tab_rect(index)
            active = index == self.hub_tab
            rounded_rect(surface, (68, 186, 142) if active else (31, 49, 82), rect, 10)
            label = name if len(name) <= 8 else {"CONQUISTAS": "CONQ.", "PERSONAGENS": "PERSON.",
                                                  "ESTATÍSTICAS": "STATS"}[name]
            text.draw(surface, label, fonts.small, rect.center,
                      (12, 48, 42) if active else (190, 205, 228), None, 1, max_width=rect.width - 6)

        # Lista com rolagem
        clip = pygame.Rect(18, LIST_TOP, WIDTH - 36, LIST_BOTTOM - LIST_TOP)
        previous_clip = surface.get_clip()
        surface.set_clip(clip)
        top = LIST_TOP - self.hub_scroll
        for index, row in enumerate(self.hub_rows):
            height = row["height"]
            if top + height >= LIST_TOP and top <= LIST_BOTTOM:
                self._draw_hub_row(surface, row, pygame.Rect(22, top, WIDTH - 82, height - 3),
                                   index == self.hub_cursor)
            top += height
        surface.set_clip(previous_clip)
        self._draw_hub_scrollbar(surface)
        self._draw_hub_preview(surface)

        if self.hub_message[1] > 0:
            text.draw(surface, self.hub_message[0], fonts.body, (WIDTH // 2, 566),
                      (255, 232, 140), OUTLINE, 2, max_width=WIDTH - 40)
        hint = "← → ABAS   ↑ ↓ ITEM   ENTER ESCOLHER   ESC VOLTAR"
        text.draw(surface, hint, fonts.small, (WIDTH // 2, 598), (160, 180, 208), None, 1,
                  max_width=WIDTH - 40)

    def _draw_hub_row(self, surface, row: Dict, rect: pygame.Rect, selected: bool) -> None:
        text, fonts = self.text, self.assets.fonts
        if row["kind"] == "header":
            text.draw(surface, row["label"], fonts.small, (rect.x + 4, rect.centery + 4),
                      (145, 170, 203), None, 1, anchor="topleft")
            pygame.draw.line(surface, (76, 99, 137), (rect.x, rect.bottom - 2),
                             (rect.right, rect.bottom - 2), 1)
            return
        fill = (44, 70, 112) if selected else (24, 38, 67)
        rounded_rect(surface, fill, rect, 10)
        if selected:
            rounded_rect(surface, (170, 232, 198), rect, 10, 2)
        has_sub = bool(row["sub"])
        label_y = rect.y + (12 if has_sub else rect.height // 2)
        label_font = fonts.body if row["height"] >= 40 else fonts.small
        self._text_left(surface, row["label"], label_font, rect.x + 12, label_y, row["color"], 190)
        if has_sub:
            self._text_left(surface, row["sub"], fonts.small, rect.x + 12, rect.y + 31,
                            (150, 172, 204), 218)
        if row["right"]:
            self._text_right(surface, row["right"], fonts.small, rect.right - 10,
                             rect.y + 12 if has_sub else rect.centery, row["right_color"], 104)
        if row["progress"] is not None:
            bar = pygame.Rect(rect.x + 12, rect.bottom - 10, rect.width - 24, 6)
            rounded_rect(surface, (14, 24, 48), bar, 3)
            fill_bar = bar.copy()
            fill_bar.width = max(0, int(bar.width * clamp(row["progress"], 0.0, 1.0)))
            if fill_bar.width > 0:
                rounded_rect(surface, (68, 186, 142) if row["progress"] >= 1 else GOLD, fill_bar, 3)

    def _text_left(self, surface, label: str, font, x: int, y: int, color, max_width: int) -> None:
        """Texto alinhado à esquerda (reduz o tamanho se ultrapassar `max_width`)."""
        image = font.render(label, True, color)
        if image.get_width() > max_width:
            scale = max_width / image.get_width()
            image = pygame.transform.smoothscale(
                image, (max_width, max(1, int(image.get_height() * scale))))
        surface.blit(image, (x, y - image.get_height() // 2))

    def _text_right(self, surface, label: str, font, x: int, y: int, color, max_width: int) -> None:
        image = font.render(label, True, color)
        if image.get_width() > max_width:
            scale = max_width / image.get_width()
            image = pygame.transform.smoothscale(
                image, (max_width, max(1, int(image.get_height() * scale))))
        surface.blit(image, (x - image.get_width(), y - image.get_height() // 2))

    def _draw_hub_scrollbar(self, surface) -> None:
        total = sum(row["height"] for row in self.hub_rows)
        view = LIST_BOTTOM - LIST_TOP
        if total <= view:
            return
        track = pygame.Rect(WIDTH - 34, LIST_TOP + 34, 8, view - 68)
        rounded_rect(surface, (26, 40, 70), track, 4)
        thumb_h = max(24, int(track.height * view / total))
        thumb_y = track.y + int((track.height - thumb_h) * self.hub_scroll / max(1, total - view))
        rounded_rect(surface, (120, 146, 190), pygame.Rect(track.x, thumb_y, track.width, thumb_h), 4)
        for rect, points in ((SCROLL_UP, [(0, -5), (-7, 4), (7, 4)]), (SCROLL_DOWN, [(0, 5), (-7, -4), (7, -4)])):
            rounded_rect(surface, (31, 49, 82), rect, 8)
            cx, cy = rect.center
            pygame.draw.polygon(surface, WHITE, [(cx + dx, cy + dy) for dx, dy in points])

    def _draw_hub_preview(self, surface) -> None:
        """Mostra o personagem com o item da loja selecionado (só na aba LOJA)."""
        if self.hub_tab != 0 or not 0 <= self.hub_cursor < len(self.hub_rows):
            return
        label = self.hub_rows[self.hub_cursor]["label"].split("  ")[0]
        skin, hat = self.skin, self.hat
        if label in {name for name, _ in SKINS}:
            skin = label
        elif label in {name for name, _ in HATS}:
            hat = label
        frames = self.assets.character_frames(self.character_index, skin, hat)
        frame = frames[(int(self.clock_time / 0.11)) % 5]
        center = (100, 33)
        pygame.draw.circle(surface, (20, 34, 64), center, 24)
        pygame.draw.circle(surface, (93, 112, 148), center, 24, 1)
        small = pygame.transform.smoothscale(frame, (36, 40))
        surface.blit(small, small.get_rect(center=center))

    # ------------------------------------------------------------------ vez do jogador 2
    def _draw_turn(self, surface) -> None:
        fonts, text = self.assets.fonts, self.text
        surface.blit(self.dim, (0, 0))
        panel = DUO_TURN_PANEL
        rounded_rect(surface, OUTLINE, panel, 18)
        rounded_rect(surface, PANEL_BG, panel.inflate(-8, -8), 14)
        text.draw(surface, "JOGADOR 1 FEZ", fonts.body, (WIDTH // 2, panel.y + 30), ORANGE, None, 1)
        text.draw(surface, f"{self.duo_scores[0]}", fonts.title, (WIDTH // 2, panel.y + 74),
                  WHITE, OUTLINE, 4)
        text.draw(surface, "pontos", fonts.body, (WIDTH // 2, panel.y + 108), ORANGE, None, 1)
        text.draw(surface, "AGORA É A VEZ DO JOGADOR 2", fonts.body, (WIDTH // 2, panel.y + 136),
                  OUTLINE, None, 1, max_width=panel.width - 24)

        # Escolha do personagem do jogador 2: setas, ← →, D-pad ou toque
        unlocked = self.progress.is_unlocked(self.character_index)
        hero = self._hero_frame(1.5, not unlocked)
        surface.blit(hero, hero.get_rect(center=(WIDTH // 2, panel.y + 190)))
        for rect, direction in ((DUO_PREV_BUTTON, -1), (DUO_NEXT_BUTTON, 1)):
            rounded_rect(surface, (31, 49, 82), rect, 10)
            cx, cy = rect.center
            tip = 6 * direction
            pygame.draw.polygon(surface, WHITE, [(cx + tip, cy), (cx - tip, cy - 8), (cx - tip, cy + 8)])
        text.draw(surface, CHARACTER_NAMES[self.character_index], fonts.heading,
                  (WIDTH // 2, panel.y + 250), OUTLINE, None, 1)
        if unlocked:
            hint, color = "TROQUE NAS SETAS OU TOQUE NELAS", OUTLINE
        else:
            hint = f"BLOQUEADO: {CHARACTER_UNLOCKS[CHARACTER_IDS[self.character_index]][2]}"
            color = ORANGE
        text.draw(surface, hint, fonts.small, (WIDTH // 2, panel.y + 276), color, None, 1,
                  max_width=panel.width - 24)

        if self.over_timer >= RESTART_DELAY:
            pulse = int(190 + 65 * math.sin(self.clock_time * 5.0))
            text.draw(surface, "TOQUE / ESPAÇO PARA COMEÇAR", fonts.small, (WIDTH // 2, panel.bottom + 30),
                      WHITE, OUTLINE, 2, alpha=pulse, max_width=WIDTH - 40)
            text.draw(surface, "ESC: voltar ao menu", fonts.small, (WIDTH // 2, panel.bottom + 56),
                      WHITE, OUTLINE, 2)

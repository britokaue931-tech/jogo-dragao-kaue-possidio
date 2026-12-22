# -*- coding: utf-8 -*-
"""Progressão do jogador: moedas, loja, missões diárias, conquistas e desbloqueios.

Esta classe não desenha nada e não conhece o `Game`: ela só lê e altera o perfil
guardado em `HighScore`. Os métodos que mudam o perfil devolvem uma lista de
mensagens (strings) para o jogo mostrar como avisos na tela.
"""
from __future__ import annotations

import datetime
import random
from typing import Dict, List, Tuple

from config import *
from storage import HighScore

# Eventos de partida -> nome da estatística correspondente no perfil.
EVENT_TO_STAT = {
    "pipes": "pipes", "stars": "stars", "perfect": "perfects", "powerups": "powerups",
    "abilities": "abilities", "bats": "bats", "bosses": "bosses",
    "challenges": "challenges", "games": "games",
}


def today_string() -> str:
    return datetime.date.today().isoformat()


class Progress:
    """Regras de progressão sobre o perfil salvo em disco."""

    def __init__(self, store: HighScore, today: str | None = None) -> None:
        self.store = store
        self._fixed_today = today          # só os testes fixam a data
        self.ensure_missions()

    @property
    def today(self) -> str:
        """Data atual: as missões e o modo diário viram à meia-noite, sem reabrir o jogo."""
        return self._fixed_today or today_string()

    @property
    def profile(self) -> dict:
        return self.store.profile

    @property
    def stats(self) -> dict:
        return self.store.profile["stats"]

    # ------------------------------------------------------------------ moedas
    @property
    def coins(self) -> int:
        return self.profile["coins"]

    def add_coins(self, amount: int) -> None:
        if amount <= 0:
            return
        self.profile["coins"] += amount
        self.profile["lifetime_coins"] += amount

    # ------------------------------------------------------------------ missões
    def ensure_missions(self) -> None:
        """Sorteia 3 missões novas por dia (a mesma escolha para a mesma data)."""
        profile = self.profile
        if profile["mission_date"] == self.today and len(profile["missions"]) == 3:
            valid = {mission[0] for mission in MISSION_POOL}
            progress = profile["mission_progress"]
            if (all(isinstance(m, str) and m in valid for m in profile["missions"])
                    and len(progress) == 3 and all(type(v) is int for v in progress)):
                return
        seed = int(self.today.replace("-", "")) if self.today.replace("-", "").isdigit() else 0
        rng = random.Random(seed)
        chosen = rng.sample(range(len(MISSION_POOL)), 3)
        profile["mission_date"] = self.today
        profile["missions"] = [MISSION_POOL[i][0] for i in chosen]
        profile["mission_progress"] = [0, 0, 0]
        profile["mission_done"] = []

    def missions(self) -> List[Tuple[str, int, int, int, bool]]:
        """Lista (texto, progresso, meta, recompensa, concluída) das missões de hoje."""
        self.ensure_missions()
        pool = {mission[0]: mission for mission in MISSION_POOL}
        rows = []
        for index, mission_id in enumerate(self.profile["missions"]):
            _, text, goal, reward = pool[mission_id]
            progress = min(goal, self.profile["mission_progress"][index])
            rows.append((text, progress, goal, reward, mission_id in self.profile["mission_done"]))
        return rows

    def _advance_missions(self, kind: str, amount: int, use_max: bool) -> List[str]:
        messages: List[str] = []
        self.ensure_missions()
        pool = {mission[0]: mission for mission in MISSION_POOL}
        for index, mission_id in enumerate(self.profile["missions"]):
            if mission_id != kind or mission_id in self.profile["mission_done"]:
                continue
            _, text, goal, reward = pool[mission_id]
            current = self.profile["mission_progress"][index]
            current = max(current, amount) if use_max else current + amount
            self.profile["mission_progress"][index] = current
            if current >= goal:
                self.profile["mission_done"].append(mission_id)
                self.add_coins(reward)
                messages.append(f"MISSÃO CUMPRIDA! +{reward} moedas")
        return messages

    # ------------------------------------------------------------------ eventos
    def record(self, kind: str, amount: int = 1, use_max: bool = False) -> List[str]:
        """Registra algo que aconteceu na partida (estatística + missões do dia)."""
        stat = EVENT_TO_STAT.get(kind, kind)
        if stat in self.stats:
            if use_max:
                self.stats[stat] = max(self.stats[stat], amount)
            else:
                self.stats[stat] += amount
        return self._advance_missions(kind, amount, use_max)

    def record_time(self, seconds: float) -> None:
        self.stats["time"] += max(0.0, seconds)

    def record_score(self, score: int) -> List[str]:
        self.stats["best_score"] = max(self.stats["best_score"], score)
        return self._advance_missions("score", score, True)

    def record_combo(self, combo: int) -> None:
        self.stats["best_combo"] = max(self.stats["best_combo"], combo)

    # ------------------------------------------------------------------ desbloqueios
    def character_best(self, character: int) -> int:
        """Melhor pontuação de um personagem em qualquer modo com recorde."""
        best = 0
        for key, value in self.store.best_by_mode.items():
            if key.split(":")[0] == str(character):
                best = max(best, value)
        for key, value in self.store.mode_bests.items():
            parts = key.split(":")
            if len(parts) == 3 and parts[1] == str(character):
                best = max(best, value)
        return best

    def is_unlocked(self, character: int) -> bool:
        return character in self.profile["unlocked"]

    def unlock_progress(self, character: int) -> Tuple[int, int]:
        """(progresso atual, meta) para desbloquear o personagem."""
        kind, goal, _ = CHARACTER_UNLOCKS[CHARACTER_IDS[character]]
        if kind == "free":
            return 1, 1
        if kind == "score":
            return min(goal, self.stats["best_score"]), goal
        if kind == "dragon_gold":
            return min(goal, self.character_best(0)), goal
        stat = {"stars": "stars", "bosses": "bosses", "challenges": "challenges",
                "games": "games"}[kind]
        return min(goal, self.stats[stat]), goal

    def check_unlocks(self) -> List[str]:
        """Desbloqueia personagens cujo objetivo foi cumprido e avisa."""
        messages: List[str] = []
        for index in range(len(CHARACTER_NAMES)):
            if self.is_unlocked(index):
                continue
            current, goal = self.unlock_progress(index)
            if current >= goal:
                self.profile["unlocked"].append(index)
                self.profile["unlocked"].sort()
                messages.append(f"{CHARACTER_NAMES[index]} DESBLOQUEADO!")
        return messages

    def stat_value(self, stat: str) -> float:
        if stat == "unlocked":
            return len(self.profile["unlocked"])
        if stat == "lifetime_coins":
            return self.profile["lifetime_coins"]
        return self.stats.get(stat, 0)

    def check_achievements(self) -> List[str]:
        messages: List[str] = []
        done = self.profile["achievements"]
        for achievement_id, name, _, stat, goal in ACHIEVEMENTS:
            if achievement_id not in done and self.stat_value(stat) >= goal:
                done.append(achievement_id)
                messages.append(f"CONQUISTA: {name}")
        return messages

    def refresh(self) -> List[str]:
        """Reavalia desbloqueios e conquistas (chamar ao fim de cada partida)."""
        return self.check_unlocks() + self.check_achievements()

    # ------------------------------------------------------------------ loja
    def owns(self, kind: str, name: str) -> bool:
        return name in self.profile["owned"][kind]

    def buy_cosmetic(self, kind: str, name: str, price: int) -> Tuple[bool, str]:
        """Compra um item cosmético (kind: skins, hats ou trails)."""
        if self.owns(kind, name):
            return True, "Já é seu"
        if self.coins < price:
            return False, f"Faltam {price - self.coins} moedas"
        self.profile["coins"] -= price
        self.profile["owned"][kind].append(name)
        return True, "Comprado!"

    def upgrade_level(self, upgrade_id: str) -> int:
        return self.profile["upgrades"].get(upgrade_id, 0)

    def upgrade_price(self, upgrade_id: str) -> int | None:
        """Preço do próximo nível, ou None se já estiver no máximo."""
        for current_id, _, _, prices in UPGRADES:
            if current_id == upgrade_id:
                level = self.upgrade_level(upgrade_id)
                return prices[level] if level < len(prices) else None
        return None

    def buy_upgrade(self, upgrade_id: str) -> Tuple[bool, str]:
        price = self.upgrade_price(upgrade_id)
        if price is None:
            return False, "Nível máximo"
        if self.coins < price:
            return False, f"Faltam {price - self.coins} moedas"
        self.profile["coins"] -= price
        self.profile["upgrades"][upgrade_id] += 1
        return True, "Melhorado!"

    # ------------------------------------------------------------------ efeitos dos upgrades
    def max_charges(self) -> int:
        return MAX_ABILITY_CHARGES + self.upgrade_level("charges")

    def start_charges(self) -> int:
        return self.upgrade_level("start")

    def cooldown_scale(self) -> float:
        return 0.85 ** self.upgrade_level("cooldown")

    def star_bonus(self) -> int:
        return STAR_BONUS + self.upgrade_level("stars")

    # ------------------------------------------------------------------ modo diário e fantasma
    def daily_best(self) -> int:
        daily = self.profile["daily"]
        return daily["best"] if daily["date"] == self.today else 0

    def submit_daily(self, score: int) -> bool:
        daily = self.profile["daily"]
        if daily["date"] != self.today:
            daily["date"], daily["best"] = self.today, 0
        if score > daily["best"]:
            daily["best"] = score
            return True
        return False

    def daily_seed(self) -> int:
        digits = self.today.replace("-", "")
        return int(digits) if digits.isdigit() else 1

    def ghost_for(self, key: str) -> Dict:
        ghost = self.profile["ghost"]
        return ghost if ghost["key"] == key and ghost["samples"] else {}

    def store_ghost(self, key: str, seed: int, score: int, samples: List[int]) -> bool:
        """Guarda a corrida como fantasma se for melhor que a salva para essa pista."""
        ghost = self.profile["ghost"]
        if ghost["key"] == key and ghost["score"] >= score:
            return False
        self.profile["ghost"] = {"key": key, "seed": seed, "score": score,
                                 "samples": [int(v) for v in samples[:3000]]}
        return True

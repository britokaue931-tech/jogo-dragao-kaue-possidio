# -*- coding: utf-8 -*-
"""Persistência: recordes, preferências e perfil do jogador em um arquivo JSON.

O arquivo antigo (`~/.flappy_py_highscore.json`) continua sendo lido: os
recordes e as preferências que já existiam são preservados, e o perfil novo
(moedas, loja, missões, estatísticas...) é acrescentado ao mesmo arquivo.
"""
from __future__ import annotations

import copy
import json
import math
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, Optional

from config import *

# Valores padrão do perfil. Só chaves e tipos que existem aqui são aceitos ao ler
# o disco, então um arquivo corrompido ou editado à mão nunca derruba o jogo.
PROFILE_DEFAULTS: Dict[str, Any] = {
    "coins": 0,
    "lifetime_coins": 0,
    "stats": {
        "games": 0, "pipes": 0, "stars": 0, "perfects": 0, "best_combo": 0,
        "powerups": 0, "bats": 0, "bosses": 0, "challenges": 0, "abilities": 0,
        "deaths": 0, "best_score": 0, "daily_played": 0, "campaigns": 0, "time": 0.0,
    },
    "owned": {"skins": ["NORMAL"], "hats": ["NENHUM"], "trails": ["NENHUM"]},
    "upgrades": {"cooldown": 0, "charges": 0, "start": 0, "stars": 0},
    "unlocked": [0, 1, 2],
    "achievements": [],
    "mission_date": "",
    "missions": [],            # ids das missões do dia
    "mission_progress": [],    # progresso de cada missão
    "mission_done": [],        # missões já recompensadas
    "daily": {"date": "", "best": 0},
    "ghost": {"key": "", "seed": 0, "score": 0, "samples": []},
}

SETTINGS_DEFAULTS: Dict[str, Any] = {
    "muted": False,
    "character": 0,
    "difficulty": 1,
    "challenge": 0,
    "reduce_effects": False,
    "ai_enabled": False,
    "mode": 0,
    "skin": "NORMAL",
    "hat": "NENHUM",
    "trail": "NENHUM",
    "high_contrast": False,
    "music": True,
    "tutorial_done": False,
    "music_volume": DEFAULT_MUSIC_VOLUME,
    "sfx_volume": DEFAULT_SFX_VOLUME,
    "quality": 0 if WEB else 2,
    "fullscreen": False,
    "show_fps": False,
    "screen_shake": True,
}

WEB_SAVE_KEY = "dragao_py_save"
MAX_GHOST_SAMPLES = 3000        # ~5 minutos de voo; evita um arquivo gigante


def merge_known(default: Any, loaded: Any) -> Any:
    """Copia `loaded` por cima de `default`, aceitando só chaves e tipos válidos."""
    if isinstance(loaded, float) and not math.isfinite(loaded):   # NaN/Infinity no JSON
        return copy.deepcopy(default)
    if isinstance(default, dict):
        result = copy.deepcopy(default)
        if isinstance(loaded, dict):
            for key, default_value in default.items():
                if key in loaded:
                    result[key] = merge_known(default_value, loaded[key])
        return result
    if isinstance(default, bool):
        return bool(loaded) if isinstance(loaded, (bool, int)) else default
    if isinstance(default, int):
        if isinstance(loaded, (int, float)) and not isinstance(loaded, bool):
            return int(loaded)
        return default
    if isinstance(default, float):
        if isinstance(loaded, (int, float)) and not isinstance(loaded, bool):
            return float(loaded)
        return default
    if isinstance(default, str):
        return loaded if isinstance(loaded, str) else default
    if isinstance(default, list):
        return list(loaded) if isinstance(loaded, list) else list(default)
    return default


class HighScore:
    """Guarda recordes por personagem/dificuldade/modo, preferências e o perfil."""

    def __init__(self, path: Optional[Path] = None, use_disk: bool = True) -> None:
        self.path: Optional[Path] = None
        self.web = None                      # localStorage, quando roda no navegador
        if use_disk and sys.platform == "emscripten":
            try:
                import platform
                self.web = platform.window.localStorage
            except (ImportError, AttributeError):
                pass
            except Exception:
                pass
        if use_disk:
            try:
                self.path = path or (Path.home() / ".flappy_py_highscore.json")
            except (RuntimeError, OSError):
                self.path = None
        self.settings: Dict[str, Any] = copy.deepcopy(SETTINGS_DEFAULTS)
        self.profile: Dict[str, Any] = copy.deepcopy(PROFILE_DEFAULTS)
        self.mode_bests: Dict[str, int] = {}     # recordes dos modos que não são o clássico
        self.best_by_mode = self._load()

    # ------------------------------------------------------------------ leitura
    def _load(self) -> Dict[str, int]:
        if self.path is None:
            return {}
        try:
            data = json.loads(self._read())
        except FileNotFoundError:
            return {}
        except RuntimeError as error:
            warnings.warn(str(error), RuntimeWarning)
            return {}
        except (OSError, ValueError, RecursionError):
            self._backup_corrupted()
            return {}
        if not isinstance(data, dict):
            self._backup_corrupted()
            return {}
        try:
            modes = self._load_classic_records(data)
            self._load_settings(data.get("settings"))
            self.profile = merge_known(PROFILE_DEFAULTS, data.get("profile"))
            self._sanitize_profile()
            stored = data.get("mode_bests")
            if isinstance(stored, dict):
                for key, value in stored.items():
                    if isinstance(key, str) and isinstance(value, (int, float)) and math.isfinite(value):
                        self.mode_bests[key] = max(0, int(value))
            return modes
        except (TypeError, ValueError, AttributeError, OverflowError):
            self._backup_corrupted()
            return {}

    def _read(self) -> str:
        if self.web is None:
            return self.path.read_text(encoding="utf-8")
        try:
            text = self.web.getItem(WEB_SAVE_KEY)
        except Exception as error:
            raise RuntimeError("O navegador bloqueou o acesso ao armazenamento") from error
        if not text:
            raise FileNotFoundError(WEB_SAVE_KEY)
        return str(text)

    def _backup_corrupted(self) -> None:
        """Copia um save ilegível para `.bak` antes que o próximo salvamento o substitua."""
        try:
            backup = self.path.with_name(self.path.name + ".bak")
            backup.write_bytes(self.path.read_bytes())
        except OSError:
            pass

    def _load_classic_records(self, data: dict) -> Dict[str, int]:
        legacy_best = max(0, int(data.get("best", 0)))
        stored = data.get("character_modes")
        modes: Dict[str, int] = {}
        if isinstance(stored, dict):
            for key, value in stored.items():
                try:
                    character, difficulty = (int(part) for part in key.split(":"))
                    if (0 <= character < len(CHARACTER_NAMES)
                            and 0 <= difficulty < len(DIFFICULTIES)):
                        modes[f"{character}:{difficulty}"] = max(0, int(value))
                except (TypeError, ValueError, AttributeError):
                    continue
        else:
            # Saves anteriores não separavam os personagens; preserva-os
            # como recordes do dragão, personagem padrão da versão antiga.
            legacy_modes = data.get("modes", {})
            for index in range(len(DIFFICULTIES)):
                try:
                    modes[f"0:{index}"] = max(0, int(legacy_modes.get(str(index), 0)))
                except (TypeError, ValueError, AttributeError):
                    modes[f"0:{index}"] = 0
            modes["0:1"] = max(modes.get("0:1", 0), legacy_best)
        return modes

    def _load_settings(self, stored: Any) -> None:
        if not isinstance(stored, dict):
            return
        merged = merge_known(SETTINGS_DEFAULTS, stored)
        if not 0 <= merged["character"] < len(CHARACTER_NAMES):
            merged["character"] = 0
        if not 0 <= merged["difficulty"] < len(DIFFICULTIES):
            merged["difficulty"] = 1
        if not 0 <= merged["challenge"] < len(CHALLENGES):
            merged["challenge"] = 0
        if not 0 <= merged["mode"] < len(MODES):
            merged["mode"] = 0
        if not 0 <= merged["quality"] < len(QUALITY_NAMES):
            merged["quality"] = 2
        for volume in ("music_volume", "sfx_volume"):
            merged[volume] = min(1.0, max(0.0, merged[volume]))
        self.settings = merged

    def _sanitize_profile(self) -> None:
        """Remove valores impossíveis (ex.: item da loja que não existe mais)."""
        profile = self.profile
        profile["coins"] = max(0, profile["coins"])
        valid = {
            "skins": {name for name, _ in SKINS},
            "hats": {name for name, _ in HATS},
            "trails": {name for name, _ in TRAILS},
        }
        first = {"skins": "NORMAL", "hats": "NENHUM", "trails": "NENHUM"}
        for kind, names in valid.items():
            owned = [n for n in profile["owned"][kind] if n in names]
            if first[kind] not in owned:
                owned.insert(0, first[kind])
            profile["owned"][kind] = owned
        for upgrade_id, _, _, prices in UPGRADES:
            level = profile["upgrades"].get(upgrade_id, 0)
            profile["upgrades"][upgrade_id] = max(0, min(len(prices), level))
        unlocked = {i for i in profile["unlocked"]
                    if isinstance(i, int) and 0 <= i < len(CHARACTER_NAMES)}
        unlocked.update((0, 1, 2))
        profile["unlocked"] = sorted(unlocked)
        ghost = profile["ghost"]
        samples = [int(v) for v in ghost["samples"]
                   if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]
        ghost["samples"] = samples[:MAX_GHOST_SAMPLES]
        kinds = {"skin": "skins", "hat": "hats", "trail": "trails"}
        for name, kind in kinds.items():
            if self.settings[name] not in profile["owned"][kind]:
                self.settings[name] = SETTINGS_DEFAULTS[name]

    # ------------------------------------------------------------------ recordes
    @property
    def best(self) -> int:
        """Recorde geral (modo clássico)."""
        return max(self.best_by_mode.values(), default=0)

    @staticmethod
    def _key(difficulty: int, character: int, mode: str) -> str:
        return (f"{character}:{difficulty}" if mode == "classic"
                else f"{mode}:{character}:{difficulty}")

    def best_for(self, difficulty: int, character: int = 0, mode: str = "classic") -> int:
        key = self._key(difficulty, character, mode)
        if mode == "classic":
            return self.best_by_mode.get(key, 0)
        return self.mode_bests.get(key, 0)

    def submit(self, score: int, difficulty: int = 1, character: int = 0,
               mode: str = "classic") -> bool:
        """Registra uma pontuação. Retorna True se for um novo recorde."""
        if mode in ("zen", "duo"):          # modos sem recorde
            return False
        key = self._key(difficulty, character, mode)
        table = self.best_by_mode if mode == "classic" else self.mode_bests
        if score > table.get(key, 0):
            table[key] = score
            self._save()
            return True
        return False

    # ------------------------------------------------------------------ gravação
    def _save(self) -> None:
        if self.path is None:
            return
        temporary_path = self.path.with_name(self.path.name + ".tmp")
        try:
            payload = {
                "best": self.best,
                "character_modes": self.best_by_mode,
                "mode_bests": self.mode_bests,
                "settings": self.settings,
                "profile": self.profile,
            }
            if self.web is not None:
                try:
                    self.web.setItem(WEB_SAVE_KEY, json.dumps(payload))
                except Exception as error:
                    warnings.warn(
                        f"O navegador bloqueou o salvamento: {error}",
                        RuntimeWarning,
                    )
                return
            temporary_path.write_text(json.dumps(payload), encoding="utf-8")
            temporary_path.replace(self.path)
        except OSError as error:
            warnings.warn(f"Não foi possível salvar recordes/configurações: {error}",
                          RuntimeWarning)

    def save(self) -> None:
        """Grava tudo (perfil, preferências e recordes) em disco."""
        self._save()

    def save_settings(self, **settings: object) -> None:
        self.settings.update(settings)
        self._save()

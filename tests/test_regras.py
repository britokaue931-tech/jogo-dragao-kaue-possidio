import json
import unittest
from unittest import mock

from config import MODES, State
from game import Game
from progress import Progress
from storage import HighScore, WEB_SAVE_KEY
from utils import circle_rect_collision


class FakeLocalStorage(dict):
    getItem = dict.get
    setItem = dict.__setitem__


class BlockedLocalStorage:
    def getItem(self, key):
        raise RuntimeError("storage blocked")

    def setItem(self, key, value):
        raise RuntimeError("storage blocked")


class RegrasTest(unittest.TestCase):
    def test_duplo_cada_jogador_com_seu_personagem(self):
        game = Game.__new__(Game)          # sem janela: só o estado necessário para a vez de cada jogador
        game._refresh_frames = mock.Mock()
        game.highscore, game.sound = mock.Mock(), mock.Mock()
        game.mode_index = [mode[0] for mode in MODES].index("duo")
        game.state, game.duo_turn, game.duo_scores = State.PLAYING, 0, [None, None]
        game.character_index, game.duo_characters = 3, [3, 3]
        game.score, game.new_record, game.over_timer = 7, False, 0.0

        game._enter_game_over()                     # jogador 1 perde
        self.assertIs(game.state, State.TURN)
        game.cycle_duo_character(1)                 # jogador 2 escolhe outro personagem
        self.assertEqual(game.character_index, 4)

        game.score = 9
        game._enter_game_over()                     # jogador 2 perde
        self.assertEqual(game.duo_scores, [7, 9])
        self.assertEqual(game.character_index, 3)   # volta ao personagem do jogador 1
        game.highscore.save_settings.assert_not_called()   # a escolha do jogador 2 não vira preferência
    def test_colisao_com_cano(self):
        self.assertTrue(circle_rect_collision(10, 10, 5, (12, 0, 20, 20)))
        self.assertFalse(circle_rect_collision(0, 0, 5, (12, 0, 20, 20)))

    def test_compra_desconta_moedas(self):
        progress = Progress(HighScore(use_disk=False))
        self.assertFalse(progress.buy_upgrade("cooldown")[0])
        progress.add_coins(10_000)
        price = progress.upgrade_price("cooldown")
        self.assertTrue(progress.buy_upgrade("cooldown")[0])
        self.assertEqual(progress.coins, 10_000 - price)

    def test_recorde_so_sobe(self):
        store = HighScore(use_disk=False)
        self.assertTrue(store.submit(10))
        self.assertFalse(store.submit(4))

    def test_save_no_navegador(self):
        store = HighScore(use_disk=False)
        store.web, store.path = FakeLocalStorage(), __import__("pathlib").Path("x.json")
        store.submit(7)
        self.assertEqual(json.loads(store.web[WEB_SAVE_KEY])["best"], 7)

    def test_save_no_navegador_bloqueado_nao_derruba(self):
        store = HighScore(use_disk=False)
        store.web, store.path = BlockedLocalStorage(), __import__("pathlib").Path("x.json")
        store.submit(7)
        self.assertEqual(store.best, 7)

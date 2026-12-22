import json
import unittest

from progress import Progress
from storage import HighScore, WEB_SAVE_KEY
from utils import circle_rect_collision


class FakeLocalStorage(dict):
    getItem = dict.get
    setItem = dict.__setitem__


class RegrasTest(unittest.TestCase):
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

import tempfile
import unittest
from pathlib import Path

from progress import Progress
from storage import HighScore


class CorrecoesTest(unittest.TestCase):
    def load(self, text):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "save.json"
        path.write_text(text, encoding="utf-8")
        return path, HighScore(path)

    def test_save_corrompido_gera_backup(self):
        path, _ = self.load("{quebrado")
        self.assertTrue(path.with_name("save.json.bak").exists())

    def test_numero_infinito_nao_derruba(self):
        _, store = self.load('{"profile": {"coins": Infinity}}')
        self.assertEqual(store.profile["coins"], 0)

    def test_missoes_invalidas_sao_refeitas(self):
        store = HighScore(use_disk=False)
        progress = Progress(store, "2026-12-22")
        store.profile["mission_progress"] = []
        self.assertEqual(len(progress.missions()), 3)


if __name__ == "__main__":
    unittest.main()

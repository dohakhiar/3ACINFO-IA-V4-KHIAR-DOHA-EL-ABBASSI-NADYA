"""Vérifie les formats de docs/contrats.md, avec les versions provisoires comme avec les vraies."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ai.rag import rechercher  # noqa: E402


class TestRecherche(unittest.TestCase):
    def test_format(self):
        passages = rechercher("Mon VPN ne se connecte plus", systeme="Windows 11")
        self.assertTrue(passages)
        for passage in passages:
            self.assertEqual(set(passage), {"texte", "titre", "reference", "version", "etape", "systeme"})

    def test_question_hors_corpus(self):
        self.assertEqual(rechercher("Comment réparer la carte mère de mon poste ?"), [])

    def test_nombre_de_passages(self):
        self.assertLessEqual(len(rechercher("VPN", k=1)), 1)


if __name__ == "__main__":
    unittest.main()

import unittest

from ai.rag import repondre_avec_contexte


class TestRag(unittest.TestCase):
    def test_coordonne_recherche_et_contexte(self):
        from ai import rag

        original = rag.rechercher
        rag.rechercher = lambda question, systeme=None, k=4: [{
            "texte": "Vérifier le profil VPN.",
            "titre": "VPN Windows",
            "reference": "PROC-VPN",
            "version": "2.0",
            "etape": 2,
            "systeme": None,
        }]
        try:
            resultat = repondre_avec_contexte(
                "VPN",
                systeme="Windows 11",
                k=1,
            )
        finally:
            rag.rechercher = original

        self.assertIn("[S1] Étape 2", resultat["contexte"])
        self.assertEqual(resultat["sources"][0]["reference"], "PROC-VPN")


if __name__ == "__main__":
    unittest.main()

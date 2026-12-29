import unittest

from ai.contexte import preparer_contexte, preparer_contexte_recherche


class TestContexte(unittest.TestCase):
    def test_contexte_cite_et_dedoublonne_sources(self):
        resultat = preparer_contexte([
            {
                "texte": "Premier passage.",
                "titre": "VPN Windows",
                "reference": "PROC-VPN",
                "version": "2.0",
                "etape": 1,
                "systeme": "Windows 11",
            },
            {
                "texte": "Deuxième passage.",
                "titre": "VPN Windows",
                "reference": "PROC-VPN",
                "version": "2.0",
                "etape": 2,
                "systeme": "Windows 11",
            },
            {
                "texte": "",
                "titre": "Vide",
                "reference": "VIDE",
            },
        ])

        self.assertEqual(len(resultat["sources"]), 1)
        self.assertEqual(resultat["sources"][0]["numero"], 1)
        self.assertIn("[S1] Étape 1", resultat["contexte"])
        self.assertIn("[S1] Étape 2", resultat["contexte"])
        self.assertNotIn("Vide", resultat["contexte"])

    def test_recherche_prepare_contextes(self):
        def fausse_recherche(question, systeme=None, k=4):
            assert question == "VPN"
            assert systeme == "Windows 11"
            assert k == 2
            return [{
                "texte": "Vérifier le profil.",
                "titre": "VPN Windows",
                "reference": "PROC-VPN",
                "version": None,
                "etape": 2,
                "systeme": None,
            }]

        resultat = preparer_contexte_recherche(
            "VPN",
            systeme="Windows 11",
            k=2,
            rechercher_fn=fausse_recherche,
        )

        self.assertEqual(resultat["sources"][0]["reference"], "PROC-VPN")
        self.assertIn("[S1] Étape 2", resultat["contexte"])


if __name__ == "__main__":
    unittest.main()

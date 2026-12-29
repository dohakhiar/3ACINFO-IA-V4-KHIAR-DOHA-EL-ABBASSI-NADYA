import unittest

import numpy as np

from ai.recherche import rechercher_semantique


class EncodeurFactice:
    def encode(self, textes, convert_to_numpy=True):
        assert convert_to_numpy is True
        assert textes == ["VPN ne se connecte plus"]
        return np.array([[0.1, 0.2]])


class CollectionFactice:
    def count(self):
        return 4

    def query(self, query_embeddings, n_results, include):
        assert query_embeddings == [[0.1, 0.2]]
        assert n_results == 4
        assert include == ["documents", "metadatas", "distances"]
        return {
            "documents": [[
                "Ancienne procédure",
                "Procédure actuelle",
                "Procédure macOS",
                "Procédure Windows",
            ]],
            "metadatas": [[
                {
                    "titre": "VPN ancien",
                    "reference": "VPN-ANCIEN",
                    "obsolete": True,
                },
                {
                    "titre": "VPN actuel",
                    "reference": "VPN-ACTUEL",
                    "obsolete": False,
                    "systeme": None,
                },
                {
                    "titre": "VPN macOS",
                    "reference": "VPN-MAC",
                    "obsolete": False,
                    "systeme": "macOS",
                },
                {
                    "titre": "VPN Windows",
                    "reference": "VPN-WINDOWS",
                    "obsolete": False,
                    "systeme": "Windows 11",
                },
            ]],
            "distances": [[0.20, 0.25, 0.30, 0.35]],
        }


class TestRecherche(unittest.TestCase):
    def test_filtre_obsolete_et_systeme(self):
        resultat = rechercher_semantique(
            "VPN ne se connecte plus",
            systeme="Windows 11",
            k=2,
            dossier_chroma="dossier-inutile",
            encodeur=EncodeurFactice(),
            collection=CollectionFactice(),
        )

        self.assertEqual(
            [passage["reference"] for passage in resultat],
            ["VPN-ACTUEL", "VPN-WINDOWS"],
        )
        self.assertEqual(resultat[0]["texte"], "Procédure actuelle")


if __name__ == "__main__":
    unittest.main()

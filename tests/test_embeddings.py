import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from ai.embeddings import generer_embeddings, texte_a_encoder


class EncodeurFactice:
    def encode(self, textes, convert_to_numpy=True):
        assert convert_to_numpy is True
        return np.array([[float(len(texte)), 1.0] for texte in textes])


class TestEmbeddings(unittest.TestCase):
    def test_texte_encode_avec_le_sujet_et_sans_entete(self):
        document = {"titre": "Hameçonnage", "categorie": "Sécurité"}
        premier = {**document, "texte": "Hameçonnage\nRéférence : A-01\nVersion : 1.0\nPortée\nLien suspect"}
        etape = {**document, "texte": "Étape 1 - Arrêter\nFermez la page."}
        self.assertEqual(texte_a_encoder(premier), "Hameçonnage - Sécurité\nPortée\nLien suspect")
        self.assertEqual(
            texte_a_encoder(etape),
            "Hameçonnage - Sécurité\nÉtape 1 - Arrêter\nFermez la page.",
        )

    def test_genere_un_embedding_par_fragment(self):
        with tempfile.TemporaryDirectory() as temporaire:
            racine = Path(temporaire)
            entree = racine / "metadata"
            sortie = racine / "embeddings"
            entree.mkdir()
            (entree / "document.json").write_text(
                json.dumps({
                    "source": "document.docx",
                    "fragments": [
                        {"numero": 1, "texte": "a"},
                        {"numero": 2, "texte": "abc"},
                    ],
                }),
                encoding="utf-8",
            )

            nombre = generer_embeddings(
                entree,
                sortie,
                encodeur=EncodeurFactice(),
                nom_modele="modele-test",
            )
            resultat = json.loads(
                (sortie / "document.json").read_text(encoding="utf-8")
            )

            self.assertEqual(nombre, 1)
            self.assertEqual(resultat["dimension"], 2)
            self.assertEqual(resultat["modele"], "modele-test")
            self.assertEqual(
                [fragment["embedding"] for fragment in resultat["fragments"]],
                [[1.0, 1.0], [3.0, 1.0]],
            )


if __name__ == "__main__":
    unittest.main()

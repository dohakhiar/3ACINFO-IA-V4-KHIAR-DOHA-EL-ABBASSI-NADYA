import json
import unittest

import numpy as np

from ai.indexation import RACINE, indexer_embeddings
from ai.metadonnees import enrichir_document, lire_entete, normaliser_systeme
from ai.recherche import rechercher_semantique

ENTETE = (
    "Procédure d'essai\nRéférence : PROC-X-01\nVersion : 2.0\nStatut : {statut}\n"
    "Type : Dépannage\nCatégorie : VPN\nSystème : Windows 10 et 11\n"
)


class TestMetadonnees(unittest.TestCase):
    def test_entete_applique_a_toutes_les_etapes(self):
        fragments = enrichir_document("nom_de_fichier.docx", [
            {"numero": 1, "texte": ENTETE.format(statut="En vigueur")},
            {"numero": 2, "texte": "Étape 1 - Ouvrir\nVoir aussi l'étape 4."},
        ])
        for fragment in fragments:
            self.assertEqual(fragment["titre"], "Procédure d'essai")
            self.assertEqual(fragment["reference"], "PROC-X-01")
            self.assertEqual(fragment["version"], "2.0")
            self.assertEqual(fragment["type"], "Dépannage")
            self.assertEqual(fragment["categorie"], "VPN")
            self.assertEqual(fragment["systeme"], "Windows 11")
            self.assertFalse(fragment["obsolete"])
        self.assertEqual([f["etape"] for f in fragments], [None, 1])

    def test_statut_obsolete_lu_dans_le_document(self):
        fragments = enrichir_document("procedure.docx", [
            {"numero": 1, "texte": ENTETE.format(statut="Obsolète")},
            {"numero": 2, "texte": "Étape 1 - Ouvrir"},
        ])
        self.assertTrue(all(f["obsolete"] for f in fragments))

    def test_champ_hors_entete_ignore(self):
        texte = "Titre\nRéférence : A-01\nIntroduction\nVersion : 9.9"
        self.assertEqual(lire_entete(texte), {"titre": "Titre", "reference": "A-01"})

    def test_document_sans_entete(self):
        fragment = enrichir_document("note_wifi.txt", [{"numero": 1, "texte": "Bonjour"}])[0]
        self.assertEqual(fragment["reference"], "NOTE_WIFI")
        self.assertIsNone(fragment["version"])

    def test_systemes_du_contrat(self):
        self.assertEqual(normaliser_systeme("Windows 10 et 11"), "Windows 11")
        self.assertEqual(normaliser_systeme("macOS"), "macOS")
        self.assertIsNone(normaliser_systeme("Tous"))


class TestIndexDuCorpus(unittest.TestCase):
    """Indexe les vecteurs du dépôt et cherche avec l'un d'eux, sans charger le modèle."""

    def chercher(self, fichier, etape, systeme):
        contenu = json.loads(
            (RACINE / "data" / "embeddings" / f"{fichier}.json").read_text(encoding="utf-8")
        )
        vecteur = next(f["embedding"] for f in contenu["fragments"] if f["etape"] == etape)

        class Encodeur:
            def encode(self, textes, convert_to_numpy=True):
                return np.array([vecteur])

        import chromadb

        client = chromadb.EphemeralClient()
        indexer_embeddings(RACINE / "data" / "embeddings", "inutile", client=client)
        return rechercher_semantique(
            "question", systeme=systeme, encodeur=Encodeur(),
            collection=client.get_collection("resolvit_corpus"), dossier_chroma="inutile",
        )

    def test_macos_ne_recoit_pas_les_etapes_windows(self):
        passages = self.chercher("depannage_vpn_macos.docx", 3, "macOS")
        self.assertEqual(passages[0]["reference"], "PROC-VPN-02")
        self.assertTrue(all(p["systeme"] in (None, "macOS") for p in passages))

    def test_ancienne_version_ecartee(self):
        passages = self.chercher("depannage_vpn_windows_v1_obsolete.docx", 2, "Windows 11")
        self.assertTrue(passages)
        for passage in passages:
            self.assertNotEqual((passage["reference"], passage["version"]), ("PROC-VPN-01", "1.0"))


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from ai.indexation import indexer_embeddings


class CollectionFactice:
    def __init__(self):
        self.arguments = None

    def upsert(self, **arguments):
        self.arguments = arguments


class ClientFactice:
    def __init__(self):
        self.collection = CollectionFactice()
        self.supprimee = False

    def get_or_create_collection(self, nom):
        assert nom == "test_corpus"
        return self.collection

    def delete_collection(self, nom):
        assert nom == "test_corpus"
        self.supprimee = True

    def create_collection(self, nom, metadata=None):
        assert nom == "test_corpus"
        assert metadata == {"hnsw:space": "cosine"}
        return self.collection


class TestIndexation(unittest.TestCase):
    def test_indexe_fragments_avec_metadonnees_compatibles(self):
        with tempfile.TemporaryDirectory() as temporaire:
            racine = Path(temporaire)
            entree = racine / "embeddings"
            entree.mkdir()
            (entree / "document.json").write_text(
                json.dumps({
                    "source": "document.docx",
                    "fragments": [
                        {
                            "numero": 1,
                            "texte": "Texte",
                            "source": "document.docx",
                            "titre": "document",
                            "reference": "DOCUMENT",
                            "format": "docx",
                            "version": None,
                            "systeme": None,
                            "etape": 1,
                            "obsolete": False,
                            "embedding": [0.1, 0.2],
                        }
                    ],
                }),
                encoding="utf-8",
            )
            client = ClientFactice()

            documents, fragments = indexer_embeddings(
                entree,
                racine / "chroma",
                nom_collection="test_corpus",
                client=client,
            )

            self.assertEqual((documents, fragments), (1, 1))
            self.assertTrue(client.supprimee)
            self.assertEqual(
                client.collection.arguments["metadatas"][0],
                {
                    "source": "document.docx",
                    "titre": "document",
                    "reference": "DOCUMENT",
                    "format": "docx",
                    "etape": 1,
                    "obsolete": False,
                    "numero": 1,
                },
            )


if __name__ == "__main__":
    unittest.main()

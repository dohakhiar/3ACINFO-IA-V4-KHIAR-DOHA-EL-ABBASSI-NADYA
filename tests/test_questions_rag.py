"""Pose de vraies questions au RAG. Demande le modèle d'embeddings et l'index :

python -m ai.embeddings
python -m ai.indexation
python -m unittest tests.test_questions_rag
"""

import unittest

from ai.evaluation import HORS_CORPUS, QUESTIONS
from ai.rag import rechercher


class TestQuestions(unittest.TestCase):
    def test_bon_document_parmi_les_passages(self):
        for question, systeme, reference in QUESTIONS:
            with self.subTest(question=question):
                passages = rechercher(question, systeme=systeme)
                self.assertIn(reference, [p["reference"] for p in passages])
                self.assertTrue(all(p["version"] for p in passages))
                self.assertTrue(all(p["systeme"] in (None, systeme) for p in passages))

    def test_aucun_passage_hors_corpus(self):
        for question in HORS_CORPUS:
            with self.subTest(question=question):
                self.assertEqual(rechercher(question), [])


if __name__ == "__main__":
    unittest.main()

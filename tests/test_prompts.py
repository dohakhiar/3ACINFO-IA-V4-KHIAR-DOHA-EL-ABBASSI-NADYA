"""Tests des prompts et du brouillon, sans appeler le modèle."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import ValidationError  # noqa: E402

from ai.brouillon import BrouillonTicket  # noqa: E402
from ai.modele import creer_modele  # noqa: E402
from ai.prompts import DIAGNOSTIC, PROCEDURE, SYNTHESE  # noqa: E402

VALEURS = {"prenom": "Imane", "role": "utilisateur", "equipement": "PC-001",
           "systeme": "Windows 11", "messages": [("human", "Mon VPN ne marche plus.")]}
TICKET = {"titre": "VPN en panne", "symptomes": "Erreur d'authentification", "essais_realises": "Aucun",
          "categorie": "VPN", "service": "VPN", "equipement": "PC-001", "impact": 1, "urgence": 3}


class TestPrompts(unittest.TestCase):

    def test_profil_et_securite_dans_chaque_prompt(self):
        for prompt in (DIAGNOSTIC, PROCEDURE, SYNTHESE):
            systeme = prompt.invoke({**VALEURS, "contexte": ""}).messages[0].content
            for texte in ("Imane", "PC-001", "Windows 11", "mot de passe"):
                self.assertIn(texte, systeme)

    def test_conversation_conservee(self):
        messages = DIAGNOSTIC.invoke(VALEURS).messages
        self.assertEqual(messages[-1].content, "Mon VPN ne marche plus.")

    def test_documentation_entre_balises(self):
        systeme = PROCEDURE.invoke({**VALEURS, "contexte": "[S1] Étape 1"}).messages[0].content
        self.assertIn("<documentation>\n[S1] Étape 1\n</documentation>", systeme)

    def test_documentation_obligatoire(self):
        with self.assertRaises(KeyError):
            PROCEDURE.invoke(VALEURS)

    def test_brouillon_valide(self):
        self.assertEqual(BrouillonTicket(**TICKET).service, "VPN")

    def test_brouillon_invalide_refuse(self):
        for champ, valeur in (("categorie", "Cafetière"), ("impact", 5)):
            with self.assertRaises(ValidationError):
                BrouillonTicket(**{**TICKET, champ: valeur})

    def test_modele_non_configure(self):
        with patch.dict("os.environ", {"LLM_PROVIDER": "", "LLM_MODEL": ""}):
            with self.assertRaisesRegex(RuntimeError, "LLM_PROVIDER"):
                creer_modele()


if __name__ == "__main__":
    unittest.main()
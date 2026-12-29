"""Tests de la base : python -m unittest discover tests"""

import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "data"))
from init_db import MOT_DE_PASSE_DEMO, creer_base, verifier  # noqa: E402


class TestBase(unittest.TestCase):
    def setUp(self):
        self.cx = creer_base(":memory:")

    def tearDown(self):
        self.cx.close()

    def lire(self, sql, *valeurs):
        return self.cx.execute(sql, valeurs).fetchall()

    def statut(self, numero):
        return self.lire("SELECT statut FROM tickets WHERE numero = ?", numero)[0][0]

    def nouveau_ticket(self, prenom, code_equipement):
        self.cx.execute(
            "INSERT INTO tickets (titre, description, categorie_id, service_id, equipement_id, demandeur_id, impact, urgence, priorite, date_echeance) "
            "VALUES ('Essai', 'Essai', 1, 1, (SELECT id FROM equipements WHERE code = ?), "
            "(SELECT id FROM utilisateurs WHERE prenom = ?), 1, 1, 'P3', datetime('now', '+1 day'))",
            (code_equipement, prenom))
        return self.lire("SELECT numero, statut FROM tickets ORDER BY id DESC LIMIT 1")[0]

    def test_volumes_du_sujet(self):
        roles = dict(self.lire("SELECT role, COUNT(*) FROM utilisateurs GROUP BY role"))
        self.assertEqual(roles, {"utilisateur": 12, "technicien": 3, "administrateur": 1})
        for table, attendu in (("equipements", 30), ("services", 8), ("tickets", 25)):
            self.assertEqual(self.lire(f"SELECT COUNT(*) FROM {table}")[0][0], attendu)
        self.assertEqual(len(self.lire("SELECT DISTINCT statut FROM tickets")), 5)

    def test_integrite(self):
        self.assertEqual(self.lire("PRAGMA foreign_key_check"), [])
        self.assertEqual(self.lire("PRAGMA integrity_check"), [("ok",)])

    def test_priorites_issues_de_la_matrice(self):
        ecarts = self.lire(
            "SELECT t.numero FROM tickets t JOIN services s ON s.id = t.service_id "
            "JOIN matrice_priorite m ON m.impact = t.impact AND m.urgence = t.urgence AND m.criticite = s.criticite "
            "WHERE m.priorite <> t.priorite")
        self.assertEqual(ecarts, [])
        self.assertEqual(self.lire("SELECT COUNT(*) FROM matrice_priorite")[0][0], 27)

    def test_dates_coherentes(self):
        self.assertEqual(self.lire(
            "SELECT numero FROM tickets WHERE date_echeance <= date_creation OR date_resolution < date_creation "
            "OR date_cloture < date_resolution OR date_creation > datetime('now', '+1 minute')"), [])
        self.assertEqual(self.lire(
            "SELECT a.numero FROM tickets a JOIN tickets b ON b.id = a.id + 1 WHERE b.date_creation < a.date_creation"), [])
        self.assertEqual(self.lire(
            "SELECT i.id FROM interventions i JOIN tickets t ON t.id = i.ticket_id WHERE i.date < t.date_creation"), [])

    def test_donnees_du_scenario_reda(self):
        prenom, statut, heures = self.lire(
            "SELECT u.prenom, t.statut, (julianday('now') - julianday(t.date_cloture)) * 24 "
            "FROM tickets t JOIN utilisateurs u ON u.id = t.demandeur_id WHERE t.numero = 'INC-1042'")[0]
        self.assertEqual((prenom, statut), ("Reda", "cloture"))
        self.assertAlmostEqual(heures, 24, delta=0.1)

    def test_etat_des_services(self):
        etat = {(s, v): e for s, v, e in self.lire("SELECT service, site, etat FROM etat_services")}
        self.assertEqual(len(etat), 24)
        self.assertEqual(etat["Messagerie", "Casablanca"], "panne")
        self.assertEqual(etat["Wi-Fi", "Rabat"], "panne")
        self.assertEqual(etat["Wi-Fi", "Casablanca"], "operationnel")

    def test_transitions(self):
        self.cx.execute("UPDATE tickets SET statut = 'cloture' WHERE numero = 'INC-1038'")
        self.assertEqual(self.statut("INC-1038"), "cloture")
        self.cx.execute("UPDATE tickets SET statut = 'rouvert' WHERE numero = 'INC-1042'")
        self.assertEqual(self.statut("INC-1042"), "rouvert")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "Transition"):
            self.cx.execute("UPDATE tickets SET statut = 'en_cours' WHERE numero = 'INC-1021'")

    def test_delai_de_reouverture(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "Délai"):
            self.cx.execute("UPDATE tickets SET statut = 'rouvert' WHERE numero = 'INC-1021'")

    def test_dates_suivent_le_statut(self):
        lire = "SELECT date_resolution IS NOT NULL, date_cloture IS NOT NULL FROM tickets WHERE numero = ?"
        self.cx.execute("UPDATE tickets SET statut = 'cloture' WHERE numero = 'INC-1038'")
        self.assertEqual(self.lire(lire, "INC-1038"), [(1, 1)])
        self.cx.execute("UPDATE tickets SET statut = 'rouvert' WHERE numero = 'INC-1042'")
        self.assertEqual(self.lire(lire, "INC-1042"), [(0, 0)])

    def test_equipement_attribue_ou_partage(self):
        self.assertEqual(self.nouveau_ticket("Imane", "PC-001"), ("INC-1046", "ouvert"))
        self.assertEqual(self.nouveau_ticket("Imane", "IMP-002"), ("INC-1047", "ouvert"))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "non attribué"):
            self.nouveau_ticket("Imane", "PC-002")

    def test_mots_de_passe(self):
        valeurs = [v for v, in self.lire("SELECT mot_de_passe_hash FROM utilisateurs")]
        self.assertEqual(len(set(valeurs)), 16)
        self.assertTrue(verifier(MOT_DE_PASSE_DEMO, valeurs[0]))
        self.assertFalse(verifier("autre", valeurs[0]))


if __name__ == "__main__":
    unittest.main()

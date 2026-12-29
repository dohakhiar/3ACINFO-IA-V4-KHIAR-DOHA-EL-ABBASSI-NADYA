-- ResolvIT : schéma de la base de données (SQLite 3.31 ou plus récent)
-- Dates en UTC, au format 'AAAA-MM-JJ HH:MM:SS'.
-- Chaque connexion doit exécuter : PRAGMA foreign_keys = ON;

-- ---------- Organisation ----------

CREATE TABLE sites (
    id    INTEGER PRIMARY KEY,
    nom   TEXT NOT NULL UNIQUE
);

CREATE TABLE utilisateurs (
    id                 INTEGER PRIMARY KEY,
    nom                TEXT NOT NULL,
    prenom             TEXT NOT NULL,
    email              TEXT NOT NULL UNIQUE,
    mot_de_passe_hash  TEXT NOT NULL,
    role               TEXT NOT NULL CHECK (role IN ('utilisateur', 'technicien', 'administrateur')),
    site_id            INTEGER NOT NULL REFERENCES sites(id),
    actif              INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0, 1))
);

-- ---------- Parc et services ----------

CREATE TABLE services (
    id         INTEGER PRIMARY KEY,
    nom        TEXT NOT NULL UNIQUE,
    criticite  INTEGER NOT NULL CHECK (criticite BETWEEN 1 AND 3)   -- 3 = très critique
);

-- utilisateur_id vide : équipement partagé (imprimante, borne Wi-Fi, serveur)
CREATE TABLE equipements (
    id              INTEGER PRIMARY KEY,
    code            TEXT NOT NULL UNIQUE,
    type            TEXT NOT NULL CHECK (type IN ('ordinateur', 'telephone', 'imprimante', 'borne_wifi', 'serveur')),
    modele          TEXT NOT NULL,
    systeme         TEXT,
    adresse_ip      TEXT,
    emplacement     TEXT,
    etat            TEXT NOT NULL DEFAULT 'en_service' CHECK (etat IN ('en_service', 'en_panne', 'en_maintenance')),
    site_id         INTEGER NOT NULL REFERENCES sites(id),
    utilisateur_id  INTEGER REFERENCES utilisateurs(id)
);

CREATE TABLE logiciels (
    id       INTEGER PRIMARY KEY,
    nom      TEXT NOT NULL,
    version  TEXT NOT NULL,
    UNIQUE (nom, version)
);

CREATE TABLE equipement_logiciels (
    equipement_id  INTEGER NOT NULL REFERENCES equipements(id) ON DELETE CASCADE,
    logiciel_id    INTEGER NOT NULL REFERENCES logiciels(id) ON DELETE CASCADE,
    PRIMARY KEY (equipement_id, logiciel_id)
);

-- Panne déclarée d'un service, à ne pas confondre avec un ticket.
-- site_id vide : tous les sites sont touchés.
CREATE TABLE incidents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    numero       TEXT GENERATED ALWAYS AS ('PAN-' || id) VIRTUAL,
    titre        TEXT NOT NULL,
    description  TEXT NOT NULL,
    service_id   INTEGER NOT NULL REFERENCES services(id),
    site_id      INTEGER REFERENCES sites(id),
    gravite      TEXT NOT NULL CHECK (gravite IN ('degrade', 'panne')),
    statut       TEXT NOT NULL DEFAULT 'en_cours' CHECK (statut IN ('en_cours', 'resolu')),
    date_debut   TEXT NOT NULL,
    date_fin     TEXT,
    CHECK ((statut = 'resolu') = (date_fin IS NOT NULL))
);

-- ---------- Priorités ----------

CREATE TABLE priorites (
    code          TEXT PRIMARY KEY,
    libelle       TEXT NOT NULL,
    delai_heures  INTEGER NOT NULL CHECK (delai_heures > 0)
);

-- Impact, urgence et criticité vont de 1 (faible) à 3 (fort).
CREATE TABLE matrice_priorite (
    impact     INTEGER NOT NULL CHECK (impact BETWEEN 1 AND 3),
    urgence    INTEGER NOT NULL CHECK (urgence BETWEEN 1 AND 3),
    criticite  INTEGER NOT NULL CHECK (criticite BETWEEN 1 AND 3),
    priorite   TEXT NOT NULL REFERENCES priorites(code),
    PRIMARY KEY (impact, urgence, criticite)
);

-- ---------- Tickets ----------

CREATE TABLE categories (
    id   INTEGER PRIMARY KEY,
    nom  TEXT NOT NULL UNIQUE
);

CREATE TABLE tickets (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    numero            TEXT GENERATED ALWAYS AS ('INC-' || id) VIRTUAL,
    titre             TEXT NOT NULL,
    description       TEXT NOT NULL,
    essais_realises   TEXT,
    categorie_id      INTEGER NOT NULL REFERENCES categories(id),
    service_id        INTEGER NOT NULL REFERENCES services(id),
    equipement_id     INTEGER REFERENCES equipements(id),
    incident_id       INTEGER REFERENCES incidents(id),
    demandeur_id      INTEGER NOT NULL REFERENCES utilisateurs(id),
    technicien_id     INTEGER REFERENCES utilisateurs(id),
    impact            INTEGER NOT NULL CHECK (impact BETWEEN 1 AND 3),
    urgence           INTEGER NOT NULL CHECK (urgence BETWEEN 1 AND 3),
    priorite          TEXT NOT NULL REFERENCES priorites(code),
    statut            TEXT NOT NULL DEFAULT 'ouvert' REFERENCES statuts(code),
    date_creation     TEXT NOT NULL DEFAULT (datetime('now')),
    date_echeance     TEXT NOT NULL,
    date_resolution   TEXT,
    date_cloture      TEXT
);

CREATE TABLE statuts (
    code     TEXT PRIMARY KEY,
    libelle  TEXT NOT NULL
);

CREATE TABLE transitions_statut (
    ancien   TEXT NOT NULL REFERENCES statuts(code),
    nouveau  TEXT NOT NULL REFERENCES statuts(code),
    PRIMARY KEY (ancien, nouveau)
);

CREATE TABLE interventions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id  INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    auteur_id  INTEGER NOT NULL REFERENCES utilisateurs(id),
    type       TEXT NOT NULL CHECK (type IN ('prise_en_charge', 'intervention', 'commentaire', 'resolution', 'cloture', 'reouverture')),
    contenu    TEXT NOT NULL,
    date       TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE parametres (
    cle          TEXT PRIMARY KEY,
    valeur       TEXT NOT NULL,
    description  TEXT NOT NULL
);

-- ---------- Assistant ----------

CREATE TABLE conversations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id  INTEGER NOT NULL REFERENCES utilisateurs(id),
    titre           TEXT NOT NULL,
    date_creation   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- sources et outils : listes au format JSON, affichées dans le chat
CREATE TABLE messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role             TEXT NOT NULL CHECK (role IN ('utilisateur', 'assistant')),
    contenu          TEXT NOT NULL,
    sources          TEXT,
    outils           TEXT,
    date             TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Métadonnées du corpus. Seuls les documents 'actif' alimentent les réponses.
CREATE TABLE documents (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    reference        TEXT NOT NULL,
    version          TEXT NOT NULL,
    titre            TEXT NOT NULL,
    type             TEXT NOT NULL CHECK (type IN ('depannage', 'installation', 'securite', 'service')),
    categorie_id     INTEGER REFERENCES categories(id),
    systeme          TEXT,
    fichier          TEXT NOT NULL,
    statut           TEXT NOT NULL DEFAULT 'actif' CHECK (statut IN ('actif', 'obsolete')),
    date_mise_a_jour TEXT NOT NULL,
    date_indexation  TEXT,
    ajoute_par       INTEGER REFERENCES utilisateurs(id),
    UNIQUE (reference, version)
);

-- Une seule version active par procédure
CREATE UNIQUE INDEX un_document_actif ON documents(reference) WHERE statut = 'actif';

-- Historique des opérations de l'agent
CREATE TABLE journal_agent (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id   INTEGER NOT NULL REFERENCES utilisateurs(id),
    conversation_id  INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    outil            TEXT NOT NULL,
    parametres       TEXT,
    resultat         TEXT,
    statut           TEXT NOT NULL CHECK (statut IN ('succes', 'erreur', 'refuse')),
    confirme         INTEGER NOT NULL DEFAULT 0 CHECK (confirme IN (0, 1)),
    date             TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ---------- Index ----------

CREATE INDEX idx_tickets_demandeur ON tickets(demandeur_id);
CREATE INDEX idx_tickets_technicien ON tickets(technicien_id, statut);
CREATE INDEX idx_interventions_ticket ON interventions(ticket_id);
CREATE INDEX idx_messages_conversation ON messages(conversation_id);

-- ---------- Règles de gestion ----------

-- Un ticket ne change de statut que selon les transitions autorisées.
CREATE TRIGGER verifier_transition
BEFORE UPDATE OF statut ON tickets
WHEN NEW.statut <> OLD.statut
 AND NOT EXISTS (SELECT 1 FROM transitions_statut
                 WHERE ancien = OLD.statut AND nouveau = NEW.statut)
BEGIN
    SELECT RAISE(ABORT, 'Transition de statut non autorisée');
END;

-- L'équipement d'un ticket est partagé ou attribué au demandeur.
CREATE TRIGGER verifier_equipement_creation
BEFORE INSERT ON tickets
WHEN EXISTS (SELECT 1 FROM equipements
             WHERE id = NEW.equipement_id AND utilisateur_id <> NEW.demandeur_id)
BEGIN
    SELECT RAISE(ABORT, 'Équipement non attribué au demandeur');
END;

CREATE TRIGGER verifier_equipement_modification
BEFORE UPDATE OF equipement_id, demandeur_id ON tickets
WHEN EXISTS (SELECT 1 FROM equipements
             WHERE id = NEW.equipement_id AND utilisateur_id <> NEW.demandeur_id)
BEGIN
    SELECT RAISE(ABORT, 'Équipement non attribué au demandeur');
END;

-- Un ticket clôturé ne peut être rouvert que pendant le délai prévu.
CREATE TRIGGER verifier_delai_reouverture
BEFORE UPDATE OF statut ON tickets
WHEN OLD.statut = 'cloture' AND NEW.statut = 'rouvert'
 AND julianday('now') - julianday(OLD.date_cloture)
     > (SELECT CAST(valeur AS REAL) FROM parametres WHERE cle = 'delai_reouverture_jours')
BEGIN
    SELECT RAISE(ABORT, 'Délai de réouverture dépassé');
END;

-- Les dates de résolution et de clôture suivent le statut.
CREATE TRIGGER dater_statut
AFTER UPDATE OF statut ON tickets
WHEN NEW.statut <> OLD.statut
BEGIN
    UPDATE tickets SET
        date_resolution = CASE WHEN NEW.statut IN ('resolu', 'cloture')
                               THEN COALESCE(OLD.date_resolution, datetime('now')) END,
        date_cloture = CASE WHEN NEW.statut = 'cloture' THEN datetime('now') END
    WHERE id = NEW.id;
END;

-- État de chaque service sur chaque site, déduit des incidents en cours.
CREATE VIEW etat_services AS
SELECT s.id AS service_id, s.nom AS service, si.id AS site_id, si.nom AS site,
       CASE MAX(CASE i.gravite WHEN 'panne' THEN 2 WHEN 'degrade' THEN 1 ELSE 0 END)
            WHEN 2 THEN 'panne' WHEN 1 THEN 'degrade' ELSE 'operationnel' END AS etat
FROM services s
CROSS JOIN sites si
LEFT JOIN incidents i ON i.service_id = s.id AND i.statut = 'en_cours'
                     AND (i.site_id IS NULL OR i.site_id = si.id)
GROUP BY s.id, si.id;

"""Documents de la base de connaissances : liste, import, retrait et réindexation.

Les fichiers de ai/corpus/ font foi. La table documents en est une copie, mise à jour
à chaque indexation. Un document retiré est gardé, mais son nom reçoit le suffixe
« _obsolete » : le RAG ne l'utilise alors plus. Le contenu importé reste une donnée,
jamais une instruction.
"""

import logging
import re
import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from ai.extraction import extraire_texte
from ai.ingestion import CORPUS_PAR_DEFAUT, FORMATS_ACCEPTES, lister_documents
from ai.metadonnees import enrichir_fragment, lire_entete
from ai.nettoyage import nettoyer_texte
from ai.pipeline import DONNEES, reindexer
from backend.auth import base, exiger_role
from backend.base import lire, lister

CORPUS = CORPUS_PAR_DEFAUT
TAILLE_MAX = 10 * 1024 * 1024
TYPES = {"dépannage": "depannage", "installation": "installation", "sécurité": "securite", "service": "service"}

# Catégorie écrite dans le document -> catégorie des tickets
CATEGORIES = {
    "wi-fi": "Réseau", "imprimante": "Impression", "comptes": "Compte", "logiciels": "Logiciel",
    "poste de travail": "Matériel", "hameçonnage": "Sécurité", "usage": "Sécurité",
}

journal = logging.getLogger("resolvit")
verrou = threading.Lock()  # une seule modification du corpus à la fois

router = APIRouter(prefix="/api/documents", tags=["Documents"])
support = exiger_role("technicien", "administrateur")


# ---------- Lecture du corpus ----------

def decrire(chemin):
    """Lit l'en-tête d'un document. ValueError si une information obligatoire manque."""
    texte = nettoyer_texte(extraire_texte(chemin))
    if not texte:
        raise ValueError("le document ne contient aucun texte lisible")
    entete = lire_entete(texte)
    manquants = [nom for nom, cle in (("Référence", "reference"), ("Version", "version"), ("Type", "type"))
                 if not entete.get(cle)]
    if manquants:
        raise ValueError(f"l'en-tête doit contenir : {', '.join(manquants)}")
    type_ = TYPES.get(entete["type"].casefold())
    if type_ is None:
        raise ValueError("le type doit être Dépannage, Installation, Sécurité ou Service")
    # Mêmes règles que le RAG pour le système et le statut
    infos = enrichir_fragment(Path(chemin).name, {"texte": texte}, entete)
    return {
        "reference": infos["reference"], "version": infos["version"], "titre": infos["titre"],
        "type": type_, "categorie": infos["categorie"], "systeme": infos["systeme"],
        "statut": "obsolete" if infos["obsolete"] else "actif",
    }


def rang(version):
    """« 2.10 » vient après « 2.9 »."""
    return [int(n) for n in re.findall(r"\d+", version)]


def lire_corpus():
    documents = []
    for chemin in lister_documents(CORPUS):
        try:
            documents.append({**decrire(chemin), "chemin": chemin})
        except Exception as erreur:  # un fichier illisible ne bloque pas les autres
            journal.warning("%s ignoré : %s", chemin.name, erreur)
    return documents


def synchroniser(cx, auteur=None, fichier_ajoute=None):
    """Recopie l'état du corpus dans la table documents, après une indexation."""
    maintenant = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    categories = {ligne["nom"].casefold(): ligne["id"] for ligne in lister(cx, "SELECT id, nom FROM categories")}
    # Les obsolètes d'abord : une référence n'a qu'une version active à la fois.
    corpus = sorted(lire_corpus(), key=lambda d: d["statut"] == "actif")
    with cx:
        cx.execute("UPDATE documents SET statut = 'obsolete'")
        for d in corpus:
            nom = (d["categorie"] or "").casefold()
            fichier = d["chemin"].relative_to(CORPUS).as_posix()
            modifie = datetime.fromtimestamp(d["chemin"].stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            cx.execute("""
                INSERT INTO documents (reference, version, titre, type, categorie_id, systeme, fichier, statut,
                                       date_mise_a_jour, date_indexation, ajoute_par)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (reference, version) DO UPDATE SET
                    titre = excluded.titre, type = excluded.type, categorie_id = excluded.categorie_id,
                    systeme = excluded.systeme, fichier = excluded.fichier, statut = excluded.statut,
                    date_mise_a_jour = excluded.date_mise_a_jour, date_indexation = excluded.date_indexation,
                    ajoute_par = COALESCE(excluded.ajoute_par, ajoute_par)""",
                (d["reference"], d["version"], d["titre"], d["type"],
                 categories.get(CATEGORIES.get(nom, nom).casefold()), d["systeme"], fichier, d["statut"],
                 modifie, maintenant, auteur if fichier == fichier_ajoute else None))


def rendre_obsolete(chemin):
    nouveau = chemin.with_name(f"{chemin.stem}_obsolete{chemin.suffix}")
    if nouveau.exists():
        raise HTTPException(409, f"Le fichier {nouveau.name} existe déjà dans le corpus.")
    return chemin.rename(nouveau)


def indexer_ou_annuler(annuler):
    """Reconstruit l'index. En cas d'échec, remet le corpus dans son état précédent."""
    try:
        return reindexer(CORPUS, DONNEES)
    except Exception as erreur:
        annuler()
        journal.error("Indexation impossible", exc_info=erreur)
        raise HTTPException(503, "L'indexation a échoué, le corpus n'a pas été modifié. "
                                 "Vérifiez l'installation de ai/requirements-rag.txt.") from erreur


# ---------- Routes ----------

LECTURE = """
SELECT d.id, d.reference, d.version, d.titre, d.type, c.nom AS categorie, d.systeme, d.fichier, d.statut,
       d.date_mise_a_jour, d.date_indexation, u.prenom || ' ' || u.nom AS ajoute_par
FROM documents d
LEFT JOIN categories c ON c.id = d.categorie_id
LEFT JOIN utilisateurs u ON u.id = d.ajoute_par
"""


@router.get("")
def lister_les_documents(cx=Depends(base), _=Depends(support)):
    """Documents connus. La liste est vide tant qu'aucune réindexation n'a été lancée."""
    return lister(cx, LECTURE + " ORDER BY d.statut, d.reference, d.version DESC")


@router.post("", status_code=201)
def importer_document(fichier: UploadFile, cx=Depends(base), utilisateur=Depends(support)):
    """Ajoute un document PDF, DOCX ou TXT et met l'index à jour.

    Le document commence par son titre, puis Référence, Version et Type (et si
    possible Catégorie et Système). Une version plus récente remplace l'ancienne.
    """
    nom = Path((fichier.filename or "").replace("\\", "/")).name
    extension = Path(nom).suffix.lower()
    if extension not in FORMATS_ACCEPTES:
        raise HTTPException(415, "Format non accepté. Utilisez un fichier PDF, DOCX ou TXT.")
    contenu = fichier.file.read(TAILLE_MAX + 1)
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(413, "Le fichier dépasse 10 Mo.")
    nom = re.sub(r"[^\w-]+", "_", Path(nom).stem).strip("_") + extension
    if nom == extension:
        raise HTTPException(422, "Nom de fichier invalide.")

    with verrou:
        destination = CORPUS / nom
        if destination.exists():
            raise HTTPException(409, f"Le fichier {nom} existe déjà. Changez son nom.")
        remplace = None

        def annuler():
            destination.unlink(missing_ok=True)
            if remplace:
                remplace[1].rename(remplace[0])

        destination.write_bytes(contenu)
        try:
            nouveau = decrire(destination)
            if nouveau["statut"] == "obsolete":
                raise ValueError("un document obsolète ne peut pas être importé")
            memes = [d for d in lire_corpus() if d["reference"] == nouveau["reference"] and d["chemin"] != destination]
            if any(rang(d["version"]) >= rang(nouveau["version"]) for d in memes):
                raise HTTPException(409, f"{nouveau['reference']} existe déjà dans une version égale ou plus récente.")
            ancien = next((d["chemin"] for d in memes if d["statut"] == "actif"), None)
            if ancien:
                remplace = (ancien, rendre_obsolete(ancien))
        except HTTPException:
            annuler()
            raise
        except Exception as erreur:
            annuler()
            raison = str(erreur) if type(erreur) is ValueError else "le fichier est illisible"
            raise HTTPException(422, f"Document refusé : {raison}.") from erreur
        indexer_ou_annuler(annuler)
        synchroniser(cx, utilisateur["id"], nom)
    return lire(cx, LECTURE + " WHERE d.reference = ? AND d.version = ?", (nouveau["reference"], nouveau["version"]))


@router.post("/reindexation")
def reindexer_corpus(cx=Depends(base), _=Depends(support)):
    """Reconstruit l'index depuis ai/corpus/ et met la liste des documents à jour."""
    with verrou:
        documents, fragments = indexer_ou_annuler(lambda: None)
        synchroniser(cx)
    return {"documents": documents, "fragments": fragments}


@router.post("/{document_id}/retrait")
def retirer_document(document_id: int, cx=Depends(base), _=Depends(exiger_role("administrateur"))):
    """Retire une procédure des réponses, sans supprimer le fichier."""
    with verrou:
        document = lire(cx, LECTURE + " WHERE d.id = ?", (document_id,))
        if document is None:
            raise HTTPException(404, "Document introuvable.")
        if document["statut"] == "obsolete":
            raise HTTPException(409, "Ce document est déjà retiré.")
        chemin = CORPUS / document["fichier"]
        if not chemin.is_file():
            raise HTTPException(409, "Le fichier n'est plus dans le corpus. Lancez une réindexation.")
        renomme = rendre_obsolete(chemin)
        indexer_ou_annuler(lambda: renomme.rename(chemin))
        synchroniser(cx)
    return lire(cx, LECTURE + " WHERE d.id = ?", (document_id,))

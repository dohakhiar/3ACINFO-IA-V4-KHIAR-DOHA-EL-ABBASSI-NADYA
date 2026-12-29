"""Extraction du texte des documents PDF, DOCX et TXT."""

from pathlib import Path


def extraire_texte(chemin):
    """Retourne le texte du document dans son ordre de lecture."""
    chemin = Path(chemin)
    if not chemin.is_file():
        raise FileNotFoundError(f"Document introuvable : {chemin}")

    extension = chemin.suffix.lower()
    if extension == ".txt":
        return chemin.read_text(encoding="utf-8-sig")
    if extension == ".pdf":
        from pypdf import PdfReader

        lecteur = PdfReader(chemin)
        return "\n\n".join(page.extract_text() or "" for page in lecteur.pages)
    if extension == ".docx":
        from docx import Document
        from docx.oxml.ns import qn
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        document = Document(chemin)
        blocs = []
        for element in document.element.body:
            if element.tag == qn("w:p"):
                blocs.append(Paragraph(element, document).text)
            elif element.tag == qn("w:tbl"):
                tableau = Table(element, document)
                for ligne in tableau.rows:
                    blocs.append(" | ".join(cellule.text for cellule in ligne.cells))
        return "\n".join(blocs)

    raise ValueError(f"Format non pris en charge : {extension}")

def sauvegarder_extractions():
    """Extrait le corpus et écrit un JSON par document dans data/extracted."""
    import json
    from ai.ingestion import CORPUS_PAR_DEFAUT, lister_documents

    racine = Path(__file__).resolve().parent.parent
    sortie = racine / "data" / "extracted"
    documents = lister_documents()
    for chemin in documents:
        relatif = chemin.relative_to(CORPUS_PAR_DEFAUT)
        destination = sortie / relatif.parent / (relatif.name + ".json")
        contenu = {
            "source": relatif.as_posix(),
            "texte": extraire_texte(chemin),
        }
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(documents)


if __name__ == "__main__":
    print(f"{sauvegarder_extractions()} documents extraits dans data/extracted/")

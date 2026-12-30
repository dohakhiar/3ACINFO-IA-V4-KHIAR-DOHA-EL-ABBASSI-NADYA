import { useState } from 'react'
import { appeler } from '../api.js'
import { BoutonConfirme, Champ, Etat, formaterDate, TOUS, useDonnees } from '../commun.jsx'

const TYPES = { depannage: 'Dépannage', installation: 'Installation', securite: 'Sécurité', service: 'Service' }
const STATUTS = { actif: 'Actif', obsolete: 'Obsolète' }
const FORMATS = '.pdf,.docx,.txt'

export default function Documents({ utilisateur }) {
  const { donnees, erreur, chargement, recharger } = useDonnees('/documents')
  const [filtres, setFiltres] = useState({ recherche: '', type: '', statut: 'actif' })
  const [travail, setTravail] = useState('') // action en cours, affichée à l'écran
  const [succes, setSucces] = useState('')
  const [refus, setRefus] = useState('')

  // Une seule action à la fois : chacune reconstruit l'index.
  async function agir(description, chemin, corps, message) {
    setSucces('')
    setRefus('')
    setTravail(description)
    try {
      setSucces(message(await appeler(chemin, { method: 'POST', corps })))
      recharger()
      return true
    } catch (e) {
      setRefus(e.message)
      return false
    } finally {
      setTravail('')
    }
  }

  async function importer(evenement) {
    evenement.preventDefault()
    const formulaire = evenement.currentTarget
    const importe = await agir('Import et indexation en cours', '/documents', new FormData(formulaire),
      (d) => `${d.titre} (${d.reference}, version ${d.version}) est ajouté à la base de connaissances.`)
    if (importe) formulaire.reset()
  }

  const reindexer = () => agir('Mise à jour de l’index en cours', '/documents/reindexation', undefined,
    (r) => `Index à jour : ${r.documents} documents, ${r.fragments} passages.`)

  const retirer = (d) => agir('Retrait en cours', `/documents/${d.id}/retrait`, undefined,
    () => `${d.titre} n’est plus utilisé par l’assistant.`)

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })
  const recherche = filtres.recherche.trim().toLowerCase()
  const visibles = donnees?.filter((d) => (!filtres.type || d.type === filtres.type)
    && (!filtres.statut || d.statut === filtres.statut)
    && `${d.titre} ${d.reference}`.toLowerCase().includes(recherche))

  return (
    <>
      <div className="titre-page">
        <h1>Documents</h1>
        <BoutonConfirme libelle="Mettre à jour l’index" question="Reconstruire l’index à partir des documents ?"
          disabled={Boolean(travail)} onConfirme={reindexer} />
      </div>
      {travail && <p role="status">{travail}. Cela peut prendre un moment…</p>}
      {succes && <p className="succes" role="status">{succes}</p>}
      {refus && <p className="erreur" role="alert">{refus}</p>}

      <form className="carte formulaire" onSubmit={importer}>
        <h2>Importer un document</h2>
        <p className="texte">
          Formats acceptés : PDF, DOCX ou TXT, 10 Mo au maximum. Le document commence par son titre, puis les lignes
          « Référence : », « Version : » et « Type : » (Dépannage, Installation, Sécurité ou Service).
          Une version plus récente remplace l’ancienne.
        </p>
        <Champ libelle="Fichier" type="file" name="fichier" accept={FORMATS} required onChange={() => setRefus('')} />
        <button type="submit" disabled={Boolean(travail)}>Importer</button>
      </form>

      <section className="carte espace">
        <h2>Base de connaissances {visibles && `(${visibles.length})`}</h2>
        <div className="filtres">
          <Champ libelle="Rechercher" type="search" placeholder="Titre ou référence" {...champ('recherche')} />
          <Champ libelle="Type" choix={[TOUS, ...Object.entries(TYPES)]} {...champ('type')} />
          <Champ libelle="Statut" choix={[TOUS, ...Object.entries(STATUTS)]} {...champ('statut')} />
        </div>
        <Etat chargement={chargement && !donnees} erreur={erreur} />
        {donnees?.length === 0 && <p>La liste est vide. Cliquez sur « Mettre à jour l’index » pour la remplir.</p>}
        {donnees?.length > 0 && visibles.length === 0 && <p>Aucun document ne correspond.</p>}
        <ul className="liste">
          {visibles?.map((d) => (
            <li key={d.id}>
              <div>
                <strong>{d.titre}</strong>
                <small>
                  {[d.reference, `version ${d.version}`, TYPES[d.type], d.categorie, d.systeme].filter(Boolean).join(', ')}
                </small>
                <small>
                  {d.fichier}, indexé le {formaterDate(d.date_indexation)}
                  {d.ajoute_par && `, ajouté par ${d.ajoute_par}`}
                </small>
              </div>
              <div className="actions">
                <span className={`etiquette ${d.statut === 'actif' ? 'bon' : 'neutre'}`}>{STATUTS[d.statut]}</span>
                {utilisateur.role === 'administrateur' && d.statut === 'actif' && (
                  <BoutonConfirme libelle="Retirer" question="Retirer ce document des réponses ?"
                    disabled={Boolean(travail)} onConfirme={() => retirer(d)} />
                )}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
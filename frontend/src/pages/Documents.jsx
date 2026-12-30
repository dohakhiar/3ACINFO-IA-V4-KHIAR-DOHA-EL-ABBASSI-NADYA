import { useState } from 'react'
import { appeler } from '../api.js'
import {
  BoutonConfirme, Champ, Etat, formaterDate, Message, Panneau, TitrePage, TOUS, useDonnees, usePages, Vide,
} from '../commun.jsx'
import '../styles/documents.css'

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

  const { visibles: page, pagination } = usePages(visibles, JSON.stringify(filtres))
  const actifs = donnees?.filter((d) => d.statut === 'actif')
  const derniere = donnees?.map((d) => d.date_indexation).filter(Boolean).sort().at(-1)
  const admin = utilisateur.role === 'administrateur'

  return (
    <>
      <TitrePage titre="Documents" resume="Les procédures que l’assistant utilise et cite dans ses réponses." />
      {travail && <Message>{travail}. Cela peut prendre un moment…</Message>}
      {succes && <Message ton="succes">{succes}</Message>}
      {refus && <Message ton="erreur">{refus}</Message>}

      <div className="bibliotheque">
        <Panneau titre="Base de connaissances" nombre={visibles?.length}>
          <div className="filtres">
            <Champ libelle="Rechercher" type="search" placeholder="Titre ou référence" {...champ('recherche')} />
            <Champ libelle="Type" choix={[TOUS, ...Object.entries(TYPES)]} {...champ('type')} />
            <Champ libelle="Statut" choix={[TOUS, ...Object.entries(STATUTS)]} {...champ('statut')} />
          </div>
          <Etat chargement={chargement && !donnees} erreur={erreur} />
          {donnees?.length === 0 && <Vide titre="La liste est vide">Mettez l’index à jour pour la remplir.</Vide>}
          {donnees?.length > 0 && visibles.length === 0 && (
            <Vide titre="Aucun document ne correspond">Modifiez la recherche ou les filtres.</Vide>
          )}
          {page.length > 0 && (
            <div className="tableau">
              <table>
                <thead>
                  <tr>
                    <th>Document</th>
                    <th className="serre">Version</th>
                    <th className="serre">Statut</th>
                    {admin && <th className="serre"><span className="masque">Action</span></th>}
                  </tr>
                </thead>
                <tbody>
                  {page.map((d) => (
                    <tr key={d.id}>
                      <td className="principal">
                        <strong>{d.titre}</strong>
                        <small>{[...new Set([d.reference, TYPES[d.type], d.categorie, d.systeme])].filter(Boolean).join(' · ')}</small>
                        <small>
                          {d.fichier}, indexé le {formaterDate(d.date_indexation)}
                          {d.ajoute_par && `, ajouté par ${d.ajoute_par}`}
                        </small>
                      </td>
                      <td className="serre">{d.version}</td>
                      <td className="serre">
                        <span className={`etiquette ${d.statut === 'actif' ? 'bon' : ''}`}>{STATUTS[d.statut]}</span>
                      </td>
                      {admin && (
                        <td className="serre">
                          {d.statut === 'actif' && (
                            <BoutonConfirme libelle="Retirer" question="Retirer ce document ?" danger
                              detail={`L’assistant n’utilisera plus « ${d.titre} ». Le fichier est conservé comme obsolète.`}
                              disabled={Boolean(travail)} onConfirme={() => retirer(d)} />
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {pagination}
        </Panneau>

        <aside>
          <Panneau titre="Index de l’assistant">
            <dl className="details">
              <div><dt>Documents actifs</dt><dd>{actifs?.length ?? '–'}</dd></div>
              <div><dt>Dernière indexation</dt><dd>{formaterDate(derniere) || 'Jamais'}</dd></div>
            </dl>
            <p>À relancer si un fichier du corpus a été modifié. Un import ou un retrait le fait déjà.</p>
            <BoutonConfirme libelle="Mettre à jour l’index" question="Reconstruire l’index à partir des documents ?"
              detail="L’opération peut prendre un moment." disabled={Boolean(travail)} onConfirme={reindexer} />
          </Panneau>
          <Panneau titre="Importer un document">
            <form className="formulaire" onSubmit={importer}>
              <Champ libelle="Fichier PDF, DOCX ou TXT, 10 Mo au maximum" type="file" name="fichier" accept={FORMATS}
                required onChange={() => setRefus('')} />
              <button type="submit" disabled={Boolean(travail)}>Importer et indexer</button>
            </form>
            <h3>Début attendu du document</h3>
            <p>Son titre, puis ces trois lignes :</p>
            <ul>
              <li>Référence : PROC-VPN-01</li>
              <li>Version : 2.0</li>
              <li>Type : Dépannage, Installation, Sécurité ou Service</li>
            </ul>
            <p>Une version plus récente remplace l’ancienne.</p>
          </Panneau>
        </aside>
      </div>
    </>
  )
}

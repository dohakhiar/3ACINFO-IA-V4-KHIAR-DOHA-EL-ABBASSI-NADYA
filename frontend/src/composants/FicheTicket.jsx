import { useEffect, useRef, useState } from 'react'
import { appeler } from '../api.js'
import { BoutonConfirme, Champ, Etat, Etiquette, formaterDate, useDonnees } from '../commun.jsx'

const SUIVI = {
  prise_en_charge: 'Prise en charge',
  intervention: 'Intervention',
  commentaire: 'Commentaire',
  resolution: 'Résolution',
  cloture: 'Clôture',
  reouverture: 'Réouverture',
}

// Fiche détaillée d'un ticket, avec le fil des interventions.
// « outils » remplace le commentaire par les actions du technicien.
export default function FicheTicket({ numero, utilisateur, onFermer, onChange, outils }) {
  const { donnees: ticket, setDonnees, erreur, chargement } = useDonnees(`/tickets/${encodeURIComponent(numero)}`)
  const [commentaire, setCommentaire] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const [refus, setRefus] = useState('')
  const entete = useRef(null)

  // Sur un petit écran, la fiche s'ouvre plus haut que la liste : on y remonte.
  useEffect(() => {
    entete.current.scrollIntoView({ block: 'nearest' })
  }, [])

  // Chaque action renvoie la fiche à jour.
  async function agir(action, corps, method = 'POST') {
    setRefus('')
    setEnvoi(true)
    try {
      setDonnees(await appeler(`/tickets/${ticket.numero}/${action}`, { method, corps }))
      onChange()
      return true
    } catch (e) {
      setRefus(e.message)
      return false
    } finally {
      setEnvoi(false)
    }
  }

  async function commenter(evenement) {
    evenement.preventDefault()
    if (await agir('commentaires', { contenu: commentaire })) setCommentaire('')
  }

  const peutAgir = ticket && (ticket.demandeur_id === utilisateur.id
    || ticket.technicien_id === utilisateur.id || utilisateur.role === 'administrateur')
  const cloture = ticket?.statut === 'cloture'

  return (
    <section className="carte">
      <div className="titre-page" ref={entete}>
        <h2>{numero}</h2>
        <button type="button" className="secondaire" onClick={onFermer}>Fermer la fiche</button>
      </div>
      <Etat chargement={chargement} erreur={erreur} />
      {ticket && (
        <>
          <h3>{ticket.titre} <Etiquette code={ticket.statut} /></h3>
          <p className="texte">{ticket.description}</p>
          <dl className="details">
            <Detail nom="Priorité" valeur={`${ticket.priorite_libelle} (${ticket.priorite})`} />
            <Detail nom="Échéance" valeur={formaterDate(ticket.date_echeance) + (ticket.en_retard ? ', en retard' : '')} />
            <Detail nom="Créé le" valeur={formaterDate(ticket.date_creation)} />
            <Detail nom="Résolu le" valeur={formaterDate(ticket.date_resolution)} />
            <Detail nom="Clôturé le" valeur={formaterDate(ticket.date_cloture)} />
            <Detail nom="Catégorie" valeur={ticket.categorie} />
            <Detail nom="Service" valeur={ticket.service} />
            <Detail nom="Équipement" valeur={ticket.equipement} />
            <Detail nom="Incident lié" valeur={ticket.incident} />
            <Detail nom="Demandeur" valeur={`${ticket.demandeur}, ${ticket.site}`} />
            <Detail nom="Technicien" valeur={ticket.technicien ?? 'Pas encore affecté'} />
            <Detail nom="Essais déjà réalisés" valeur={ticket.essais_realises} />
          </dl>

          <h3>Fil des interventions</h3>
          {ticket.interventions.length === 0 && <p>Aucune intervention pour le moment.</p>}
          <ol className="fil">
            {ticket.interventions.map((i) => (
              <li key={i.id}>
                <small>{formaterDate(i.date)}, {i.auteur} ({i.auteur_role})</small>
                <strong>{SUIVI[i.type]}</strong>
                <p className="texte">{i.contenu}</p>
              </li>
            ))}
          </ol>

          {refus && <p className="erreur" role="alert">{refus}</p>}
          {outils?.({ ticket, agir, envoi })}
          {!outils && peutAgir && !cloture && (
            <form className="formulaire" onSubmit={commenter}>
              <Champ libelle="Compléter le ticket" multiligne rows={3} maxLength={4000} required
                value={commentaire} onChange={setCommentaire} />
              <button type="submit" disabled={envoi}>{envoi ? 'Envoi…' : 'Ajouter le commentaire'}</button>
            </form>
          )}
          {peutAgir && (
            <div className="actions">
              {!cloture && (
                <BoutonConfirme libelle="Clôturer" question="Clôturer ce ticket ?" disabled={envoi}
                  onConfirme={() => agir('statut', { statut: 'cloture' })} />
              )}
              {['resolu', 'cloture'].includes(ticket.statut) && (
                <BoutonConfirme libelle="Rouvrir" question="Rouvrir ce ticket ?" disabled={envoi}
                  onConfirme={() => agir('statut', { statut: 'rouvert' })} />
              )}
            </div>
          )}
        </>
      )}
    </section>
  )
}

function Detail({ nom, valeur }) {
  return valeur ? <div><dt>{nom}</dt><dd>{valeur}</dd></div> : null
}
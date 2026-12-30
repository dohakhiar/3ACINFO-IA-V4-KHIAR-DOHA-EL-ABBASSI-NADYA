import { useState } from 'react'
import { appeler } from '../api.js'
import {
  BoutonConfirme, Champ, Echeance, Etat, Etiquette, formaterDate, Message, Panneau, Priorite, TitrePage, useDonnees, Vide,
} from '../commun.jsx'
import Icone from './Icone.jsx'
import '../styles/fiche-ticket.css'

const SUIVI = {
  prise_en_charge: 'Prise en charge',
  intervention: 'Intervention',
  commentaire: 'Commentaire',
  resolution: 'Résolution',
  cloture: 'Clôture',
  reouverture: 'Réouverture',
}

const FAIT = {
  commentaires: 'Commentaire ajouté.',
  'prise-en-charge': 'Vous avez pris ce ticket en charge.',
  interventions: 'Intervention enregistrée.',
  affectation: 'Ticket affecté.',
  priorite: 'Priorité réévaluée.',
  statut: 'Statut mis à jour.',
}

// Fiche détaillée d'un ticket, avec le fil des interventions.
// « outils » remplace le commentaire par les actions du technicien.
export default function FicheTicket({ numero, utilisateur, onFermer, onChange, outils }) {
  const { donnees: ticket, setDonnees, erreur, chargement } = useDonnees(`/tickets/${encodeURIComponent(numero)}`)
  const [commentaire, setCommentaire] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const [refus, setRefus] = useState('')
  const [succes, setSucces] = useState('')

  // Chaque action renvoie la fiche à jour.
  async function agir(action, corps, method = 'POST') {
    setRefus('')
    setSucces('')
    setEnvoi(true)
    try {
      setDonnees(await appeler(`/tickets/${ticket.numero}/${action}`, { method, corps }))
      setSucces(FAIT[action])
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
    <article className="fiche">
      <button type="button" className="lien retour" onClick={onFermer}><Icone nom="retour" />Retour aux tickets</button>
      <TitrePage titre={ticket?.titre ?? numero}
        resume={ticket && <><Etiquette code={ticket.statut} /> {ticket.numero}, ouvert par {ticket.demandeur} ({ticket.site})</>}>
        {peutAgir && ['resolu', 'cloture'].includes(ticket.statut) && (
          <BoutonConfirme libelle="Rouvrir" question="Rouvrir ce ticket ?" disabled={envoi}
            detail="Le support reprendra le traitement, avec une nouvelle échéance."
            onConfirme={() => agir('statut', { statut: 'rouvert' })} />
        )}
        {peutAgir && !cloture && (
          <BoutonConfirme libelle="Clôturer" question="Clôturer ce ticket ?" disabled={envoi}
            detail="Il ne pourra plus être complété, sauf si vous le rouvrez."
            onConfirme={() => agir('statut', { statut: 'cloture' })} />
        )}
      </TitrePage>
      {succes && <Message ton="succes">{succes}</Message>}
      {refus && <Message ton="erreur">{refus}</Message>}
      <Etat chargement={chargement} erreur={erreur} />
      {ticket && (
        <div className="corps">
          <aside className="carte">
            <dl>
              <Detail nom="Priorité"><Priorite code={ticket.priorite} libelle={ticket.priorite_libelle} /></Detail>
              <Detail nom="Échéance"><Echeance ticket={ticket} /></Detail>
              <Detail nom="Technicien">{ticket.technicien ?? 'Pas encore affecté'}</Detail>
              <Detail nom="Service">{ticket.service}</Detail>
              <Detail nom="Catégorie">{ticket.categorie}</Detail>
              <Detail nom="Équipement">{ticket.equipement}</Detail>
              <Detail nom="Incident lié">{ticket.incident}</Detail>
              <Detail nom="Créé le">{formaterDate(ticket.date_creation)}</Detail>
              <Detail nom="Résolu le">{formaterDate(ticket.date_resolution)}</Detail>
              <Detail nom="Clôturé le">{formaterDate(ticket.date_cloture)}</Detail>
            </dl>
          </aside>
          <div>
            <Panneau titre="Description">
              <p className="texte">{ticket.description}</p>
              {ticket.essais_realises && (
                <>
                  <h3>Essais déjà réalisés</h3>
                  <p className="texte">{ticket.essais_realises}</p>
                </>
              )}
            </Panneau>
            {outils?.({ ticket, agir, envoi })}
            <Panneau titre="Historique" nombre={ticket.interventions.length}>
              {ticket.interventions.length === 0 && <Vide titre="Aucune intervention pour le moment" />}
              <ol className="fil">
                {ticket.interventions.map((i) => (
                  <li key={i.id} className={i.type}>
                    <div><strong>{SUIVI[i.type]}</strong><small>{formaterDate(i.date)}</small></div>
                    <p className="texte">{i.contenu}</p>
                    <small>{i.auteur}, {i.auteur_role}</small>
                  </li>
                ))}
              </ol>
              {!outils && peutAgir && !cloture && (
                <form className="formulaire reponse" onSubmit={commenter}>
                  <Champ libelle="Compléter le ticket" multiligne rows={3} maxLength={4000} required
                    value={commentaire} onChange={setCommentaire} />
                  <button type="submit" disabled={envoi}>{envoi ? 'Envoi…' : 'Ajouter le commentaire'}</button>
                </form>
              )}
            </Panneau>
          </div>
        </div>
      )}
    </article>
  )
}

function Detail({ nom, children }) {
  return children ? <div><dt>{nom}</dt><dd>{children}</dd></div> : null
}

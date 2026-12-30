import { useState } from 'react'
import { BoutonConfirme, Champ, Message, Panneau, Segments } from '../commun.jsx'

const IMPACTS = [[1, 'Une personne'], [2, 'Une équipe'], [3, 'Tout un site']]
const URGENCES = [[1, 'Peut attendre'], [2, 'Gêne le travail'], [3, 'Bloque le travail']]

// Actions du support sur un ticket. Le backend vérifie de nouveau chaque droit.
export default function OutilsTechnicien({ ticket, utilisateur, techniciens, agir, envoi }) {
  const [compteRendu, setCompteRendu] = useState('')
  const [technicien, setTechnicien] = useState('')
  const [impact, setImpact] = useState(ticket.impact)
  const [urgence, setUrgence] = useState(ticket.urgence)

  if (ticket.statut === 'cloture') return <Message>Ce ticket est clôturé. Rouvrez-le pour le modifier.</Message>

  const estTechnicien = utilisateur.role === 'technicien'
  const libre = ticket.technicien_id === null
  const traitant = utilisateur.role === 'administrateur' || ticket.technicien_id === utilisateur.id
  const aTraiter = ['ouvert', 'rouvert'].includes(ticket.statut)
  const inchange = Number(impact) === ticket.impact && Number(urgence) === ticket.urgence
  const vide = !compteRendu.trim()

  async function ecrire(action, corps) {
    if (await agir(action, corps)) setCompteRendu('')
  }

  async function affecter() {
    if (await agir('affectation', { technicien_id: Number(technicien) })) setTechnicien('')
  }

  const reevaluer = () => agir('priorite', { impact: Number(impact), urgence: Number(urgence) }, 'PATCH')
  const choisi = techniciens.find((t) => t.id === Number(technicien))

  return (
    <Panneau titre="Traitement" className="traitement">
      {!libre && !traitant && <p>Ce ticket est affecté à {ticket.technicien}. Vous pouvez le consulter, sans le modifier.</p>}
      {estTechnicien && aTraiter && (libre || traitant) && (
        <div className="prise">
          <p>{libre ? 'Aucun technicien ne traite encore ce ticket.' : 'Ce ticket vous est affecté.'}</p>
          <button type="button" disabled={envoi} onClick={() => agir('prise-en-charge')}>Prendre en charge</button>
        </div>
      )}

      {traitant && (
        <div className="formulaire">
          <Champ libelle="Compte rendu ou solution" multiligne rows={4} maxLength={4000}
            placeholder="Ce que vous avez vérifié, fait et constaté" value={compteRendu} onChange={setCompteRendu} />
          <div className="actions">
            <button type="button" disabled={envoi || vide}
              onClick={() => ecrire('interventions', { contenu: compteRendu })}>
              Consigner l’intervention
            </button>
            {ticket.statut !== 'resolu' && (
              <BoutonConfirme libelle="Marquer comme résolu" disabled={envoi || vide}
                question="Enregistrer ce texte comme solution ?" detail="Le demandeur verra la solution dans son ticket."
                onConfirme={() => ecrire('statut', { statut: 'resolu', commentaire: compteRendu })} />
            )}
          </div>
        </div>
      )}

      {(libre || traitant) && (
        <details>
          <summary>{libre ? 'Affecter à un technicien' : 'Réaffecter à un autre technicien'}</summary>
          <div className="ajustement">
            <Champ libelle="Technicien" value={technicien} onChange={setTechnicien}
              choix={[['', 'Choisir…'], ...techniciens.filter((t) => t.id !== ticket.technicien_id)
                .map((t) => [t.id, `${t.prenom} ${t.nom}`])]} />
            <BoutonConfirme libelle="Affecter" disabled={envoi || !choisi}
              question={`Affecter ce ticket à ${choisi?.prenom} ${choisi?.nom} ?`}
              detail="Seul ce technicien pourra ensuite le traiter." onConfirme={affecter} />
          </div>
        </details>
      )}

      {traitant && (
        <details>
          <summary>Réévaluer la priorité</summary>
          <div className="ajustement">
            <Segments libelle="Personnes touchées" choix={IMPACTS} value={impact} onChange={setImpact} />
            <Segments libelle="Urgence" choix={URGENCES} value={urgence} onChange={setUrgence} />
            <BoutonConfirme libelle="Réévaluer" disabled={envoi || inchange}
              question="Modifier la priorité de ce ticket ?"
              detail="La priorité et l’échéance seront recalculées." onConfirme={reevaluer} />
          </div>
        </details>
      )}
    </Panneau>
  )
}

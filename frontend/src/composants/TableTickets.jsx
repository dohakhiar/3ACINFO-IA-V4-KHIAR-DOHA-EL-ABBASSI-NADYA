import { Link } from 'react-router-dom'
import { Echeance, Etiquette, Priorite } from '../commun.jsx'

// Tableau de tickets, commun au tableau de bord, à la liste et à l'espace technicien.
// « groupes » : [[titre, tickets], …] ; un groupe sans titre n'a pas de ligne de séparation.
// « adresse » donne la page à ouvrir pour un ticket.
export default function TableTickets({ groupes, adresse, demandeur, technicien }) {
  const colonnes = 5 + Number(Boolean(demandeur)) + Number(Boolean(technicien))
  return (
    <div className="tableau">
      <table>
        <thead>
          <tr>
            <th className="serre">Numéro</th>
            <th>Ticket</th>
            {demandeur && <th className="annexe">Demandeur</th>}
            <th className="serre">Priorité</th>
            <th className="serre">Statut</th>
            {technicien && <th className="annexe">Technicien</th>}
            <th className="serre">Échéance</th>
          </tr>
        </thead>
        {groupes.filter(([, tickets]) => tickets.length > 0).map(([titre, tickets]) => (
          <tbody key={titre}>
            {titre && <tr className="groupe"><th colSpan={colonnes}>{titre}<span>{tickets.length}</span></th></tr>}
            {tickets.map((t) => (
              <tr key={t.id} className="cliquable">
                <td className="serre">{t.numero}</td>
                <td className="principal">
                  < Link to={adresse(t)}>{t.titre}</Link>
                  <small>{[t.service, t.equipement].filter(Boolean).join(' · ')}</small>
                </td>
                {demandeur && <td className="annexe">{t.demandeur}<small>{t.site}</small></td>}
                <td className="serre"><Priorite code={t.priorite} libelle={t.priorite_libelle} /></td>
                <td className="serre"><Etiquette code={t.statut} /></td>
                {technicien && <td className="annexe">{t.technicien ?? <small>Non affecté</small>}</td>}
                <td className="serre"><Echeance ticket={t} /></td>
              </tr>
            ))}
          </tbody>
        ))}
      </table>
    </div>
  )
}

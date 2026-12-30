import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  avecFiltres, Champ, Echeance, Etat, Etiquette, Priorite, Segments, tempsRestant, TitrePage, useDonnees, Vide,
} from '../commun.jsx'
import FicheTicket from '../composants/FicheTicket.jsx'
import OutilsTechnicien from '../composants/OutilsTechnicien.jsx'
import TableTickets from '../composants/TableTickets.jsx'
import Volumes from '../composants/Volumes.jsx'
import '../styles/technicien.css'

const FERMES = ['resolu', 'cloture']
const JOUR = 24 * 3600000

const presse = (t) => tempsRestant(t) < JOUR // en retard compris
const passeDevant = (t) => t.priorite === 'P1' || (t.priorite === 'P2' && presse(t))

// Range la file : un ticket critique passe avant un vieux retard peu important.
// L'ordre du backend (priorité, puis échéance) est gardé dans chaque groupe.
function grouper(file) {
  const autres = file.filter((t) => !passeDevant(t))
  return [
    ['À traiter en premier', file.filter(passeDevant)],
    ['En retard', autres.filter((t) => t.en_retard)],
    ['À résoudre dans les 24 heures', autres.filter((t) => !t.en_retard && presse(t))],
    ['Plus tard', autres.filter((t) => !presse(t))],
  ]
}

export default function Technicien({ utilisateur }) {
  const estTechnicien = utilisateur.role === 'technicien'
  const [filtres, setFiltres] = useState({ affectation: estTechnicien ? 'moi' : '', priorite: '' })
  const [parametres, setParametres] = useSearchParams()
  const ouvert = parametres.get('ticket')

  const listes = useDonnees('/referentiels')
  const statistiques = useDonnees('/tickets/statistiques')
  // Le backend trie déjà la file par priorité, puis par échéance.
  const { donnees, erreur, chargement, recharger } = useDonnees(avecFiltres('/tickets', filtres))
  const file = donnees?.filter((t) => !FERMES.includes(t.statut))

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })
  const affectations = [['aucune', 'Non affectés'], ['', 'Toute la file']]
  if (estTechnicien) affectations.unshift(['moi', 'Mes tickets'])

  function actualiser() {
    recharger()
    statistiques.recharger()
  }

  const adresse = (t) => `/technicien?ticket=${t.numero}`
  const groupes = grouper(file ?? [])
  const etat = <Etat chargement={chargement && !donnees} erreur={erreur || listes.erreur} />
  const vide = file?.length === 0 && (
    <Vide titre="Aucun ticket à traiter">
      {filtres.affectation === 'moi' && 'Consultez les tickets non affectés pour en prendre un en charge.'}
    </Vide>
  )
  const reglages = (
    <div className="filtres">
      <Segments libelle="Afficher" choix={affectations} {...champ('affectation')} />
      <Champ libelle="Priorité" {...champ('priorite')}
        choix={[['', 'Toutes'], ...(listes.donnees?.priorites ?? []).map((p) => [p.code, p.libelle])]} />
    </div>
  )

  // Un ticket ouvert : la file reste à gauche pour passer de l'un à l'autre.
  if (ouvert) {
    return (
      <div className="poste">
        <section className="carte file" aria-label="File des tickets">
          {reglages}
          {etat}
          {vide}
          {groupes.filter(([, tickets]) => tickets.length > 0).map(([titre, tickets]) => (
            <div key={titre}>
              <h3>{titre}<span>{tickets.length}</span></h3>
              <ol>
                {tickets.map((t) => (
                  <li key={t.id}>
                    < Link to={adresse(t)} aria-current={t.numero === ouvert ? 'true' : undefined}>
                      <strong>{t.titre}</strong>
                      <span><Priorite code={t.priorite} /><Etiquette code={t.statut} /></span>
                      <Echeance ticket={t} />
                    </Link>
                  </li>
                ))}
              </ol>
            </div>
          ))}
        </section>
        <FicheTicket key={ouvert} numero={ouvert} utilisateur={utilisateur}
          onFermer={() => setParametres({})} onChange={actualiser}
          outils={(actions) => (
            <OutilsTechnicien {...actions} utilisateur={utilisateur}
              techniciens={listes.donnees?.techniciens ?? []} />
          )} />
      </div>
    )
  }

  return (
    <>
      <TitrePage titre="Espace technicien" resume={file && resumer(file)} />
      <section className="carte">
        {reglages}
        {etat}
        {vide}
        {file?.length > 0 && (
          <div className={chargement ? 'occupe' : ''}>
            <TableTickets groupes={groupes} adresse={adresse} demandeur technicien={filtres.affectation === ''} />
          </div>
        )}
      </section>
      <Etat erreur={statistiques.erreur} />
      {statistiques.donnees && <Volumes statistiques={statistiques.donnees} />}
    </>
  )
}

function resumer(file) {
  const retards = file.filter((t) => t.en_retard).length
  return `${file.length} à traiter, dont ${retards} en retard.`
}

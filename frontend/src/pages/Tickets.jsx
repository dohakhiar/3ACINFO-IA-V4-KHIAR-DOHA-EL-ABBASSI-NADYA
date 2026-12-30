import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  avecFiltres, Champ, choixLibelles, choixNoms, Etat, Etiquette, formaterDate, TOUS, useDonnees,
} from '../commun.jsx'
import FicheTicket from '../composants/FicheTicket.jsx'
import Incidents from '../composants/Incidents.jsx'
import NouveauTicket from '../composants/NouveauTicket.jsx'
import Parc from '../composants/Parc.jsx'

const ONGLETS = { tickets: 'Tickets', parc: 'Équipements', incidents: 'Incidents' }

export default function Tickets({ utilisateur }) {
  // L'onglet et le ticket ouvert sont dans l'adresse : /tickets?ticket=INC-1043
  const [parametres, setParametres] = useSearchParams()
  const onglet = ONGLETS[parametres.get('onglet')] ? parametres.get('onglet') : 'tickets'
  const { donnees: listes, erreur, chargement } = useDonnees('/referentiels')

  return (
    <>
      <h1>Tickets et parc</h1>
      <div className="onglets">
        {Object.entries(ONGLETS).map(([code, libelle]) => (
          <button key={code} type="button" className="secondaire" aria-pressed={onglet === code}
            onClick={() => setParametres({ onglet: code })}>
            {libelle}
          </button>
        ))}
      </div>
      <Etat chargement={chargement} erreur={erreur} />
      {listes && onglet === 'tickets' && (
        <ListeTickets utilisateur={utilisateur} listes={listes} ouvert={parametres.get('ticket')}
          ouvrir={(numero) => setParametres(numero ? { ticket: numero } : {})} />
      )}
      {listes && onglet === 'parc' && <Parc utilisateur={utilisateur} listes={listes} />}
      {listes && onglet === 'incidents' && <Incidents listes={listes} />}
    </>
  )
}

function ListeTickets({ utilisateur, listes, ouvert, ouvrir }) {
  const [filtres, setFiltres] = useState({ recherche: '', statut: '', priorite: '', categorie_id: '', service_id: '' })
  const [creation, setCreation] = useState(false)
  const { donnees, erreur, chargement, recharger } = useDonnees(avecFiltres('/tickets', filtres))

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })

  if (creation) {
    return (
      <NouveauTicket utilisateur={utilisateur} listes={listes} onAnnuler={() => setCreation(false)}
        onCree={(numero) => {
          setCreation(false)
          recharger()
          ouvrir(numero)
        }} />
    )
  }

  return (
    <>
      <div className="filtres">
        <Champ libelle="Rechercher" type="search" placeholder="Numéro ou mot du ticket" {...champ('recherche')} />
        <Champ libelle="Statut" {...champ('statut')}
          choix={[TOUS, ...choixLibelles('ouvert', 'en_cours', 'rouvert', 'resolu', 'cloture')]} />
        <Champ libelle="Priorité" choix={[TOUS, ...listes.priorites.map((p) => [p.code, p.libelle])]} {...champ('priorite')} />
        <Champ libelle="Catégorie" choix={[TOUS, ...choixNoms(listes.categories)]} {...champ('categorie_id')} />
        <Champ libelle="Service" choix={[TOUS, ...choixNoms(listes.services)]} {...champ('service_id')} />
      </div>
      <button type="button" onClick={() => setCreation(true)}>Nouveau ticket</button>
      <div className="grille espace">
        {ouvert && (
          <FicheTicket key={ouvert} numero={ouvert} utilisateur={utilisateur}
            onFermer={() => ouvrir(null)} onChange={recharger} />
        )}
        <section className="carte">
          <h2>Tickets {donnees && `(${donnees.length})`}</h2>
          <Etat chargement={chargement && !donnees} erreur={erreur} />
          {donnees?.length === 0 && <p>Aucun ticket ne correspond.</p>}
          <ul className="liste">
            {donnees?.map((t) => (
              <li key={t.id}>
                <div>
                  <button type="button" className="lien" aria-current={t.numero === ouvert} onClick={() => ouvrir(t.numero)}>
                    {t.titre}
                  </button>
                  <small>
                    {t.numero}, priorité {t.priorite_libelle.toLowerCase()}, échéance le {formaterDate(t.date_echeance)}
                    {t.en_retard && <span className="erreur"> (en retard)</span>}
                  </small>
                </div>
                <Etiquette code={t.statut} />
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  )
}
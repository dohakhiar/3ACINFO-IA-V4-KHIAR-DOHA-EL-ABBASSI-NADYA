import { useEffect, useState } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import {
  avecFiltres, Champ, choixLibelles, choixNoms, Etat, TitrePage, TOUS, useDonnees, usePages, Vide,
} from '../commun.jsx'
import FicheTicket from '../composants/FicheTicket.jsx'
import Icone from '../composants/Icone.jsx'
import Incidents from '../composants/Incidents.jsx'
import NouveauTicket from '../composants/NouveauTicket.jsx'
import Parc from '../composants/Parc.jsx'
import TableTickets from '../composants/TableTickets.jsx'
import '../styles/tickets.css'

const VIDES = { recherche: '', statut: '', priorite: '', categorie_id: '', service_id: '' }

export default function Tickets({ utilisateur }) {
  // La vue est dans l'adresse : ?onglet=parc, ?onglet=incidents, ?ticket=INC-1043 ou ?nouveau=1
  const [parametres] = useSearchParams()
  const onglet = parametres.get('onglet')
  const { donnees: listes, erreur, chargement } = useDonnees('/referentiels')

  if (!listes) return <Etat chargement={chargement} erreur={erreur} />
  if (onglet === 'parc') return <Parc utilisateur={utilisateur} listes={listes} />
  if (onglet === 'incidents') return <Incidents listes={listes} />
  return <ListeTickets utilisateur={utilisateur} listes={listes} parametres={parametres} />
}

function ListeTickets({ utilisateur, listes, parametres }) {
  const support = utilisateur.role !== 'utilisateur'
  const naviguer = useNavigate()
  const lieu = useLocation()
  const recherche = parametres.get('recherche')
  const ouvert = parametres.get('ticket')
  const [filtres, setFiltres] = useState({ ...VIDES, recherche: recherche ?? '' })
  const { donnees, erreur, chargement, recharger } = useDonnees(avecFiltres('/tickets', filtres))
  const { visibles, pagination } = usePages(donnees ?? [], JSON.stringify(filtres))

  // Une recherche lancée depuis le header remplace les filtres.
  useEffect(() => {
    if (recherche !== null) setFiltres({ ...VIDES, recherche })
  }, [lieu.key, recherche])

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })

  if (parametres.get('nouveau')) {
    return (
      <NouveauTicket utilisateur={utilisateur} listes={listes} onAnnuler={() => naviguer('/tickets')}
        onCree={(numero) => {
          recharger()
          naviguer(`/tickets?ticket=${numero}`, { replace: true })
        }} />
    )
  }

  if (ouvert) {
    return (
      <FicheTicket key={ouvert} numero={ouvert} utilisateur={utilisateur}
        onFermer={() => naviguer('/tickets')} onChange={recharger} />
    )
  }

  const filtre = Object.values(filtres).some(Boolean)
  return (
    <>
      <TitrePage titre="Tickets" resume={support ? 'Toutes les demandes, par priorité puis par échéance.'
        : 'Vos demandes, par priorité puis par échéance.'} />
      <section className="carte">
        <div className="filtres">
          <Champ libelle="Rechercher" type="search" placeholder="Numéro ou mot du ticket" {...champ('recherche')} />
          <Champ libelle="Statut" {...champ('statut')}
            choix={[TOUS, ...choixLibelles('ouvert', 'en_cours', 'rouvert', 'resolu', 'cloture')]} />
          <Champ libelle="Priorité" choix={[['', 'Toutes'], ...listes.priorites.map((p) => [p.code, p.libelle])]}
            {...champ('priorite')} />
          <Champ libelle="Catégorie" choix={[['', 'Toutes'], ...choixNoms(listes.categories)]} {...champ('categorie_id')} />
          <Champ libelle="Service" choix={[TOUS, ...choixNoms(listes.services)]} {...champ('service_id')} />
          {filtre && (
            <button type="button" className="discret" onClick={() => setFiltres(VIDES)}>Effacer les filtres</button>
          )}
        </div>
        <Etat chargement={chargement && !donnees} erreur={erreur} />
        {donnees?.length === 0 && (
          <Vide titre={filtre ? 'Aucun ticket ne correspond' : 'Aucun ticket pour le moment'}>
            {filtre ? 'Modifiez la recherche ou effacez les filtres.' : 'Décrivez votre problème et le support le prendra en charge.'}
            {!filtre && (
              <div>
                <button type="button" onClick={() => naviguer('/tickets?nouveau=1')}><Icone nom="plus" />Nouveau ticket</button>
              </div>
            )}
          </Vide>
        )}
        {donnees?.length > 0 && (
          <div className={chargement ? 'occupe' : ''}>
            <TableTickets groupes={[['', visibles]]} adresse={(t) => `/tickets?ticket=${t.numero}`}
              demandeur={support} technicien />
            {pagination}
          </div>
        )}
      </section>
    </>
  )
}

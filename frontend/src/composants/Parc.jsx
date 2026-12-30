import { useState } from 'react'
import {
  avecFiltres, Champ, choixLibelles, choixNoms, Etat, Etiquette, TOUS, TYPES_EQUIPEMENT, useDonnees,
} from '../commun.jsx'

// Équipements visibles, avec la fiche et les logiciels de celui qu'on ouvre.
export default function Parc({ utilisateur, listes }) {
  const [filtres, setFiltres] = useState({ recherche: '', type: '', etat: '', site_id: '' })
  const [code, setCode] = useState('')
  const { donnees, erreur, chargement } = useDonnees(avecFiltres('/equipements', filtres))

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })

  return (
    <>
      <div className="filtres">
        <Champ libelle="Rechercher" type="search" placeholder="Code, modèle, emplacement" {...champ('recherche')} />
        <Champ libelle="Type" choix={[TOUS, ...Object.entries(TYPES_EQUIPEMENT)]} {...champ('type')} />
        <Champ libelle="État" choix={[TOUS, ...choixLibelles('en_service', 'en_maintenance', 'en_panne')]} {...champ('etat')} />
        {utilisateur.role !== 'utilisateur' && (
          <Champ libelle="Site" choix={[TOUS, ...choixNoms(listes.sites)]} {...champ('site_id')} />
        )}
      </div>
      <Etat chargement={chargement && !donnees} erreur={erreur} />
      {donnees?.length === 0 && <p>Aucun équipement ne correspond.</p>}
      <ul className="liste">
        {donnees?.map((e) => (
          <li key={e.id} className="depliable">
            <div className="ligne">
              <div>
                <button type="button" className="lien" aria-expanded={code === e.code}
                  onClick={() => setCode(code === e.code ? '' : e.code)}>
                  {e.modele}
                </button>
                <small>{[e.code, TYPES_EQUIPEMENT[e.type], e.site, e.utilisateur ?? 'partagé'].join(', ')}</small>
              </div>
              <Etiquette code={e.etat} />
            </div>
            {code === e.code && <FicheEquipement code={code} />}
          </li>
        ))}
      </ul>
    </>
  )
}

function FicheEquipement({ code }) {
  const { donnees: e, erreur, chargement } = useDonnees(`/equipements/${code}`)
  return (
    <div>
      <Etat chargement={chargement} erreur={erreur} />
      {e && (
        <dl className="details">
          <div><dt>Système</dt><dd>{e.systeme ?? 'Non renseigné'}</dd></div>
          <div><dt>Adresse IP</dt><dd>{e.adresse_ip ?? 'Non renseignée'}</dd></div>
          <div><dt>Emplacement</dt><dd>{e.emplacement ?? 'Non renseigné'}</dd></div>
          <div>
            <dt>Logiciels</dt>
            <dd>{e.logiciels.map((l) => `${l.nom} ${l.version}`).join(', ') || 'Aucun'}</dd>
          </div>
        </dl>
      )}
    </div>
  )
}
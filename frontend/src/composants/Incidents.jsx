import { useState } from 'react'
import { avecFiltres, Champ, choixNoms, Etat, Etiquette, formaterDate, TOUS, useDonnees } from '../commun.jsx'

// Pannes déclarées, par service, site ou période.
export default function Incidents({ listes }) {
  const [filtres, setFiltres] = useState({ service_id: '', site_id: '', statut: '', du: '', au: '' })
  const { donnees, erreur, chargement } = useDonnees(avecFiltres('/incidents', filtres))

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })

  return (
    <>
      <div className="filtres">
        <Champ libelle="Service" choix={[TOUS, ...choixNoms(listes.services)]} {...champ('service_id')} />
        <Champ libelle="Site" choix={[TOUS, ...choixNoms(listes.sites)]} {...champ('site_id')} />
        <Champ libelle="Statut" choix={[TOUS, ['en_cours', 'En cours'], ['resolu', 'Résolu']]} {...champ('statut')} />
        <Champ libelle="Du" type="date" max={filtres.au} {...champ('du')} />
        <Champ libelle="Au" type="date" min={filtres.du} {...champ('au')} />
      </div>
      <Etat chargement={chargement && !donnees} erreur={erreur} />
      {donnees?.length === 0 && <p>Aucun incident ne correspond.</p>}
      <ul className="liste">
        {donnees?.map((i) => (
          <li key={i.id}>
            <div>
              <strong>{i.titre}</strong>
              <small>
                {i.numero}, {i.service}, {i.site}, depuis le {formaterDate(i.date_debut)}
                {i.date_fin && `, terminé le ${formaterDate(i.date_fin)}`}
              </small>
              <small>{i.description}</small>
            </div>
            <Etiquette code={i.statut === 'resolu' ? 'resolu' : i.gravite} />
          </li>
        ))}
      </ul>
    </>
  )
}
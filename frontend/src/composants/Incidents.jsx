import { useState } from 'react'
import {
  avecFiltres, Champ, choixNoms, Etat, Etiquette, formaterDate, TitrePage, TOUS, useDonnees, usePages, Vide,
} from '../commun.jsx'

// Pannes déclarées, par service, site ou période.
export default function Incidents({ listes }) {
  const [filtres, setFiltres] = useState({ service_id: '', site_id: '', statut: '', du: '', au: '' })
  const { donnees, erreur, chargement } = useDonnees(avecFiltres('/incidents', filtres))
  const { visibles, pagination } = usePages(donnees ?? [], JSON.stringify(filtres))

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })

  return (
    <>
      <TitrePage titre="Incidents" resume="Les pannes de service déclarées par le support, sur tous les sites." />
      <section className="carte">
        <div className="filtres">
          <Champ libelle="Service" choix={[TOUS, ...choixNoms(listes.services)]} {...champ('service_id')} />
          <Champ libelle="Site" choix={[TOUS, ...choixNoms(listes.sites)]} {...champ('site_id')} />
          <Champ libelle="Statut" choix={[TOUS, ['en_cours', 'En cours'], ['resolu', 'Résolu']]} {...champ('statut')} />
          <Champ libelle="Du" type="date" max={filtres.au} {...champ('du')} />
          <Champ libelle="Au" type="date" min={filtres.du} {...champ('au')} />
        </div>
        <Etat chargement={chargement && !donnees} erreur={erreur} />
        {donnees?.length === 0 && <Vide titre="Aucun incident ne correspond">Modifiez les filtres ou la période.</Vide>}
        {donnees?.length > 0 && (
          <div className={chargement ? 'occupe' : ''}>
            <div className="tableau">
              <table>
                <thead>
                  <tr>
                    <th className="serre">Numéro</th>
                    <th>Incident</th>
                    <th>Service</th>
                    <th className="annexe">Site</th>
                    <th className="serre">État</th>
                    <th className="serre">Période</th>
                  </tr>
                </thead>
                <tbody>
                  {visibles.map((i) => (
                    <tr key={i.id}>
                      <td className="serre">{i.numero}</td>
                      <td className="principal"><strong>{i.titre}</strong><small>{i.description}</small></td>
                      <td>{i.service}</td>
                      <td className="annexe">{i.site}</td>
                      <td className="serre"><Etiquette code={i.statut === 'resolu' ? 'resolu' : i.gravite} /></td>
                      <td className="serre">
                        Depuis le {formaterDate(i.date_debut)}
                        {i.date_fin && <small>Terminé le {formaterDate(i.date_fin)}</small>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {pagination}
          </div>
        )}
      </section>
    </>
  )
}

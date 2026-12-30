import { Fragment, useState } from 'react'
import {
  avecFiltres, Champ, choixLibelles, choixNoms, Etat, Etiquette, TitrePage, TOUS, TYPES_EQUIPEMENT, useDonnees,
  usePages, Vide,
} from '../commun.jsx'

// Équipements visibles, avec la fiche et les logiciels de celui qu'on ouvre.
export default function Parc({ utilisateur, listes }) {
  const support = utilisateur.role !== 'utilisateur'
  const [filtres, setFiltres] = useState({ recherche: '', type: '', etat: '', site_id: '' })
  const [code, setCode] = useState('')
  const { donnees, erreur, chargement } = useDonnees(avecFiltres('/equipements', filtres))
  const { visibles, pagination } = usePages(donnees ?? [], JSON.stringify(filtres))

  const champ = (nom) => ({
    value: filtres[nom],
    onChange: (valeur) => setFiltres((f) => ({ ...f, [nom]: valeur })),
  })

  return (
    <>
      <TitrePage titre="Équipements" resume={support ? 'Tout le parc, avec le système et les logiciels de chaque poste.'
        : 'Vos équipements et ceux partagés sur votre site.'} />
      <section className="carte">
        <div className="filtres">
          <Champ libelle="Rechercher" type="search" placeholder="Code, modèle, emplacement" {...champ('recherche')} />
          <Champ libelle="Type" choix={[TOUS, ...Object.entries(TYPES_EQUIPEMENT)]} {...champ('type')} />
          <Champ libelle="État" choix={[TOUS, ...choixLibelles('en_service', 'en_maintenance', 'en_panne')]} {...champ('etat')} />
          {support && <Champ libelle="Site" choix={[TOUS, ...choixNoms(listes.sites)]} {...champ('site_id')} />}
        </div>
        <Etat chargement={chargement && !donnees} erreur={erreur} />
        {donnees?.length === 0 && <Vide titre="Aucun équipement ne correspond">Modifiez la recherche ou les filtres.</Vide>}
        {donnees?.length > 0 && (
          <div className={chargement ? 'occupe' : ''}>
            <div className="tableau">
              <table>
                <thead>
                  <tr>
                    <th className="serre">Code</th>
                    <th>Modèle</th>
                    <th className="annexe">Type</th>
                    <th>Site</th>
                    <th className="annexe">Attribué à</th>
                    <th className="serre">État</th>
                  </tr>
                </thead>
                <tbody>
                  {visibles.map((e) => (
                    <Fragment key={e.id}>
                      <tr className="cliquable">
                        <td className="serre">{e.code}</td>
                        <td className="principal">
                          <button type="button" className="lien" aria-expanded={code === e.code}
                            onClick={() => setCode(code === e.code ? '' : e.code)}>
                            {e.modele}
                          </button>
                        </td>
                        <td className="annexe">{TYPES_EQUIPEMENT[e.type]}</td>
                        <td>{e.site}</td>
                        <td className="annexe">{e.utilisateur ?? <small>Partagé</small>}</td>
                        <td className="serre"><Etiquette code={e.etat} /></td>
                      </tr>
                      {code === e.code && (
                        <tr className="deplie"><td colSpan={6}><FicheEquipement code={code} /></td></tr>
                      )}
                    </Fragment>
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

function FicheEquipement({ code }) {
  const { donnees: e, erreur, chargement } = useDonnees(`/equipements/${code}`)
  return (
    <>
      <Etat chargement={chargement} erreur={erreur} />
      {e && (
        <dl className="details">
          <div><dt>Type</dt><dd>{TYPES_EQUIPEMENT[e.type]}</dd></div>
          <div><dt>Attribué à</dt><dd>{e.utilisateur ?? 'Partagé'}</dd></div>
          <div><dt>Système</dt><dd>{e.systeme ?? 'Non renseigné'}</dd></div>
          <div><dt>Adresse IP</dt><dd>{e.adresse_ip ?? 'Non renseignée'}</dd></div>
          <div><dt>Emplacement</dt><dd>{e.emplacement ?? 'Non renseigné'}</dd></div>
          <div>
            <dt>Logiciels</dt>
            <dd>{e.logiciels.map((l) => `${l.nom} ${l.version}`).join(', ') || 'Aucun'}</dd>
          </div>
        </dl>
      )}
    </>
  )
}

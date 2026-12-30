import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { avecFiltres, Champ, Etat, Etiquette, formaterDate, useDonnees } from '../commun.jsx'
import FicheTicket from '../composants/FicheTicket.jsx'
import OutilsTechnicien from '../composants/OutilsTechnicien.jsx'
import Volumes from '../composants/Volumes.jsx'

const FERMES = ['resolu', 'cloture']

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
  const affectations = [['', 'Toute la file'], ['aucune', 'Non affectés']]
  if (estTechnicien) affectations.unshift(['moi', 'Mes tickets'])

  function actualiser() {
    recharger()
    statistiques.recharger()
  }

  return (
    <>
      <h1>Espace technicien</h1>
      <div className="filtres">
        <Champ libelle="Afficher" choix={affectations} {...champ('affectation')} />
        <Champ libelle="Priorité" {...champ('priorite')}
          choix={[['', 'Toutes'], ...(listes.donnees?.priorites ?? []).map((p) => [p.code, p.libelle])]} />
      </div>
      <div className="grille">
        {ouvert && (
          <FicheTicket key={ouvert} numero={ouvert} utilisateur={utilisateur}
            onFermer={() => setParametres({})} onChange={actualiser}
            outils={(actions) => (
              <OutilsTechnicien {...actions} utilisateur={utilisateur}
                techniciens={listes.donnees?.techniciens ?? []} />
            )} />
        )}
        <section className="carte">
          <h2>Tickets à traiter {file && `(${file.length})`}</h2>
          <Etat chargement={chargement && !donnees} erreur={erreur || listes.erreur} />
          {file?.length === 0 && <p>Aucun ticket à traiter.</p>}
          <ol className="liste">
            {file?.map((t) => (
              <li key={t.id}>
                <div>
                  <button type="button" className="lien" aria-current={t.numero === ouvert}
                    onClick={() => setParametres({ ticket: t.numero })}>
                    {t.titre}
                  </button>
                  <small>
                    <strong>{t.priorite_libelle}</strong>, échéance le {formaterDate(t.date_echeance)}
                    {t.en_retard && <span className="erreur"> (en retard)</span>}
                  </small>
                  <small>{t.numero}, {t.demandeur} ({t.site}), {t.technicien ?? 'non affecté'}</small>
                </div>
                <Etiquette code={t.statut} />
              </li>
            ))}
          </ol>
        </section>
      </div>
      <Etat erreur={statistiques.erreur} />
      {statistiques.donnees && <Volumes statistiques={statistiques.donnees} />}
    </>
  )
}
import { useState } from 'react'
import {
  avecFiltres, Champ, Etat, formaterDate, Panneau, TitrePage, TOUS, useDonnees, usePages, Vide,
} from '../commun.jsx'

const STATUTS = { succes: ['Réussi', 'bon'], erreur: ['Erreur', 'mauvais'], refuse: ['Refusé', 'moyen'] }

// Opérations réalisées par l'agent, pour l'administrateur
export default function Journal() {
  const [statut, setStatut] = useState('')
  const { donnees, erreur, chargement } = useDonnees(avecFiltres('/journal', { statut }))
  const { visibles, pagination } = usePages(donnees ?? [], statut)

  return (
    <>
      <TitrePage titre="Journal de l’agent" resume="Les outils appelés par l’assistant, pour qui et avec quel résultat." />
      <Panneau titre="Opérations" nombre={donnees?.length}>
        <div className="filtres">
          <Champ libelle="Statut" value={statut} onChange={setStatut}
            choix={[TOUS, ...Object.entries(STATUTS).map(([code, [libelle]]) => [code, libelle])]} />
        </div>
        <Etat chargement={chargement && !donnees} erreur={erreur} />
        {donnees?.length === 0 && <Vide titre="Aucune opération">L’assistant n’a encore appelé aucun outil.</Vide>}
        {visibles.length > 0 && (
          <div className="tableau">
            <table>
              <thead>
                <tr>
                  <th>Outil</th>
                  <th className="serre annexe">Utilisateur</th>
                  <th className="serre">Statut</th>
                  <th className="serre">Confirmé</th>
                </tr>
              </thead>
              <tbody>
                {visibles.map((ligne) => (
                  <tr key={ligne.id}>
                    <td className="principal">
                      <strong>{ligne.outil}</strong>
                      <small>{formaterDate(ligne.date)}</small>
                      <details>
                        <summary>Détail</summary>
                        <p className="texte">Paramètres : {ligne.parametres}</p>
                        <p className="texte">Résultat : {ligne.resultat}</p>
                      </details>
                    </td>
                    <td className="serre annexe">{ligne.utilisateur}</td>
                    <td className="serre">
                      <span className={`etiquette ${STATUTS[ligne.statut][1]}`}>{STATUTS[ligne.statut][0]}</span>
                    </td>
                    <td className="serre">{ligne.confirme === 1 ? 'Oui' : 'Non'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {pagination}
      </Panneau>
    </>
  )
}

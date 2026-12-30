import { Panneau } from '../commun.jsx'

// Volume des tickets : un tableau par critère, avec une barre et le nombre exact.
export default function Volumes({ statistiques }) {
  const { total, par_statut, par_priorite, par_categorie } = statistiques
  return (
    <Panneau titre="Volume des tickets" nombre={total} className="espace">
      <div className="grille volumes">
        <Volume titre="Par statut" lignes={par_statut} />
        <Volume titre="Par priorité" lignes={par_priorite} />
        <Volume titre="Par catégorie" lignes={par_categorie} />
      </div>
    </Panneau>
  )
}

function Volume({ titre, lignes }) {
  const maximum = Math.max(1, ...lignes.map((l) => l.total))
  return (
    <table className="volume">
      <caption>{titre}</caption>
      <tbody>
        {lignes.map((l) => (
          <tr key={l.code}>
            <th scope="row">{l.libelle}</th>
            <td className="barre"><div style={{ width: `${(l.total / maximum) * 100}%` }} /></td>
            <td>{l.total}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
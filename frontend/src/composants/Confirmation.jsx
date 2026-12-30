import { useState } from 'react'
import { Champ, Priorite, Segments } from '../commun.jsx'

const TITRES = {
  creer: 'Créer ce ticket ?',
  completer: 'Compléter ce ticket ?',
  cloturer: 'Clôturer ce ticket ?',
  rouvrir: 'Rouvrir ce ticket ?',
}
const IMPACTS = [[1, 'Une personne'], [2, 'Une équipe'], [3, 'Tout un site']]
const URGENCES = [[1, 'Peut attendre'], [2, 'Gêne le travail'], [3, 'Bloque le travail']]
const LONG = { multiligne: true, rows: 3, maxLength: 4000 }

// Champs affichés, dans l'ordre. « modifiable » dit comment l'utilisateur peut corriger la valeur.
const CHAMPS = [
  { nom: 'numero', libelle: 'Ticket' },
  { nom: 'titre', libelle: 'Titre', modifiable: { maxLength: 150 } },
  { nom: 'description', libelle: 'Symptômes', modifiable: LONG },
  { nom: 'essais_realises', libelle: 'Essais déjà réalisés', modifiable: LONG },
  { nom: 'commentaire', libelle: 'Commentaire', modifiable: LONG },
  { nom: 'categorie', libelle: 'Catégorie' },
  { nom: 'service', libelle: 'Service' },
  { nom: 'equipement', libelle: 'Équipement' },
  { nom: 'incident', libelle: 'Panne rattachée' },
  { nom: 'impact', libelle: 'Personnes touchées', choix: IMPACTS },
  { nom: 'urgence', libelle: 'Urgence', choix: URGENCES },
]

// Demande l'accord de l'utilisateur avant que l'assistant enregistre quelque chose.
export default function Confirmation({ demande, onDecision }) {
  const [valeurs, setValeurs] = useState(demande.parametres)
  const [modification, setModification] = useState(false)
  const { priorite } = demande
  const champs = CHAMPS.filter(({ nom }) => demande.parametres[nom] != null)
  const modifiables = champs.filter((c) => c.modifiable || c.choix)

  const saisie = (nom) => ({
    value: valeurs[nom],
    onChange: (valeur) => setValeurs((v) => ({ ...v, [nom]: valeur })),
  })

  function confirmer(evenement) {
    evenement.preventDefault()
    onDecision({ accepte: true, parametres: valeurs })
  }

  return (
    <form className="confirmation formulaire" onSubmit={confirmer}>
      <h2>{TITRES[valeurs.operation] ?? 'Confirmer cette action ?'}</h2>
      {modification ? (
        modifiables.map((c) => (c.choix
          ? <Segments key={c.nom} libelle={c.libelle} choix={c.choix} {...saisie(c.nom)} />
          : <Champ key={c.nom} libelle={c.libelle} required {...c.modifiable} {...saisie(c.nom)} />))
      ) : (
        <dl className="details">
          {champs.map((c) => (
            <div key={c.nom}>
              <dt>{c.libelle}</dt>
              <dd>{texteDe(c, valeurs[c.nom])}</dd>
            </div>
          ))}
          {priorite && (
            <div>
              <dt>Priorité prévue</dt>
              <dd>
                <Priorite code={priorite.priorite} libelle={priorite.libelle} />
                <small> sous {priorite.delai_heures} heures</small>
              </dd>
            </div>
          )}
        </dl>
      )}
      {modification && priorite && <p>La priorité sera recalculée à l’enregistrement.</p>}
      <div className="actions">
        <button type="submit">Confirmer</button>
        {!modification && modifiables.length > 0 && (
          <button type="button" className="secondaire" onClick={() => setModification(true)}>Modifier</button>
        )}
        <button type="button" className="secondaire" onClick={() => onDecision({ accepte: false })}>Refuser</button>
      </div>
    </form>
  )
}

function texteDe(champ, valeur) {
  return champ.choix?.find(([code]) => code === valeur)?.[1] ?? valeur
}

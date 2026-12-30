// Éléments partagés par les écrans.
import { useCallback, useEffect, useState } from 'react'
import { appeler } from './api.js'

const LIBELLES = {
  // Équipements
  en_service: ['En service', 'bon'],
  en_maintenance: ['En maintenance', 'moyen'],
  en_panne: ['En panne', 'mauvais'],
  // Services et incidents
  operationnel: ['Opérationnel', 'bon'],
  degrade: ['Dégradé', 'moyen'],
  panne: ['Panne', 'mauvais'],
  // Tickets
  ouvert: ['Ouvert', 'moyen'],
  en_cours: ['En cours', 'moyen'],
  rouvert: ['Rouvert', 'moyen'],
  resolu: ['Résolu', 'bon'],
  cloture: ['Clôturé', 'neutre'],
}

export const TYPES_EQUIPEMENT = {
  ordinateur: 'Ordinateur',
  telephone: 'Téléphone',
  imprimante: 'Imprimante',
  borne_wifi: 'Borne Wi-Fi',
  serveur: 'Serveur',
}

// Choix des listes déroulantes : [valeur, texte]
export const TOUS = ['', 'Tous']
export const choixLibelles = (...codes) => codes.map((code) => [code, LIBELLES[code][0]])
export const choixNoms = (elements = []) => elements.map((e) => [e.id, e.nom])

export function Etiquette({ code }) {
  const [libelle, ton] = LIBELLES[code] ?? [code, 'neutre']
  return <span className={`etiquette ${ton}`}>{libelle}</span>
}

// La base enregistre les dates en UTC : on les affiche à l'heure locale.
export function formaterDate(date) {
  if (!date) return ''
  return new Date(`${date.replace(' ', 'T')}Z`).toLocaleString('fr-FR', {
    dateStyle: 'short',
    timeStyle: 'short',
  })
}

// Ajoute à un chemin les filtres remplis : /tickets?statut=ouvert
export function avecFiltres(chemin, filtres) {
  const remplis = Object.entries(filtres).filter(([, valeur]) => valeur !== '')
  return remplis.length ? `${chemin}?${new URLSearchParams(remplis)}` : chemin
}

// Charge une adresse de l'API, et recommence quand l'adresse change. Sans chemin, ne charge rien.
export function useDonnees(chemin) {
  const [donnees, setDonnees] = useState(null)
  const [erreur, setErreur] = useState('')
  const [chargement, setChargement] = useState(Boolean(chemin))
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let actif = true // une réponse arrivée trop tard est ignorée
    setErreur('')
    setChargement(Boolean(chemin))
    if (!chemin) {
      setDonnees(null)
      return undefined
    }
    appeler(chemin)
      .then((resultat) => actif && setDonnees(resultat))
      .catch((e) => {
        if (!actif) return
        setDonnees(null)
        setErreur(e.message)
      })
      .finally(() => actif && setChargement(false))
    return () => {
      actif = false
    }
  }, [chemin, version])

  const recharger = useCallback(() => setVersion((v) => v + 1), [])
  return { donnees, setDonnees, erreur, chargement, recharger }
}

// Message d'attente ou d'erreur d'un chargement
export function Etat({ chargement, erreur }) {
  if (erreur) return <p className="erreur" role="alert">{erreur}</p>
  return chargement ? <p role="status">Chargement…</p> : null
}

// Champ avec son libellé : liste si « choix » est donné, texte long si « multiligne ».
export function Champ({ libelle, choix, multiligne, onChange, ...reste }) {
  const Balise = choix ? 'select' : multiligne ? 'textarea' : 'input'
  return (
    <label className="champ">
      <span>{libelle}</span>
      <Balise {...reste} onChange={(e) => onChange(e.target.value)}>
        {choix?.map(([valeur, texte]) => <option key={valeur} value={valeur}>{texte}</option>)}
      </Balise>
    </label>
  )
}

// Bouton qui demande une confirmation avant d'agir
export function BoutonConfirme({ libelle, question, onConfirme, disabled }) {
  const [ouvert, setOuvert] = useState(false)
  if (!ouvert) {
    return (
      <button type="button" className="secondaire" disabled={disabled} onClick={() => setOuvert(true)}>
        {libelle}
      </button>
    )
  }
  return (
    <span className="actions" role="group" aria-label={question}>
      <span>{question}</span>
      <button type="button" autoFocus onClick={() => { setOuvert(false); onConfirme() }}>Confirmer</button>
      <button type="button" className="secondaire" onClick={() => setOuvert(false)}>Annuler</button>
    </span>
  )
}
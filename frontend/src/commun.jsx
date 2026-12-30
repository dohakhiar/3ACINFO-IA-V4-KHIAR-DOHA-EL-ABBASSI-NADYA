// Éléments partagés par les écrans.
import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { appeler } from './api.js'
import Icone from './composants/Icone.jsx'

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
  en_cours: ['En cours', 'info'],
  rouvert: ['Rouvert', 'mauvais'],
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

// Priorité : le code de la base, coloré selon la gravité, puis son nom
export function Priorite({ code, libelle }) {
  return <span className={`priorite ${code}`}><b>{code}</b>{libelle}</span>
}

const HEURE = 3600000

// « 5 h » en dessous de deux jours, « 3 j » au-delà
function duree(ecart) {
  const heures = Math.abs(ecart) / HEURE
  if (heures < 1) return 'moins d’une heure'
  return heures < 48 ? `${Math.floor(heures)} h` : `${Math.floor(heures / 24)} j`
}

export const tempsRestant = (ticket) => new Date(`${ticket.date_echeance.replace(' ', 'T')}Z`) - Date.now()

// Échéance d'un ticket : le retard et les prochaines 24 heures ressortent.
export function Echeance({ ticket }) {
  const date = formaterDate(ticket.date_echeance)
  if (['resolu', 'cloture'].includes(ticket.statut)) return <span className="echeance">{date}</span>
  const reste = tempsRestant(ticket)
  const ton = ticket.en_retard ? 'retard' : reste < 24 * HEURE ? 'proche' : ''
  return (
    <div className={`echeance ${ton}`}>
      <span>{ticket.en_retard ? `En retard de ${duree(reste)}` : `Dans ${duree(reste)}`}</span>
      <small>{date}</small>
    </div>
  )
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

// Titre d'une page, phrase de résumé et actions à droite
export function TitrePage({ titre, resume, children }) {
  useEffect(() => {
    document.title = `${titre} · ResolvIT`
  }, [titre])
  return (
    <div className="titre-page">
      <div>
        <h1>{titre}</h1>
        {resume && <p>{resume}</p>}
      </div>
      {children && <div className="actions">{children}</div>}
    </div>
  )
}

// Panneau avec son titre, un nombre facultatif et des actions
export function Panneau({ titre, nombre, actions, className = '', children }) {
  return (
    <section className={`carte ${className}`}>
      <header>
        <h2>{titre}{nombre !== undefined && <span>{nombre}</span>}</h2>
        {actions}
      </header>
      {children}
    </section>
  )
}

const ICONES = { erreur: 'alerte', attention: 'alerte', succes: 'coche', info: 'info' }

// Message à l'utilisateur. Tons : info, succes, attention, erreur.
export function Message({ ton = 'info', children }) {
  return (
    <div className={`message ${ton}`} role={ton === 'erreur' ? 'alert' : 'status'}>
      <Icone nom={ICONES[ton]} />
      <div>{children}</div>
    </div>
  )
}

// Liste sans résultat : ce qui se passe, et quoi faire
export function Vide({ titre, children }) {
  return <div className="vide"><strong>{titre}</strong>{children}</div>
}

// Attente ou erreur d'un chargement
export function Etat({ chargement, erreur }) {
  if (erreur) return <Message ton="erreur">{erreur}</Message>
  if (!chargement) return null
  return <div className="attente" role="status"><span className="masque">Chargement…</span><i /><i /><i /></div>
}

// Découpe une liste en pages. « cle » change quand il faut revenir à la première.
export function usePages(elements = [], cle = '', taille = 15) {
  const [choix, setChoix] = useState({ cle, page: 0 })
  const derniere = Math.max(0, Math.ceil(elements.length / taille) - 1)
  const page = choix.cle === cle ? Math.min(choix.page, derniere) : 0
  const debut = page * taille
  const visibles = elements.slice(debut, debut + taille)
  const aller = (numero) => setChoix({ cle, page: numero })
  const pagination = derniere > 0 && (
    <nav className="pagination" aria-label="Pages">
      <span>{debut + 1} à {debut + visibles.length} sur {elements.length}</span>
      <span className="actions">
        <button type="button" className="secondaire" disabled={page === 0} onClick={() => aller(page - 1)}>
          Précédent
        </button>
        <button type="button" className="secondaire" disabled={page === derniere} onClick={() => aller(page + 1)}>
          Suivant
        </button>
      </span>
    </nav>
  )
  return { visibles, pagination }
}

function motifRefus({ validity, minLength }) {
  if (validity.valueMissing) return 'Ce champ est obligatoire.'
  if (validity.tooShort) return `Saisissez au moins ${minLength} caractères.`
  if (validity.typeMismatch) return 'Le format n’est pas valide.'
  return 'Cette valeur n’est pas acceptée.'
}

// Champ avec son libellé : liste si « choix » est donné, texte long si « multiligne ».
// Une saisie refusée est expliquée sous le champ.
export function Champ({ libelle, choix, multiligne, onChange, ...reste }) {
  const [refus, setRefus] = useState('')
  const aide = useId()
  const Balise = choix ? 'select' : multiligne ? 'textarea' : 'input'

  function expliquer(evenement) {
    evenement.preventDefault() // remplace la bulle du navigateur
    const champ = evenement.target
    setRefus(motifRefus(champ))
    if (champ.form?.querySelector(':is(input, select, textarea):invalid') === champ) champ.focus()
  }

  return (
    <label className="champ">
      <span className="libelle">{libelle}</span>
      <Balise {...reste} aria-invalid={Boolean(refus)} aria-describedby={refus ? aide : undefined}
        onInvalid={expliquer}
        onChange={(e) => {
          setRefus('')
          onChange(e.target.value)
        }}>
        {choix?.map(([valeur, texte]) => <option key={valeur} value={valeur}>{texte}</option>)}
      </Balise>
      {refus && <span className="refus" id={aide}>{refus}</span>}
    </label>
  )
}

// Choix unique parmi quelques réponses toutes visibles
export function Segments({ libelle, choix, value, onChange }) {
  const nom = useId()
  return (
    <fieldset className="segments">
      <legend>{libelle}</legend>
      <div>
        {choix.map(([valeur, texte]) => (
          <label key={valeur}>
            < input type="radio" name={nom} checked={String(valeur) === String(value)}
              onChange={() => onChange(valeur)} />
            {texte}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

// Bouton qui ouvre une fenêtre de confirmation avant d'agir
export function BoutonConfirme({ libelle, question, detail, danger, onConfirme, disabled }) {
  const fenetre = useRef(null)
  const titre = useId()

  function confirmer() {
    fenetre.current.close()
    onConfirme()
  }

  return (
    <>
      <button type="button" className="secondaire" disabled={disabled} onClick={() => fenetre.current.showModal()}>
        {libelle}
      </button>
      <dialog ref={fenetre} className="dialogue" aria-labelledby={titre}>
        <h2 id={titre}>{question}</h2>
        {detail && <p>{detail}</p>}
        <div className="actions">
          <button type="button" className="secondaire" onClick={() => fenetre.current.close()}>Annuler</button>
          <button type="button" className={danger ? 'danger' : ''} onClick={confirmer}>{libelle}</button>
        </div>
      </dialog>
    </>
  )
}

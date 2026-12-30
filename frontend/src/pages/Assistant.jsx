import { useEffect, useRef, useState } from 'react'
import Markdown from 'react-markdown'
import { Link } from 'react-router-dom'
import { appeler } from '../api.js'
import { Etat, formaterDate, Message, Panneau, TitrePage, useDonnees, Vide } from '../commun.jsx'
import Confirmation from '../composants/Confirmation.jsx'
import Icone from '../composants/Icone.jsx'
import '../styles/assistant.css'

const EXEMPLES = [
  'Mon VPN ne se connecte plus et j’ai une réunion dans une heure.',
  'Quelles règles un mot de passe doit-il respecter ?',
  'Y a-t-il une panne de messagerie en cours ?',
]

const OUTILS = {
  rechercher_documentation: 'Recherche dans la documentation',
  rechercher_actifs_incidents: 'Recherche des équipements et des pannes',
  consulter_tickets: 'Consultation des tickets',
  evaluer_priorite: 'Calcul de la priorité',
  preparer_ticket: 'Préparation du brouillon',
  enregistrer_ticket: 'Enregistrement du ticket',
}

export default function Assistant() {
  const historique = useDonnees('/chat/conversations')
  const [numero, setNumero] = useState(null) // conversation ouverte, null pour une nouvelle
  const [messages, setMessages] = useState([])
  const [confirmation, setConfirmation] = useState(null)
  const [texte, setTexte] = useState('')
  const [travail, setTravail] = useState('') // action en cours, affichée à l'écran
  const [erreur, setErreur] = useState('')
  const zone = useRef(null)

  // Le dernier message reste visible.
  useEffect(() => {
    zone.current.scrollTop = zone.current.scrollHeight
  }, [messages, confirmation, travail, erreur])

  function nouvelle() {
    setNumero(null)
    setMessages([])
    setConfirmation(null)
    setErreur('')
  }

  // Lance une action, affiche ce qui se passe et explique un échec.
  async function agir(description, action, surEchec) {
    setErreur('')
    setTravail(description)
    try {
      await action()
    } catch (e) {
      surEchec?.()
      setErreur(e.message)
    } finally {
      setTravail('')
    }
  }

  function recevoir(resultat) {
    if (resultat.reponse) setMessages((liste) => [...liste, { role: 'assistant', ...resultat.reponse }])
    setConfirmation(resultat.confirmation)
  }

  const ouvrir = (id) => agir('Chargement de la conversation…', async () => {
    const conversation = await appeler(`/chat/conversations/${id}`)
    setNumero(id)
    setMessages(conversation.messages)
    setConfirmation(conversation.confirmation)
  })

  function envoyer(contenu) {
    const question = contenu.trim()
    if (!question || travail || confirmation) return
    setTexte('')
    setMessages((liste) => [...liste, { role: 'utilisateur', contenu: question }])
    agir('L’assistant cherche une réponse…', async () => {
      const resultat = await appeler('/chat/messages', {
        method: 'POST',
        corps: { contenu: question, conversation_id: numero },
      })
      recevoir(resultat)
      if (numero === null) {
        setNumero(resultat.conversation_id)
        historique.recharger()
      }
    }, () => {
      // La question n'est pas enregistrée : on la remet dans la zone de saisie.
      setMessages((liste) => liste.slice(0, -1))
      setTexte(question)
    })
  }

  const decider = (decision) => agir(
    decision.accepte ? 'Enregistrement en cours…' : 'Annulation en cours…',
    async () => recevoir(await appeler(`/chat/conversations/${numero}/confirmation`, { method: 'POST', corps: decision })),
    () => setConfirmation(null),
  )

  function clavier(evenement) {
    if (evenement.key === 'Enter' && !evenement.shiftKey) {
      evenement.preventDefault()
      envoyer(texte)
    }
  }

  return (
    <>
      <TitrePage titre="Assistant" resume="Décrivez votre problème. Ne donnez jamais votre mot de passe.">
        <button type="button" className="secondaire" onClick={nouvelle} disabled={Boolean(travail)}>
          <Icone nom="plus" />Nouvelle conversation
        </button>
      </TitrePage>

      <div className="assistant">
        <section className="carte discussion" aria-label="Discussion">
          <div className="messages" ref={zone}>
            {messages.length === 0 && !travail && (
              <div className="suggestions">
                <h2>Comment puis-je vous aider ?</h2>
                <p>L’assistant cherche la bonne procédure et prépare un ticket si besoin.</p>
                {EXEMPLES.map((exemple) => (
                  <button key={exemple} type="button" className="secondaire" onClick={() => envoyer(exemple)}>
                    {exemple}
                  </button>
                ))}
              </div>
            )}
            {messages.map((message, position) => <Echange key={position} message={message} />)}
            {confirmation && !travail && <Confirmation demande={confirmation} onDecision={decider} />}
            {travail && <p className="travail" role="status">{travail}</p>}
            {erreur && <Message ton="erreur">{erreur}</Message>}
          </div>

          <form className="saisie" onSubmit={(e) => { e.preventDefault(); envoyer(texte) }}>
            <textarea rows={2} maxLength={4000} value={texte} onChange={(e) => setTexte(e.target.value)}
              onKeyDown={clavier} aria-label="Votre message" disabled={Boolean(confirmation)}
              placeholder={confirmation ? 'Répondez d’abord à la demande ci-dessus.' : 'Votre message'} />
            <button type="submit" disabled={Boolean(travail || confirmation) || !texte.trim()}>Envoyer</button>
          </form>
        </section>

        <Panneau titre="Mes conversations" nombre={historique.donnees?.length} className="historique">
          <Etat chargement={historique.chargement && !historique.donnees} erreur={historique.erreur} />
          {historique.donnees?.length === 0 && <Vide titre="Aucune conversation">Posez votre première question.</Vide>}
          <ul className="liste">
            {historique.donnees?.map((c) => (
              <li key={c.id}>
                <div>
                  <button type="button" className="lien" aria-current={c.id === numero}
                    disabled={Boolean(travail)} onClick={() => ouvrir(c.id)}>
                    {c.titre}
                  </button>
                  <small>{formaterDate(c.date_creation)}</small>
                </div>
              </li>
            ))}
          </ul>
        </Panneau>
      </div>
    </>
  )
}

// Un message de la discussion, avec ses sources et les outils utilisés
function Echange({ message }) {
  if (message.role === 'utilisateur') return <p className="echange moi">{message.contenu}</p>
  const ticket = ticketEnregistre(message.outils)
  return (
    <div className="echange">
      <Markdown disallowedElements={['img']}>{message.contenu}</Markdown>
      {ticket && <p><Link to={`/tickets?ticket=${ticket}`}>Voir le ticket {ticket}</Link></p>}
      {message.sources?.length > 0 && (
        <div className="sources">
          <h3>Sources</h3>
          <ul>
            {message.sources.map((s) => <li key={s.numero}>[S{s.numero}] {s.libelle}</li>)}
          </ul>
        </div>
      )}
      {message.outils?.length > 0 && (
        <details>
          <summary>Outils utilisés ({message.outils.length})</summary>
          {message.outils.map((outil, position) => (
            <div key={position} className="outil">
              <span>{OUTILS[outil.nom] ?? outil.nom}</span>
              <span className={`etiquette ${outil.reussi ? 'bon' : 'mauvais'}`}>{outil.reussi ? 'Réussi' : 'Refusé'}</span>
              <pre>{lisible(outil.resultat)}</pre>
            </div>
          ))}
        </details>
      )}
    </div>
  )
}

// Met en forme le résultat d'un outil quand c'est du JSON
function lisible(resultat) {
  try {
    return JSON.stringify(JSON.parse(resultat), null, 2)
  } catch {
    return resultat
  }
}

// Numéro du ticket créé ou modifié par ce message, s'il y en a un
function ticketEnregistre(outils = []) {
  const outil = outils.find((o) => o.nom === 'enregistrer_ticket' && o.reussi)
  return outil && JSON.parse(outil.resultat).numero
}

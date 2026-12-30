import { useEffect, useState } from 'react'
import { appeler } from '../api.js'
import { Champ, Message } from '../commun.jsx'

export default function Connexion({ expiree, surConnexion }) {
  const [email, setEmail] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  useEffect(() => {
    document.title = 'Connexion · ResolvIT'
  }, [])

  async function seConnecter(evenement) {
    evenement.preventDefault()
    setErreur('')
    setEnvoi(true)
    try {
      const { jeton } = await appeler('/connexion', {
        method: 'POST',
        corps: { email, mot_de_passe: motDePasse },
      })
      localStorage.setItem('jeton', jeton)
      surConnexion(await appeler('/moi'))
    } catch (e) {
      setErreur(e.message)
      setEnvoi(false)
    }
  }

  return (
    <main className="connexion">
      <div className="presentation">
        <img src="/logo.png" alt="" />
        <strong>ResolvIT</strong>
        <p>Le support informatique de votre entreprise : diagnostic, tickets et suivi du parc.</p>
      </div>
      <form className="formulaire" onSubmit={seConnecter}>
        <div>
          <h1>Connexion</h1>
          <p>Utilisez votre compte professionnel.</p>
        </div>
        {expiree && !erreur && <Message>Votre session a expiré. Reconnectez-vous.</Message>}
        {erreur && <Message ton="erreur">{erreur}</Message>}
        <Champ libelle="Adresse email" type="email" autoComplete="username" required
          value={email} onChange={setEmail} />
        <Champ libelle="Mot de passe" type="password" autoComplete="current-password" required
          value={motDePasse} onChange={setMotDePasse} />
        <button type="submit" disabled={envoi}>{envoi ? 'Connexion en cours…' : 'Se connecter'}</button>
      </form>
    </main>
  )
}

import { useState } from 'react'
import { appeler } from '../api.js'

export default function Connexion({ surConnexion }) {
  const [email, setEmail] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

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
    <form className="carte connexion" onSubmit={seConnecter}>
      <h1>Connexion</h1>
      <label htmlFor="email">Adresse email</label>
      < input
        id="email"
        type="email"
        autoComplete="username"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
      />
      <label htmlFor="mot-de-passe">Mot de passe</label>
      < input
        id="mot-de-passe"
        type="password"
        autoComplete="current-password"
        value={motDePasse}
        onChange={(e) => setMotDePasse(e.target.value)}
        required
      />
      {erreur && <p className="erreur" role="alert">{erreur}</p>}
      <button type="submit" disabled={envoi}>
        {envoi ? 'Connexion en cours…' : 'Se connecter'}
      </button>
    </form>
  )
}
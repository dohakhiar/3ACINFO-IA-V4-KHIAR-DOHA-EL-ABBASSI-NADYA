import { useCallback, useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { appeler } from './api.js'
import { Message } from './commun.jsx'
import Structure from './composants/Structure.jsx'
import Administration from './pages/Administration.jsx'
import Assistant from './pages/Assistant.jsx'
import Connexion from './pages/Connexion.jsx'
import Documents from './pages/Documents.jsx'
import Journal from './pages/Journal.jsx'
import TableauDeBord from './pages/TableauDeBord.jsx'
import Technicien from './pages/Technicien.jsx'
import Tickets from './pages/Tickets.jsx'

export default function App() {
  const [utilisateur, setUtilisateur] = useState(null)
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')
  const [expiree, setExpiree] = useState(false)

  // Au démarrage, un jeton déjà rangé évite de se reconnecter.
  const retrouverSession = useCallback(async () => {
    setErreur('')
    setChargement(true)
    try {
      if (localStorage.getItem('jeton')) setUtilisateur(await appeler('/moi'))
    } catch (e) {
      // Jeton encore présent : le serveur est en panne, la session n'est pas refusée.
      if (localStorage.getItem('jeton')) setErreur(e.message)
    } finally {
      setChargement(false)
    }
  }, [])

  useEffect(() => {
    retrouverSession()
  }, [retrouverSession])

  useEffect(() => {
    const fermer = () => {
      setUtilisateur(null)
      setExpiree(true)
    }
    window.addEventListener('session-expiree', fermer)
    return () => window.removeEventListener('session-expiree', fermer)
  }, [])

  function ouvrirSession(compte) {
    setExpiree(false)
    setUtilisateur(compte)
  }

  function seDeconnecter() {
    localStorage.removeItem('jeton')
    setUtilisateur(null)
  }

  if (chargement || erreur) {
    return (
      <main className="plein-ecran">
        <img src="/logo.png" alt="ResolvIT" width="72" height="72" />
        {chargement && <p role="status">Chargement…</p>}
        {erreur && <Message ton="erreur">{erreur}</Message>}
        {erreur && <button type="button" onClick={retrouverSession}>Réessayer</button>}
      </main>
    )
  }

  if (!utilisateur) return <Connexion expiree={expiree} surConnexion={ouvrirSession} />

  const support = utilisateur.role !== 'utilisateur'

  return (
    <Structure utilisateur={utilisateur} surDeconnexion={seDeconnecter}>
      <Routes>
        <Route path="/" element={<TableauDeBord utilisateur={utilisateur} />} />
        <Route path="/tickets" element={<Tickets utilisateur={utilisateur} />} />
        <Route path="/assistant" element={<Assistant />} />
        {support && <Route path="/technicien" element={<Technicien utilisateur={utilisateur} />} />}
        {support && <Route path="/documents" element={<Documents utilisateur={utilisateur} />} />}
        {utilisateur.role === 'administrateur' && <Route path="/journal" element={<Journal />} />}
        {utilisateur.role === 'administrateur' && <Route path="/administration" element={<Administration />} />}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Structure>
  )
}

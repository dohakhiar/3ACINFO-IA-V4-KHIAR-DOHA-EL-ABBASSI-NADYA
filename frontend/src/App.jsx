import { useCallback, useEffect, useState } from 'react'
import { Navigate, NavLink, Route, Routes } from 'react-router-dom'
import { appeler } from './api.js'
import Assistant from './pages/Assistant.jsx'
import Connexion from './pages/Connexion.jsx'
import Documents from './pages/Documents.jsx'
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

  if (chargement) return <main><p role="status">Chargement…</p></main>

  if (erreur) {
    return (
      <main>
        <p className="erreur" role="alert">{erreur}</p>
        <button type="button" onClick={retrouverSession}>Réessayer</button>
      </main>
    )
  }

  if (!utilisateur) {
    return (
      <>
        <header><strong>ResolvIT</strong></header>
        <main>
          {expiree && <p role="status">Votre session a expiré. Reconnectez-vous.</p>}
          <Connexion surConnexion={ouvrirSession} />
        </main>
      </>
    )
  }

  const support = utilisateur.role !== 'utilisateur'

  return (
    <>
      <header>
        <strong>ResolvIT</strong>
        <nav>
          <NavLink to="/">Tableau de bord</NavLink>
          <NavLink to="/tickets">Tickets et parc</NavLink>
          <NavLink to="/assistant">Assistant</NavLink>
          {support && <NavLink to="/technicien">Technicien</NavLink>}
          {support && <NavLink to="/documents">Documents</NavLink>}
        </nav>
        <span>{utilisateur.prenom} {utilisateur.nom} ({utilisateur.role})</span>
        <button type="button" className="secondaire" onClick={seDeconnecter}>Se déconnecter</button>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<TableauDeBord utilisateur={utilisateur} />} />
          <Route path="/tickets" element={<Tickets utilisateur={utilisateur} />} />
          <Route path="/assistant" element={<Assistant />} />
          {support && <Route path="/technicien" element={<Technicien utilisateur={utilisateur} />} />}
          {support && <Route path="/documents" element={<Documents utilisateur={utilisateur} />} />}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  )
}
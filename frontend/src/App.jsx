import { useEffect, useState } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import { appeler } from './api.js'
import Assistant from './pages/Assistant.jsx'
import Connexion from './pages/Connexion.jsx'
import Documents from './pages/Documents.jsx'
import TableauDeBord from './pages/TableauDeBord.jsx'
import Technicien from './pages/Technicien.jsx'
import Tickets from './pages/Tickets.jsx'

export default function App() {
  const [utilisateur, setUtilisateur] = useState(null)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    appeler('/moi').then(setUtilisateur).catch((e) => setErreur(e.message))
  }, [])

  return (
    <>
      <header>
        <strong>ResolvIT</strong>
        <nav>
          <NavLink to="/">Tableau de bord</NavLink>
          <NavLink to="/tickets">Tickets et parc</NavLink>
          <NavLink to="/assistant">Assistant</NavLink>
          <NavLink to="/technicien">Technicien</NavLink>
          <NavLink to="/documents">Documents</NavLink>
        </nav>
        <span>{utilisateur && `${utilisateur.prenom} ${utilisateur.nom}`}</span>
      </header>
      <main>
        {erreur && <p className="erreur" role="alert">{erreur}</p>}
        <Routes>
          <Route path="/" element={<TableauDeBord />} />
          <Route path="/tickets" element={<Tickets />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="/technicien" element={<Technicien />} />
          <Route path="/documents" element={<Documents />} />
          <Route path="/connexion" element={<Connexion />} />
        </Routes>
      </main>
    </>
  )
}

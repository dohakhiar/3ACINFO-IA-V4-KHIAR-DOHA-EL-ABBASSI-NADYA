import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Echeance, Etiquette, useDonnees, Vide } from '../commun.jsx'
import Icone from './Icone.jsx'

// Menu : [titre du groupe, [[adresse, libellé, icône], …], rôles autorisés si le groupe est réservé]
const MENU = [
  ['', [['/', 'Tableau de bord', 'tableau'], ['/assistant', 'Assistant', 'assistant']]],
  ['Suivi', [
    ['/tickets', 'Tickets', 'ticket'],
    ['/tickets?onglet=parc', 'Équipements', 'equipement'],
    ['/tickets?onglet=incidents', 'Incidents', 'alerte'],
  ]],
  ['Support', [
    ['/technicien', 'Espace technicien', 'technicien'],
    ['/documents', 'Documents', 'document'],
  ], ['technicien', 'administrateur']],
  ['Administration', [
    ['/administration', 'Comptes et parc', 'reglages'],
    ['/journal', 'Journal de l’agent', 'journal'],
  ], ['administrateur']],
]

const ROLES = { utilisateur: 'Utilisateur', technicien: 'Technicien', administrateur: 'Administrateur' }

// Cadre commun à toutes les pages : barre latérale, header et contenu.
export default function Structure({ utilisateur, surDeconnexion, children }) {
  const lieu = useLocation()
  const [menuOuvert, setMenuOuvert] = useState(false)
  const alertes = useAlertes(utilisateur, lieu)

  // Sur tablette, le menu se referme après un choix ou avec Échap.
  useEffect(() => {
    setMenuOuvert(false)
    window.scrollTo(0, 0)
  }, [lieu])
  useEffect(() => {
    const fermer = (e) => e.key === 'Escape' && setMenuOuvert(false)
    window.addEventListener('keydown', fermer)
    return () => window.removeEventListener('keydown', fermer)
  }, [])

  return (
    <div className="application">
      <aside id="menu" className={menuOuvert ? 'lateral ouvert' : 'lateral'}>
        <Menu utilisateur={utilisateur} lieu={lieu} incidents={alertes.incidents.length} />
      </aside>
      {menuOuvert && <div className="fond-menu" onClick={() => setMenuOuvert(false)} />}
      <div>
        <header className="entete">
          <button type="button" className="discret icone-seule ouvrir-menu" aria-label="Ouvrir le menu"
            aria-expanded={menuOuvert} aria-controls="menu" onClick={() => setMenuOuvert(true)}>
            <Icone nom="menu" />
          </button>
          <Recherche />
          < Link to="/tickets?nouveau=1" className="bouton" title="Nouveau ticket" aria-label="Nouveau ticket">
            <Icone nom="plus" /><span>Nouveau ticket</span>
          </Link>
          <Alertes {...alertes} />
          <Compte utilisateur={utilisateur} surDeconnexion={surDeconnexion} />
        </header>
        <main className="contenu">{children}</main>
      </div>
    </div>
  )
}

function Menu({ utilisateur, lieu, incidents }) {
  const onglet = new URLSearchParams(lieu.search).get('onglet')
  const actuelle = ['parc', 'incidents'].includes(onglet) ? `${lieu.pathname}?onglet=${onglet}` : lieu.pathname
  return (
    <>
      < Link to="/" className="marque"><img src="/logo.png" alt="" />ResolvIT</Link>
      <nav aria-label="Navigation principale">
        {MENU.filter(([, , roles]) => !roles || roles.includes(utilisateur.role)).map(([groupe, liens]) => (
          <div key={groupe}>
            {groupe && <h2>{groupe}</h2>}
            <ul>
              {liens.map(([adresse, libelle, icone]) => (
                <li key={adresse}>
                  < Link to={adresse} aria-current={adresse === actuelle ? 'page' : undefined}>
                    <Icone nom={icone} />
                    {libelle}
                    {icone === 'alerte' && incidents > 0 && <b title="Incidents en cours sur votre site">{incidents}</b>}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
    </>
  )
}

// Cherche dans les tickets depuis n'importe quelle page.
function Recherche() {
  const [texte, setTexte] = useState('')
  const naviguer = useNavigate()

  function chercher(evenement) {
    evenement.preventDefault()
    if (!texte.trim()) return
    naviguer(`/tickets?${new URLSearchParams({ recherche: texte.trim() })}`)
    setTexte('')
  }

  return (
    <form className="recherche" role="search" onSubmit={chercher}>
      <Icone nom="recherche" />
      < input type="search" aria-label="Rechercher un ticket" placeholder="Rechercher un ticket (INC-1043, VPN…)"
        value={texte} onChange={(e) => setTexte(e.target.value)} />
    </form>
  )
}

// Alertes tirées des données existantes : pannes du site et tickets en retard de la personne.
function useAlertes(utilisateur, lieu) {
  const pannes = useDonnees(`/incidents?statut=en_cours&site_id=${utilisateur.site_id}`)
  const tickets = useDonnees('/tickets')
  const premier = useRef(true)

  useEffect(() => {
    if (premier.current) {
      premier.current = false
      return
    }
    pannes.recharger()
    tickets.recharger()
  }, [lieu, pannes.recharger, tickets.recharger])

  return {
    incidents: pannes.donnees ?? [],
    retards: (tickets.donnees ?? []).filter((t) => t.en_retard
      && [t.demandeur_id, t.technicien_id].includes(utilisateur.id)),
    erreur: pannes.erreur || tickets.erreur,
  }
}

// Volet du header, refermé par Échap, un clic à l'extérieur ou un changement de page.
function useVolet() {
  const [ouvert, setOuvert] = useState(false)
  const volet = useRef(null)
  const lieu = useLocation()

  useEffect(() => setOuvert(false), [lieu])
  useEffect(() => {
    if (!ouvert) return undefined
    const surClic = (e) => !volet.current.contains(e.target) && setOuvert(false)
    const surTouche = (e) => {
      if (e.key !== 'Escape') return
      setOuvert(false)
      volet.current.querySelector('button').focus()
    }
    document.addEventListener('mousedown', surClic)
    document.addEventListener('keydown', surTouche)
    return () => {
      document.removeEventListener('mousedown', surClic)
      document.removeEventListener('keydown', surTouche)
    }
  }, [ouvert])

  return { ouvert, volet, basculer: () => setOuvert((o) => !o) }
}

function Alertes({ incidents, retards, erreur }) {
  const { ouvert, volet, basculer } = useVolet()
  const total = incidents.length + retards.length
  return (
    <div className="volet" ref={volet}>
      <button type="button" className="discret icone-seule" aria-expanded={ouvert}
        aria-label={`Alertes : ${total}`} onClick={basculer}>
        <Icone nom="cloche" />
        {total > 0 && <b>{total}</b>}
      </button>
      {ouvert && (
        <div>
          <h2>Alertes</h2>
          {erreur && <Vide titre="Alertes indisponibles">{erreur}</Vide>}
          {!erreur && total === 0 && <Vide titre="Rien à signaler">Aucune panne ni aucun retard.</Vide>}
          {retards.length > 0 && <h3>Vos tickets en retard</h3>}
          <ul className="liste">
            {retards.map((t) => (
              <li key={t.id}>
                <div>
                  < Link to={`/tickets?ticket=${t.numero}`}>{t.titre}</Link>
                  <small>{t.numero}</small>
                </div>
                <Echeance ticket={t} />
              </li>
            ))}
          </ul>
          {incidents.length > 0 && <h3>Pannes en cours sur votre site</h3>}
          <ul className="liste">
            {incidents.map((i) => (
              <li key={i.id}>
                <div>
                  < Link to="/tickets?onglet=incidents">{i.titre}</Link>
                  <small>{i.numero}, {i.service}</small>
                </div>
                <Etiquette code={i.gravite} />
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

function Compte({ utilisateur, surDeconnexion }) {
  const { ouvert, volet, basculer } = useVolet()
  const { prenom, nom, role } = utilisateur
  return (
    <div className="volet" ref={volet}>
      <button type="button" className="discret profil" aria-expanded={ouvert}
        aria-label={`Compte de ${prenom} ${nom}`} onClick={basculer}>
        <span className="initiales">{prenom[0]}{nom[0]}</span>
        <span>{prenom} {nom}<small>{ROLES[role]}</small></span>
        <Icone nom="bas" />
      </button>
      {ouvert && (
        <div className="compte">
          <strong>{prenom} {nom}</strong>
          <small>{ROLES[role]}</small>
          <button type="button" className="secondaire" onClick={surDeconnexion}>Se déconnecter</button>
        </div>
      )}
    </div>
  )
}

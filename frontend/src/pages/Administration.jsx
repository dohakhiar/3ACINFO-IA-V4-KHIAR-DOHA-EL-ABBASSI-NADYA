import { useState } from 'react'
import { appeler } from '../api.js'
import {
  Champ, choixLibelles, choixNoms, Etat, Etiquette, Message, Panneau, Segments, TitrePage, TYPES_EQUIPEMENT,
  useDonnees, usePages,
} from '../commun.jsx'
import '../styles/administration.css'

const ROLES = { utilisateur: 'Utilisateur', technicien: 'Technicien', administrateur: 'Administrateur' }
const CRITICITES = { 1: 'Faible', 2: 'Moyenne', 3: 'Forte' }
const SYSTEMES = ['Windows 11', 'macOS', 'Ubuntu 24.04', 'Android']
const NOMBRES = ['site_id', 'utilisateur_id', 'criticite']

// Chaque rubrique décrit son adresse, son tableau et son formulaire.
// Un champ « creation » n'est demandé qu'à l'ajout. Un champ facultatif vide est envoyé à null.
const RUBRIQUES = {
  comptes: {
    libelle: 'Comptes', ajout: 'Ajouter un compte', chemin: '/utilisateurs', cle: 'id',
    nom: (c) => `${c.prenom} ${c.nom}`,
    colonnes: [
      ['Nom', (c) => <><strong>{c.prenom} {c.nom}</strong><small>{c.email}</small></>],
      ['Rôle', (c) => ROLES[c.role]],
      ['Site', (c) => c.site],
      ['Accès', (c) => <span className={`etiquette ${c.actif ? 'bon' : ''}`}>{c.actif ? 'Actif' : 'Désactivé'}</span>],
    ],
    vide: { prenom: '', nom: '', email: '', mot_de_passe: '', role: 'utilisateur', site_id: '', actif: 'true' },
    champs: ({ sites }, nouveau) => [
      ['prenom', 'Prénom', { required: true, maxLength: 80 }],
      ['nom', 'Nom', { required: true, maxLength: 80 }],
      ['email', 'Adresse', { required: true, type: 'email' }],
      ['mot_de_passe', nouveau ? 'Mot de passe provisoire' : 'Nouveau mot de passe, si besoin',
        { required: nouveau, type: 'password', minLength: 8, autoComplete: 'new-password' }],
      ['role', 'Rôle', { choix: Object.entries(ROLES) }],
      ['site_id', 'Site', { required: true, choix: [['', 'Choisir…'], ...choixNoms(sites)] }],
      ...(nouveau ? [] : [['actif', 'Accès', { choix: [['true', 'Actif'], ['false', 'Désactivé']] }]]),
    ],
  },
  parc: {
    libelle: 'Parc', ajout: 'Ajouter un équipement', chemin: '/equipements', cle: 'code',
    nom: (e) => e.code,
    colonnes: [
      ['Équipement', (e) => <><strong>{e.modele}</strong><small>{e.code}, {TYPES_EQUIPEMENT[e.type]}</small></>],
      ['Attribué à', (e) => e.utilisateur ?? 'Partagé'],
      ['Site', (e) => e.site],
      ['État', (e) => <Etiquette code={e.etat} />],
    ],
    vide: { code: '', type: 'ordinateur', modele: '', systeme: '', adresse_ip: '', emplacement: '', etat: 'en_service', site_id: '', utilisateur_id: '' },
    facultatifs: ['systeme', 'adresse_ip', 'emplacement', 'utilisateur_id'],
    champs: ({ sites, comptes }, nouveau) => [
      ...(nouveau ? [
        ['code', 'Code, par exemple PC-031', { required: true, pattern: '[A-Za-z]+-[0-9]{3,}' }],
        ['type', 'Type', { choix: Object.entries(TYPES_EQUIPEMENT) }],
      ] : []),
      ['modele', 'Modèle', { required: true, maxLength: 150 }],
      ['systeme', 'Système', { choix: [['', 'Aucun'], ...SYSTEMES.map((s) => [s, s])] }],
      ['adresse_ip', 'Adresse IP (fictive)', {}],
      ['emplacement', 'Emplacement', {}],
      ['etat', 'État', { choix: choixLibelles('en_service', 'en_maintenance', 'en_panne') }],
      ['site_id', 'Site', { required: true, choix: [['', 'Choisir…'], ...choixNoms(sites)] }],
      ['utilisateur_id', 'Attribué à', { choix: [['', 'Partagé'], ...comptes.map((c) => [c.id, `${c.prenom} ${c.nom}`])] }],
    ],
  },
  services: {
    libelle: 'Services', ajout: 'Ajouter un service', chemin: '/services', cle: 'id',
    nom: (s) => s.nom,
    colonnes: [
      ['Service', (s) => <strong>{s.nom}</strong>],
      ['Criticité', (s) => CRITICITES[s.criticite]],
    ],
    vide: { nom: '', criticite: '2' },
    champs: () => [
      ['nom', 'Nom', { required: true, maxLength: 150 }],
      ['criticite', 'Criticité, utilisée pour la priorité', { choix: Object.entries(CRITICITES) }],
    ],
  },
}

// Comptes, parc et services : écran réservé à l'administrateur
export default function Administration() {
  const [choix, setChoix] = useState('comptes')
  return (
    <>
      <TitrePage titre="Administration" resume="Les comptes, le parc et les services utilisés par toute l’application." />
      <Segments libelle="Gérer" choix={Object.entries(RUBRIQUES).map(([cle, r]) => [cle, r.libelle])}
        value={choix} onChange={setChoix} />
      <Rubrique key={choix} rubrique={RUBRIQUES[choix]} />
    </>
  )
}

function Rubrique({ rubrique }) {
  const { donnees, erreur, chargement, recharger } = useDonnees(rubrique.chemin)
  const referentiels = useDonnees('/referentiels')
  const comptes = useDonnees('/utilisateurs')
  const [recherche, setRecherche] = useState('')
  const [edition, setEdition] = useState(null) // null : fermé, {} : ajout, sinon l'élément à modifier
  const [succes, setSucces] = useState('')

  const mots = recherche.trim().toLowerCase()
  const trouves = donnees?.filter((e) => Object.values(e).join(' ').toLowerCase().includes(mots))
  const { visibles, pagination } = usePages(trouves, recherche)

  function ouvrir(element) {
    setSucces('')
    setEdition(element)
    window.scrollTo(0, 0)
  }

  function terminer(message) {
    setSucces(message)
    setEdition(null)
    recharger()
  }

  return (
    <div className="administration">
      {succes && <Message ton="succes">{succes}</Message>}
      <Etat erreur={erreur || referentiels.erreur || comptes.erreur} />
      {edition && referentiels.donnees && comptes.donnees && (
        <Formulaire key={edition[rubrique.cle] ?? 'nouveau'} rubrique={rubrique} element={edition}
          listes={{ sites: referentiels.donnees.sites, comptes: comptes.donnees }}
          onFermer={() => setEdition(null)} onFait={terminer} />
      )}
      <Panneau titre={rubrique.libelle} nombre={trouves?.length}
        actions={<button type="button" onClick={() => ouvrir({})}>{rubrique.ajout}</button>}>
        <div className="filtres">
          <Champ libelle="Rechercher" type="search" value={recherche} onChange={setRecherche} />
        </div>
        <Etat chargement={chargement && !donnees} />
        {visibles.length > 0 && (
          <div className="tableau">
            <table>
              <thead>
                <tr>
                  {rubrique.colonnes.map(([titre]) => <th key={titre}>{titre}</th>)}
                  <th className="serre"><span className="masque">Action</span></th>
                </tr>
              </thead>
              <tbody>
                {visibles.map((element) => (
                  <tr key={element[rubrique.cle]}>
                    {rubrique.colonnes.map(([titre, afficher], rang) => (
                      <td key={titre} className={rang ? '' : 'principal'}>{afficher(element)}</td>
                    ))}
                    <td className="serre">
                      <button type="button" className="secondaire" onClick={() => ouvrir(element)}
                        aria-label={`Modifier ${rubrique.nom(element)}`}>Modifier</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {pagination}
      </Panneau>
    </div>
  )
}

function Formulaire({ rubrique, element, listes, onFermer, onFait }) {
  const nouveau = element[rubrique.cle] === undefined
  const champs = rubrique.champs(listes, nouveau)
  const [valeurs, setValeurs] = useState(() => Object.fromEntries(
    champs.map(([nom]) => [nom, String(element[nom] ?? rubrique.vide[nom])]),
  ))
  const [envoi, setEnvoi] = useState(false)
  const [refus, setRefus] = useState('')

  // Remet chaque valeur au type attendu par l'API.
  function preparer() {
    const corps = {}
    for (const [nom, valeur] of Object.entries(valeurs)) {
      if (nom === 'mot_de_passe' && !valeur) continue
      if (valeur === '' && rubrique.facultatifs?.includes(nom)) corps[nom] = null
      else if (NOMBRES.includes(nom)) corps[nom] = Number(valeur)
      else corps[nom] = nom === 'actif' ? valeur === 'true' : valeur
    }
    return corps
  }

  async function enregistrer(evenement) {
    evenement.preventDefault()
    setRefus('')
    setEnvoi(true)
    try {
      const adresse = nouveau ? rubrique.chemin : `${rubrique.chemin}/${element[rubrique.cle]}`
      const resultat = await appeler(adresse, { method: nouveau ? 'POST' : 'PATCH', corps: preparer() })
      onFait(`${rubrique.nom(resultat)} : ${nouveau ? 'ajout enregistré' : 'modification enregistrée'}.`)
    } catch (e) {
      setRefus(e.message)
      setEnvoi(false)
    }
  }

  return (
    <Panneau titre={nouveau ? rubrique.ajout : `Modifier ${rubrique.nom(element)}`}>
      {refus && <Message ton="erreur">{refus}</Message>}
      <form className="formulaire" onSubmit={enregistrer}>
        <div className="grille">
          {champs.map(([nom, libelle, options]) => (
            <Champ key={nom} libelle={libelle} {...options} value={valeurs[nom]}
              onChange={(valeur) => setValeurs((v) => ({ ...v, [nom]: valeur }))} />
          ))}
        </div>
        <div className="actions">
          <button type="submit" disabled={envoi}>{envoi ? 'Enregistrement…' : 'Enregistrer'}</button>
          <button type="button" className="secondaire" onClick={onFermer}>Annuler</button>
        </div>
      </form>
    </Panneau>
  )
}

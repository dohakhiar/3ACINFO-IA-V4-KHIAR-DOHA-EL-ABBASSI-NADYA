import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { appeler } from '../api.js'
import { Etat, Etiquette, formaterDate, Panneau, TitrePage, TYPES_EQUIPEMENT, Vide } from '../commun.jsx'
import Icone from '../composants/Icone.jsx'
import TableTickets from '../composants/TableTickets.jsx'
import '../styles/tableau-de-bord.css'

const FERMES = ['resolu', 'cloture']

export default function TableauDeBord({ utilisateur }) {
  const [donnees, setDonnees] = useState(null)
  const [erreur, setErreur] = useState('')
  const [chargement, setChargement] = useState(true)

  const charger = useCallback(async () => {
    setErreur('')
    setChargement(true)
    try {
      const [equipements, services, tickets, incidents] = await Promise.all([
        appeler('/equipements'),
        appeler('/services'),
        appeler('/tickets'),
        appeler(`/incidents?statut=en_cours&site_id=${utilisateur.site_id}`),
      ])
      // Le support reçoit tout le parc et tous les tickets : on garde ce qui le concerne.
      setDonnees({
        personnels: equipements.filter((e) => e.utilisateur_id === utilisateur.id),
        partages: equipements.filter((e) => e.utilisateur_id === null && e.site_id === utilisateur.site_id),
        services,
        tickets: tickets.filter((t) => !FERMES.includes(t.statut)
          && [t.demandeur_id, t.technicien_id].includes(utilisateur.id)),
        incidents,
      })
    } catch (e) {
      setErreur(e.message)
    } finally {
      setChargement(false)
    }
  }, [utilisateur])

  useEffect(() => {
    charger()
  }, [charger])

  return (
    <>
      <TitrePage titre={`Bonjour ${utilisateur.prenom}`} resume={donnees && resumer(donnees)}>
        <button type="button" className="secondaire" onClick={charger} disabled={chargement}>
          <Icone nom="actualiser" />{chargement ? 'Chargement…' : 'Actualiser'}
        </button>
      </TitrePage>
      <Etat chargement={chargement && !donnees} erreur={erreur} />
      {donnees && <Contenu {...donnees} utilisateur={utilisateur} />}
    </>
  )
}

const accorder = (nombre, un, plusieurs) => `${nombre} ${nombre > 1 ? plusieurs : un}`

// La phrase sous le titre dit d'abord ce qui demande une action.
function resumer({ tickets, incidents }) {
  const retards = tickets.filter((t) => t.en_retard).length
  const points = []
  if (retards) points.push(accorder(retards, 'ticket en retard', 'tickets en retard'))
  if (incidents.length) points.push(accorder(incidents.length, 'incident touche votre site', 'incidents touchent votre site'))
  return points.length ? `${points.join(' et ')}.` : 'Aucun retard ni incident sur votre site.'
}

function Contenu({ personnels, partages, services, tickets, incidents, utilisateur }) {
  const retards = tickets.filter((t) => t.en_retard).length
  const perturbes = services.filter((s) => s.etat !== 'operationnel')
  const equipements = [...personnels, ...partages]
  const indisponibles = equipements.filter((e) => e.etat !== 'en_service').length
  // Les services perturbés passent en tête de liste.
  const tries = [...perturbes, ...services.filter((s) => s.etat === 'operationnel')]

  // Un ticket à traiter s'ouvre dans l'espace technicien, les autres dans la page des tickets.
  const adresse = (t) => `${t.technicien_id === utilisateur.id ? '/technicien' : '/tickets'}?ticket=${t.numero}`

  return (
    <>
      <div className="indicateurs">
        <Indicateur vers="/tickets" nom="Tickets ouverts" valeur={tickets.length}
          detail={retards ? `dont ${retards} en retard` : 'aucun en retard'} alerte={retards > 0} />
        <Indicateur vers="/tickets?onglet=incidents" nom="Incidents en cours" valeur={incidents.length}
          detail="sur votre site" alerte={incidents.length > 0} />
        <Indicateur nom="Services perturbés" valeur={perturbes.length}
          detail={`sur ${services.length} services`} alerte={perturbes.length > 0} />
        <Indicateur vers="/tickets?onglet=parc" nom="Équipements indisponibles" valeur={indisponibles}
          detail={`sur ${equipements.length} à votre disposition`} alerte={indisponibles > 0} />
      </div>

      <div className="accueil">
        <div>
          <Panneau titre="Tickets ouverts" nombre={tickets.length} actions={< Link to="/tickets">Voir tous les tickets</Link>}>
            {tickets.length > 0
              ? <TableTickets groupes={[['', tickets]]} adresse={adresse} />
              : <Vide titre="Aucun ticket ouvert">Vos demandes en cours apparaîtront ici.</Vide>}
          </Panneau>
          <Panneau titre="Incidents en cours" nombre={incidents.length}
            actions={< Link to="/tickets?onglet=incidents">Voir l’historique</Link>}>
            {incidents.length === 0 && <Vide titre="Aucun incident sur votre site" />}
            <ul className="liste">
              {incidents.map((i) => (
                <li key={i.id}>
                  <div>
                    <strong>{i.titre}</strong>
                    <small>{i.numero} · {i.service} · {i.site} · depuis le {formaterDate(i.date_debut)}</small>
                  </div>
                  <Etiquette code={i.gravite} />
                </li>
              ))}
            </ul>
          </Panneau>
          <Panneau titre="Équipements" nombre={equipements.length} actions={< Link to="/tickets?onglet=parc">Voir les fiches</Link>}>
            <div className="grille">
              <div>
                <h3>Les miens</h3>
                <Equipements elements={personnels} vide="Aucun équipement attribué" />
              </div>
              <div>
                <h3>Partagés sur mon site</h3>
                <Equipements elements={partages} vide="Aucun équipement partagé" />
              </div>
            </div>
          </Panneau>
        </div>
        <Panneau titre="État des services">
          {services.length === 0 && <Vide titre="Aucun service enregistré" />}
          <ul className="liste dense">
            {tries.map((s) => <li key={s.id}><span>{s.nom}</span><Etiquette code={s.etat} /></li>)}
          </ul>
        </Panneau>
      </div>
    </>
  )
}

function Indicateur({ vers, nom, valeur, detail, alerte }) {
  const contenu = (
    <>
      <span>{nom}</span>
      <strong>{valeur}</strong>
      <small className={alerte ? 'alerte' : ''}>{detail}</small>
    </>
  )
  return vers ? < Link to={vers}>{contenu}</Link> : <div>{contenu}</div>
}

function Equipements({ elements, vide }) {
  if (elements.length === 0) return <Vide titre={vide} />
  return (
    <ul className="liste dense">
      {elements.map((e) => (
        <li key={e.id}>
          <div>
            <strong>{e.modele}</strong>
            <small>{[e.code, TYPES_EQUIPEMENT[e.type], e.systeme, e.emplacement].filter(Boolean).join(' · ')}</small>
          </div>
          <Etiquette code={e.etat} />
        </li>
      ))}
    </ul>
  )
}

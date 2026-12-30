import { useCallback, useEffect, useState } from 'react'
import { NavLink } from 'react-router-dom'
import { appeler } from '../api.js'
import { Etiquette, formaterDate, TYPES_EQUIPEMENT } from '../commun.jsx'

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
      <div className="titre-page">
        <h1>Bonjour {utilisateur.prenom}</h1>
        <button type="button" className="secondaire" onClick={charger} disabled={chargement}>
          {chargement ? 'Chargement…' : 'Actualiser'}
        </button>
      </div>
      {erreur && <p className="erreur" role="alert">{erreur}</p>}
      {donnees && (
        <div className="grille">
          <Bloc titre="Incidents en cours" vide="Aucun incident sur votre site." elements={donnees.incidents}>
            {(i) => (
              <li key={i.id}>
                <div>
                  <strong>{i.titre}</strong>
                  <small>{i.numero}, {i.service}, {i.site}, depuis le {formaterDate(i.date_debut)}</small>
                </div>
                <Etiquette code={i.gravite} />
              </li>
            )}
          </Bloc>
          <Bloc titre="Tickets ouverts" vide="Aucun ticket ouvert." elements={donnees.tickets}
            pied={<NavLink to="/tickets">Voir tous les tickets</NavLink>}>
            {(t) => (
              <li key={t.id}>
                <div>
                  <strong>{t.titre}</strong>
                  <small>
                    {t.numero}, priorité {t.priorite_libelle.toLowerCase()}, échéance le {formaterDate(t.date_echeance)}
                    {t.en_retard && <span className="erreur"> (en retard)</span>}
                  </small>
                </div>
                <Etiquette code={t.statut} />
              </li>
            )}
          </Bloc>
          <Bloc titre="Mes équipements" vide="Aucun équipement attribué." elements={donnees.personnels}>
            {ligneEquipement}
          </Bloc>
          <Bloc titre="État des services" vide="Aucun service enregistré." elements={donnees.services}>
            {(s) => (
              <li key={s.id}>
                <span>{s.nom}</span>
                <Etiquette code={s.etat} />
              </li>
            )}
          </Bloc>
          <Bloc titre="Équipements partagés de mon site" vide="Aucun équipement partagé." elements={donnees.partages}>
            {ligneEquipement}
          </Bloc>
        </div>
      )}
    </>
  )
}

function ligneEquipement(e) {
  const details = [e.code, TYPES_EQUIPEMENT[e.type], e.systeme, e.emplacement]
  return (
    <li key={e.id}>
      <div>
        <strong>{e.modele}</strong>
        <small>{details.filter(Boolean).join(', ')}</small>
      </div>
      <Etiquette code={e.etat} />
    </li>
  )
}

function Bloc({ titre, vide, elements, pied, children }) {
  return (
    <section className="carte">
      <h2>{titre} ({elements.length})</h2>
      {elements.length ? <ul className="liste">{elements.map(children)}</ul> : <p>{vide}</p>}
      {pied}
    </section>
  )
}
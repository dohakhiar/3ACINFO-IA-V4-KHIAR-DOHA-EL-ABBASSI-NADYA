import { useState } from 'react'
import { appeler } from '../api.js'
import { avecFiltres, Champ, choixNoms, Etat, useDonnees } from '../commun.jsx'

const CHOISIR = ['', 'Choisir…']
const IMPACTS = [[1, 'Une personne'], [2, 'Une équipe'], [3, 'Tout un site']]
const URGENCES = [[1, 'Peut attendre'], [2, 'Gêne le travail'], [3, 'Bloque le travail']]
const VIDE = {
  titre: '', description: '', essais: '', categorie: '', service: '', equipement: '', impact: 1, urgence: 1,
}

// Création d'un ticket, avec estimation de la priorité et rattachement à une panne déjà déclarée.
export default function NouveauTicket({ utilisateur, listes, onCree, onAnnuler }) {
  const [saisie, setSaisie] = useState(VIDE)
  const [panne, setPanne] = useState('')
  const [refus, setRefus] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const { service, impact, urgence } = saisie

  const equipements = useDonnees('/equipements')
  const priorite = useDonnees(service && avecFiltres('/priorite', { service_id: service, impact, urgence }))
  const pannes = useDonnees(service && avecFiltres('/incidents', {
    statut: 'en_cours', service_id: service, site_id: utilisateur.site_id,
  }))

  const champ = (nom) => ({
    value: saisie[nom],
    onChange: (valeur) => setSaisie((s) => ({ ...s, [nom]: valeur })),
  })

  function choisirService(valeur) {
    setSaisie((s) => ({ ...s, service: valeur }))
    setPanne('')
  }

  async function creer(evenement) {
    evenement.preventDefault()
    setRefus('')
    setEnvoi(true)
    try {
      const ticket = await appeler('/tickets', {
        method: 'POST',
        corps: {
          titre: saisie.titre,
          description: saisie.description,
          essais_realises: saisie.essais.trim() || null,
          categorie_id: Number(saisie.categorie),
          service_id: Number(service),
          equipement: saisie.equipement || null,
          incident: panne === 'autre' ? null : panne || null,
          ignorer_incident: panne === 'autre',
          impact: Number(impact),
          urgence: Number(urgence),
        },
      })
      onCree(ticket.numero)
    } catch (e) {
      setRefus(e.message)
      setEnvoi(false)
    }
  }

  return (
    <form className="carte formulaire" onSubmit={creer}>
      <h2>Nouveau ticket</h2>
      <Champ libelle="Titre" required minLength={3} maxLength={150} {...champ('titre')} />
      <Champ libelle="Description du problème" multiligne rows={4} maxLength={4000} required {...champ('description')} />
      <Champ libelle="Essais déjà réalisés (facultatif)" multiligne rows={2} maxLength={4000} {...champ('essais')} />
      <div className="filtres">
        <Champ libelle="Catégorie" required choix={[CHOISIR, ...choixNoms(listes.categories)]} {...champ('categorie')} />
        <Champ libelle="Service concerné" required choix={[CHOISIR, ...choixNoms(listes.services)]}
          value={service} onChange={choisirService} />
        <Champ libelle="Équipement (facultatif)" {...champ('equipement')}
          choix={[['', 'Aucun'], ...(equipements.donnees ?? []).map((e) => [e.code, `${e.code}, ${e.modele}`])]} />
        <Champ libelle="Personnes touchées" choix={IMPACTS} {...champ('impact')} />
        <Champ libelle="Urgence" choix={URGENCES} {...champ('urgence')} />
      </div>
      <Etat erreur={equipements.erreur || priorite.erreur || pannes.erreur} />
      {pannes.donnees?.length > 0 && (
        <Champ libelle="Une panne est déjà déclarée pour ce service. Est-ce votre problème ?" required
          value={panne} onChange={setPanne}
          choix={[CHOISIR, ...pannes.donnees.map((p) => [p.numero, `Oui, ${p.numero} : ${p.titre}`]),
            ['autre', 'Non, c’est un autre problème']]} />
      )}
      {priorite.donnees && (
        <p role="status">
          Priorité estimée : <strong>{priorite.donnees.libelle} ({priorite.donnees.priorite})</strong>,
          résolution visée sous {priorite.donnees.delai_heures} heures.
        </p>
      )}
      {refus && <p className="erreur" role="alert">{refus}</p>}
      <div className="actions">
        <button type="submit" disabled={envoi || pannes.chargement}>{envoi ? 'Création…' : 'Créer le ticket'}</button>
        <button type="button" className="secondaire" onClick={onAnnuler}>Annuler</button>
      </div>
    </form>
  )
}
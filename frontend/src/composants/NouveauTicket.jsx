import { useState } from 'react'
import { appeler } from '../api.js'
import {
  avecFiltres, Champ, choixNoms, Etat, Message, Priorite, Segments, TitrePage, useDonnees,
} from '../commun.jsx'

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
    <>
      <TitrePage titre="Nouveau ticket" resume="Plus la description est précise, plus la prise en charge est rapide." />
      <form className="creation" onSubmit={creer}>
        <div>
          <section className="carte formulaire">
            <h2>Le problème</h2>
            <Champ libelle="Titre" required minLength={3} maxLength={150}
              placeholder="Exemple : le VPN ne se connecte plus" {...champ('titre')} />
            <Champ libelle="Description du problème" multiligne rows={4} maxLength={4000} required
              placeholder="Ce que vous observez, depuis quand, et le message d’erreur affiché" {...champ('description')} />
            <Champ libelle="Essais déjà réalisés (facultatif)" multiligne rows={2} maxLength={4000} {...champ('essais')} />
          </section>
          <section className="carte formulaire">
            <h2>Ce qui est touché</h2>
            <div className="colonnes">
              <Champ libelle="Catégorie" required choix={[CHOISIR, ...choixNoms(listes.categories)]} {...champ('categorie')} />
              <Champ libelle="Service concerné" required choix={[CHOISIR, ...choixNoms(listes.services)]}
                value={service} onChange={choisirService} />
              <Champ libelle="Équipement (facultatif)" {...champ('equipement')}
                choix={[['', 'Aucun'], ...(equipements.donnees ?? []).map((e) => [e.code, `${e.code}, ${e.modele}`])]} />
            </div>
            <Segments libelle="Personnes touchées" choix={IMPACTS} {...champ('impact')} />
            <Segments libelle="Urgence" choix={URGENCES} {...champ('urgence')} />
            <Etat erreur={equipements.erreur || priorite.erreur || pannes.erreur} />
            {pannes.donnees?.length > 0 && (
              <div className="panne-declaree">
                <Message ton="attention">Une panne est déjà déclarée pour ce service sur votre site.</Message>
                <Champ libelle="Est-ce votre problème ?" required value={panne} onChange={setPanne}
                  choix={[CHOISIR, ...pannes.donnees.map((p) => [p.numero, `Oui, ${p.numero} : ${p.titre}`]),
                    ['autre', 'Non, c’est un autre problème']]} />
              </div>
            )}
          </section>
        </div>
        <aside className="carte">
          <h2>Priorité estimée</h2>
          <div role="status">
            {priorite.donnees ? (
              <>
                <Priorite code={priorite.donnees.priorite} libelle={priorite.donnees.libelle} />
                <p>Résolution visée sous {priorite.donnees.delai_heures} heures.</p>
              </>
            ) : <p>Choisissez le service concerné pour connaître la priorité et le délai.</p>}
          </div>
          {refus && <Message ton="erreur">{refus}</Message>}
          <button type="submit" disabled={envoi || pannes.chargement}>{envoi ? 'Création…' : 'Créer le ticket'}</button>
          <button type="button" className="secondaire" onClick={onAnnuler}>Annuler</button>
        </aside>
      </form>
    </>
  )
}

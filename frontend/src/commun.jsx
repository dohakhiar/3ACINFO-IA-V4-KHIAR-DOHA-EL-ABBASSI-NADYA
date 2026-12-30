// Libellés, dates et étiquettes partagés par les écrans.
const LIBELLES = {
  // Équipements
  en_service: ['En service', 'bon'],
  en_maintenance: ['En maintenance', 'moyen'],
  en_panne: ['En panne', 'mauvais'],
  // Services et incidents
  operationnel: ['Opérationnel', 'bon'],
  degrade: ['Dégradé', 'moyen'],
  panne: ['Panne', 'mauvais'],
  // Tickets
  ouvert: ['Ouvert', 'moyen'],
  en_cours: ['En cours', 'moyen'],
  rouvert: ['Rouvert', 'moyen'],
  resolu: ['Résolu', 'bon'],
  cloture: ['Clôturé', 'neutre'],
}

export const TYPES_EQUIPEMENT = {
  ordinateur: 'Ordinateur',
  telephone: 'Téléphone',
  imprimante: 'Imprimante',
  borne_wifi: 'Borne Wi-Fi',
  serveur: 'Serveur',
}

export function Etiquette({ code }) {
  const [libelle, ton] = LIBELLES[code] ?? [code, 'neutre']
  return <span className={`etiquette ${ton}`}>{libelle}</span>
}

// La base enregistre les dates en UTC : on les affiche à l'heure locale.
export function formaterDate(date) {
  if (!date) return ''
  return new Date(`${date.replace(' ', 'T')}Z`).toLocaleString('fr-FR', {
    dateStyle: 'short',
    timeStyle: 'short',
  })
}
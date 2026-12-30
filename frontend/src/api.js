// Toutes les pages passent par cette fonction pour appeler le backend.
// Exemple : appeler('/tickets', { method: 'POST', corps: { titre: '...' } })
export async function appeler(chemin, { method = 'GET', corps } = {}) {
  const jeton = localStorage.getItem('jeton')
  let reponse
  try {
    reponse = await fetch(`/api${chemin}`, {
      method,
      headers: {
        ...(corps && { 'Content-Type': 'application/json' }),
        ...(jeton && { Authorization: `Bearer ${jeton}` }),
      },
      body: corps && JSON.stringify(corps),
    })
  } catch {
    throw new Error('Le serveur ne répond pas.')
  }
  const donnees = await reponse.json().catch(() => null)
  if (!reponse.ok) {
    // Jeton refusé : App.jsx écoute ce signal et affiche la page de connexion.
    if (reponse.status === 401 && jeton) {
      localStorage.removeItem('jeton')
      window.dispatchEvent(new Event('session-expiree'))
    }
    const detail = donnees?.detail
    throw new Error(typeof detail === 'string' ? detail : 'Le serveur a rencontré un problème ou n’est pas démarré.')
  }
  return donnees
}
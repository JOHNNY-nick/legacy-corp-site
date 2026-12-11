// Page de paiement SIMULÉE (démonstration) : appelle /api/simulateur, puis renvoie vers la page
// de succès (paiement simulé) ou vers la boutique (échec simulé), comme un prestataire.
const params = new URLSearchParams(location.search);
const session = params.get('session');

async function go(outcome) {
  const msg = document.getElementById('message');
  msg.textContent = '';
  const res = await fetch('/api/simulateur', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session, outcome, email: document.getElementById('email').value }),
  });
  const data = await res.json();
  if (!res.ok) {
    msg.textContent = data.error?.message || 'Erreur';
    return;
  }
  if (outcome === 'paid') {
    const back = new URLSearchParams({ commande: params.get('commande') || '', secret: params.get('secret') || '' });
    location.href = `/boutique/succes/?${back}`;
  } else {
    location.href = '/boutique/';
  }
}

document.getElementById('payer').addEventListener('click', () => go('paid'));
document.getElementById('refuser').addEventListener('click', () => go('failed'));

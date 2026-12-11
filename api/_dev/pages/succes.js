// Lit commande + secret, efface l'URL, interroge /api/order jusqu'au paiement confirmé.
const params = new URLSearchParams(location.search);
const body = JSON.stringify({ order_id: params.get('commande'), secret: params.get('secret') });
history.replaceState(null, '', location.pathname);
const etat = document.getElementById('etat');
const el = (tag, text) => {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
};
const STATUS = {
  failed: 'Le paiement a échoué.',
  expired: 'La session de paiement a expiré.',
  refunded: 'Commande remboursée : licences révoquées.',
  disputed: 'Paiement contesté auprès de la banque : licences révoquées.',
};

for (let i = 0; i < 30; i++) {
  const res = await fetch('/api/order', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body });
  const data = await res.json();
  if (res.status === 202) {
    await new Promise((r) => setTimeout(r, 2000));
    continue;
  }
  if (!res.ok) {
    etat.textContent = data.error?.message || 'Commande introuvable.';
    break;
  }
  if (data.status !== 'paid') {
    etat.textContent = STATUS[data.status] || 'Commande non payée.';
    break;
  }
  etat.textContent = `Paiement confirmé. Licences envoyées aussi à ${data.email}.`;
  const box = document.getElementById('licences');
  for (const l of data.licences) {
    const card = el('div');
    card.className = 'licence';
    card.append(el('h2', `${l.product_name} — ${l.seats} poste${l.seats > 1 ? 's' : ''}`), el('pre', l.licence));
    const copy = el('button', 'Copier');
    copy.type = 'button';
    copy.addEventListener('click', () => navigator.clipboard.writeText(l.licence));
    const dl = el('a', 'Télécharger le fichier .lic');
    dl.href = URL.createObjectURL(new Blob([`${l.licence}\n`], { type: 'text/plain' }));
    dl.download = `${l.product}-${l.licence_id}.lic`;
    card.append(copy, ' ', dl);
    box.append(card);
  }
  break;
}

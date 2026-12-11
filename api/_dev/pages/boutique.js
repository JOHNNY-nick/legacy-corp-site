// Panier en localStorage (aucun cookie) ; prix affichés depuis le catalogue, recalculés par le serveur.
const KEY = 'lc-panier';
const cat = await (await fetch('/_dev/catalogue.json')).json();
const fmt = (cents) => new Intl.NumberFormat('fr-FR', { style: 'currency', currency: cat.currency.toUpperCase() }).format(cents / 100);
const load = () => {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || [];
  } catch {
    return [];
  }
};
const save = (items) => localStorage.setItem(KEY, JSON.stringify(items));
const el = (tag, text) => {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
};
const REASONS = {
  open_source: 'Gratuit et open source (MIT) : aucune licence.',
  invitation: 'Sur invitation.',
  not_released: 'Pas encore disponible.',
};

function price(item) {
  const ed = cat.products[item.product]?.editions?.[item.edition];
  return ed ? ed.prices[String(item.seats)].amount * item.quantity : 0;
}

function render() {
  const fiches = document.getElementById('fiches');
  fiches.replaceChildren();
  for (const [id, prod] of Object.entries(cat.products)) {
    const box = el('div');
    box.className = 'fiche';
    box.append(el('h2', prod.name));
    if (!prod.sellable) {
      box.append(el('p', REASONS[prod.reason] || 'Non vendu.'));
      fiches.append(box);
      continue;
    }
    for (const [edId, ed] of Object.entries(prod.editions)) {
      for (const [seats, price] of Object.entries(ed.prices)) {
        const b = el('button', `${seats} poste${seats > 1 ? 's' : ''} — ${fmt(price.amount)}${(price.note || '').includes('[PROVISOIRE]') ? ' (Provisoire)' : ''}`);
        b.type = 'button';
        b.addEventListener('click', () => {
          const items = load();
          items.push({ product: id, edition: edId, seats: Number(seats), quantity: 1 });
          save(items);
          render();
        });
        box.append(b, ' ');
      }
    }
    fiches.append(box);
  }
  const panier = document.getElementById('panier');
  panier.replaceChildren();
  const items = load();
  items.forEach((it, i) => {
    const row = el('div', `${cat.products[it.product]?.name} — ${it.seats} poste(s) × ${it.quantity} = ${fmt(price(it))} `);
    row.className = 'ligne';
    const rm = el('button', 'Retirer');
    rm.type = 'button';
    rm.addEventListener('click', () => {
      items.splice(i, 1);
      save(items);
      render();
    });
    row.append(rm);
    panier.append(row);
  });
  document.getElementById('total').textContent = fmt(items.reduce((s, it) => s + price(it), 0));
}

document.getElementById('vider').addEventListener('click', () => {
  save([]);
  render();
});
document.getElementById('payer').addEventListener('click', async () => {
  const msg = document.getElementById('message');
  msg.textContent = '';
  const res = await fetch('/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items: load() }) });
  const data = await res.json();
  if (!res.ok) {
    msg.textContent = data.error?.message || 'Erreur';
    return;
  }
  save([]);
  location.href = data.url;
});
render();

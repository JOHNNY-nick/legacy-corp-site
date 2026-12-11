// Recalcul des prix côté serveur à partir du catalogue (spec § 6, § 8.2).
import catalogue from '../_data/catalogue.json' with { type: 'json' };
import { ApiError } from './http.mjs';

export { catalogue };

const MAX_LINES = 10;
const MAX_QUANTITY = 10;

/**
 * Transforme le panier du client en lignes tarifées par le serveur.
 * Tout champ de prix envoyé par le client est ignoré.
 */
export function priceCart(items, env, cat = catalogue) {
  if (!Array.isArray(items) || items.length === 0) throw new ApiError(400, 'invalid_request', 'Panier vide ou invalide.');
  if (items.length > MAX_LINES) throw new ApiError(400, 'cart_too_large', `Pas plus de ${MAX_LINES} lignes par commande.`);
  const lines = items.map((item, index) => {
    if (!item || typeof item !== 'object') throw new ApiError(400, 'invalid_request', 'Ligne de panier invalide.');
    const { product, edition, seats, quantity } = item;
    const prod = typeof product === 'string' && Object.hasOwn(cat.products, product) ? cat.products[product] : null;
    if (!prod) throw new ApiError(400, 'unknown_product', 'Produit inconnu.');
    if (!prod.sellable) throw new ApiError(400, 'not_for_sale', `${prod.name} n'est pas en vente.`);
    // Produit réservé à la démonstration (2026-12-03) : jamais vendu en vente réelle.
    if (env === 'production' && prod.demo_only === true) throw new ApiError(400, 'not_for_sale', `${prod.name} n'est pas en vente.`);
    const ed = typeof edition === 'string' && Object.hasOwn(prod.editions, edition) ? prod.editions[edition] : null;
    if (!ed) throw new ApiError(400, 'invalid_option', 'Édition inconnue.');
    if (!Number.isSafeInteger(seats) || !Object.hasOwn(ed.prices, String(seats))) throw new ApiError(400, 'invalid_option', 'Nombre de postes non proposé.');
    const price = ed.prices[String(seats)];
    // [PROVISOIRE] sur le prix ou sur l'édition, ou prix « indicatif » (démonstration) :
    // invendable en production (spec § 6.2).
    if (env === 'production' && (isProvisional(ed, String(seats)) || isIndicative(price))) throw new ApiError(400, 'not_for_sale', `${ed.name} n'est pas encore en vente à ce prix.`);
    if (!Number.isSafeInteger(quantity) || quantity < 1 || quantity > MAX_QUANTITY) throw new ApiError(400, 'cart_too_large', `Quantité entre 1 et ${MAX_QUANTITY}.`);
    const unitAmount = price?.amount;
    if (!Number.isSafeInteger(unitAmount) || unitAmount <= 0) throw new Error(`catalogue : montant invalide pour ${product}/${edition}/${seats}`);
    return {
      line_no: index + 1,
      product,
      edition,
      name: `${ed.name} — ${seats} ${seatLabel(ed, seats)}`,
      seats,
      quantity,
      unit_amount: unitAmount,
      licence_days: ed.licence_days,
    };
  });
  const total = lines.reduce((sum, l) => sum + l.unit_amount * l.quantity, 0);
  return { lines, currency: cat.currency, total };
}

/** Unité des postes affichée (« poste » par défaut ; « installation », « appareil »…). */
function seatLabel(ed, seats) {
  const [one, many] = Array.isArray(ed.seat_label) ? ed.seat_label : ['poste', 'postes'];
  return seats > 1 ? many : one;
}

export const MARKER = '[PROVISOIRE]';

/** Vrai si le prix (ou l'édition, hors autres prix) porte le marqueur [PROVISOIRE]. */
export function isProvisional(ed, seats) {
  const { prices, ...rest } = ed;
  return JSON.stringify(prices?.[seats] ?? null).includes(MARKER) || JSON.stringify(rest).includes(MARKER);
}

/** Note des prix de démonstration (décision du 2026-12-02) : affichés « Prix indicatif ». */
export const INDICATIVE = 'indicatif';

/** Vrai si le prix porte la note « indicatif » : vendable en démonstration seulement. */
export function isIndicative(price) {
  return typeof price?.note === 'string' && price.note.toLowerCase().includes(INDICATIVE);
}

export function productName(product) {
  return catalogue.products[product]?.name || product;
}

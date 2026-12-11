// Modèle de l'e-mail de licences (spec § 9) : texte + HTML simple,
// sans image distante, sans pixel ni lien de suivi.

export const DEMO_NOTICE = 'Mode démonstration : aucun paiement réel';

const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

const REVOCATION_REASONS = {
  refund: 'le paiement de cette commande a été remboursé',
  dispute: 'le paiement de cette commande a été contesté auprès de votre banque',
};

/**
 * E-mail de révocation (décision du 2026-12-01) : ton neutre, motif, marche à suivre en cas
 * d'erreur. Ne contient aucune clé de licence.
 * @param {{ mode: string, reason: 'refund'|'dispute', orderId: string, productNames: string[], contactUrl: string }} p
 */
export function revocationEmail({ mode, reason, orderId, productNames, contactUrl }) {
  const demo = mode === 'demonstration';
  const products = [...new Set(productNames)].join(', ');
  const why = REVOCATION_REASONS[reason];
  const subject = `${demo ? '[DÉMONSTRATION] ' : ''}Votre licence ${products} n'est plus active`;
  const steps = [
    `Si vous pensez qu'il s'agit d'une erreur, écrivez-nous par le formulaire de contact du site (${contactUrl}) en indiquant la référence de commande ${orderId}.`,
    'Nous vérifierons la situation et, le cas échéant, rétablirons votre licence.',
  ];
  const text = [
    demo ? `*** ${DEMO_NOTICE}. ***\n` : '',
    'Bonjour,',
    '',
    `Nous vous informons que la licence ${products} associée à la commande ${orderId} a été désactivée, car ${why}.`,
    'Les postes activés avec cette licence cesseront de fonctionner lors de leur prochaine vérification en ligne.',
    '',
    ...steps,
    '',
    'Legacy Corporation',
  ].join('\n');
  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>${escapeHtml(subject)}</title></head>
<body style="font-family:Arial,Helvetica,sans-serif;color:#111;max-width:640px;margin:0 auto;padding:24px">
${demo ? `<p style="border:2px solid #b45309;background:#fef3c7;padding:12px;font-weight:bold">${DEMO_NOTICE}.</p>` : ''}
<p>Bonjour,</p>
<p>Nous vous informons que la licence ${escapeHtml(products)} associée à la commande <strong>${escapeHtml(orderId)}</strong> a été désactivée, car ${escapeHtml(why)}.</p>
<p>Les postes activés avec cette licence cesseront de fonctionner lors de leur prochaine vérification en ligne.</p>
${steps.map((s) => `<p>${escapeHtml(s)}</p>`).join('\n')}
<p>Legacy Corporation</p>
</body></html>`;
  return { subject, text, html };
}

/** @param {{ mode: string, licences: Array<{licence:string, product_name:string, seats:number}> }} p */
export function licenceEmail({ mode, licences }) {
  const demo = mode === 'demonstration';
  const subject = `${demo ? '[DÉMONSTRATION] ' : ''}Votre licence ${licences[0]?.product_name || ''}`.trim();
  const steps = [
    'Collez la clé de licence ci-dessous dans le logiciel quand il vous la demande : le poste est activé.',
    "Pour changer d'ordinateur, libérez d'abord le poste depuis le logiciel.",
  ];
  const blocks = licences.map((l, i) => ({
    title: `Licence ${i + 1} : ${l.product_name}, ${l.seats} poste${l.seats > 1 ? 's' : ''}`,
    key: l.licence,
  }));
  const text = [
    demo ? `*** ${DEMO_NOTICE}. Ces licences ne fonctionnent pas dans une version publiée du logiciel. ***\n` : '',
    'Bonjour,',
    '',
    'Merci pour votre commande. Voici vos clés de licence.',
    '',
    ...blocks.flatMap((b) => [b.title, b.key, '']),
    'Pour activer :',
    ...steps.map((s, i) => `${i + 1}. ${s}`),
    '',
    'Conservez ce message : il contient vos clés.',
    '',
    'Legacy Corporation',
  ].join('\n');
  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>${escapeHtml(subject)}</title></head>
<body style="font-family:Arial,Helvetica,sans-serif;color:#111;max-width:640px;margin:0 auto;padding:24px">
${demo ? `<p style="border:2px solid #b45309;background:#fef3c7;padding:12px;font-weight:bold">${DEMO_NOTICE}. Ces licences ne fonctionnent pas dans une version publiée du logiciel.</p>` : ''}
<p>Bonjour,</p><p>Merci pour votre commande. Voici vos clés de licence.</p>
${blocks.map((b) => `<h2 style="font-size:16px">${escapeHtml(b.title)}</h2><pre style="white-space:pre-wrap;word-break:break-all;background:#f3f4f6;padding:12px;font-size:12px">${escapeHtml(b.key)}</pre>`).join('\n')}
<p><strong>Pour activer :</strong></p><ol>${steps.map((s) => `<li>${escapeHtml(s)}</li>`).join('')}</ol>
<p>Conservez ce message : il contient vos clés.</p><p>Legacy Corporation</p>
</body></html>`;
  return { subject, text, html };
}

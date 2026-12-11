// Choix du prestataire de paiement (spec § 10.1).
import { ConfigError } from '../config.mjs';
import { createStripe } from './stripe.mjs';
import { createSimulateur } from './simulateur.mjs';

export function paymentProvider(cfg) {
  // Démonstration en ligne : le simulateur et rien d'autre (aucun prestataire réel appelable).
  if (cfg.demoPublic && cfg.paymentProvider !== 'simulateur') throw new ConfigError('démonstration en ligne : simulateur seulement');
  switch (cfg.paymentProvider) {
    case 'stripe':
      return createStripe(cfg);
    case 'simulateur':
      return createSimulateur(cfg);
    default:
      throw new ConfigError(`prestataire de paiement inconnu : ${cfg.paymentProvider}`);
  }
}

// Schéma de la base (docs/07-systeme-licences.md § 11), en module JavaScript : aucun accès
// au système de fichiers (compatible Cloudflare Workers). Source unique du schéma.
export const SCHEMA = `
-- Schéma de la base (docs/07-systeme-licences.md § 11).
-- Les hachés et HMAC sont stockés en hexadécimal (text) : même type avec Neon et PGlite.
CREATE TABLE IF NOT EXISTS orders (
  id                   text PRIMARY KEY,
  env                  text NOT NULL CHECK (env IN ('test','production')),
  status               text NOT NULL,
  status_reason        text,
  provider             text NOT NULL,
  provider_ref         text UNIQUE,
  provider_payment_ref text,
  email                text,
  currency             text NOT NULL,
  amount_total         integer NOT NULL CHECK (amount_total >= 0),
  items                jsonb NOT NULL,
  secret_hash          text NOT NULL,
  created_at           timestamptz NOT NULL DEFAULT now(),
  paid_at              timestamptz
);
CREATE INDEX IF NOT EXISTS orders_payment_ref ON orders (provider, provider_payment_ref);
-- Contrainte des statuts, (re)posée à chaque migration (ajout de « disputed » le 2026-12-01).
ALTER TABLE orders DROP CONSTRAINT IF EXISTS orders_status_check;
ALTER TABLE orders ADD CONSTRAINT orders_status_check
  CHECK (status IN ('pending','paid','failed','expired','refunded','disputed'));

CREATE TABLE IF NOT EXISTS licences (
  id               text PRIMARY KEY,
  env              text NOT NULL,
  order_id         text NOT NULL REFERENCES orders(id),
  line_no          integer NOT NULL,
  unit_no          integer NOT NULL,
  product          text NOT NULL,
  edition          text NOT NULL,
  seats            integer NOT NULL CHECK (seats >= 1),
  email            text NOT NULL,
  issued_at        timestamptz NOT NULL,
  expires_at       timestamptz,
  status           text NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
  revoked_reason   text,
  emailed_at       timestamptz,
  UNIQUE (order_id, line_no, unit_no)
);

CREATE TABLE IF NOT EXISTS activations (
  id               text PRIMARY KEY,
  licence_id       text NOT NULL REFERENCES licences(id),
  device_hmac      text NOT NULL,
  label            text CHECK (char_length(label) <= 64),
  status           text NOT NULL DEFAULT 'active' CHECK (status IN ('active','deactivated','revoked')),
  created_at       timestamptz NOT NULL DEFAULT now(),
  last_seen_at     timestamptz NOT NULL DEFAULT now(),
  deactivated_at   timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS activations_poste_unique
  ON activations (licence_id, device_hmac) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS activations_licence ON activations (licence_id);

CREATE TABLE IF NOT EXISTS webhook_events (
  provider         text NOT NULL,
  event_id         text NOT NULL,
  received_at      timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (provider, event_id)
);

CREATE TABLE IF NOT EXISTS rate_limits (
  bucket           text NOT NULL,
  window_start     timestamptz NOT NULL,
  hits             integer NOT NULL,
  PRIMARY KEY (bucket, window_start)
);

-- Marque de la base (spec § 14 ter) : une seule ligne, posée par « migrer.mjs --demo » sur la
-- base DÉDIÉE à la démonstration en ligne. Exigée par DEMO_PUBLIC=1, refusée en production.
CREATE TABLE IF NOT EXISTS deployment (
  singleton        boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  kind             text NOT NULL CHECK (kind IN ('demonstration')),
  created_at       timestamptz NOT NULL DEFAULT now()
);
`;

/** Instructions SQL du schéma, une par élément (commentaires retirés). */
export function schemaStatements() {
  return SCHEMA.split('\n').filter((l) => !l.trim().startsWith('--')).join('\n')
    .split(/;\s*(?:\n|$)/).map((s) => s.trim()).filter(Boolean);
}

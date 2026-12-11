// Legacy Corp (2026-12-02): demonstration purchase flow of Clean Slate Pro, following the common
// contract of docs/JOURNAL-licences.md (points 9 ter to 13) and docs/07-systeme-licences.md § 8.
// - Calls only /api/* on the same origin (POST, JSON); the API's messages are shown with
//   textContent, never innerHTML; a network error or a non-JSON answer shows one common message.
// - Cart: localStorage only (key « lc-panier »), lines {product, edition, seats, quantity}; prices
//   are read from the catalogue written in the page at build time, for display only (the server
//   recomputes everything). No cookie.
// - Loaded only by the local build (never by --preview: no API on the Vercel preview).
(function () {
    'use strict';
    const CART_KEY = 'lc-panier';
    const COMMON_ERROR = 'Service momentanément indisponible, réessayez dans un instant.';
    const MAX_LINES = 10, MAX_QTY = 10;

    // ---- helpers ------------------------------------------------------------------------------
    const el = (tag, cls, text) => {
        const node = document.createElement(tag);
        if (cls) node.className = cls;
        if (text !== undefined) node.textContent = text;
        return node;
    };
    const provisional = () => el('span', 'provisional', 'Provisoire');
    function readCatalogue() {
        const node = document.getElementById('shop-catalogue');
        if (!node) return null;
        try { return JSON.parse(node.textContent); } catch (error) { return null; }
    }
    function money(amount, currency) {
        try {
            return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: String(currency || 'eur').toUpperCase(),
                minimumFractionDigits: amount % 100 === 0 ? 0 : 2 }).format(amount / 100);
        } catch (error) { return `${(amount / 100).toFixed(2)} ${currency}`; }
    }
    const seatsLabel = n => `${n} poste${Number(n) > 1 ? 's' : ''}`;
    // point 11 (session Licences, 2026-12-03) : unité de l'édition (« installation », « appareil ») ou postes
    const unitLabel = (edition, n) => {
        const label = edition && edition.seat_label;
        return label ? `${n} ${Number(n) > 1 ? label[1] : label[0]}` : seatsLabel(n);
    };

    // POST /api/<route> with a JSON body; resolves to {ok, status, data, retryAfter}; network error or
    // non-JSON answer → {ok: false, status: 0, data: null}
    async function api(route, body) {
        let response;
        try {
            response = await fetch(`/api/${route}`, {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body), credentials: 'same-origin', cache: 'no-store'
            });
        } catch (error) { return { ok: false, status: 0, data: null }; }
        let data = null;
        try { data = await response.json(); } catch (error) { return { ok: false, status: 0, data: null }; }
        return { ok: response.ok, status: response.status, data, retryAfter: response.headers.get('Retry-After') };
    }
    const errorCode = result => (result.data && result.data.error && result.data.error.code) || '';
    // 2026-12-04 : le message du plafond du jour de l'API parle de « démonstration » : texte du site à la place.
    // Seulement ce message-là : le même code (rate_limited) sert aussi à « réessayez dans quelques minutes ».
    const apiMessage = result =>
        (result.data && result.data.error && typeof result.data.error.message === 'string' && result.data.error.message) || '';
    const errorMessage = (result, fallback) => {
        const text = apiMessage(result);
        if (errorCode(result) === 'rate_limited' && /monstration/i.test(text)) {
            return 'Trop de commandes pour aujourd\'hui : réessayez demain.';
        }
        return text || fallback || COMMON_ERROR;
    };
    function show(node, text) {
        if (!node) return;
        node.textContent = text || '';
        node.hidden = !text;
    }

    // ---- cart (localStorage) ------------------------------------------------------------------
    function loadCart(catalogue) {
        let lines;
        try { lines = JSON.parse(localStorage.getItem(CART_KEY)) || []; } catch (error) { lines = []; }
        if (!Array.isArray(lines)) lines = [];
        // keep only lines the catalogue still sells (product, edition, seats), quantity 1..10
        return lines.filter(l => l && catalogue && catalogue.products[l.product]
            && catalogue.products[l.product].editions[l.edition]
            && catalogue.products[l.product].editions[l.edition].prices[String(l.seats)]
            && Number.isInteger(l.quantity) && l.quantity >= 1 && l.quantity <= MAX_QTY)
            .slice(0, MAX_LINES)
            .map(l => ({ product: l.product, edition: l.edition, seats: Number(l.seats), quantity: l.quantity }));
    }
    function saveCart(lines) {
        try {
            if (lines.length) localStorage.setItem(CART_KEY, JSON.stringify(lines));
            else localStorage.removeItem(CART_KEY);
        } catch (error) { /* storage refused (private mode): the cart lives for this page only */ }
    }
    function rawCount() {
        try {
            const lines = JSON.parse(localStorage.getItem(CART_KEY)) || [];
            return Array.isArray(lines) ? lines.reduce((sum, l) => sum + (Number(l && l.quantity) || 0), 0) : 0;
        } catch (error) { return 0; }
    }
    function updateCount() {
        for (const node of document.querySelectorAll('.shop-count')) {
            const n = rawCount();
            node.textContent = n ? String(n) : '';
            node.hidden = !n;
            node.setAttribute('aria-label', n ? `${n} article${n > 1 ? 's' : ''}` : '');
        }
    }

    // ---- Boutique: « Ajouter au panier », payment refused message ------------------------------
    function setupBoutique() {
        updateCount();
        const params = new URLSearchParams(location.search);
        const notice = document.querySelector('.shop-notice');
        if (params.get('paiement') === 'refuse' && notice) {
            show(notice, 'Paiement annulé : aucune licence n\'a été créée.');
            history.replaceState(null, '', location.pathname);
        }
        for (const form of document.querySelectorAll('.shop-buy')) {
            const feedback = form.querySelector('.shop-feedback');
            form.addEventListener('submit', event => {
                event.preventDefault();
                const choice = form.querySelector('input[type="radio"]:checked');
                if (!choice && !form.dataset.seats) return;
                let lines;
                try { lines = JSON.parse(localStorage.getItem(CART_KEY)) || []; } catch (error) { lines = []; }
                if (!Array.isArray(lines)) lines = [];
                const product = form.dataset.product, edition = form.dataset.edition;
                const seats = Number(choice ? choice.value : form.dataset.seats);   // prix unique : data-seats
                const same = lines.find(l => l && l.product === product && l.edition === edition && Number(l.seats) === seats);
                if (same) {
                    if (same.quantity >= MAX_QTY) { feedback.textContent = `Quantité maximale atteinte (${MAX_QTY}).`; return; }
                    same.quantity += 1;
                } else {
                    if (lines.length >= MAX_LINES) { feedback.textContent = `Le panier compte déjà ${MAX_LINES} lignes.`; return; }
                    lines.push({ product, edition, seats, quantity: 1 });
                }
                saveCart(lines);
                updateCount();
                feedback.replaceChildren(document.createTextNode(`Ajouté au panier : ${form.dataset.label || seatsLabel(seats)}. `));
                const link = el('a', 'shop-feedback-link', 'Voir le panier');
                link.href = 'panier/';
                feedback.append(link);
            });
        }
    }

    // ---- Panier --------------------------------------------------------------------------------
    function setupPanier(root) {
        const catalogue = readCatalogue();
        const list = root.querySelector('.shop-lines'), empty = root.querySelector('.shop-empty');
        const total = root.querySelector('.shop-total'), totalValue = root.querySelector('.shop-total-value');
        const form = root.querySelector('.shop-checkout'), pay = root.querySelector('.shop-pay');
        const cgv = form.querySelector('input[name="cgv"]'), message = root.querySelector('.shop-message');
        let lines = loadCart(catalogue);
        saveCart(lines);

        function render() {
            list.replaceChildren();
            let sum = 0, anyProvisional = false;
            lines.forEach((line, index) => {
                const product = catalogue.products[line.product];
                const price = product.editions[line.edition].prices[String(line.seats)];
                sum += price.amount * line.quantity;
                anyProvisional = anyProvisional || price.provisional;
                const item = el('li', 'shop-line');
                const name = el('div', 'shop-line-name');
                const ed = product.editions[line.edition];
                name.append(el('strong', '', product.name), el('span', '', unitLabel(ed, line.seats)));
                const unit = el('p', 'shop-line-unit', `${money(price.amount, catalogue.currency)} l'unité`);
                if (price.provisional) unit.append(' ', provisional());
                const qty = el('div', 'shop-qty');
                const minus = el('button', 'shop-qty-btn', '−'), plus = el('button', 'shop-qty-btn', '+');
                minus.type = plus.type = 'button';
                const label = `${product.name}, ${unitLabel(ed, line.seats)}`;
                minus.setAttribute('aria-label', `Retirer un exemplaire : ${label}`);
                plus.setAttribute('aria-label', `Ajouter un exemplaire : ${label}`);
                minus.disabled = line.quantity <= 1;
                plus.disabled = line.quantity >= MAX_QTY;
                const value = el('output', 'shop-qty-value', String(line.quantity));
                value.setAttribute('aria-label', `Quantité : ${line.quantity}`);
                minus.addEventListener('click', () => change(index, -1, 'minus'));
                plus.addEventListener('click', () => change(index, 1, 'plus'));
                qty.append(minus, value, plus);
                const lineTotal = el('p', 'shop-line-total', money(price.amount * line.quantity, catalogue.currency));
                const remove = el('button', 'shop-remove', 'Retirer');
                remove.type = 'button';
                remove.setAttribute('aria-label', `Retirer du panier : ${label}`);
                remove.addEventListener('click', () => { lines.splice(index, 1); commit(); focusAfterRemove(index); });
                item.append(name, unit, qty, lineTotal, remove);
                list.append(item);
            });
            const has = lines.length > 0;
            empty.hidden = has;
            list.hidden = !has;
            total.hidden = !has;
            form.hidden = !has;
            totalValue.replaceChildren(document.createTextNode(money(sum, catalogue.currency)));
            if (anyProvisional) totalValue.append(' ', provisional());
        }
        function commit() { saveCart(lines); render(); updateCount(); }
        function change(index, delta, which) {
            const line = lines[index];
            line.quantity = Math.min(MAX_QTY, Math.max(1, line.quantity + delta));
            commit();
            // keep the focus on the same button after the re-render (or its twin when it got disabled)
            const buttons = list.children[index] && list.children[index].querySelectorAll('.shop-qty-btn');
            if (buttons) {
                const target = which === 'minus' ? buttons[0] : buttons[1];
                (target.disabled ? (which === 'minus' ? buttons[1] : buttons[0]) : target).focus();
            }
        }
        function focusAfterRemove(index) {
            const next = list.children[Math.min(index, list.children.length - 1)];
            if (next) next.querySelector('.shop-remove').focus();
            else empty.querySelector('a').focus();
        }

        form.addEventListener('submit', async event => {
            event.preventDefault();
            show(message, '');
            if (!lines.length) return;
            if (!cgv.checked) {
                show(message, 'Cochez la case pour accepter les conditions d’achat.');
                cgv.focus();
                return;
            }
            pay.disabled = true;
            pay.setAttribute('aria-busy', 'true');
            const result = await api('checkout', { items: lines });
            pay.disabled = false;
            pay.removeAttribute('aria-busy');
            if (result.ok && result.data && typeof result.data.url === 'string') {
                const data = result.data;
                // 2026-12-02 : démonstration seulement. Le site ne suit que le paiement simulé de la même
                // adresse ; tout autre mode ou toute autre adresse (un vrai prestataire) est refusé.
                let target = null;
                try { target = new URL(data.url, location.href); } catch (error) { target = null; }
                if (data.mode !== 'demonstration' || !target || target.origin !== location.origin
                    || !target.pathname.startsWith('/boutique/paiement-demo/')) {
                    show(message, 'Le paiement n\'a pas pu être lancé. Réessayez plus tard.');
                    return;
                }
                lines = [];
                saveCart(lines);
                location.href = data.url;               // simulator page or the provider's page: not presumed
                return;
            }
            const code = errorCode(result);
            if (code === 'invalid_option' || code === 'unknown_product' || code === 'not_for_sale') {
                lines = loadCart(catalogue);            // drop what the catalogue does not sell any more
                commit();
            }
            const fallback = result.status === 502 ? 'Le service de paiement est indisponible, réessayez plus tard.' : COMMON_ERROR;
            show(message, result.status === 0 ? COMMON_ERROR : errorMessage(result, fallback));
        });
        render();
    }

    // ---- Paiement simulé -----------------------------------------------------------------------
    function setupPaiement(root) {
        const params = new URLSearchParams(location.search);
        const session = params.get('session'), order = params.get('commande'), secret = params.get('secret');
        const form = root.querySelector('.shop-simulate'), message = root.querySelector('.shop-message');
        const buttons = [...form.querySelectorAll('button')];
        const email = form.querySelector('input[name="email"]');
        if (!session || !order || !secret) {
            show(message, 'Lien de paiement invalide, recommencez depuis la boutique.');
            buttons.forEach(b => { b.disabled = true; });
            email.disabled = true;
            return;
        }
        // amount of the order (2026-12-02, point 9 ter): POST /api/order with the order and secret of the
        // address; amount and currency come with every status, 202 included. Already paid → success
        // page; 404 → invalid link; network error → no amount, the buttons stay usable. No storage.
        (async () => {
            const result = await api('order', { order_id: order, secret });
            if (result.status === 404) {
                show(message, 'Lien de paiement invalide, recommencez depuis la boutique.');
                buttons.forEach(b => { b.disabled = true; });
                email.disabled = true;
                return;
            }
            const data = result.data || {};
            if (result.ok && data.status === 'paid') {
                location.replace(`/boutique/succes/?${new URLSearchParams({ commande: order, secret })}`);
                return;
            }
            if ((result.ok || result.status === 202) && Number.isInteger(data.amount)) {
                const value = root.querySelector('.shop-amount-value');
                value.textContent = money(data.amount, data.currency);
                if (root.querySelector('.shop-amount').dataset.provisional === 'true') value.append(' ', provisional());
                root.querySelector('.shop-amount').hidden = false;
            }
        })();
        let busy = false;
        form.addEventListener('submit', async event => {
            event.preventDefault();
            if (busy) return;
            const outcome = event.submitter && event.submitter.value === 'failed' ? 'failed' : 'paid';
            show(message, '');
            if (outcome === 'paid' && !email.checkValidity()) {
                show(message, 'Saisissez une adresse e-mail valide.');
                email.focus();
                return;
            }
            busy = true;
            buttons.forEach(b => { b.disabled = true; });
            const result = await api('simulateur', { session, outcome, email: email.value.trim() });
            busy = false;
            buttons.forEach(b => { b.disabled = false; });
            if (!result.ok) {
                show(message, result.status === 0 ? COMMON_ERROR : errorMessage(result));
                return;
            }
            const status = result.data && result.data.status;
            if (status === 'paid') {
                location.href = `/boutique/succes/?${new URLSearchParams({ commande: order, secret })}`;
            } else {
                location.href = status === 'failed' ? '/boutique/?paiement=refuse' : '/boutique/';
            }
        });
    }

    // ---- Succès --------------------------------------------------------------------------------
    function setupSucces(root) {
        const params = new URLSearchParams(location.search);
        const order = params.get('commande'), secret = params.get('secret');   // kept in memory only
        history.replaceState(null, '', location.pathname);
        const title = root.querySelector('.shop-state-title'), text = root.querySelector('.shop-state-text');
        const retry = root.querySelector('.shop-retry'), list = root.querySelector('.shop-licences');
        const state = (t, x, kind) => {
            title.textContent = t;
            text.textContent = x || '';
            root.dataset.state = kind;
        };
        const STATES = {
            failed: 'Le paiement a échoué : aucune licence n\'a été créée.',
            expired: 'La session de paiement a expiré.',
            refunded: 'Commande remboursée : les licences ont été révoquées.',
            disputed: 'Paiement contesté auprès de la banque : les licences ont été révoquées.'
        };
        if (!order || !secret) {
            state('Commande introuvable. Vérifiez le lien, ou écrivez-nous.', '', 'not-found');
            return;
        }
        let run = 0;
        async function poll() {
            const mine = ++run;
            retry.hidden = true;
            state('Paiement en cours de confirmation…', '', 'pending');
            for (let attempt = 0; attempt < 30; attempt++) {
                const result = await api('order', { order_id: order, secret });
                if (mine !== run) return;
                if (result.status === 202) {
                    await new Promise(resolve => setTimeout(resolve, 2000));
                    continue;
                }
                return settle(result);
            }
            state('La confirmation prend plus de temps que prévu.', '', 'slow');
            retry.hidden = false;
        }
        function settle(result) {
            const code = errorCode(result);
            if (result.status === 0 || result.status >= 500) {
                state(COMMON_ERROR, '', 'error');
                retry.hidden = false;
                return;
            }
            if (result.status === 404 || code === 'order_not_found') {
                return state('Commande introuvable. Vérifiez le lien, ou écrivez-nous.', '', 'not-found');
            }
            if (result.status === 410 || code === 'order_secret_expired') {
                return state(errorMessage(result, 'Ce lien a expiré : vos licences vous ont été envoyées par e-mail.'), '', 'expired-link');
            }
            if (result.status === 429) {
                return state('Trop de tentatives, réessayez dans quelques minutes.', '', 'rate-limited');
            }
            if (!result.ok) {
                state(errorMessage(result), '', 'error');
                retry.hidden = false;
                return;
            }
            const data = result.data || {};
            if (data.status !== 'paid') {
                return state(STATES[data.status] || COMMON_ERROR, '', data.status || 'error');
            }
            const mail = data.email_sent
                ? `Vos licences ont aussi été envoyées à ${data.email}.`
                : 'Conservez votre clé : elle n\'est pas envoyée par e-mail.';
            state('Paiement confirmé.', mail, 'paid');
            list.replaceChildren(...(data.licences || []).map(licenceCard));
        }
        function licenceCard(licence) {
            const item = el('li', 'shop-licence');
            item.append(el('h3', 'shop-licence-name', licence.product_name || licence.product));
            const catalogue = readCatalogue();
            const product = catalogue && catalogue.products[licence.product];
            const edition = product && product.editions[licence.edition];
            const meta = el('p', 'shop-licence-meta', unitLabel(edition, licence.seats));
            const until = licence.expires_at
                ? `valable jusqu'au ${new Date(typeof licence.expires_at === 'number'
                    ? licence.expires_at * (licence.expires_at < 1e12 ? 1000 : 1) : licence.expires_at).toLocaleDateString('fr-FR')}`
                : 'sans limite de durée';
            meta.append(` · ${until}`);
            const keyLabel = el('p', 'shop-licence-label', 'Clé de licence');
            const key = el('code', 'shop-licence-key', licence.licence);
            key.tabIndex = 0;
            key.setAttribute('aria-label', 'Clé de licence');
            const actions = el('div', 'shop-licence-actions');
            const copy = el('button', 'shop-btn shop-btn-primary shop-copy', 'Copier la clé');
            copy.type = 'button';
            const done = el('span', 'shop-copy-done', '');
            done.setAttribute('role', 'status');
            copy.addEventListener('click', async () => {
                try {
                    await navigator.clipboard.writeText(licence.licence);
                    done.textContent = 'Clé copiée.';
                } catch (error) {
                    const range = document.createRange();
                    range.selectNodeContents(key);
                    const selection = getSelection();
                    selection.removeAllRanges();
                    selection.addRange(range);
                    done.textContent = 'Copie impossible : la clé est sélectionnée, copiez-la avec Ctrl+C.';
                }
            });
            const download = el('a', 'shop-btn shop-btn-secondary shop-download', 'Télécharger le fichier .lic');
            download.href = URL.createObjectURL(new Blob([`${licence.licence}\n`], { type: 'text/plain' }));
            download.download = `${licence.product}-${licence.licence_id}.lic`;
            actions.append(copy, download, done);
            // 2026-12-05 : démo ouverte à tous (sans Cloudflare Access) → mention minimale sur chaque licence
            const demo = el('p', 'shop-licence-demo', 'Licence de démonstration');
            item.append(meta, demo, keyLabel, key, actions);
            return item;
        }
        retry.addEventListener('click', poll);
        poll();
    }

    // ---- start -------------------------------------------------------------------------------
    updateCount();
    if (document.querySelector('.shop-buy, .shop-notice')) setupBoutique();
    const cart = document.querySelector('[data-shop="panier"]');
    if (cart) setupPanier(cart);
    const payment = document.querySelector('[data-shop="paiement-demo"]');
    if (payment) setupPaiement(payment);
    const success = document.querySelector('[data-shop="succes"]');
    if (success) setupSucces(success);
})();

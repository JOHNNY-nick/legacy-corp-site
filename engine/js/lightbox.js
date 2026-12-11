// Legacy Corp (2026-12-02): viewer for the screenshots (galleries, chapter 4). A click on a
// thumbnail opens the large image in a modal <dialog> over the page, with its caption (labels
// « Provisoire » and the mockup notice included). Close: a click outside the image, the Close button
// or Escape (native to <dialog>); arrows (buttons or keys) go to the previous / next screenshot of
// the same strip. Focus stays in the dialog and returns to the thumbnail. The page does not scroll
// behind it. Without this script the thumbnail link still opens the image itself (fallback).
// Separate file: app.js (engine) is not modified.
(function () {
    // 2026-12-02 (phase 11 recette, page weight): the captures of chapter 4 carry their addresses in
    // data-src / data-srcset and are loaded on approach: as soon as chapter 3 (or 4) is active, or, on
    // the page without 3D (no-webgl, content in flow), when the strip comes within 800 px of the view.
    const deferred = [...document.querySelectorAll('img[data-src]')];
    if (deferred.length) {
        let loaded = false, io = null;
        const root = document.documentElement;
        const load = () => {
            if (loaded) return;
            loaded = true;
            for (const img of deferred) {
                if (img.dataset.srcset) img.srcset = img.dataset.srcset;
                img.src = img.dataset.src;
                img.removeAttribute('data-src');
                img.removeAttribute('data-srcset');
            }
            watch.disconnect();
            if (io) io.disconnect();
        };
        const near = () => document.querySelector('#slide-3.active, #slide-4.active');
        const flow = () => {
            if (!root.classList.contains('no-webgl') || io || loaded) return;
            if (!('IntersectionObserver' in window)) { load(); return; }
            io = new IntersectionObserver(entries => { if (entries.some(e => e.isIntersecting)) load(); }, { rootMargin: '800px 0px' });
            deferred.forEach(img => io.observe(img));
        };
        const watch = new MutationObserver(() => { if (near()) load(); else flow(); });
        for (const node of [root, ...document.querySelectorAll('#slide-3, #slide-4')]) {
            watch.observe(node, { attributes: true, attributeFilter: ['class'] });
        }
        if (near()) load(); else flow();
    }

    // 2026-12-02: arrows of the full-width strip of chapter 4 (.captures-band). One press = one
    // capture (the strip snaps); disabled at either end. Without this script they stay hidden and
    // the strip still scrolls by touch, trackpad or the arrow keys once focused.
    for (const band of document.querySelectorAll('.captures-band')) {
        const track = band.querySelector('.gallery-track');
        const prevButton = band.querySelector('.captures-prev'), nextButton = band.querySelector('.captures-next');
        if (!track || !prevButton || !nextButton) continue;
        const step = () => {
            const item = track.querySelector('.gallery-item');
            const gap = parseFloat(getComputedStyle(track).columnGap) || 0;
            return item ? item.getBoundingClientRect().width + gap : track.clientWidth * 0.8;
        };
        const update = () => {
            const max = track.scrollWidth - track.clientWidth;
            prevButton.disabled = track.scrollLeft <= 2;
            nextButton.disabled = track.scrollLeft >= max - 2;
        };
        prevButton.addEventListener('click', () => track.scrollBy({ left: -step() }));
        nextButton.addEventListener('click', () => track.scrollBy({ left: step() }));
        track.addEventListener('scroll', update, { passive: true });
        window.addEventListener('resize', update);
        prevButton.hidden = nextButton.hidden = false;
        update();
        autoScroll(band, track, step);
    }

    // 2026-12-02: automatic scrolling of the strip, one capture every 4 s, back to the start at the end.
    // Never under reduced motion. Stops while the keyboard focus is in it, for 8 s after a touch, a drag,
    // a click or a wheel on it, while the viewer is open, while the page is hidden or the chapter not
    // shown; the Pause / Lecture button stops it for good (WCAG 2.2.2). 2026-12-02: no longer stops while
    // the mouse merely rests over the strip (it never moved for a visitor looking at the captures).
    function autoScroll(band, track, step) {
        const button = band.querySelector('.captures-auto');
        const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
        if (!button || reduce.matches) return;
        let paused = false, heldUntil = 0;
        const label = () => {
            button.textContent = paused ? 'Lecture' : 'Pause';
            button.setAttribute('aria-pressed', String(paused));
            button.setAttribute('aria-label', paused ? 'Reprendre le défilement automatique des captures'
                : 'Mettre en pause le défilement automatique des captures');
        };
        button.hidden = false;
        label();
        button.addEventListener('click', () => { paused = !paused; label(); });
        // keyboard focus only (a mouse click on a capture focuses its link without :focus-visible)
        const keyboardFocus = () => { try { return Boolean(band.querySelector(':focus-visible')); } catch (e) { return band.contains(document.activeElement); } };
        const hold = () => { heldUntil = Date.now() + 8000; };
        for (const type of ['pointerdown', 'touchstart', 'wheel']) track.addEventListener(type, hold, { passive: true });
        setInterval(() => {
            if (paused || keyboardFocus() || reduce.matches || Date.now() < heldUntil || document.hidden
                || document.documentElement.classList.contains('lightbox-open')) return;
            if (getComputedStyle(band).visibility !== 'visible') return;
            const rect = band.getBoundingClientRect();
            if (rect.bottom < 0 || rect.top > window.innerHeight) return;
            const max = track.scrollWidth - track.clientWidth;
            if (max <= 2) return;
            if (track.scrollLeft >= max - 2) track.scrollTo({ left: 0 });
            else track.scrollBy({ left: step() });
        }, 4000);
    }

    const frames = [...document.querySelectorAll('.gallery-frame')];
    if (!frames.length || typeof HTMLDialogElement !== 'function') return;

    const dialog = document.createElement('dialog');
    dialog.className = 'lightbox';
    dialog.setAttribute('aria-label', 'Capture agrandie');
    const figure = document.createElement('figure');
    figure.className = 'lightbox-figure';
    const image = document.createElement('img');
    image.className = 'lightbox-image';
    image.decoding = 'async';
    image.alt = '';                 // replaced by the thumbnail's text when a capture opens
    const caption = document.createElement('figcaption');
    caption.className = 'lightbox-caption';
    figure.append(image, caption);
    const button = (cls, label, text) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = cls; b.setAttribute('aria-label', label); b.textContent = text;
        return b;
    };
    const close = button('lightbox-close', 'Fermer', '×');
    const prev = button('lightbox-nav lightbox-prev', 'Capture précédente', '‹');
    const next = button('lightbox-nav lightbox-next', 'Capture suivante', '›');
    dialog.append(close, prev, figure, next);
    document.body.append(dialog);

    let strip = [], index = 0;
    function show(i) {
        index = (i + strip.length) % strip.length;
        const frame = strip[index];
        const thumb = frame.querySelector('img');
        image.src = frame.getAttribute('href');
        image.alt = thumb ? thumb.alt : '';
        caption.replaceChildren();
        const source = frame.closest('figure') && frame.closest('figure').querySelector('figcaption');
        if (source) caption.append(...[...source.childNodes].map(node => node.cloneNode(true)));
        // mention unique de la bande (« Maquettes de conception… », 2026-12-02) : reprise sous l'image agrandie
        const bandNotice = frame.closest('.captures-band') && frame.closest('.captures-band').querySelector('.captures-band-notice');
        if (bandNotice) {
            const line = document.createElement('span');
            line.className = 'gallery-notice';
            line.append(...[...bandNotice.childNodes].map(node => node.cloneNode(true)));
            caption.append(line);
        }
        const several = strip.length > 1;
        prev.hidden = next.hidden = !several;
    }
    function open(frame) {
        strip = [...frame.closest('ul').querySelectorAll('.gallery-frame')];
        show(strip.indexOf(frame));
        document.documentElement.classList.add('lightbox-open');
        dialog.showModal();
        close.focus();
    }
    frames.forEach(frame => frame.addEventListener('click', event => {
        if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey) return;   // nouvel onglet : laissé au navigateur
        event.preventDefault();
        open(frame);
    }));
    close.addEventListener('click', () => dialog.close());
    prev.addEventListener('click', () => show(index - 1));
    next.addEventListener('click', () => show(index + 1));
    // a click outside the image and its caption (on the dark backdrop) closes the viewer
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
    dialog.addEventListener('keydown', event => {
        if (event.key === 'ArrowLeft') { event.preventDefault(); show(index - 1); }
        if (event.key === 'ArrowRight') { event.preventDefault(); show(index + 1); }
        // the engine (app.js) listens on window for chapter keys: keys typed in the viewer stay in it
        // (Escape still closes the <dialog>: the browser's own behaviour, not a listener)
        event.stopPropagation();
    });
    // wheel and touch gestures in the viewer must not reach the engine's chapter snapping (app.js,
    // listeners on window): the page would jump to another chapter behind the viewer
    for (const type of ['wheel', 'touchmove']) {
        dialog.addEventListener(type, event => { event.preventDefault(); event.stopPropagation(); }, { passive: false });
    }
    dialog.addEventListener('close', () => {
        document.documentElement.classList.remove('lightbox-open');
        image.removeAttribute('src');
    });
})();

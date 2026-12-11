// Legacy Corp (2026-11-20): editorial pages (« Qui sommes-nous ») shown one screen at a time,
// like the chapters of the 3D pages: intro, then each founder on their own screen, then the
// mission and the contact. One wheel / trackpad gesture or one key = one screen (same rule as
// setupChapterSnap in app.js: momentum ignored until the gesture ends). Inside the last screen
// scrolling is free (footer). Each screen fades in when it arrives (.is-in). Touch screens keep
// native scrolling; the reveal still works there.
const root = document.documentElement;
const screens = [...document.querySelectorAll('.ed-screen')];
const reduce = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function setupReveal() {
    if (!('IntersectionObserver' in window)) return;
    root.classList.add('has-reveal');
    const observer = new IntersectionObserver(entries => {
        for (const entry of entries) entry.target.classList.toggle('is-in', entry.isIntersecting);
    }, { threshold: 0.45 });
    for (const screen of screens) observer.observe(screen);
}

function setupScreenSnap() {
    if (screens.length < 2) return;
    // a screen stops right under the sticky header (the first one at 0)
    const header = document.querySelector('.main-header');
    const top = el => Math.max(0, Math.round(el.getBoundingClientRect().top + window.scrollY - (header ? header.offsetHeight : 0)));
    const stops = () => screens.map(top);
    const lastTop = () => top(screens[screens.length - 1]);
    let movedAt = -Infinity, targetY = 0;
    const go = (direction, at = performance.now()) => {
        const list = stops(), y = window.scrollY;
        let target = -1;
        if (direction > 0) target = list.findIndex(v => v > y + 8);
        else for (let i = list.length - 1; i >= 0; i--) if (list[i] < y - 8) { target = i; break; }
        if (target < 0) return false;
        window.scrollTo({ top: list[target], behavior: reduce() ? 'auto' : 'smooth' });
        movedAt = at; targetY = list[target];
        return true;
    };
    const free = down => {
        const y = window.scrollY, t = lastTop();
        return y >= t - 4 && (down || y > t + 4);
    };
    // the screen change asked by the last gesture is over
    // on the events' clock too: a late-handled event must not find the move already over
    const settled = (now = performance.now()) => {
        const since = now - movedAt;
        return since > 1200 || (since > 600 && Math.abs(window.scrollY - targetY) < 3);
    };
    // Wheel / trackpad (2026-11-21, v2; « un coup de deux doigts ne marche pas toujours »).
    // - Times are the events' own (e.timeStamp: when the system produced them), not the handling
    //   time: while the glass of the cards is drawn, a gesture's events arrive late and in bursts,
    //   and a pause at handling time was taken for a new gesture (two screens at once) or the
    //   real next gesture was swallowed.
    // - The steps of a gesture add up (12 px): a slow two-finger stroke sends 1 to 3 px per event,
    //   each one was dropped, and the page did not move at all.
    // - A gesture ends after 180 ms without an event. A new stroke over the momentum of the
    //   previous one (steps growing again, or reversed) starts a new gesture once the move is over.
    // - A gesture that starts inside the last screen scrolls natively, and stops at its top.
    const gesture = { at: -Infinity, dir: 0, sum: 0, fired: false, native: false, recent: [] };
    window.addEventListener('wheel', e => {
        if (e.ctrlKey || document.body.classList.contains('is-loading')) return;
        if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
        const step = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? window.innerHeight : 1);
        const size = Math.abs(step), dir = Math.sign(step);
        if (!dir) return;
        const { recent } = gesture;
        const average = recent.reduce((a, b) => a + b, 0) / (recent.length || 1);
        // a pause of the same stroke (between the fingers and the momentum) must not move twice:
        // the same direction starts a new gesture only once the move is over (2026-11-22)
        const pause = e.timeStamp - gesture.at > 180;
        const decaying = recent.length === 3 && recent[0] >= recent[1] && recent[1] >= recent[2];
        const fresh = (pause && (dir !== gesture.dir || !gesture.fired || settled(e.timeStamp)))
            || (size >= 6 && settled(e.timeStamp) && (dir !== gesture.dir || (decaying && size >= 10 && size > 3 * average)));
        gesture.at = e.timeStamp;
        if (fresh) Object.assign(gesture, { dir, sum: 0, fired: false, native: free(dir > 0), recent: [] });
        gesture.recent.push(size);
        if (gesture.recent.length > 3) gesture.recent.shift();
        if (gesture.native) {
            if (free(dir > 0)) return;
            Object.assign(gesture, { native: false, fired: true });   // reached the top of the last screen
        }
        e.preventDefault();
        if (gesture.fired) return;                                       // same gesture, momentum included
        if (dir !== gesture.dir) Object.assign(gesture, { dir, sum: 0 });
        gesture.sum += size;
        if (gesture.sum >= 12) { gesture.fired = true; go(dir, e.timeStamp); }
    }, { passive: false });
    // touch: one swipe = one screen (same rule as setupChapterSnap in app.js)
    let touchX = 0, touchY = null, touchHeld = null;
    window.addEventListener('touchstart', e => {
        touchY = null;
        if (e.touches.length !== 1 || document.body.classList.contains('is-loading')) return;
        if (e.target instanceof Element && e.target.closest('input, textarea, select')) return;
        touchX = e.touches[0].clientX; touchY = e.touches[0].clientY; touchHeld = null;
    }, { passive: true });
    window.addEventListener('touchmove', e => {
        if (touchY === null || e.touches.length !== 1) { touchY = null; return; }
        const dx = touchX - e.touches[0].clientX, dy = touchY - e.touches[0].clientY;
        if (touchHeld === null) {
            if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return;
            touchHeld = Math.abs(dy) > Math.abs(dx) && !free(dy > 0);
            if (!touchHeld) { touchY = null; return; }
        }
        if (e.cancelable) e.preventDefault();
    }, { passive: false });
    window.addEventListener('touchend', e => {
        if (touchY === null || !touchHeld) { touchY = null; return; }
        const dy = touchY - e.changedTouches[0].clientY;
        touchY = null;
        if (Math.abs(dy) > 40) go(Math.sign(dy));
    }, { passive: true });
    window.addEventListener('touchcancel', () => { touchY = null; }, { passive: true });
    window.addEventListener('keydown', e => {
        if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
        const active = document.activeElement;
        if (active && active.closest && active.closest('input, textarea, select, button, [contenteditable], .main-header')) return;
        const down = e.key === 'ArrowDown' || e.key === 'PageDown' || (e.key === ' ' && !e.shiftKey);
        const up = e.key === 'ArrowUp' || e.key === 'PageUp' || (e.key === ' ' && e.shiftKey);
        if (!(down || up) || free(down)) return;
        e.preventDefault();
        go(down ? 1 : -1);
    });
    // header « Contact » and footer « Haut de page »: smooth, to the right screen
    document.addEventListener('click', e => {
        const link = e.target instanceof Element ? e.target.closest('a[href="#contact"], a[href="#top"]') : null;
        if (!link) return;
        e.preventDefault();
        const y = link.getAttribute('href') === '#top' ? 0 : lastTop();
        window.scrollTo({ top: y, behavior: reduce() ? 'auto' : 'smooth' });
    });
}

// The reticle of the 3D pages (same markup and CSS; logic as in app.js): dot on the pointer,
// ring that follows softly, readout = page progress, CONTACT on the last screen. Expands over
// links, steps aside for the system cursor over fields, hidden on touch.
function setupReticle() {
    const inner = document.querySelector('.cursor-inner'), outer = document.querySelector('.cursor-outer');
    const label = document.querySelector('.cursor-label');
    if (!inner || !outer || !label) return;
    root.classList.add('has-reticle');
    const body = document.body;
    let x = window.innerWidth / 2, y = window.innerHeight / 2, ox = x, oy = y, text = '', last = 0, running = false;
    // dernier écran (Qui sommes-nous) ; sans écrans (FAQ, légales, Vision) : la section contact
    const lastScreen = screens[screens.length - 1] || document.getElementById('contact');
    const frame = now => {
        const dt = last ? Math.min(0.1, (now - last) / 1000) : 0.016;
        last = now;
        const k = 1 - Math.pow(1 - 0.2, dt * 60);
        ox += (x - ox) * k; oy += (y - oy) * k;
        // phase 10: layout reads before style writes (no forced reflow in the frame)
        const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        const atEnd = lastScreen && lastScreen.getBoundingClientRect().top < window.innerHeight * 0.5;
        outer.style.left = label.style.left = `${ox}px`;
        outer.style.top = label.style.top = `${oy}px`;
        const next = atEnd ? 'CONTACT' : String(Math.round(100 * window.scrollY / max)).padStart(3, '0');
        if (next !== text) { label.textContent = next; text = next; }
        if (Math.abs(x - ox) + Math.abs(y - oy) > 0.3) requestAnimationFrame(frame);
        else { running = false; last = 0; }
    };
    const wake = () => { if (!running) { running = true; requestAnimationFrame(frame); } };
    window.addEventListener('mousemove', e => {
        x = e.clientX; y = e.clientY;
        inner.style.left = `${x}px`; inner.style.top = `${y}px`;
        body.classList.remove('cursor-hidden');
        wake();
    });
    const hover = target => {
        body.classList.toggle('cursor-hover', Boolean(target && target.closest('a, button, summary')));
        body.classList.toggle('cursor-text', Boolean(target && target.closest('input, textarea, select, [contenteditable]')));
    };
    // a screen change moves the page under a still pointer: no mouseover fires, so the hover
    // state is read again once the scroll settles
    let settle = 0;
    window.addEventListener('scroll', () => {
        wake();
        clearTimeout(settle);
        settle = setTimeout(() => hover(document.elementFromPoint(x, y)), 120);
    }, { passive: true });
    document.addEventListener('mouseover', e => hover(e.target instanceof Element ? e.target : null));
    document.addEventListener('mouseleave', () => body.classList.add('cursor-hidden'));
    let lastTouch = null;
    for (const type of ['pointerdown', 'pointermove']) {
        window.addEventListener(type, e => {
            const touch = e.pointerType === 'touch';
            if (touch === lastTouch) return;
            lastTouch = touch;
            root.classList.toggle('is-touch', touch);
        }, { passive: true });
    }
    wake();
}

// Phase 10: « Boutique » menu (ex-« Produits »), disclosure pattern of app.js (setupNavGroups, copied): Enter or
// Space toggles aria-expanded, arrows walk the links, Escape closes and gives focus back, leaving
// by Tab or an outside click closes. Without this script the CSS still opens it on hover / focus.
function setupNavGroups() {
    const groups = [...document.querySelectorAll('.nav-group')];
    if (!groups.length) return;
    root.classList.add('has-nav-groups');
    const isOpen = group => group.classList.contains('is-open');
    const setOpen = (group, open) => {
        group.classList.toggle('is-open', open);
        group.querySelector('.nav-group-btn').setAttribute('aria-expanded', String(open));
    };
    groups.forEach(group => {
        const button = group.querySelector('.nav-group-btn');
        button.addEventListener('click', () => {
            groups.forEach(other => { if (other !== group) setOpen(other, false); });
            setOpen(group, !isOpen(group));
        });
        group.addEventListener('keydown', e => {
            if (e.key === 'Escape' && isOpen(group)) {
                e.preventDefault(); setOpen(group, false); button.focus(); return;
            }
            if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
            const links = [...group.querySelectorAll('.nav-group-panel a')];
            if (!links.length) return;
            e.preventDefault();
            setOpen(group, true);
            const index = links.indexOf(document.activeElement);
            const next = e.key === 'ArrowDown' ? (index + 1) % links.length : (index <= 0 ? links.length - 1 : index - 1);
            links[next].focus();
        });
        group.addEventListener('focusout', e => { if (!group.contains(e.relatedTarget)) setOpen(group, false); });
    });
    document.addEventListener('click', e => {
        groups.forEach(group => { if (isOpen(group) && !group.contains(e.target)) setOpen(group, false); });
    });
}

setupNavGroups();
setupReveal();
setupScreenSnap();
setupReticle();

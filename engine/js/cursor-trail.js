// Legacy Corp (2026-11-21): light trail behind the reticle, in the page's colour (--trail from
// <page>/theme.css, written by build_all.py: the halo's colour, or the palette's first one).
// Chosen by the project owner: reticle + trail combined (option 8 of tools/curseurs.html).
//
// A 2D canvas above the page, below the reticle. Each pointer position lives 320 ms and the trail
// is drawn from the living ones, thinner and fainter with age; no shadowBlur (costly), a wide
// faint pass then a thin bright one. Nothing is drawn, and no frame is requested, once the trail
// has faded: idle cost zero. Off on touch, with reduced motion, while loading, over form fields
// (system caret) and when the reticle is not used (editorial page without its script).
(function () {
    if (!window.matchMedia || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const root = document.documentElement, body = document.body;
    const LIFE = 320;                                   // ms a point stays in the trail

    const canvas = document.createElement('canvas');
    canvas.className = 'cursor-trail';
    canvas.setAttribute('aria-hidden', 'true');
    body.appendChild(canvas);
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    function colour() {
        const value = getComputedStyle(root).getPropertyValue('--trail').trim();
        const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(value);
        return m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : [25, 181, 255];
    }
    let rgb = null;

    function resize() {
        const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
        canvas.width = Math.round(window.innerWidth * ratio);
        canvas.height = Math.round(window.innerHeight * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }
    resize();
    window.addEventListener('resize', resize);

    function enabled() {
        if (reduceMotion.matches || root.classList.contains('is-touch')) return false;
        if (root.classList.contains('page-editorial') && !root.classList.contains('has-reticle')) return false;
        return !(body.classList.contains('is-loading') || body.classList.contains('cursor-text')
                 || body.classList.contains('cursor-hidden'));
    }

    const points = [];
    let running = false;
    window.addEventListener('mousemove', event => {
        if (!enabled()) { points.length = 0; return; }
        points.push({ x: event.clientX, y: event.clientY, t: performance.now() });
        if (!running) { running = true; canvas.style.visibility = 'visible'; requestAnimationFrame(frame); }
    }, { passive: true });

    // Phase 10: hidden while empty, so the compositor does not blend (mix-blend-mode: screen)
    // a viewport-sized empty layer over the 3D canvas on every frame.
    canvas.style.visibility = 'hidden';
    function frame(now) {
        ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
        while (points.length && now - points[0].t > LIFE) points.shift();
        if (points.length < 2) {
            points.length = Math.min(points.length, 1);
            running = false;
            canvas.style.visibility = 'hidden';
            return;
        }
        if (!rgb) rgb = colour();
        const [r, g, b] = rgb;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        for (let pass = 0; pass < 2; pass++) {          // 0: wide faint glow, 1: thin bright core
            for (let i = 1; i < points.length; i++) {
                const a = points[i - 1], p = points[i];
                const life = Math.max(0, 1 - (now - p.t) / LIFE);
                ctx.strokeStyle = pass === 0
                    ? `rgba(${r}, ${g}, ${b}, ${life * 0.22})`
                    : `rgba(${Math.min(255, r + 70)}, ${Math.min(255, g + 70)}, ${Math.min(255, b + 70)}, ${life * 0.85})`;
                ctx.lineWidth = pass === 0 ? 4 + life * 12 : 0.8 + life * 3.2;
                ctx.beginPath();
                ctx.moveTo(a.x, a.y);
                ctx.lineTo(p.x, p.y);
                ctx.stroke();
            }
        }
        requestAnimationFrame(frame);
    }
})();

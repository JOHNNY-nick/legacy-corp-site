// Legacy Corp (2026-11-20): real 3D glass behind the cards of the editorial pages
// (« Qui sommes-nous »), like the slab pinned behind the contact form of the cinematic pages.
//
// app.js is not loaded on editorial pages (it runs the whole logo cinematic), so this module
// reuses its building blocks as they are, copied without change: the glass material with its
// dispersion graft (createGlassMaterial), the smoked settings of the contact slab, the bevelled
// rounded slab (buildGlassCardGeometry: 16 px rim, 30 px radius), the studio environment
// (createGlassEnvironment) and the animated background shader, here in the page's colours
// (--ed-a/b/c from <page>/theme.css). One slab per .ed-card, pinned every frame to the card's
// DOM rectangle, with the same whisper of pointer parallax. Fixed resolution (see below).
// Without WebGL 2 (or on any error) nothing happens and the CSS glass of the cards stays.
import * as THREE from 'three';

const cardElements = [...document.querySelectorAll('.ed-card')];
const CARD_DISTANCE = 6.0, CARD_RIM_PX = 16, CARD_RADIUS_PX = 30, CARD_DEPTH = 0.08, CARD_RIM_DEPTH = 0.06;
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
// Legacy Corp (phase 10): light mode, same criteria as app.js: pixel ratio 1 and the dispersion
// graft not attached (flag around its assignment, graft unchanged).
const lightMode = (navigator.hardwareConcurrency || 8) <= 4
    || (navigator.connection && navigator.connection.saveData === true)
    || (navigator.deviceMemory !== undefined && navigator.deviceMemory <= 2);
const sizes = { width: window.innerWidth, height: window.innerHeight };
let renderer, scene, camera, slabs = [];
let mouseX = 0, mouseY = 0, targetMouseX = 0, targetMouseY = 0;

function cssColour(name, fallback) {
    const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return new THREE.Color(value || fallback);
}

// ---- copied from app.js (createGlassMaterial), unchanged ---------------------------------
function createGlassMaterial() {
    const glass = new THREE.MeshPhysicalMaterial({
        color: '#fafcff', metalness: 0.0, roughness: 0.025, transmission: 1.0, thickness: 0.48, ior: 1.46,
        attenuationColor: new THREE.Color('#edf7ff'), attenuationDistance: 8.0,
        clearcoat: 0.65, clearcoatRoughness: 0.018,
        iridescence: 0.60, iridescenceIOR: 1.3, iridescenceThicknessRange: [100, 420],
        envMapIntensity: 1.10, side: THREE.DoubleSide
    });
    if (!lightMode) {                                // phase 10: flag only
    glass.onBeforeCompile = shader => {
        shader.uniforms.uChromaticSpread = { value: 0.018 };
        shader.fragmentShader = 'uniform float uChromaticSpread;\n' + shader.fragmentShader;
        const transmission = THREE.ShaderChunk.transmission_fragment.replace(
            /vec4 transmitted = getIBLVolumeRefraction\([\s\S]*?\);/,
            `float chromaticSpread = uChromaticSpread * mix(0.35, 1.0,
                smoothstep(0.15, 0.85, 1.0 - abs(dot(n, v))));
            vec4 transmitted = getIBLVolumeRefraction(
                n, v, material.roughness, material.diffuseColor, material.specularColor, material.specularF90,
                pos, modelMatrix, viewMatrix, projectionMatrix, material.ior, material.thickness,
                material.attenuationColor, material.attenuationDistance );
            vec4 transmittedRed = getIBLVolumeRefraction(
                n, v, material.roughness, material.diffuseColor, material.specularColor, material.specularF90,
                pos, modelMatrix, viewMatrix, projectionMatrix, material.ior - chromaticSpread, material.thickness,
                material.attenuationColor, material.attenuationDistance );
            vec4 transmittedBlue = getIBLVolumeRefraction(
                n, v, material.roughness, material.diffuseColor, material.specularColor, material.specularF90,
                pos, modelMatrix, viewMatrix, projectionMatrix, material.ior + chromaticSpread, material.thickness,
                material.attenuationColor, material.attenuationDistance );
            transmitted = vec4(transmittedRed.r, transmitted.g, transmittedBlue.b,
                (transmittedRed.a + transmitted.a + transmittedBlue.a) / 3.0);`
        );
        shader.fragmentShader = shader.fragmentShader.replace('#include <transmission_fragment>', transmission);
    };
    glass.customProgramCacheKey = () => 'apple-clear-glass-edge-dispersion-v1';
    }
    return glass;
}

// ---- copied from app.js (createGlassEnvironment), unchanged -------------------------------
function createGlassEnvironment() {
    const studio = new THREE.Scene();
    studio.background = new THREE.Color('#080b10');
    const panels = [
        [2.8, 8, -4, 2, 3, '#ffffff', 2.6], [0.65, 7, 3, 1, 2, '#dceeff', 4.0], [5, 0.7, 0, 5, -1, '#ffffff', 3.5],
        [0.5, 6, -2, 0, -4, '#a78bfa', 3.0], [1.0, 5, 3, -1, -3, '#ffc2e0', 2.4], [4, 0.35, 0, -3, 3, '#92bbff', 3.0],
        [0.16, 5, -3, 0, 2, '#ffffff', 5.0], [0.35, 4, 4, 0, -2, '#ffb36b', 2.0]
    ];
    for (const [w, h, x, y, z, color, intensity] of panels) {
        const panel = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
            new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(intensity), side: THREE.DoubleSide }));
        panel.position.set(x, y, z);
        panel.lookAt(0, 0, 0);
        studio.add(panel);
    }
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(studio, 0.025, 0.1, 100).texture;
    studio.traverse(object => { if (object.isMesh) { object.geometry.dispose(); object.material.dispose(); } });
    pmrem.dispose();
}

// ---- copied from app.js (roundedRectShape, buildGlassCardGeometry), unchanged -------------
function roundedRectShape(w, h, r) {
    const shape = new THREE.Shape();
    const x = -w / 2, y = -h / 2;
    shape.moveTo(x + r, y);
    shape.lineTo(x + w - r, y);
    shape.absarc(x + w - r, y + r, r, -Math.PI / 2, 0, false);
    shape.lineTo(x + w, y + h - r);
    shape.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2, false);
    shape.lineTo(x + r, y + h);
    shape.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI, false);
    shape.lineTo(x, y + r);
    shape.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5, false);
    return shape;
}
function cardUnitsPerPixel() {
    return 2 * CARD_DISTANCE * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / sizes.height;
}
function buildGlassCardGeometry(w, h, unitsPerPixel) {
    const rim = CARD_RIM_PX * unitsPerPixel;
    const radius = Math.max(rim + 0.002, CARD_RADIUS_PX * unitsPerPixel);
    const shape = roundedRectShape(w - 2 * rim, h - 2 * rim, radius - rim);
    const geometry = new THREE.ExtrudeGeometry(shape, {
        depth: CARD_DEPTH, steps: 1, bevelEnabled: true, bevelSize: rim, bevelThickness: CARD_RIM_DEPTH,
        bevelSegments: 10, curveSegments: 18
    });
    geometry.translate(0, 0, -(CARD_DEPTH + CARD_RIM_DEPTH));
    return geometry;
}

// ---- background: the shader of app.js, in the page's colours ------------------------------
const uniforms = {
    uTime: { value: 0 }, uResolution: { value: new THREE.Vector2(sizes.width, sizes.height) },
    uMouse: { value: new THREE.Vector2() }, uScroll: { value: 0.2 }, uVelocity: { value: 0 },
    uC0: { value: null }, uC1: { value: null }, uC2: { value: null }, uC3: { value: null }, uC4: { value: null }
};
const BACKGROUND = `
    uniform float uTime; uniform vec2 uResolution; uniform vec2 uMouse; uniform float uScroll; uniform float uVelocity;
    uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uC2; uniform vec3 uC3; uniform vec3 uC4;
    mat2 rotate2d(float a) { return mat2(cos(a), -sin(a), sin(a), cos(a)); }
    float fineLine(float d, float width) { return 1.0 - smoothstep(width, width + 1.5 / uResolution.y, abs(d)); }
    vec3 chapterColor(float progress) {
        if (progress < 0.34) return mix(uC0, uC1, smoothstep(0.02, 0.32, progress));
        if (progress < 0.62) return mix(uC1, uC2, smoothstep(0.36, 0.60, progress));
        if (progress < 1.0) return mix(uC2, uC3, smoothstep(0.66, 0.94, progress));
        return mix(uC3, uC4, smoothstep(1.0, 1.2, progress));
    }
    void main() {
        vec2 uv = (gl_FragCoord.xy - 0.5 * uResolution) / uResolution.y;
        float s = uScroll; float time = uTime * 0.065;
        vec3 primary = chapterColor(s); vec3 secondary = chapterColor(min(1.22, s + 0.18));
        vec3 color = vec3(0.003, 0.005, 0.010);
        vec2 haloUv = (uv - vec2(0.16 + 0.16 * sin(s * 4.0), 0.14)) * vec2(1.20, 1.8);
        float halo = exp(-dot(haloUv, haloUv) * 2.8);
        vec2 lowerUv = (uv + vec2(0.40, 0.30)) * vec2(1.6, 2.6);
        color += primary * halo * 0.13;
        color += secondary * exp(-dot(lowerUv, lowerUv) * 2.0) * 0.04;
        vec2 p = rotate2d(-0.24 + s * 0.65) * (uv - vec2(0.06, -0.08));
        p += uMouse * 0.018;
        p.x += 0.15 * sin(p.y * 2.8 + s * 4.8 + time * 0.3);
        p.y += 0.09 * cos(p.x * 3.1 - s * 3.8 - time * 0.2);
        for (int i = 0; i < 3; i++) {
            float k = float(i);
            vec2 q = p + vec2(0.0, 0.012 * sin(time + k));
            float radius = length(q * vec2(0.90, 1.22));
            float angle = atan(q.y, q.x);
            float contour = 0.34 + k * 0.145 + 0.075 * sin(angle * 2.0 + s * 5.0 + k * 0.28) + 0.022 * cos(angle * 3.0 - time);
            float d = radius - contour;
            float arc = smoothstep(-0.65, 0.65, sin(angle + k * 0.55 + s * 3.5));
            vec3 tint = mix(primary, secondary, k * 0.38);
            float body = exp(-pow(d * 25.0, 2.0));
            float shoulder = exp(-pow((d + 0.018) * 13.0, 2.0));
            color += tint * (body * 0.10 + shoulder * 0.025) * arc;
            color += mix(tint, vec3(0.72, 0.82, 0.94), 0.20) * fineLine(d, 0.0008) * arc * (0.16 + uVelocity * 0.06);
        }
        vec2 gridUv = rotate2d(-0.20 + s * 0.18) * uv + vec2(s * 0.08, s * 0.16);
        vec2 cell = abs(fract(gridUv * 10.0) - 0.5);
        float grid = max(fineLine((0.5 - cell.x) / 10.0, 0.0002), fineLine((0.5 - cell.y) / 10.0, 0.0002));
        color += primary * grid * smoothstep(0.28, 0.80, length(uv)) * 0.025;
        float vignette = 1.0 - smoothstep(0.36, 1.20, length(uv * vec2(0.8, 1.0)));
        color *= mix(0.25, 1.0, vignette);
        gl_FragColor = vec4(color, 1.0);
    }`;

function createBackground() {
    const a = cssColour('--ed-a', '#2f7dff'), b = cssColour('--ed-b', '#3b2bd8'), c = cssColour('--ed-c', '#7a2bff');
    [a, b, c, b, a].forEach((colour, i) => { uniforms[`uC${i}`].value = colour; });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShaderMaterial({
        vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: BACKGROUND, uniforms, depthWrite: false, depthTest: false
    }));
    mesh.position.set(0, 0, -8);
    mesh.renderOrder = -10;
    camera.add(mesh);
}

// ---- slabs pinned to the cards -------------------------------------------------------------
function createSlabs() {
    for (const element of cardElements) {
        // the contact slab's smoked, frosted variant (createGlassCard in app.js)
        const glass = createGlassMaterial();
        glass.side = THREE.FrontSide;
        glass.color.set('#9ea6b8');
        glass.roughness = 0.34;
        glass.thickness = 0.35;
        glass.attenuationColor.set('#2b1f2f');
        glass.attenuationDistance = 1.8;
        glass.clearcoat = 1.0;
        glass.clearcoatRoughness = 0.14;
        glass.iridescence = 0.18;
        glass.envMapIntensity = 0.55;
        const mesh = new THREE.Mesh(buildGlassCardGeometry(1, 1, 1), glass);
        mesh.userData = { w: 0, h: 0, element };
        camera.add(mesh);
        slabs.push(mesh);
    }
}
function updateSlabs(fading = true) {
    const upp = cardUnitsPerPixel();
    for (const slab of slabs) {
        const rect = slab.userData.element.getBoundingClientRect();
        // the slab appears with its card (fade of .ed-card, editorial.js), by scale, not opacity:
        // a transmissive material cannot fade without losing its refraction
        // Phase 10: the computed opacity is read only while a card may be fading (a class changed
        // less than 1.4 s ago); otherwise the last value holds, no style recalculation per frame.
        if (fading || slab.userData.shown === undefined) slab.userData.shown = Number(getComputedStyle(slab.userData.element).opacity);
        const shown = slab.userData.shown;
        slab.visible = shown > 0.02 && rect.bottom > -40 && rect.top < sizes.height + 40;
        if (!slab.visible) continue;
        const w = rect.width * upp, h = rect.height * upp;
        if (Math.abs(slab.userData.w - w) > 0.003 || Math.abs(slab.userData.h - h) > 0.003) {
            slab.geometry.dispose();
            slab.geometry = buildGlassCardGeometry(w, h, upp);
            slab.userData.w = w; slab.userData.h = h;
        }
        const cx = rect.left + rect.width / 2 - sizes.width / 2;
        const cy = sizes.height / 2 - (rect.top + rect.height / 2);
        slab.position.set(cx * upp, cy * upp, -CARD_DISTANCE);
        slab.rotation.set(-mouseY * 0.02, mouseX * 0.025, 0);
        slab.scale.setScalar(0.9 + 0.1 * shown);
    }
}

// ---- resolution: fixed (2026-11-21) ---------------------------------------------------------
// The adaptive rule of app.js is not used here: every change of pixel ratio reallocates the
// drawing buffer and the transmission target, and froze the page (and the reticle) for about
// 0.8 s each time. Two slabs do not need it: the screen's definition, capped at 1.5.
const quality = { ratio: Math.min(window.devicePixelRatio || 1, lightMode ? 1 : 1.5) };
function setRatio(ratio) {
    quality.ratio = ratio;
    renderer.setPixelRatio(ratio);
    renderer.getDrawingBufferSize(uniforms.uResolution.value);
}

// ---- loop ----------------------------------------------------------------------------------
let lastFrameAt = 0, lastInputAt = performance.now(), clockStart = performance.now(), revealAt = 0;
let scrollRange = 1;                                  // phase 10: cached, not read every frame
const measureScroll = () => { scrollRange = Math.max(1, document.documentElement.scrollHeight - sizes.height); };
new MutationObserver(() => { revealAt = performance.now(); measureScroll(); })
    .observe(document.querySelector('.ed-main') || document.body, { subtree: true, attributeFilter: ['class'] });
for (const event of ['scroll', 'pointermove', 'resize', 'keydown']) {
    window.addEventListener(event, () => { lastInputAt = performance.now(); }, { passive: true });
}
window.addEventListener('pointermove', event => {
    targetMouseX = (event.clientX / sizes.width) * 2 - 1;
    targetMouseY = (event.clientY / sizes.height) * 2 - 1;
}, { passive: true });
window.addEventListener('resize', () => {
    sizes.width = window.innerWidth; sizes.height = window.innerHeight;
    camera.aspect = sizes.width / sizes.height;
    camera.updateProjectionMatrix();
    renderer.setSize(sizes.width, sizes.height);
    setRatio(Math.min(window.devicePixelRatio || 1, lightMode ? 1 : 1.5));
    measureScroll();
});

function animate(now = performance.now()) {
    requestAnimationFrame(animate);
    if (document.hidden) return;
    // a card still fading in keeps the full frame rate (its slab follows it)
    const fading = now - revealAt < 1400;
    const active = now - lastInputAt < 1500 || fading;
    // phase 10: at rest 8 fps (was 30), enough for the very slow background drift (uTime × 0.065)
    const fps = active ? 60 : (reduceMotion ? 4 : 8);
    if (lastFrameAt && now - lastFrameAt < 1000 / fps - 1) return;
    const dt = lastFrameAt ? Math.min(0.1, (now - lastFrameAt) / 1000) : 0.016;
    lastFrameAt = now;
    const k = reduceMotion ? 1 : 1 - Math.pow(1 - 0.05, dt * 60);
    mouseX += (targetMouseX - mouseX) * k;
    mouseY += (targetMouseY - mouseY) * k;
    uniforms.uScroll.value = 0.12 + 0.5 * (window.scrollY / scrollRange);
    uniforms.uTime.value = reduceMotion ? 0 : (now - clockStart) / 1000;
    uniforms.uMouse.value.set(mouseX, -mouseY);
    updateSlabs(fading);
    renderer.render(scene, camera);
}

function supportsWebGL2() {
    try {
        const gl = document.createElement('canvas').getContext('webgl2');
        if (!gl) return false;
        // 2026-12-02: no loseContext() on the test context (Firefox logged « WebGL context was lost. »)
        return true;
    } catch (error) { return false; }
}

function start() {
    const canvas = document.createElement('canvas');
    canvas.className = 'ed-webgl';
    canvas.setAttribute('aria-hidden', 'true');
    // antialias off (2026-11-21): a multisampled canvas on top of the multisampled transmission
    // target made the browser compositor wait on the GPU for 1 to 1.5 s, about twice every three
    // screen changes (page and reticle frozen). Off: no freeze measured in 5 runs. The slab edges
    // stay smooth: the bevel catches the light over 16 px, and the canvas runs at the screen's DPR.
    renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
    // phase 10: a lost context hides the canvas, the CSS glass of the cards stays
    canvas.addEventListener('webglcontextlost', () => {
        document.documentElement.classList.remove('has-glass-cards');
        canvas.remove();
    }, { once: true });
    renderer.setSize(sizes.width, sizes.height);
    setRatio(quality.ratio);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 2.2;
    scene = new THREE.Scene();
    scene.background = new THREE.Color('#000000');
    camera = new THREE.PerspectiveCamera(50, sizes.width / sizes.height, 0.1, 100);
    scene.add(camera);
    scene.add(new THREE.AmbientLight('#ffffff', 0.1));
    const key = new THREE.DirectionalLight('#ffffff', 3.0);
    key.position.set(-3, 4, 2);
    camera.add(key);
    const rim = new THREE.DirectionalLight('#e3f2ff', 4.0);
    rim.position.set(4, 1, -2);
    camera.add(rim);
    createGlassEnvironment();
    createBackground();
    createSlabs();
    // Warm-up under the preloader (2026-11-21). The cards start hidden (they fade in,
    // editorial.js) and compile() skips hidden objects, so the glass shader, the transmission
    // target and its background variant were only built when the first card appeared: the page
    // and the reticle froze for 1.3 to 2 s. Now card-sized slabs (a 1 × 1 one is empty, culled)
    // are drawn in front of the camera, in the page, for a few real frames, and readPixels waits
    // for the GPU to finish them, all before the preloader lets go.
    const upp = cardUnitsPerPixel();
    for (const slab of slabs) {
        slab.geometry.dispose();
        slab.geometry = buildGlassCardGeometry(600 * upp, 400 * upp, upp);
        slab.userData.w = slab.userData.h = 0;  // rebuilt at the card's size on the first update
        slab.visible = true;
        slab.position.set(0, 0, -CARD_DISTANCE);
    }
    document.body.prepend(canvas);
    renderer.compile(scene, camera);
    const gl = renderer.getContext(), pixel = new Uint8Array(4);
    let warm = 0;
    const warmUp = () => {
        renderer.render(scene, camera);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);   // wait for the GPU
        if (++warm < 3) { requestAnimationFrame(warmUp); return; }
        measureScroll();
        updateSlabs();
        document.documentElement.classList.add('has-glass-cards');
        animate();
        // first real frame drawn: the preloader of editorial.html may finish
        requestAnimationFrame(() => { if (window.__glassLoader) window.__glassLoader.done(); });
    };
    warmUp();
}

if (cardElements.length && supportsWebGL2()) {
    try { start(); } catch (error) {
        console.warn('[legacy] verre 3D des fiches indisponible, verre CSS conservé :', error.message);
        document.documentElement.classList.remove('has-glass-cards');
    }
}

import * as THREE from 'three';
import { SVGLoader } from 'three/examples/jsm/loaders/SVGLoader.js';

// ---- Site configuration ------------------------------------------------------
// Written by tools/build_site.py. `shapes` holds ONE silhouette in the normal case:
// it decomposes into fragments then recomposes into itself, and stays the same object
// for the whole scroll. Give two silhouettes instead and the scroll morphs from the
// first into the second (legacy behaviour). Any SVG with one outer contour (plus
// optional holes or separate solids) works — from tools/make_shape.py, hand-authored,
// or a real logo. `palette` colours the five chapters of the background, from the hero
// to the contact section.
// Legacy Corp (phase 04): the object lives in each page's own config.js, resolved through
// that page's import map ("legacy/config"), so one shared app.js serves every page.
// Same keys as before: { shapes, palette, fragments }.
import SITE from 'legacy/config';

const SINGLE_SHAPE = SITE.shapes.length === 1;
// Legacy Corp (phase 05): optional per-page framing, `frame` in config.js. `x` = sideways
// shift of the object per chapter in landscape (engine defaults below), `radius` = added
// to the landscape orbit distance (positive = object smaller), `portrait_radius` the same
// for portrait screens (phase 06), `tablet_radius` for landscape screens narrower than 16:10 (phase 10).
const FRAME = { x: [-1.5, 1.5, -1.8, -1.4], radius: 0, portrait_radius: 0, tablet_radius: 0, ...(SITE.frame || {}) };
// Legacy Corp (phase 10): light mode (cahier technique §5). On a modest device (≤ 4 cores,
// data saver, ≤ 2 GB) the drawing buffer stays at device pixel ratio 1 and the dispersion graft
// is NOT attached to the glass (flag around its assignment in createGlassMaterial; the graft
// itself is untouched). During the visit, under 30 fps for 2 s at the lowest ratio switches light
// mode on (one recompile); still under 30 fps in light mode: the page without 3D.
let lightMode = (navigator.hardwareConcurrency || 8) <= 4
    || (navigator.connection && navigator.connection.saveData === true)
    || (navigator.deviceMemory !== undefined && navigator.deviceMemory <= 2);
const glassMaterials = [];                            // materials built by createGlassMaterial
// Legacy Corp (phase 10): prefers-reduced-motion stops what moves on its own (pointer tilt,
// drifting sparks, background drift, counting figures). Scroll still drives the object.
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

const shapeSources = await Promise.all(SITE.shapes.map(async (path) => {
    const response = await fetch(new URL(path, document.baseURI));
    if (!response.ok) throw new Error(`Unable to load ${path}`);
    return response.text();
}));

// One shape means the morph targets the silhouette itself: the fragments fly apart and
// come back to exactly where they left. Using the same source on both ends keeps the
// rest of the engine untouched — the correspondence it builds is simply the identity.
// (build_monofichier.py replaces the block above with a literal of the same length, so
// the two ends are derived here rather than by fetching the file twice.)
const openingSource = shapeSources[0];
const finalSource = SINGLE_SHAPE ? shapeSources[0] : shapeSources[1];

// ---- Tunables ---------------------------------------------------------------
const LOGO_HEIGHT = 3.1;                              // opening shape, world units
const LOGO_DEPTH = 0.44;
const LOGO_BEVEL = { size: 0.042, thickness: 0.052 };
// With a single shape the recomposed prism must match the one that broke apart, down to
// the bevel: any difference would read as the object quietly resizing mid-scroll.
const ICON_SIZE = SINGLE_SHAPE ? LOGO_HEIGHT : 2.9;   // final shape
const ICON_DEPTH = SINGLE_SHAPE ? LOGO_DEPTH : 0.50;
const ICON_BEVEL = SINGLE_SHAPE ? LOGO_BEVEL : { size: 0.028, thickness: 0.038 };
const SEAM_BEVEL = 0.006;                             // bevel while fragments merge

const canvas = document.querySelector('#webgl');
let scene, camera, renderer;
let modelPivot;    // pivot group for perfect center-rotation
const logoPieces = [];
let wholeBody;     // the opening shape, whole, while it is still assembled
let glassIcon;     // single final prism: the whole final shape
let iconOutline = [];                    // final outline, world units, centred
let iconHoles = [];                      // its holes, punched once the fragments merge
let lastLogoMorph = -1;
const clock = new THREE.Clock();
let currentScroll = 0;   // smoothed accumulated scroll for lerping
let currentContact = 0, targetContact = 0;   // 0..1 progress into the contact chapter
const stageElement = document.querySelector('.scroll-stage');
const contactSection = document.querySelector('#contact');
const contactCardElement = document.querySelector('.contact-card');
let glassCard;                 // liquid-glass slab pinned behind the contact card
let cardGlass;                 // its smoked, frosted material
const CARD_DISTANCE = 6.0;     // camera-space depth of the slab's front face
const CARD_RIM_PX = 16, CARD_RADIUS_PX = 30, CARD_DEPTH = 0.08, CARD_RIM_DEPTH = 0.06;

let mouseX = 0, mouseY = 0, targetMouseX = 0, targetMouseY = 0;

let cursorX = window.innerWidth / 2,  cursorY = window.innerHeight / 2;
let outerCursorX = window.innerWidth / 2, outerCursorY = window.innerHeight / 2;

let bgMaterial, bgMesh;
const paletteUniforms = Object.fromEntries(SITE.palette.map((hex, index) =>
    [`uC${index}`, { value: new THREE.Color(hex) }]));
const shaderUniforms = {
    ...paletteUniforms,
    uTime: { value: 0 },
    uResolution: { value: new THREE.Vector2(window.innerWidth, window.innerHeight) },
    uMouse: { value: new THREE.Vector2(0, 0) },
    uScroll: { value: 0 },
    uVelocity: { value: 0 }
};

let sparkParticles;
const sparkCount = 450;
const sparkData = [];

const sizes = { width: window.innerWidth, height: window.innerHeight };

const V2 = (x = 0, y = 0) => new THREE.Vector2(x, y);
const cross2 = (a, b) => a.x * b.y - a.y * b.x;
const lerp = THREE.MathUtils.lerp;


function createSparkTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 16; canvas.height = 16;
    const ctx = canvas.getContext('2d');
    const gradient = ctx.createRadialGradient(8, 8, 0, 8, 8, 8);
    gradient.addColorStop(0, 'rgba(255, 255, 255, 1)');
    gradient.addColorStop(0.25, 'rgba(255, 255, 255, 0.85)');
    gradient.addColorStop(0.6, 'rgba(255, 255, 255, 0.3)');
    gradient.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 16, 16);
    return new THREE.CanvasTexture(canvas);
}

function createSparks() {
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(sparkCount * 3);
    const colors = new Float32Array(sparkCount * 3);

    for (let i = 0; i < sparkCount; i++) {
        const x = (Math.random() - 0.5) * 6.5;
        const y = (Math.random() - 0.5) * 5.0 - 0.5;
        const z = (Math.random() - 0.5) * 6.5;
        positions[i * 3] = x;
        positions[i * 3 + 1] = y;
        positions[i * 3 + 2] = z;

        if (Math.random() < 0.6) {
            // cold white glass dust
            colors[i * 3] = 0.82 + Math.random() * 0.18;
            colors[i * 3 + 1] = 0.90 + Math.random() * 0.10;
            colors[i * 3 + 2] = 1.0;
        } else {
            // soft violet-pink accents (matches the background palette)
            colors[i * 3] = 0.78 + Math.random() * 0.12;
            colors[i * 3 + 1] = 0.50 + Math.random() * 0.15;
            colors[i * 3 + 2] = 1.0;
        }

        sparkData.push({
            speedX: (Math.random() - 0.5) * 0.4,
            speedY: 0.15 + Math.random() * 0.3,
            speedZ: (Math.random() - 0.5) * 0.4,
            swaySpeed: 0.5 + Math.random() * 1.5,
            swayRadius: 0.05 + Math.random() * 0.15,
            phase: Math.random() * Math.PI * 2
        });
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));

    const material = new THREE.PointsMaterial({
        size: 0.025,
        vertexColors: true,
        transparent: true,
        opacity: 0.40,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        map: createSparkTexture()
    });

    sparkParticles = new THREE.Points(geometry, material);
    scene.add(sparkParticles);
}

// Procedural studio environment: long softboxes produce clear, spectral reflections.
// It lights the glass without replacing the scrolling background.
function createGlassEnvironment() {
    const studio = new THREE.Scene();
    studio.background = new THREE.Color('#080b10');
    const panels = [
        [2.8, 8, -4, 2, 3, '#ffffff', 2.6],
        [0.65, 7, 3, 1, 2, '#dceeff', 4.0],
        [5, 0.7, 0, 5, -1, '#ffffff', 3.5],
        [0.5, 6, -2, 0, -4, '#a78bfa', 3.0],
        [1.0, 5, 3, -1, -3, '#ffc2e0', 2.4],
        [4, 0.35, 0, -3, 3, '#92bbff', 3.0],
        [0.16, 5, -3, 0, 2, '#ffffff', 5.0],
        [0.35, 4, 4, 0, -2, '#ffb36b', 2.0]
    ];
    for (const [w, h, x, y, z, color, intensity] of panels) {
        const panel = new THREE.Mesh(
            new THREE.PlaneGeometry(w, h),
            new THREE.MeshBasicMaterial({
                color: new THREE.Color(color).multiplyScalar(intensity),
                side: THREE.DoubleSide
            })
        );
        panel.position.set(x, y, z);
        panel.lookAt(0, 0, 0);
        studio.add(panel);
    }
    const pmrem = new THREE.PMREMGenerator(renderer);
    const environment = pmrem.fromScene(studio, 0.025, 0.1, 100);
    scene.environment = environment.texture;
    studio.traverse(object => {
        if (object.isMesh) {
            object.geometry.dispose();
            object.material.dispose();
        }
    });
    pmrem.dispose();
}

function createGlassMaterial() {
    const glass = new THREE.MeshPhysicalMaterial({
        color: '#fafcff',
        metalness: 0.0,
        roughness: 0.025,
        transmission: 1.0,
        thickness: 0.48,
        ior: 1.46,
        attenuationColor: new THREE.Color('#edf7ff'),
        attenuationDistance: 8.0,
        clearcoat: 0.65,
        clearcoatRoughness: 0.018,
        iridescence: 0.60,
        iridescenceIOR: 1.3,
        iridescenceThicknessRange: [100, 420],
        envMapIntensity: 1.10,
        side: THREE.DoubleSide
    });
    // r160 has no built-in dispersion parameter. Split only the object's
    // transmitted light into three slightly different refractive indices.
    // Legacy Corp (phase 10): not attached in light mode (flag only, graft unchanged).
    glassMaterials.push(glass);
    if (!lightMode) {
    glass.onBeforeCompile = shader => {
        shader.uniforms.uChromaticSpread = { value: 0.018 };
        shader.fragmentShader = 'uniform float uChromaticSpread;\n' + shader.fragmentShader;
        const transmission = THREE.ShaderChunk.transmission_fragment.replace(
            /vec4 transmitted = getIBLVolumeRefraction\([\s\S]*?\);/,
            `// Keep the front faces clear, with spectral accents on grazing edges.
            float chromaticSpread = uChromaticSpread * mix(0.35, 1.0,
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

// ---- 2D contour helpers ------------------------------------------------------

// Remove near-duplicate and collinear vertices, force counter-clockwise order.
function cleanContour(points, epsilon = 1e-4) {
    const contour = [];
    for (const p of points) {
        if (!contour.length || contour[contour.length - 1].distanceTo(p) > epsilon) contour.push(p.clone());
    }
    while (contour.length > 1 && contour[0].distanceTo(contour[contour.length - 1]) <= epsilon) contour.pop();
    const result = contour.filter((p, i) => {
        const prev = contour[(i - 1 + contour.length) % contour.length];
        const next = contour[(i + 1) % contour.length];
        return Math.abs(cross2(p.clone().sub(prev), next.clone().sub(p))) > 1e-7;
    });
    if (THREE.ShapeUtils.isClockWise(result)) result.reverse();
    return result;
}

// Sutherland-Hodgman clipping against a convex set of half-planes.
function clipContour(points, halfPlanes) {
    let polygon = points.map(p => p.clone());
    for (const { origin, normal } of halfPlanes) {
        const clipped = [];
        for (let i = 0; i < polygon.length; i++) {
            const p = polygon[i], q = polygon[(i + 1) % polygon.length];
            const dp = p.clone().sub(origin).dot(normal), dq = q.clone().sub(origin).dot(normal);
            if (dp >= 0) clipped.push(p);
            if ((dp >= 0) !== (dq >= 0)) clipped.push(p.clone().lerp(q, dp / (dp - dq)));
        }
        polygon = clipped;
        if (!polygon.length) break;
    }
    return cleanContour(polygon);
}

// Convex sector between two rays (counter-clockwise, less than 180 degrees apart).
function wedgeHalfPlanes(center, startDeg, endDeg) {
    const dir = deg => V2(Math.cos(THREE.MathUtils.degToRad(deg)), Math.sin(THREE.MathUtils.degToRad(deg)));
    const a = dir(startDeg), b = dir(endDeg);
    return [{ origin: center, normal: V2(-a.y, a.x) }, { origin: center, normal: V2(b.y, -b.x) }];
}

// Local contour around the bounding-box centre, plus that centre as a home position.
function recentre(points) {
    const centre = new THREE.Box2().setFromPoints(points).getCenter(V2());
    return {
        contour: points.map(p => p.clone().sub(centre)),
        home: new THREE.Vector3(centre.x, centre.y, 0)
    };
}

// Final shape: outline plus its holes, each scaled by holeScale (0 = not punched yet).
function makeIconPrism(bevelSize, bevelThickness, holeScale) {
    const shape = new THREE.Shape(iconOutline);
    if (holeScale > 0.02) {
        for (const hole of iconHoles) {
            const centre = new THREE.Box2().setFromPoints(hole).getCenter(V2());
            shape.holes.push(new THREE.Path(hole.map(p =>
                p.clone().sub(centre).multiplyScalar(holeScale).add(centre))));
        }
    }
    const geometry = new THREE.ExtrudeGeometry(shape, {
        depth: ICON_DEPTH, steps: 1, bevelEnabled: true, bevelSize, bevelThickness,
        bevelSegments: 6, curveSegments: 24
    });
    geometry.translate(0, 0, -ICON_DEPTH / 2);
    return geometry;
}


function makePrism(points, depth, bevelSize, bevelThickness) {
    const geometry = new THREE.ExtrudeGeometry(new THREE.Shape(points), {
        depth, steps: 1, bevelEnabled: true, bevelSize, bevelThickness,
        bevelSegments: 6, curveSegments: 24
    });
    geometry.translate(0, 0, -depth / 2);
    return geometry;
}

// ---- Morph correspondence ----------------------------------------------------

// Radial matching around each polygon's visibility kernel: fold-free morphs
// for star-shaped fragments. Throws when a kernel does not exist.
function matchRadially(source, target) {
    const prepare = points => {
        const contour = points.filter((p, i) => i === 0 || p.distanceToSquared(points[i - 1]) > 1e-12);
        if (contour[0].distanceToSquared(contour[contour.length - 1]) < 1e-12) contour.pop();
        if (THREE.ShapeUtils.isClockWise(contour)) contour.reverse();
        let kernel = [V2(-10, -10), V2(10, -10), V2(10, 10), V2(-10, 10)];
        for (let i = 0; i < contour.length; i++) {
            const a = contour[i], edge = contour[(i + 1) % contour.length].clone().sub(a);
            const clipped = [];
            for (let j = 0; j < kernel.length; j++) {
                const p = kernel[j], q = kernel[(j + 1) % kernel.length];
                const dp = cross2(edge, p.clone().sub(a)), dq = cross2(edge, q.clone().sub(a));
                if (dp >= -1e-10) clipped.push(p);
                if ((dp >= 0) !== (dq >= 0)) clipped.push(p.clone().lerp(q, dp / (dp - dq)));
            }
            kernel = clipped;
        }
        if (!kernel.length) throw new Error('Contour has no visibility kernel.');
        const center = kernel.reduce((sum, p) => sum.add(p), V2()).multiplyScalar(1 / kernel.length);
        return { contour, center };
    };
    const a = prepare(source), b = prepare(target);
    const angle = (p, center) => (Math.atan2(p.y - center.y, p.x - center.x) + Math.PI * 2) % (Math.PI * 2);
    const angles = [...a.contour.map(p => angle(p, a.center)), ...b.contour.map(p => angle(p, b.center)),
        ...Array.from({ length: 32 }, (_, i) => i / 32 * Math.PI * 2)].sort((x, y) => x - y)
        .filter((value, i, values) => i === 0 || value - values[i - 1] > 1e-8);
    const sample = ({ contour, center }, angle) => {
        const direction = V2(Math.cos(angle), Math.sin(angle));
        let distance = Infinity;
        for (let i = 0; i < contour.length; i++) {
            const p = contour[i], edge = contour[(i + 1) % contour.length].clone().sub(p);
            const denominator = cross2(direction, edge);
            if (Math.abs(denominator) < 1e-12) continue;
            const relative = p.clone().sub(center);
            const t = cross2(relative, edge) / denominator;
            const u = cross2(relative, direction) / denominator;
            if (t >= 0 && u >= -1e-8 && u <= 1 + 1e-8) distance = Math.min(distance, t);
        }
        if (!isFinite(distance)) throw new Error('Ray missed the contour.');
        return center.clone().addScaledVector(direction, distance);
    };
    return angles.map(angle => ({ source: sample(a, angle), target: sample(b, angle) }));
}

// Fallback for arbitrary polygons: equal arc-length resampling with the best
// rotational alignment. Works for any simple contour, may fold on wild shapes.
function matchByArcLength(source, target, samples = 160) {
    const resample = points => {
        const lengths = [0];
        for (let i = 0; i < points.length; i++) {
            lengths.push(lengths[i] + points[i].distanceTo(points[(i + 1) % points.length]));
        }
        const total = lengths[points.length];
        const out = [];
        let segment = 0;
        for (let i = 0; i < samples; i++) {
            const d = i / samples * total;
            while (segment < points.length - 1 && lengths[segment + 1] < d) segment++;
            const p = points[segment], q = points[(segment + 1) % points.length];
            const span = lengths[segment + 1] - lengths[segment];
            out.push(p.clone().lerp(q, span > 0 ? (d - lengths[segment]) / span : 0));
        }
        return out;
    };
    const a = resample(source), b = resample(target);
    let best = 0, bestCost = Infinity;
    for (let k = 0; k < samples; k++) {
        let cost = 0;
        for (let i = 0; i < samples; i++) cost += a[i].distanceToSquared(b[(i + k) % samples]);
        if (cost < bestCost) { bestCost = cost; best = k; }
    }
    return a.map((p, i) => ({ source: p, target: b[(i + best) % samples] }));
}

function matchMorphContours(source, target, name) {
    try {
        return matchRadially(source, target);
    } catch (error) {
        console.warn(`[glass] radial morph unavailable for "${name}" (${error.message}); using arc-length matching.`);
        return matchByArcLength(source, target);
    }
}

// ---- Reading a shape ---------------------------------------------------------
// Any SVG works. The largest contour is the outline; contours inside it are holes;
// anything else is a separate solid (the leaf of an apple, the dot of an i).
function pointInPolygon(point, polygon) {
    let inside = false;
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
        const a = polygon[i], b = polygon[j];
        if ((a.y > point.y) !== (b.y > point.y)
            && point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x) inside = !inside;
    }
    return inside;
}

function parseShape(svgText) {
    const svg = new SVGLoader().parse(svgText);
    const contours = svg.paths
        .flatMap(path => path.subPaths.map(sub => cleanContour(sub.getPoints(6).map(p => V2(p.x, -p.y)))))
        .filter(contour => contour.length >= 3 && Math.abs(THREE.ShapeUtils.area(contour)) > 1e-9)
        .sort((a, b) => Math.abs(THREE.ShapeUtils.area(b)) - Math.abs(THREE.ShapeUtils.area(a)));
    if (!contours.length) throw new Error('This SVG has no closed contour.');
    const [outline, ...rest] = contours;
    const holes = [], extras = [];
    for (const contour of rest) {
        const centre = new THREE.Box2().setFromPoints(contour).getCenter(V2());
        (pointInPolygon(centre, outline) ? holes : extras).push(contour);
    }
    return { outline, holes, extras };
}

// Centre a shape on the origin and scale it to `height` world units.
function fitShape(shape, height) {
    const bounds = new THREE.Box2().setFromPoints(
        [shape.outline, ...shape.holes, ...shape.extras].flat());
    const centre = bounds.getCenter(V2());
    const size = bounds.getSize(V2());
    const scale = height / Math.max(size.x, size.y);
    const fit = contour => contour.map(p => p.clone().sub(centre).multiplyScalar(scale));
    return { outline: fit(shape.outline), holes: shape.holes.map(fit), extras: shape.extras.map(fit) };
}

// Visibility kernel of a polygon: from any point of it the whole contour is visible.
// A non-empty kernel is what makes the radial morph fold-free.
function visibilityKernel(points) {
    const contour = points.slice();
    if (THREE.ShapeUtils.isClockWise(contour)) contour.reverse();
    const span = new THREE.Box2().setFromPoints(contour).getSize(V2()).length() * 2 + 1;
    let kernel = [V2(-span, -span), V2(span, -span), V2(span, span), V2(-span, span)];
    for (let i = 0; i < contour.length; i++) {
        const a = contour[i];
        const edge = contour[(i + 1) % contour.length].clone().sub(a);
        const clipped = [];
        for (let j = 0; j < kernel.length; j++) {
            const p = kernel[j], q = kernel[(j + 1) % kernel.length];
            const dp = cross2(edge, p.clone().sub(a)), dq = cross2(edge, q.clone().sub(a));
            if (dp >= -1e-10) clipped.push(p);
            if ((dp >= 0) !== (dq >= 0)) clipped.push(p.clone().lerp(q, dp / (dp - dq)));
        }
        kernel = clipped;
        if (!kernel.length) return [];
    }
    return kernel;
}

// Cut a contour into `count` radial fragments. The start angle is chosen by scanning:
// the winner is the split whose worst fragment has the largest visibility kernel, so
// the morph stays fold-free on shapes this code has never seen.
function partitionContour(outline, count) {
    if (count <= 1) return [outline];
    const centre = new THREE.Box2().setFromPoints(outline).getCenter(V2());
    const step = 360 / count;
    let best = null;
    for (let offset = 0; offset < step - 0.001; offset += 5) {
        const pieces = [];
        let worst = Infinity;
        for (let i = 0; i < count; i++) {
            const piece = clipContour(outline,
                wedgeHalfPlanes(centre, offset + i * step, offset + (i + 1) * step));
            if (piece.length < 3) { worst = -1; break; }
            const kernel = visibilityKernel(piece);
            const ratio = kernel.length
                ? Math.abs(THREE.ShapeUtils.area(kernel)) / Math.abs(THREE.ShapeUtils.area(piece)) : 0;
            worst = Math.min(worst, ratio);
            pieces.push(piece);
        }
        if (worst >= 0 && (!best || worst > best.worst)) best = { worst, pieces };
    }
    if (!best) throw new Error(`Could not split this shape into ${count} fragments.`);
    if (best.worst === 0) {
        console.warn('[glass] a fragment has no visibility kernel; using arc-length morphing there.');
    }
    return best.pieces;
}

// Fragments of a fitted shape: radial wedges of the outline plus any separate solids,
// ordered by angle so both shapes are matched fragment to fragment along short paths.
function shapeFragments(fit, count) {
    const wedges = Math.max(1, count - fit.extras.length);
    // Separate solids are tagged: they stay visible while the outline is assembled.
    const extras = fit.extras.map(contour => Object.assign(contour.slice(), { isExtra: true }));
    const pieces = [...partitionContour(fit.outline, wedges), ...extras].slice(0, Math.max(1, count));
    const angle = contour => {
        const c = new THREE.Box2().setFromPoints(contour).getCenter(V2());
        return (Math.atan2(c.y, c.x) + Math.PI * 2) % (Math.PI * 2);
    };
    return pieces.sort((a, b) => angle(a) - angle(b));
}

// Legacy Corp (2026-11-20): optional `glass_halo` { colors: [centre, …, edge], size, strength,
// y } — a soft glow behind the object, like the flame around the Kratos logo. A camera-facing
// sprite in the object's group, drawn from a radial gradient painted once on a canvas (no
// file, no request). Additive and NOT transparent, so three.js renders it with the opaque
// objects: it is part of the transmission pass and is seen through the glass, refracted, as
// well as around it. The glass material, the morph and the shaders are untouched.
function setupGlassHalo() {
    const spec = SITE.glass_halo;
    if (!spec) return;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 256;
    const ctx = canvas.getContext('2d');
    const gradient = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
    const colours = spec.colors || ['#ffb15a', '#ff5a1a'];
    colours.forEach((hex, index) => {
        const c = new THREE.Color(hex);
        const t = index / colours.length;                     // the last stop fades to nothing
        gradient.addColorStop(t, `rgba(${c.r * 255}, ${c.g * 255}, ${c.b * 255}, ${(1 - t) ** 1.6})`);
    });
    gradient.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 256, 256);
    const map = new THREE.CanvasTexture(canvas);
    map.colorSpace = THREE.SRGBColorSpace;
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
        map, blending: THREE.AdditiveBlending, transparent: false, depthWrite: false,
        color: new THREE.Color(1, 1, 1).multiplyScalar(spec.strength ?? 0.8),   // intensity
    }));
    const size = (spec.size ?? 2.2) * LOGO_HEIGHT;
    halo.scale.set(size, size, 1);
    halo.position.set(0, spec.y ?? 0, -1.2);               // behind the glass
    halo.renderOrder = -1;
    modelPivot.add(halo);
}

// ---- Building the two glass shapes -------------------------------------------
function createGlassLogo() {
    createGlassEnvironment();
    modelPivot = new THREE.Group();
    modelPivot.position.y = -0.3;
    scene.add(modelPivot);

    const glass = createGlassMaterial();
    // Legacy Corp (phase 06): optional per-page tint of the object only (not the contact
    // card), `glass_tint` in config.js (§4 bis). Material colour and absorption only: the
    // dispersion graft (onBeforeCompile) and the shaders are untouched. Absent = neutral glass.
    if (SITE.glass_tint) {
        const tint = new THREE.Color(SITE.glass_tint);
        glass.attenuationColor.copy(tint);
        glass.attenuationDistance = SITE.glass_tint_distance || 2.5;
        glass.color.lerp(tint, SITE.glass_tint_mix ?? 0.6);
        // A faint glow in the tint: on the near-black stage, absorption alone only darkens.
        glass.emissive.copy(tint).multiplyScalar(SITE.glass_tint_glow ?? 0.35);
    }
    setupGlassPaint(glass);
    const logo = new THREE.Group();
    // Legacy Corp (2026-11-20): `glass_rotation` [x, y, z] overrides the resting angle of the
    // object (a logo can face the camera); absent = the template's three-quarter view.
    logo.rotation.set(...(SITE.glass_rotation || [-0.08, 0.28, -0.08]));
    modelPivot.add(logo);
    setupGlassHalo();

    const opening = fitShape(parseShape(openingSource), LOGO_HEIGHT);
    const final = fitShape(parseShape(finalSource), ICON_SIZE);
    iconOutline = final.outline;
    iconHoles = final.holes;

    // Assembled opening shape: one watertight prism, holes included, so the mark is
    // exact before it breaks apart. Fragments ignore holes while they are separated.
    const whole = recentre(opening.outline);
    const wholeShape = new THREE.Shape(whole.contour);
    const wholeOffset = V2(whole.home.x, whole.home.y);
    for (const hole of opening.holes) {
        wholeShape.holes.push(new THREE.Path(hole.map(p => p.clone().sub(wholeOffset))));
    }
    const wholeGeometry = new THREE.ExtrudeGeometry(wholeShape, {
        depth: LOGO_DEPTH, steps: 1, bevelEnabled: true,
        bevelSize: LOGO_BEVEL.size, bevelThickness: LOGO_BEVEL.thickness,
        bevelSegments: 6, curveSegments: 24
    });
    wholeGeometry.translate(0, 0, -LOGO_DEPTH / 2);
    wholeBody = new THREE.Mesh(wholeGeometry, glass);
    wholeBody.position.copy(whole.home);
    logo.add(wholeBody);

    // Final watertight prism: bevels grow and holes open once the fragments merge.
    glassIcon = new THREE.Mesh(makeIconPrism(SEAM_BEVEL, SEAM_BEVEL, 0), glass);
    glassIcon.userData.progress = -1;
    glassIcon.visible = false;
    logo.add(glassIcon);

    const sources = shapeFragments(opening, SITE.fragments);
    const targets = shapeFragments(final, sources.length);
    sources.forEach((sourceContour, index) => {
        const isExtra = !!sourceContour.isExtra;
        const source = recentre(sourceContour);
        const target = recentre(targets[Math.min(index, targets.length - 1)]);
        const geometry = makePrism(source.contour, LOGO_DEPTH, LOGO_BEVEL.size, LOGO_BEVEL.thickness);
        const mesh = new THREE.Mesh(geometry, glass);
        mesh.position.copy(source.home);
        logo.add(mesh);
        const radial = V2(source.home.x, source.home.y);
        if (radial.lengthSq() < 1e-6) radial.set(Math.cos(index), Math.sin(index));
        const offset = new THREE.Vector3(radial.x, radial.y, 0).normalize().multiplyScalar(1.15);
        offset.z = (index % 2 === 0 ? 1 : -1) * 0.55;
        const side = Math.sign(offset.x) || 1, vertical = Math.sign(offset.y) || 1;
        logoPieces.push({
            name: `fragment-${index}`, mesh, home: source.home, offset,
            twist: new THREE.Vector3(vertical * 0.12, side * 0.18, -side * vertical * 0.09),
            targetHome: target.home,
            correspondence: matchMorphContours(source.contour, target.contour, `fragment-${index}`),
            originalGeometry: geometry, morphGeometry: null, isBody: !isExtra,
            // A separate solid never merges into the outline: it keeps its own final prism.
            finalGeometry: isExtra ? makePrism(target.contour, ICON_DEPTH, ICON_BEVEL.size, ICON_BEVEL.thickness) : null,
            targetContour: isExtra ? target.contour : null, extraBevel: -1
        });
    });
}


// ---- Legacy Corp (phase 06 bis): the object painted in the logo's colours -----------
// Optional, `glass_paint` in config.js: { strength, glow, parts: [{ at: [fx, fy] (a point
// inside one solid, as fractions of the shape's box, y down), colors: [from, to],
// dir: [dx, dy] (gradient direction, y down) }] }.
// The colours live in the space of the ORIGINAL shape: a canvas texture is painted once
// from the parsed SVG, and every geometry the engine builds (assembled body, fragments,
// morph steps, final prism) gets UVs that point back into that space: its local vertex
// position plus the base it was built around, over LOGO_HEIGHT. A fragment therefore
// carries its colours when it flies apart, comes back, and while its geometry is rebuilt
// between 40 and 60 %. Standard material maps only (map tints the transmitted light,
// emissiveMap adds a faint glow): the dispersion graft, the partition and the morph are
// untouched, and updateGlassPaint() only reads their results. The contact card keeps
// its own material. Single-shape mode only (opening and final share one size).
let glassPaint = null;
const PAINT_SIZE = 512;

function setupGlassPaint(material) {
    const spec = SITE.glass_paint;
    if (!spec || !SINGLE_SHAPE) return;
    const raw = parseShape(openingSource);                 // SVG coordinates, y flipped
    const bounds = new THREE.Box2().setFromPoints([raw.outline, ...raw.holes, ...raw.extras].flat());
    const centre = bounds.getCenter(V2());
    const span = Math.max(...bounds.getSize(V2()).toArray());
    // Canvas pixel of a parsed point: u = 0.5 + x / span, canvas y = (0.5 - y / span) * N.
    const px = p => V2((0.5 + (p.x - centre.x) / span) * PAINT_SIZE, (0.5 - (p.y - centre.y) / span) * PAINT_SIZE);
    const solids = [raw.outline, ...raw.extras];
    const parts = (spec.parts || []).map(part => {
        // `at` in fractions of the shape's bounding box (0 = left / top, 1 = right / bottom):
        // independent of the coordinates the build gives the imported SVG.
        const inside = V2(bounds.min.x + part.at[0] * (bounds.max.x - bounds.min.x),
                          bounds.max.y - part.at[1] * (bounds.max.y - bounds.min.y));
        const solid = solids.find(s => pointInPolygon(inside, s));
        if (!solid) console.warn(`[legacy] glass_paint: no solid contains (${part.at})`);
        return solid ? { ...part, points: solid.map(px), holes: solid === raw.outline ? raw.holes.map(h => h.map(px)) : [] } : null;
    }).filter(Boolean);
    // Legacy Corp (2026-11-20): `lines` [{ points: [[fx, fy], …], color, width }] — strokes
    // painted over the parts (the fold of the Kratos ribbons), same box fractions as `at`,
    // width in fractions of the shape's largest side. They follow every fragment like the rest.
    // Legacy Corp (2026-11-21): a line may carry `shade` { color, strength, glow }: the part of
    // its solid BELOW the line (canvas y down) is painted darker, like the lower half of each
    // Kratos ribbon on the logo. Clipped to the solid that contains the line's middle point.
    const fromBox = ([fx, fy]) => V2(bounds.min.x + fx * (bounds.max.x - bounds.min.x),
                                     bounds.max.y - fy * (bounds.max.y - bounds.min.y));
    const lines = (spec.lines || []).map(line => {
        const middle = line.points[Math.floor(line.points.length / 2)];
        const solid = line.shade ? solids.find(s => pointInPolygon(fromBox(middle), s)) : null;
        if (line.shade && !solid) console.warn('[legacy] glass_paint: no solid under the shaded line');
        return { ...line, points: line.points.map(q => px(fromBox(q))), clip: solid ? solid.map(px) : null };
    });
    const strength = spec.strength ?? 0.5;
    const paint = (background, colourOf, shadeOf) => {
        const canvas = document.createElement('canvas');
        canvas.width = canvas.height = PAINT_SIZE;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = background;
        ctx.fillRect(0, 0, PAINT_SIZE, PAINT_SIZE);
        const trace = part => {
            ctx.beginPath();
            for (const ring of [part.points, ...part.holes]) {
                ring.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
                ctx.closePath();
            }
        };
        const gradient = part => {
            const d = V2(part.dir ? part.dir[0] : 1, part.dir ? part.dir[1] : 0).normalize();
            const t = part.points.map(p => p.dot(d));
            const g = ctx.createLinearGradient(d.x * Math.min(...t), d.y * Math.min(...t), d.x * Math.max(...t), d.y * Math.max(...t));
            part.colors.forEach((c, i) => g.addColorStop(part.colors.length > 1 ? i / (part.colors.length - 1) : 0, colourOf(c)));
            return g;
        };
        // A wide stroke first: bevels and seams sample just outside the outline.
        ctx.lineJoin = 'round';
        ctx.lineWidth = PAINT_SIZE * 0.03;
        for (const part of parts) { trace(part); ctx.strokeStyle = gradient(part); ctx.stroke(); }
        for (const part of parts) { trace(part); ctx.fillStyle = gradient(part); ctx.fill('evenodd'); }
        // shaded zones under the lines, before the lines themselves
        for (const line of lines) {
            if (!line.clip || !shadeOf) continue;
            ctx.save();
            ctx.beginPath();
            line.clip.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
            ctx.closePath();
            ctx.clip();
            const first = line.points[0], last = line.points[line.points.length - 1];
            ctx.beginPath();
            line.points.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
            ctx.lineTo(last.x, last.y + 2 * PAINT_SIZE);
            ctx.lineTo(first.x, first.y + 2 * PAINT_SIZE);
            ctx.closePath();
            ctx.fillStyle = shadeOf(line.shade);
            ctx.fill();
            ctx.restore();
        }
        ctx.lineCap = 'round';
        for (const line of lines) {
            ctx.beginPath();
            line.points.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
            ctx.lineWidth = (line.width ?? 0.008) * PAINT_SIZE;
            ctx.strokeStyle = colourOf(line.color);
            ctx.stroke();
        }
        const texture = new THREE.CanvasTexture(canvas);
        texture.colorSpace = THREE.SRGBColorSpace;
        return texture;
    };
    const white = new THREE.Color('#ffffff');
    material.map = paint('#ffffff', c => white.clone().lerp(new THREE.Color(c), strength).getStyle(),
        shade => white.clone().lerp(new THREE.Color(shade.color), shade.strength ?? 0.7).getStyle());
    if (parts.length) {
        material.emissiveMap = paint('#000000', c => new THREE.Color(c).getStyle(),
            shade => new THREE.Color(shade.color).getStyle());
        material.emissive.setScalar(spec.glow ?? 0.2);
    } else {
        // Lines only: the glow of the page (glass_tint) stays as it is everywhere else, and the
        // lines glow in their own colour at `glow`.
        const base = '#' + material.emissive.getHexString();
        const glow = spec.glow ?? 0.6;
        material.emissiveMap = paint(base, c => new THREE.Color(c).multiplyScalar(glow).getStyle(),
            shade => new THREE.Color(base).multiplyScalar(shade.glow ?? 0.35).getStyle());
        material.emissive.setScalar(1);
    }
    material.needsUpdate = true;
    glassPaint = { origin: new THREE.Vector3() };
}

// UVs of one geometry in the original shape space, written once per geometry.
function paintUV(geometry, base) {
    if (!geometry || geometry.userData.painted) return;
    const position = geometry.attributes.position, uv = geometry.attributes.uv;
    for (let i = 0; i < position.count; i++) {
        uv.setXY(i, 0.5 + (position.getX(i) + base.x) / LOGO_HEIGHT, 0.5 + (position.getY(i) + base.y) / LOGO_HEIGHT);
    }
    uv.needsUpdate = true;
    geometry.userData.painted = true;
}

// Called after updateLogoPieces(): reads which geometry each mesh shows and around which
// base it was built (home for the opening pieces, targetHome for the final ones, the same
// interpolation as the morph in between), and paints any geometry not seen before.
function updateGlassPaint(scroll) {
    if (!glassPaint) return;
    if (wholeBody) paintUV(wholeBody.geometry, wholeBody.position);
    if (glassIcon) paintUV(glassIcon.geometry, glassPaint.origin);
    const morph = smoothScrollRange(scroll, 0.40, 0.54);
    for (const piece of logoPieces) {
        const geometry = piece.mesh.geometry;
        const base = geometry === piece.originalGeometry ? piece.home
            : (!piece.isBody && morph >= 1) ? piece.targetHome
            : piece.home.clone().lerp(piece.targetHome, geometryStep(morph));
        paintUV(geometry, base);
    }
}


// ---- Liquid glass card: a transmissive slab pinned to the DOM card ----------
// The slab lives in camera space at a fixed distance, so CSS pixels map linearly
// to world units. Its refraction, blur and rim lensing are real: the background
// shader is bent through the bevelled edge, like Apple's Liquid Glass.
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
    const rim = CARD_RIM_PX * unitsPerPixel;                  // refractive rim width
    const radius = Math.max(rim + 0.002, CARD_RADIUS_PX * unitsPerPixel);
    const shape = roundedRectShape(w - 2 * rim, h - 2 * rim, radius - rim);
    const geometry = new THREE.ExtrudeGeometry(shape, {
        depth: CARD_DEPTH, steps: 1, bevelEnabled: true, bevelSize: rim, bevelThickness: CARD_RIM_DEPTH,
        bevelSegments: 10, curveSegments: 18
    });
    geometry.translate(0, 0, -(CARD_DEPTH + CARD_RIM_DEPTH));   // front face at local z = 0
    return geometry;
}

function createGlassCard() {
    if (!contactCardElement) return;
    // Smoked, frosted variant of the logo glass: dims what shows through for legible text,
    // blurs the background, and the bevelled rim still bends light like a lens.
    cardGlass = createGlassMaterial();
    cardGlass.side = THREE.FrontSide;
    cardGlass.color.set('#9ea6b8');
    cardGlass.roughness = 0.34;
    cardGlass.thickness = 0.35;
    cardGlass.attenuationColor.set('#2b1f2f');
    cardGlass.attenuationDistance = 1.8;
    cardGlass.clearcoat = 1.0;
    cardGlass.clearcoatRoughness = 0.14;
    cardGlass.iridescence = 0.18;
    cardGlass.envMapIntensity = 0.55;
    glassCard = new THREE.Mesh(buildGlassCardGeometry(1, 1, 1), cardGlass);
    glassCard.userData = { w: 0, h: 0 };
    glassCard.visible = false;
    camera.add(glassCard);
    document.body.classList.add('has-glass-card');
}

// Pin the slab to the live DOM rectangle of the card (rebuilt only when its size changes).
function updateGlassCard() {
    if (!glassCard || !contactCardElement) return;
    glassCard.visible = targetContact > 0.001;
    if (!glassCard.visible) return;
    const rect = contactCardElement.getBoundingClientRect();
    const upp = cardUnitsPerPixel();
    const w = rect.width * upp, h = rect.height * upp;
    if (Math.abs(glassCard.userData.w - w) > 0.003 || Math.abs(glassCard.userData.h - h) > 0.003) {
        glassCard.geometry.dispose();
        glassCard.geometry = buildGlassCardGeometry(w, h, upp);
        glassCard.userData = { w, h };
    }
    const cx = rect.left + rect.width / 2 - sizes.width / 2;
    const cy = sizes.height / 2 - (rect.top + rect.height / 2);
    glassCard.position.set(cx * upp, cy * upp, -CARD_DISTANCE);
    // A whisper of parallax so the highlights travel with the pointer.
    glassCard.rotation.set(-mouseY * 0.02, mouseX * 0.025, 0);
}

// The cinematic runs over the scroll stage only; the contact section follows it.
function stageMaxScroll() {
    const height = stageElement ? stageElement.offsetHeight : document.documentElement.scrollHeight;
    return Math.max(1, height - window.innerHeight);
}

function smoothScrollRange(scroll, start, end) {
    const t = THREE.MathUtils.clamp((scroll - start) / (end - start), 0, 1);
    return t * t * t * (t * (t * 6 - 15) + 10);
}

// Camera framing. Landscape: orbit close, object pushed sideways to clear the text
// columns. Portrait (phones, tablets): orbit further out and stack vertically, the
// object taking the lower half on slides 1 and 3 and the upper half on 2 and 4.
function cameraFrame(scroll) {
    const aspect = sizes.width / sizes.height;
    const portrait = THREE.MathUtils.clamp((1.0 - aspect) / 0.2, 0, 1);
    const separation = getLogoSeparation(scroll);
    const morph = smoothScrollRange(scroll, 0.40, 0.54);
    // Legacy Corp (phase 10): landscape narrower than 16:10 (tablet, 4:3) adds `tablet_radius`, in full at 4:3.
    const tablet = THREE.MathUtils.clamp((1.6 - aspect) / (1.6 - 4 / 3), 0, 1) * (1 - portrait);
    const landscapeRadius = 4.7 + FRAME.radius + tablet * FRAME.tablet_radius - Math.sin(scroll * Math.PI) * 0.6 + separation * 2.6 + morph * 0.9;
    const portraitRadius = 8.9 + FRAME.portrait_radius - Math.sin(scroll * Math.PI) * 0.4 + separation * 2.0 + morph * 0.4;
    const radius = lerp(landscapeRadius, portraitRadius, portrait);
    // Landscape: shift the object sideways so it never sits under a text block.
    // One weight per chapter, negative pushes the object right (text on the left).
    const ch1 = 1 - smoothScrollRange(scroll, 0.12, 0.24);
    const ch2 = smoothScrollRange(scroll, 0.12, 0.24) - smoothScrollRange(scroll, 0.40, 0.50);
    const ch3 = smoothScrollRange(scroll, 0.52, 0.62) - smoothScrollRange(scroll, 0.74, 0.86);
    const ch4 = smoothScrollRange(scroll, 0.74, 0.86);
    // phase 10: `tablet_x` (optional) replaces `x` in full at 4:3, blended in up to 16:10
    const shifts = FRAME.tablet_x ? FRAME.x.map((value, i) => lerp(value, FRAME.tablet_x[i], tablet)) : FRAME.x;
    const x = (shifts[0] * ch1 + shifts[1] * ch2 + shifts[2] * ch3 + shifts[3] * ch4) * (1 - portrait);
    // Portrait: +1 puts the object low on screen, -1 high; alternates per chapter.
    const stack = 1 - 2 * smoothScrollRange(scroll, 0.16, 0.26)
        + 2 * smoothScrollRange(scroll, 0.44, 0.54)
        - 2 * smoothScrollRange(scroll, 0.72, 0.82);
    const visibleHeight = 2 * radius * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    // Object centre at 70 % of the height when low, 31 % when high (clear of the header).
    const y = -0.15 + portrait * stack * (stack > 0 ? 0.20 : 0.19) * visibleHeight;
    // Screen-right axis for this orbit position (camera looks at the origin).
    const phi = scroll * Math.PI * 2.0;
    const right = new THREE.Vector3(Math.cos(phi), 0, -Math.sin(phi));
    const lookAt = new THREE.Vector3(0, y, 0).addScaledVector(right, x);
    return { radius, lookAt, portrait };
}

function getLogoSeparation(scroll) {
    return smoothScrollRange(scroll, 0.12, 0.28) * (1 - smoothScrollRange(scroll, 0.40, 0.54));
}

function cachedGeometry(owner, key, build) {
    const cache = owner.geometryCache || (owner.geometryCache = new Map());
    let geometry = cache.get(key);
    if (geometry) cache.delete(key);
    else geometry = build();
    cache.set(key, geometry);
    if (cache.size > 24) {
        const oldest = cache.keys().next().value;
        cache.get(oldest).dispose();
        cache.delete(oldest);
    }
    return geometry;
}
const geometryStep = value => Math.round(value * 96) / 96;

function updateLogoPieces(scroll) {
    const separation = getLogoSeparation(scroll);
    const morph = smoothScrollRange(scroll, 0.40, 0.54);
    const geometryMorph = geometryStep(morph);
    const complete = morph >= 1;
    const assembled = separation <= 0 && morph <= 0;
    if (wholeBody) wholeBody.visible = assembled;
    if (glassIcon) {
        glassIcon.visible = complete;
        if (complete) {
            const bevel = geometryStep(smoothScrollRange(scroll, 0.54, 0.56));
            const hole = geometryStep(smoothScrollRange(scroll, 0.54, 0.60));
            const key = `${bevel}:${hole}`;
            if (key !== glassIcon.userData.progress) {
                if (!glassIcon.geometryCache) glassIcon.geometry.dispose();
                glassIcon.geometry = cachedGeometry(glassIcon, key, () => makeIconPrism(
                    lerp(SEAM_BEVEL, ICON_BEVEL.size, bevel),
                    lerp(SEAM_BEVEL, ICON_BEVEL.thickness, bevel), hole));
                glassIcon.userData.progress = key;
            }
        }
    }
    for (const piece of logoPieces) {
        const { mesh, home, targetHome, offset, twist, correspondence } = piece;
        mesh.visible = piece.isBody ? !complete && !assembled : true;
        mesh.position.copy(home).lerp(targetHome, morph).addScaledVector(offset, separation);
        mesh.rotation.set(twist.x * separation, twist.y * separation, twist.z * separation);
        if (!mesh.visible) continue;
        if (!piece.isBody && complete) {
            const bevel = geometryStep(smoothScrollRange(scroll, 0.54, 0.56));
            mesh.geometry = bevel >= 1 ? piece.finalGeometry : cachedGeometry(piece, `extra:${bevel}`,
                () => makePrism(piece.targetContour, ICON_DEPTH,
                    lerp(SEAM_BEVEL, ICON_BEVEL.size, bevel),
                    lerp(SEAM_BEVEL, ICON_BEVEL.thickness, bevel)));
        } else if (morph <= 0) {
            mesh.geometry = piece.originalGeometry;
        } else {
            mesh.geometry = cachedGeometry(piece, `morph:${geometryMorph}`, () => {
                const contour = correspondence.map(({source, target}) => source.clone().lerp(target, geometryMorph));
                return makePrism(contour, lerp(LOGO_DEPTH, ICON_DEPTH, geometryMorph),
                    lerp(LOGO_BEVEL.size, SEAM_BEVEL, geometryMorph),
                    lerp(LOGO_BEVEL.thickness, SEAM_BEVEL, geometryMorph));
            });
        }
    }
}


function createBackgroundShader() {
    const vertexShader = `
        varying vec2 vUv;
        void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
    `;

    const fragmentShader = `
        varying vec2 vUv;
        uniform float uTime;
        uniform vec2 uResolution;
        uniform vec2 uMouse;
        uniform float uScroll;
        uniform float uVelocity;

        mat2 rotate2d(float a) { return mat2(cos(a), -sin(a), sin(a), cos(a)); }
        float fineLine(float d, float width) {
            return 1.0 - smoothstep(width, width + 1.5 / uResolution.y, abs(d));
        }
        // Five brand colours, one per chapter, set from SITE.palette.
        uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uC2; uniform vec3 uC3; uniform vec3 uC4;
        vec3 chapterColor(float progress) {
            if (progress < 0.34) return mix(uC0, uC1, smoothstep(0.02, 0.32, progress));
            if (progress < 0.62) return mix(uC1, uC2, smoothstep(0.36, 0.60, progress));
            if (progress < 1.0) return mix(uC2, uC3, smoothstep(0.66, 0.94, progress));
            return mix(uC3, uC4, smoothstep(1.0, 1.2, progress));
        }
        void main() {
            vec2 uv = (gl_FragCoord.xy - 0.5 * uResolution) / uResolution.y;
            float s = uScroll;
            float time = uTime * 0.065;
            vec3 primary = chapterColor(s);
            vec3 secondary = chapterColor(min(1.22, s + 0.18));
            vec3 color = vec3(0.003, 0.005, 0.010);

            // Two restrained volumes supply depth without washing out the black stage.
            vec2 haloUv = (uv - vec2(0.16 + 0.16 * sin(s * 4.0), 0.14)) * vec2(1.20, 1.8);
            float halo = exp(-dot(haloUv, haloUv) * 2.8);
            vec2 lowerUv = (uv + vec2(0.40, 0.30)) * vec2(1.6, 2.6);
            color += primary * halo * 0.13;
            color += secondary * exp(-dot(lowerUv, lowerUv) * 2.0) * 0.04;

            vec2 p = rotate2d(-0.24 + s * 0.65) * (uv - vec2(0.06, -0.08));
            p += uMouse * 0.018;
            p.x += 0.15 * sin(p.y * 2.8 + s * 4.8 + time * 0.3);
            p.y += 0.09 * cos(p.x * 3.1 - s * 3.8 - time * 0.2);

            // Three broad sculptural folds, spaced apart, with thin polished edges.
            for (int i = 0; i < 3; i++) {
                float k = float(i);
                vec2 q = p + vec2(0.0, 0.012 * sin(time + k));
                float radius = length(q * vec2(0.90, 1.22));
                float angle = atan(q.y, q.x);
                float contour = 0.34 + k * 0.145
                    + 0.075 * sin(angle * 2.0 + s * 5.0 + k * 0.28)
                    + 0.022 * cos(angle * 3.0 - time);
                float d = radius - contour;
                float arc = smoothstep(-0.65, 0.65, sin(angle + k * 0.55 + s * 3.5));
                vec3 tint = mix(primary, secondary, k * 0.38);
                float body = exp(-pow(d * 25.0, 2.0));
                float shoulder = exp(-pow((d + 0.018) * 13.0, 2.0));
                color += tint * (body * 0.10 + shoulder * 0.025) * arc;
                color += mix(tint, vec3(0.72, 0.82, 0.94), 0.20)
                    * fineLine(d, 0.0008) * arc * (0.16 + uVelocity * 0.06);
            }

            // A barely visible peripheral lattice: no scanning beam or dotted overlay.
            vec2 gridUv = rotate2d(-0.20 + s * 0.18) * uv + vec2(s * 0.08, s * 0.16);
            vec2 cell = abs(fract(gridUv * 10.0) - 0.5);
            float grid = max(fineLine((0.5 - cell.x) / 10.0, 0.0002), fineLine((0.5 - cell.y) / 10.0, 0.0002));
            float periphery = smoothstep(0.28, 0.80, length(uv));
            color += primary * grid * periphery * 0.025;

            float vignette = 1.0 - smoothstep(0.36, 1.20, length(uv * vec2(0.8, 1.0)));
            color *= mix(0.25, 1.0, vignette);
            float textShade = (1.0 - smoothstep(-0.5, 0.1, uv.y)) * (1.0 - smoothstep(-0.25, 0.3, uv.x));
            color *= 1.0 - textShade * 0.38;
            gl_FragColor = vec4(color, 1.0);
        }
    `;

    bgMaterial = new THREE.ShaderMaterial({
        vertexShader: vertexShader,
        fragmentShader: fragmentShader,
        uniforms: shaderUniforms,
        depthWrite: false,
        depthTest: false
    });

    const bgGeometry = new THREE.PlaneGeometry(30, 30);
    bgMesh = new THREE.Mesh(bgGeometry, bgMaterial);
    bgMesh.position.set(0.0, 0.0, -8.0);   // local camera space, far behind
    bgMesh.renderOrder = -10;
    camera.add(bgMesh);                    // attach to camera so it always fills view
}

// Legacy Corp (2026-11-20): resolution in two regimes. The glass is costly per pixel
// (transmission, iridescence, dispersion). In MOTION (scroll, morph, pointer) the ratio is
// adaptive for fluidity: start chosen by calibrateResolution(); every 20 frames aimed at 60 fps,
// above 22 ms it drops by 15 % (25 % above 30 ms), after three windows under 18 ms it rises by
// 10 %, never back to a ratio that proved too slow, at most one change every 0.8 s; its floor
// is the screen's own pixel on dense screens (1.0 when devicePixelRatio ≥ 1.25, else 0.8): at
// 0.65 the glass looked blurred and jagged. At REST (settled, no input for 1.5 s: the 30 fps
// regime) the scene switches to full definition, devicePixelRatio up to 2, where the object is
// actually looked at. Only the drawing-buffer resolution changes: glass, morph, shaders untouched.
const renderQuality = { max: 0, rest: 0, min: 0, ratio: 0, ceiling: 0, sum: 0, count: 0, good: 0, changedAt: 0, resting: false };
function setQualityBounds() {
    const dpr = window.devicePixelRatio || 1;
    renderQuality.max = Math.min(dpr, lightMode ? 1 : 1.5);   // motion cap (phase 10: 1 in light mode)
    renderQuality.rest = Math.min(dpr, lightMode ? 1 : 2);    // rest: full definition
    renderQuality.min = dpr >= 1.25 ? 1 : 0.8;            // motion floor
}
setQualityBounds();
renderQuality.ratio = renderQuality.ceiling = renderQuality.max;
function applyRenderRatio() {
    renderer.setPixelRatio(renderQuality.resting ? renderQuality.rest : renderQuality.ratio);
    if (shaderUniforms) renderer.getDrawingBufferSize(shaderUniforms.uResolution.value);
}
function setRenderRatio(ratio) {                          // motion ratio
    renderQuality.ratio = ratio;
    if (!renderQuality.resting) applyRenderRatio();
}
function setResting(resting) {
    if (resting === renderQuality.resting) return;
    renderQuality.resting = resting;
    renderQuality.sum = renderQuality.count = 0;          // a fresh motion window
    applyRenderRatio();
}
function adaptResolution(now, interval) {
    if (!interval || interval > 250) return;              // first frame, tab switch, pause
    const q = renderQuality;
    q.sum += interval;
    if (++q.count < 20) return;
    const mean = q.sum / q.count;
    q.sum = q.count = 0;
    watchFrameRate(now, mean);
    if (now - q.changedAt < 800) return;
    let next = q.ratio;
    // A ratio that proved too slow becomes a ceiling: the quality never climbs back to it, so it
    // cannot oscillate (light chapter → climb → heavy chapter → drop), each change being a hitch.
    if (mean > 22) { q.ceiling = q.ratio; next = Math.max(q.min, q.ratio * (mean > 30 ? 0.75 : 0.85)); q.good = 0; }
    else if (mean < 18 && ++q.good >= 3) { next = Math.min(q.max, q.ceiling * 0.95, q.ratio * 1.1); q.good = 0; }
    if (Math.abs(next - q.ratio) > 0.01) { setRenderRatio(next); q.changedAt = now; }
}

// Legacy Corp (phase 10): under 30 fps for 2 s with the ratio already at its floor (measured on
// the 20-frame windows above, preloader gone): light mode, then the page without 3D.
let slowSince = 0;
function watchFrameRate(now, mean) {
    const atFloor = renderQuality.ratio <= renderQuality.min + 0.01;
    if (mean <= 1000 / 30 || !atFloor || document.body.classList.contains('is-loading')) { slowSince = 0; return; }
    if (!slowSince) { slowSince = now; return; }
    if (now - slowSince < 2000) return;
    slowSince = 0;
    if (lightMode) startWithout3D('cadence inférieure à 30 i/s en mode léger');
    else enterLightMode('cadence inférieure à 30 i/s');
}
function enterLightMode(reason) {
    lightMode = true;
    document.documentElement.classList.add('is-light');
    for (const material of glassMaterials) {          // back to the prototype's no-op hooks
        delete material.onBeforeCompile;
        delete material.customProgramCacheKey;
        material.needsUpdate = true;
    }
    setQualityBounds();
    renderQuality.ratio = renderQuality.ceiling = renderQuality.max;
    if (renderer) applyRenderRatio();
    console.info(`[legacy] mode léger : ${reason}`);
}

// Legacy Corp (2026-11-20): starting resolution measured behind the preloader. Climbing down
// from the cap took ~4 s of 50-67 ms frames on a modest GPU (the first scroll felt sluggish).
// A few timed renders of the heavy close-up (94 %) choose the start at once: the cost grows
// with the pixel count, so ratio × sqrt(target / measured). readPixels waits for the GPU.
function calibrateResolution() {
    const gl = renderer.getContext(), pixel = new Uint8Array(4), q = renderQuality;
    const sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    updateLogoPieces(0.94);
    updateGlassPaint(0.94);
    renderer.render(scene, camera);
    sync();
    const start = performance.now();
    for (let i = 0; i < 3; i++) renderer.render(scene, camera);
    sync();
    const ms = (performance.now() - start) / 3;
    const ratio = THREE.MathUtils.clamp(q.ratio * Math.sqrt(13 / Math.max(ms, 1)), q.min, q.max);
    if (ratio < q.ratio) q.ceiling = Math.min(q.max, ratio * 1.15);
    setRenderRatio(ratio);
    updateLogoPieces(0);
    updateGlassPaint(0);
}

function onWindowResize() {
    sizes.width = window.innerWidth;
    sizes.height = window.innerHeight;
    camera.aspect = sizes.width / sizes.height;
    camera.updateProjectionMatrix();
    renderer.setSize(sizes.width, sizes.height);
    setQualityBounds();
    renderQuality.ratio = THREE.MathUtils.clamp(renderQuality.ratio, renderQuality.min, renderQuality.max);
    applyRenderRatio();
}

window.addEventListener('mousemove', (event) => {
    cursorX = event.clientX;
    cursorY = event.clientY;
    const cursorInner = document.querySelector('.cursor-inner');
    if (cursorInner) { cursorInner.style.left = `${cursorX}px`; cursorInner.style.top = `${cursorY}px`; }
    // Legacy Corp (2026-12-02): reduced motion, the outer ring sits on the pointer at once (no catch-up)
    if (reducedMotion.matches) {
        outerCursorX = cursorX; outerCursorY = cursorY;
        const cursorOuter = document.querySelector('.cursor-outer');
        if (cursorOuter) { cursorOuter.style.left = `${cursorX}px`; cursorOuter.style.top = `${cursorY}px`; }
    }
    targetMouseX = (event.clientX / window.innerWidth) * 2 - 1;
    targetMouseY = (event.clientY / window.innerHeight) * 2 - 1;
    document.body.classList.remove('cursor-hidden');
});
// Reticle states: expands over links and buttons, becomes a caret over text fields.
document.addEventListener('mouseover', (event) => {
    const target = event.target instanceof Element ? event.target : null;
    document.body.classList.toggle('cursor-hover', Boolean(target && target.closest('a, button')));
    // Legacy Corp: over form fields the reticle steps aside for the system cursor (CSS).
    document.body.classList.toggle('cursor-text', Boolean(target && target.closest('input, textarea, select, [contenteditable]')));
});
// Legacy Corp: touch input (hybrid devices too) hides the reticle; a mouse brings it back.
let lastTouch = null;
for (const type of ['pointerdown', 'pointermove']) {
    window.addEventListener(type, (event) => {
        const touch = event.pointerType === 'touch';
        if (touch === lastTouch) return;          // pointermove fires constantly: write only on change
        lastTouch = touch;
        document.documentElement.classList.toggle('is-touch', touch);
    }, { passive: true });
}
document.addEventListener('mouseleave', () => document.body.classList.add('cursor-hidden'));
let cursorLabelText = '';
function updateCursorLabel() {
    const label = document.querySelector('.cursor-label');
    if (!label) return;
    label.style.left = `${outerCursorX}px`;
    label.style.top = `${outerCursorY}px`;
    const text = targetContact > 0.02 ? 'CONTACT' : String(Math.round(currentScroll * 100)).padStart(3, '0');
    if (text !== cursorLabelText) { label.textContent = text; cursorLabelText = text; }
}
window.addEventListener('resize', () => { if (!without3D) onWindowResize(); headerState.chapter = -1; fitTitles(); });

function splitTitlesIntoLines() {
    document.querySelectorAll('.slide-title').forEach(title => {
        const parts = title.innerHTML.split(/(<br\s*\/?>)/i);
        let html = '', line = 0;
        parts.forEach(part => {
            if (part.toLowerCase().startsWith('<br')) { line++; return; }   // lines are blocks
            // Every line after the first is rendered in muted silver.
            html += `<span class="line${line > 0 ? ' muted' : ''}"><span class="line-inner">${part.trim()}</span></span>`;
        });
        title.innerHTML = html;
    });
}

// A title is two lines, never three: lines do not wrap, and a title whose widest line
// would overflow its column shrinks until it fits. Measured with the loaded font,
// again on resize.
function fitTitles() {
    document.querySelectorAll('.slide-title, .contact-title').forEach(title => {
        title.style.fontSize = '';
        const lines = [...title.querySelectorAll('.line-inner')];
        if (!lines.length) return;
        const widest = Math.max(...lines.map(line => {
            const range = document.createRange();
            range.selectNodeContents(line);
            return range.getBoundingClientRect().width;
        }));
        const available = title.clientWidth;
        if (widest > available && available > 0) {
            const size = parseFloat(getComputedStyle(title).fontSize);
            title.style.fontSize = `${Math.floor(size * available / widest * 0.985)}px`;
        }
    });
}

let animationRequest = 0;
let lastFrameAt = 0;
let lastInputAt = performance.now();
for (const event of ['scroll', 'pointermove', 'pointerdown', 'keydown', 'resize']) {
    window.addEventListener(event, () => { lastInputAt = performance.now(); }, { passive: true });
}
document.addEventListener('visibilitychange', () => {
    cancelAnimationFrame(animationRequest);
    animationRequest = 0;
    if (!document.hidden && !without3D) {
        clock.getDelta();
        lastFrameAt = 0;
        lastInputAt = performance.now();
        animationRequest = requestAnimationFrame(animate);
    }
});
function animate(now = performance.now()) {
    if (document.hidden) return;
    animationRequest = requestAnimationFrame(animate);
    const unsettled = Math.abs(THREE.MathUtils.clamp(window.scrollY / stageMaxScroll(), 0, 1) - currentScroll) > 0.0001
        || Math.abs(targetContact - currentContact) > 0.0001;
    const fps = unsettled || now - lastInputAt < 1500 ? 60 : 30;
    if (lastFrameAt && now - lastFrameAt < 1000 / fps - 1) return;
    setResting(fps === 30);                               // full definition at rest, adaptive in motion
    if (fps === 60) adaptResolution(now, lastFrameAt ? now - lastFrameAt : 0);   // only frames aimed at 60 fps
    lastFrameAt = now;
    const deltaTime = Math.min(clock.getDelta(), 0.1);
    const damping = factor => 1 - Math.pow(1 - factor, deltaTime * 60);

    // 1. target scroll [0..1] over the stage, then [0..1] into the contact chapter
    const maxScroll = stageMaxScroll();
    const scrollTop = window.scrollY !== undefined ? window.scrollY
        : (window.pageYOffset !== undefined ? window.pageYOffset : document.documentElement.scrollTop);
    const targetScroll = THREE.MathUtils.clamp(scrollTop / maxScroll, 0, 1);
    targetContact = contactSection
        ? THREE.MathUtils.clamp((scrollTop - maxScroll) / window.innerHeight, 0, 1) : 0;

    // smooth physical lerp (inertia); the icon must be whole quickly once the form is reached
    // Legacy Corp (2026-11-20): 0.025 → 0.06, the scene followed the scroll with a ~0.6 s lag
    // (with the shorter stage, one trackpad swipe now moves one chapter promptly).
    currentScroll += (targetScroll - currentScroll) * damping(0.06);
    currentContact += (targetContact - currentContact) * damping(0.06);
    if (Math.abs(targetContact - currentContact) < 0.0015) currentContact = targetContact;

    // smooth model rotation lerp
    // Legacy Corp (phase 10): reduced motion, no pointer tilt, no sparks drift, no background drift.
    const still = reducedMotion.matches;
    mouseX += ((still ? 0 : targetMouseX) - mouseX) * damping(0.05);
    mouseY += ((still ? 0 : targetMouseY) - mouseY) * damping(0.05);

    // outer cursor ring lerps toward inner (Legacy Corp 2026-12-02: no lerp under reduced motion)
    const ring = still ? 1 : damping(0.2);
    outerCursorX += (cursorX - outerCursorX) * ring;
    outerCursorY += (cursorY - outerCursorY) * ring;
    const cursorOuter = document.querySelector('.cursor-outer');
    if (cursorOuter) { cursorOuter.style.left = `${outerCursorX}px`; cursorOuter.style.top = `${outerCursorY}px`; }
    updateCursorLabel();

    // gentle interactive model tilt from mouse
    if (modelPivot) {
        // Contact chapter: the icon drifts up and to the left, away from the form,
        // turning slowly on itself and shrinking until it leaves the frame.
        const exit = smoothScrollRange(currentContact, 0, 0.85);
        modelPivot.rotation.y = mouseX * 0.25 + exit * 1.35;
        modelPivot.rotation.x = mouseY * 0.15 - exit * 0.35;
        modelPivot.rotation.z = exit * 0.55;
        modelPivot.position.set(-exit * 3.4, -0.3 + exit * 4.8, -exit * 1.2);
        modelPivot.scale.setScalar(1 - exit * 0.5);
    }

    // 2. sparks physics, accelerated/turbulent on fast scroll
    if (sparkParticles && !still) {
        const positions = sparkParticles.geometry.attributes.position.array;
        const time = clock.getElapsedTime();
        const scrollVelocity = Math.abs(targetScroll - currentScroll);
        const speedMultiplier = 1.0 + scrollVelocity * 9.0;
        const turbulence = scrollVelocity * 0.8;

        for (let i = 0; i < sparkCount; i++) {
            const idx = i * 3;
            const data = sparkData[i];
            positions[idx]     += data.speedX * deltaTime * speedMultiplier;
            positions[idx + 1] += data.speedY * deltaTime * speedMultiplier;
            positions[idx + 2] += data.speedZ * deltaTime * speedMultiplier;

            const currentSway = data.swayRadius * (1.0 + turbulence * 4.0);
            positions[idx]     += Math.sin(time * data.swaySpeed + data.phase) * currentSway * deltaTime;
            positions[idx + 2] += Math.cos(time * data.swaySpeed + data.phase) * currentSway * deltaTime;

            // recycle when out of bounds
            if (positions[idx + 1] > 3.0 || Math.abs(positions[idx]) > 3.5 || Math.abs(positions[idx + 2]) > 3.5) {
                positions[idx + 1] = -2.5;
                positions[idx]     = (Math.random() - 0.5) * 3.0;
                positions[idx + 2] = (Math.random() - 0.5) * 3.0;
            }
        }
        sparkParticles.geometry.attributes.position.needsUpdate = true;
    }

    // 3. camera orbits the model 360° driven by scroll
    const frame = cameraFrame(currentScroll);
    const phi = currentScroll * Math.PI * 2.0;
    const y = 0.35 + Math.sin(currentScroll * Math.PI) * 0.8;
    const targetPos = new THREE.Vector3(frame.radius * Math.sin(phi), y, frame.radius * Math.cos(phi));
    camera.position.lerp(targetPos, damping(0.06));
    camera.lookAt(frame.lookAt);
    updateGlassCard();

    // background shader uniforms
    if (shaderUniforms) {
        if (!still) shaderUniforms.uTime.value = clock.getElapsedTime();
        shaderUniforms.uMouse.value.set(mouseX, -mouseY);
        shaderUniforms.uScroll.value = currentScroll + currentContact * 0.22;   // past 1: crimson
        shaderUniforms.uVelocity.value += (Math.min(1, Math.abs(targetScroll - currentScroll) * 14) - shaderUniforms.uVelocity.value) * damping(0.06);
    }

    updateLogoPieces(currentScroll);
    updateGlassPaint(currentScroll);
    updateSlides(currentScroll);
    updateHeader(currentScroll);
    updateContact();
    renderer.render(scene, camera);
}

// Header: active chapter link, chapter counter, progress hairline.
const headerState = { chapter: -1, progress: '' };
function updateHeader(scroll) {
    // Legacy Corp: header links are pages now, not chapters; chapter links (none in the
    // multi-page template) would still follow the scroll.
    const links = document.querySelectorAll('.chapter-link');
    const chapter = targetContact > 0.02 ? 4 : scroll < 0.20 ? 0 : scroll < 0.48 ? 1 : scroll < 0.76 ? 2 : 3;
    if (chapter !== headerState.chapter) {
        headerState.chapter = chapter;
        links.forEach((link, index) => link.classList.toggle('is-active', index === chapter));
        const counter = document.getElementById('brand-chapter');
        if (counter) counter.textContent = String(chapter + 1).padStart(2, '0');
    }
    const fill = document.getElementById('header-progress-fill');
    if (fill) {
        const total = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        const progress = `${Math.min(100, (window.scrollY / total) * 100).toFixed(2)}%`;
        if (progress !== headerState.progress) { fill.style.width = progress; headerState.progress = progress; }
    }
}

// Chapter windows (smoothed scroll) and hold times so copy never flashes past on a
// fast scroll: a slide stays at least MIN_SHOW ms once shown and lingers LEAVE_HOLD ms
// after the scroll leaves its window, unless the next chapter takes over.
const SLIDE_WINDOWS = [[-0.10, 0.15], [0.26, 0.43], [0.54, 0.71], [0.82, 1.05]];
const SLIDE_MIN_SHOW = 1500, SLIDE_LEAVE_HOLD = 400;
const slideState = SLIDE_WINDOWS.map(() => ({ active: false, since: 0, left: 0 }));

function updateSlides(scroll) {
    const slides = [1, 2, 3, 4].map(i => document.getElementById(`slide-${i}`));
    for (let i = 1; i <= 4; i++) {
        const fill = document.getElementById(`dash-fill-${i}`);
        if (fill) {
            const start = (i - 1) * 0.25;
            const end = i * 0.25;
            let progress = (scroll - start) / (end - start);
            progress = Math.max(0, Math.min(1, progress));
            fill.style.height = `${progress * 100}%`;
        }
    }

    const now = performance.now();
    const loading = document.body.classList.contains('is-loading');
    const contactOpen = targetContact > 0.02;
    const inside = SLIDE_WINDOWS.map(([start, end]) => !loading && !contactOpen && scroll >= start && scroll <= end);
    const current = inside.indexOf(true);
    const actives = slideState.map((state, index) => {
        if (current === index) {
            if (!state.active) state.since = now;
            state.active = true;
            state.left = 0;
            return true;
        }
        if (state.active && current === -1 && !contactOpen && !loading) {
            if (!state.left) state.left = now;
            if (now - state.since < SLIDE_MIN_SHOW || now - state.left < SLIDE_LEAVE_HOLD) return true;
        }
        state.active = false;
        state.left = 0;
        return false;
    });
    slides.forEach((slide, index) => {
        if (!slide) return;
        slide.classList.toggle('active', actives[index]);
        // Legacy Corp: a hidden chapter can be neither clicked nor reached with Tab.
        if (slide.inert === actives[index]) slide.inert = !actives[index];
    });
    playFigures(actives[3]);
}

// Slide 4 key figures count up each time the chapter appears.
let figuresPlaying = false, figuresShown = false;
function playFigures(show) {
    const values = document.querySelectorAll('.figure-value');
    if (!values.length || show === figuresShown) return;
    figuresShown = show;
    if (!show) { values.forEach(el => { el.textContent = (0).toFixed(Number(el.dataset.decimals || 0)); }); return; }
    const start = performance.now(), duration = reducedMotion.matches ? 0 : 1400;   // phase 10: final value at once
    const token = Symbol('figures');
    figuresPlaying = token;
    const frame = now => {
        if (figuresPlaying !== token) return;
        const t = duration ? Math.min(1, (now - start) / duration) : 1;
        const eased = 1 - Math.pow(1 - t, 4);
        values.forEach(el => {
            const target = Number(el.dataset.count || 0), decimals = Number(el.dataset.decimals || 0);
            el.textContent = (target * eased).toFixed(decimals);
        });
        if (t < 1) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
}

// Legacy Corp (phase 04): header links are real page links. In-page anchors are handled
// by delegation: #slide-N scrolls to its chapter (same positions as the template's chapter
// nav), #contact to the contact section (carrying an optional mail subject), #top to the top.
const CHAPTER_SCROLLS = [0.0, 0.34, 0.62, 0.94];
function scrollToAnchor(hash) {
    const smooth = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    if (hash === '#top') { window.scrollTo({ top: 0, behavior: smooth }); return true; }
    if (hash === '#contact' && contactSection) {
        window.scrollTo({ top: contactSection.offsetTop, behavior: smooth });
        return true;
    }
    const chapter = /^#slide-([1-4])$/.exec(hash);
    if (!chapter) return false;
    const target = document.getElementById(hash.slice(1));
    if (document.documentElement.classList.contains('no-webgl')) {
        if (target) target.scrollIntoView({ behavior: smooth });
    } else {
        window.scrollTo({ top: stageMaxScroll() * CHAPTER_SCROLLS[Number(chapter[1]) - 1], behavior: smooth });
    }
    return true;
}

// Legacy Corp (2026-11-20): one gesture = one chapter. Native scroll-snap (tried first) snaps to
// the NEAREST point: a short trackpad swipe sprang back, a long one skipped a chapter. Here a
// wheel / trackpad gesture or a key moves to the next or previous stop in its direction (the four
// CHAPTER_SCROLLS, then the contact), and the rest of the gesture, trackpad momentum included,
// is ignored until it ends (no event for 180 ms, at least 700 ms after the move). Inside the
// contact chapter scrolling is free again (form); an upward gesture from its top returns to
// chapter 4. Touch swipes follow the same rule (below). Navigation only: the scene is untouched.
function setupChapterSnap() {
    if (!stageElement) return;
    const behavior = () => (window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth');
    const contactTop = () => (contactSection ? contactSection.offsetTop : Infinity);
    const stops = () => [...CHAPTER_SCROLLS.map(f => f * stageMaxScroll()),
        contactSection ? contactSection.offsetTop : stageMaxScroll() + window.innerHeight];
    let movedAt = -Infinity, targetY = 0;
    const go = (direction, at = performance.now()) => {
        const list = stops(), y = window.scrollY;
        let target = -1;
        if (direction > 0) target = list.findIndex(v => v > y + 8);
        else for (let i = list.length - 1; i >= 0; i--) if (list[i] < y - 8) { target = i; break; }
        if (target < 0) return false;
        window.scrollTo({ top: list[target], behavior: behavior() });
        movedAt = at; targetY = list[target];
        return true;
    };
    // Inside the contact chapter: free scrolling, except going up from its very top.
    const free = down => {
        const y = window.scrollY, top = contactTop();
        return y >= top - 4 && (down || y > top + 4);
    };
    // the chapter change asked by the last gesture is over
    // on the events' clock too: a late-handled event must not find the move already over
    const settled = (now = performance.now()) => {
        const since = now - movedAt;
        return since > 1200 || (since > 600 && Math.abs(window.scrollY - targetY) < 3);
    };
    // Wheel / trackpad (2026-11-21, v2, same rule as editorial.js; « un coup de deux doigts ne
    // marche pas toujours »): times are the events' own (e.timeStamp), not the handling time,
    // which a busy frame delays and bunches up; the steps of a gesture add up (12 px), so a slow
    // stroke counts; a gesture ends after 180 ms without an event, or when a new stroke grows (or
    // reverses) over the momentum once the move is over; a gesture started inside the contact
    // chapter scrolls natively and stops at its top.
    const gesture = { at: -Infinity, dir: 0, sum: 0, fired: false, native: false, recent: [] };
    window.addEventListener('wheel', e => {
        if (e.ctrlKey || document.body.classList.contains('menu-open')) return;
        if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
        if (e.target instanceof Element && e.target.closest('textarea, select')) return;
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
            Object.assign(gesture, { native: false, fired: true });   // reached the top of the contact
        }
        e.preventDefault();
        if (gesture.fired) return;                                       // same gesture, momentum included
        if (dir !== gesture.dir) Object.assign(gesture, { dir, sum: 0 });
        gesture.sum += size;
        if (gesture.sum >= 12) { gesture.fired = true; go(dir, e.timeStamp); }
    }, { passive: false });
    // Touch (2026-11-20): one swipe = one chapter on phones too. A vertical swipe outside the
    // contact chapter is held (no native scroll) and, past 40 px, moves to the next or previous
    // stop when the finger lifts. Horizontal swipes, pinches, the open menu and form fields keep
    // the native behaviour.
    let touchX = 0, touchY = null, touchHeld = null;
    window.addEventListener('touchstart', e => {
        touchY = null;
        if (e.touches.length !== 1 || document.body.classList.contains('menu-open')) return;
        if (e.target instanceof Element && e.target.closest('input, textarea, select, #mobile-menu')) return;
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
        if (active && active.closest && active.closest('input, textarea, select, button, [contenteditable], .main-header, #mobile-menu')) return;
        const down = e.key === 'ArrowDown' || e.key === 'PageDown' || (e.key === ' ' && !e.shiftKey);
        const up = e.key === 'ArrowUp' || e.key === 'PageUp' || (e.key === ' ' && e.shiftKey);
        if (e.key === 'Home' || e.key === 'End') {
            e.preventDefault();
            window.scrollTo({ top: e.key === 'Home' ? 0 : contactTop(), behavior: behavior() });
            return;
        }
        if (!(down || up) || free(down)) return;
        e.preventDefault();
        go(down ? 1 : -1);
    });
}

function setupNavigation() {
    document.addEventListener('click', (e) => {
        const link = e.target instanceof Element ? e.target.closest('a[href^="#"]') : null;
        if (!link) return;
        const hash = link.getAttribute('href');
        if (!scrollToAnchor(hash)) return;
        e.preventDefault();
        // A #contact link without a subject (header, menu) clears one left by a call to action.
        if (hash === '#contact') setFormSubject(link.dataset.subject || '');
        const fromMenu = Boolean(link.closest('#mobile-menu'));
        closeMobileMenu(false);
        if (fromMenu && hash === '#contact') {
            const field = document.querySelector('#contact-form input, #contact-form select');
            if (field) field.focus({ preventScroll: true });
        }
    });
    // The brand returns to the top on the home page; elsewhere it is a plain link home.
    const brand = document.querySelector('.brand');
    if (brand && brand.dataset.home === 'current') {
        brand.addEventListener('click', (e) => { e.preventDefault(); scrollToAnchor('#top'); });
    }
    setupNavGroups();
    setupMobileMenu();
}

// Header page groups ("Boutique", ex-"Produits"): disclosure pattern. The button toggles a list of real
// links; Escape returns to the button, arrows move through the links, a click outside or
// focus leaving the group closes it. Works for any number of groups and links.
function setupNavGroups() {
    const groups = [...document.querySelectorAll('.nav-group')];
    if (!groups.length) return;
    document.documentElement.classList.add('has-nav-groups');   // without it, CSS opens on hover / focus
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
        group.addEventListener('keydown', (e) => {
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
        group.addEventListener('focusout', (e) => { if (!group.contains(e.relatedTarget)) setOpen(group, false); });
    });
    document.addEventListener('click', (e) => {
        groups.forEach(group => { if (isOpen(group) && !group.contains(e.target)) setOpen(group, false); });
    });
}

// Mobile menu: a frosted panel, Escape closes it, focus stays inside while it is open and
// returns to the button afterwards.
let mobileMenuOpen = false;
function menuParts() {
    return { button: document.querySelector('.menu-btn'), panel: document.getElementById('mobile-menu') };
}
function focusables(root) {
    return [...root.querySelectorAll('a[href], button:not([disabled])')].filter(el => el.offsetParent !== null);
}
function openMobileMenu() {
    const { button, panel } = menuParts();
    if (!button || !panel) return;
    mobileMenuOpen = true;
    panel.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    document.body.classList.add('menu-open');
    const first = panel.querySelector('[aria-current="page"]') || focusables(panel)[0];
    if (first) first.focus();
}
function closeMobileMenu(returnFocus = true) {
    const { button, panel } = menuParts();
    if (!mobileMenuOpen || !button || !panel) return;
    mobileMenuOpen = false;
    panel.hidden = true;
    button.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('menu-open');
    if (returnFocus) button.focus();
}
function setupMobileMenu() {
    const { button, panel } = menuParts();
    if (!button || !panel) return;
    document.documentElement.classList.add('has-menu');   // the Menu button only shows once it works
    button.addEventListener('click',() => (mobileMenuOpen ? closeMobileMenu() : openMobileMenu()));
    panel.addEventListener('click', (e) => { if (e.target === panel) closeMobileMenu(); });
    document.addEventListener('keydown', (e) => {
        if (!mobileMenuOpen) return;
        if (e.key === 'Escape') { e.preventDefault(); closeMobileMenu(); return; }
        if (e.key !== 'Tab') return;
        const items = [button, ...focusables(panel)];
        const index = items.indexOf(document.activeElement);
        const next = e.shiftKey ? (index <= 0 ? items.length - 1 : index - 1) : (index + 1) % items.length;
        e.preventDefault();
        items[next].focus();
    });
    window.matchMedia('(min-width: 1201px)').addEventListener('change', (e) => { if (e.matches) closeMobileMenu(false); });
}

function updateContact() {
    if (!contactSection) return;
    document.body.classList.toggle('contact-open', targetContact > 0.02);
    contactSection.classList.toggle('is-visible', currentContact > 0.45);
}

// The form opens the visitor's mail client with a ready-to-send message.
// Legacy Corp (phase 04): French mail, no fallback address (it comes from the build only).
// Subject, in order: one set by a call to action (data-subject on a #contact link), the
// option picked in the page's selector (its value is the full subject), the page's subject.
let forcedSubject = '';
function setFormSubject(subject) {
    forcedSubject = subject;
    if (!subject) return;
    const select = document.querySelector('#contact-form select[name="subject_choice"]');
    if (select && [...select.options].some(option => option.value === subject)) {
        select.value = subject;
        forcedSubject = '';
    }
}
function fieldLabel(form, name) {
    const control = form.elements.namedItem(name);
    const label = control && control.closest('.field') && control.closest('.field').querySelector('.field-label');
    if (!label) return name;
    const copy = label.cloneNode(true);
    copy.querySelectorAll('em, small').forEach(el => el.remove());
    return copy.textContent.trim();
}
function buildMailto(form) {
    const to = form.dataset.email;
    if (!to) {
        console.error('[legacy] adresse de contact absente (data-email) : relancer build_all.py');
        return null;
    }
    const data = new FormData(form);
    const field = name => String(data.get(name) || '').trim();
    const subject = forcedSubject || field('subject_choice') || form.dataset.subject || '';
    const lines = ['name', 'email', 'company']
        .filter(name => field(name))
        .map(name => `${fieldLabel(form, name)} : ${field(name)}`);
    const body = [...lines, '', field('project')].join('\n');
    return `mailto:${to}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

function setupContactForm() {
    const form = document.querySelector('#contact-form');
    if (!form) return;
    const select = form.querySelector('select[name="subject_choice"]');
    if (select) select.addEventListener('change', () => { forcedSubject = ''; });
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const href = buildMailto(form);
        if (href) window.location.href = href;
    });
}

// QA hook: jump the smoothed scroll straight to a normalised position (0..1).
window.__glassSite = {
    snap(value) {
        window.scrollTo(0, stageMaxScroll() * value);
        currentScroll = value;
        currentContact = targetContact = 0;
        // Let the camera settle immediately as well.
        const phi = value * Math.PI * 2.0;
        const { radius } = cameraFrame(value);
        if (camera) camera.position.set(radius * Math.sin(phi), 0.35 + Math.sin(value * Math.PI) * 0.8, radius * Math.cos(phi));
    },
    snapContact(value) {
        window.scrollTo(0, stageMaxScroll() + window.innerHeight * value);
        currentScroll = 1;
        currentContact = targetContact = value;
        this.snap(1);
        window.scrollTo(0, stageMaxScroll() + window.innerHeight * value);
        currentContact = targetContact = value;
    },
    mailto() { const form = document.querySelector('#contact-form'); return form ? buildMailto(form) : null; },
    get scroll() { return currentScroll; },
    get contact() { return currentContact; },
    get pieces() { return logoPieces.map(p => ({ name: p.name, points: p.correspondence.length })); },
    // phase 10: screen rectangle of the glass object (QA: still images for the fallback and sharing)
    objectRect() {
        if (!modelPivot || !camera) return null;
        const box = new THREE.Box3().setFromObject(modelPivot), v = new THREE.Vector3();
        let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
        for (let i = 0; i < 8; i++) {
            v.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).project(camera);
            const x = (v.x + 1) / 2 * sizes.width, y = (1 - v.y) / 2 * sizes.height;
            x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
        }
        return { x: x0, y: y0, width: x1 - x0, height: y1 - y0 };
    },
    get light() { return lightMode; },               // phase 10: light mode (QA)
    get without3D() { return without3D; }
};

// Legacy Corp (phase 04): page without 3D. Reached when the preloader found no WebGL 2 or
// no import maps (class no-webgl on <html>), when the renderer cannot be created, or when
// the preloader's 6 s safety net fired first (event legacy:no3d). DOM only: the text is
// laid out in the normal flow (CSS), every chapter is readable and the form works.
// The full fallback (still image, light mode) comes in phase 10.
let without3D = false, navigationReady = false;
function startWithout3D(reason) {
    if (without3D) return;
    without3D = true;
    document.documentElement.classList.add('no-webgl');
    cancelAnimationFrame(animationRequest);
    animationRequest = 0;
    if (renderer) { renderer.forceContextLoss(); renderer.dispose(); }
    SITE.palette.forEach((hex, index) => document.documentElement.style.setProperty(`--p${index}`, hex));
    if (!document.querySelector('.slide-title .line')) splitTitlesIntoLines();
    document.querySelectorAll('.slide').forEach(slide => { slide.classList.add('active'); slide.inert = false; });
    if (contactSection) contactSection.classList.add('is-visible');
    document.body.classList.remove('contact-open');
    fitTitles();
    playFigures(true);
    if (!navigationReady) { navigationReady = true; setupNavigation(); setupContactForm(); }
    if (window.__glassLoader) window.__glassLoader.done(true);
    if (reason) console.info(`[legacy] page sans 3D : ${reason}`);
}
window.addEventListener('legacy:no3d', (event) => startWithout3D(event.detail || 'délai de chargement dépassé'));

function init() {
    if (document.documentElement.classList.contains('no-webgl')) { startWithout3D('WebGL 2 ou import maps indisponibles'); return; }
    if (window.__glassLoader && window.__glassLoader.started) window.__glassLoader.started();
    splitTitlesIntoLines();
    fitTitles();
    scene = new THREE.Scene();
    scene.background = new THREE.Color('#000000');
    scene.fog = new THREE.FogExp2('#000000', 0.01);

    camera = new THREE.PerspectiveCamera(50, sizes.width / sizes.height, 0.1, 100);
    camera.position.set(0, 0.2, 3.0);
    scene.add(camera);

    createBackgroundShader();   // adds the wave plane as a child of the camera

    try {
        renderer = new THREE.WebGLRenderer({
            canvas: canvas,
            antialias: true,
            alpha: false,
            powerPreference: "high-performance"
        });
    } catch (error) {
        startWithout3D(`contexte WebGL refusé (${error.message})`);
        return;
    }
    // Legacy Corp (phase 10): a lost context (GPU reset, driver, memory) leaves the page without 3D.
    canvas.addEventListener('webglcontextlost', () => startWithout3D('contexte WebGL perdu'), { once: true });
    if (lightMode) { document.documentElement.classList.add('is-light'); console.info('[legacy] mode léger : appareil modeste ou économie de données'); }
    renderer.setSize(sizes.width, sizes.height);
    renderer.setPixelRatio(renderQuality.ratio);         // motion ratio; rest / motion afterwards

    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 2.2;
    const ambientLight = new THREE.AmbientLight('#ffffff', 0.1);
    scene.add(ambientLight);

    // Key light: super-bright white from upper-right, casts shadows
    const keyLight = new THREE.SpotLight('#ffffff', 18.0);
    keyLight.position.set(4, 6, 3);
    keyLight.angle = Math.PI / 4;
    keyLight.penumbra = 0.9;
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.width = 2048;
    keyLight.shadow.mapSize.height = 2048;
    keyLight.shadow.camera.near = 1.0;
    keyLight.shadow.camera.far = 15;
    keyLight.shadow.bias = -0.001;
    scene.add(keyLight);

    // Rim light: cool blue from behind-left, defines the silhouette
    const rimLight = new THREE.DirectionalLight('#e3f2ff', 10.0);
    rimLight.position.set(-5, 3, -4);
    scene.add(rimLight);

    // Fill light: very faint warm cream from below-front
    const fillLight = new THREE.DirectionalLight('#fff3e6', 0.8);
    fillLight.position.set(-2, -4, 2);
    scene.add(fillLight);

    createSparks();
    createGlassLogo();
    createGlassCard();
    onWindowResize();
    // Compile the card's shader now rather than when the visitor reaches the form.
    if (glassCard) {
        glassCard.visible = true;
        renderer.compile(scene, camera);
        glassCard.visible = false;
    }
    calibrateResolution();
    // Commit the hidden letter state before the first reveal.
    document.querySelector('.slide-title').getBoundingClientRect();
    animate();
    navigationReady = true;
    setupNavigation();
    setupChapterSnap();                                  // 3D pages only (not in startWithout3D)
    setupContactForm();
    // First frame rendered, shaders compiled: release the preloader once fonts are in.
    const release = () => { fitTitles(); if (window.__glassLoader) window.__glassLoader.done(); };
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(release, release); else release();
}
if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', init, { once: true });
} else {
    init();
}

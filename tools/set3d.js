// The 3D set viewer (Assets > Sets > 3D): spin around a set in the browser with three.js (tools/vendor/three).
// The model is bounce/tools/set_glb.py's export (<set>.glb + <set>_3d.json, built on demand through /api/set3d/<set>;
// a set's other looks are <set>__<slug>.glb through /api/set3d/<set>@<slug>, picked in the bar's look menu):
// the set's shapes, sizes and base colours, lit like its look (sky, sun, ambient, lamps) but without the haze, bloom
// and grade, so it's for layout and scale, not the final look. Indoor walls cut away like the renderer's (a wall
// hides while the camera is behind it). The bar shows the plan.json (x, y, z) of the point under the mouse.
// Loaded with import() by tools/dash/assets.js: open(name) shows it, Esc or Close removes it and frees the GPU memory.
import * as THREE from "three";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";

const CSS = `
#v3d{position:fixed;inset:0;z-index:30;display:flex;flex-direction:column;background:var(--bg,#0d1117);color:var(--text,#e6e6e6)}
#v3d .v3bar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 16px;border-bottom:var(--bw,1px) solid var(--border,#333);background:var(--surface,#161b22)}
#v3d .v3bar b{font-size:16px}
#v3d .v3grp{display:flex;align-items:center;gap:4px;padding-left:10px;border-left:var(--bw,1px) solid var(--border,#333)}
#v3d .v3grp label{display:inline-flex;align-items:center;gap:5px;font-size:13px;color:var(--dim,#aaa);margin-right:8px;cursor:pointer;user-select:none}
#v3d .v3grp button.on{background:var(--accent-soft,#3a2d10);color:var(--accent,#f5a623)}
#v3d .grow{flex:1}
#v3d .v3view{position:relative;flex:1;min-height:0}
#v3d canvas{display:block;width:100%;height:100%;outline:none;cursor:grab}
#v3d canvas:active{cursor:grabbing}
#v3d .v3msg{position:absolute;inset:0;display:grid;place-items:center;text-align:center;pointer-events:none;font-size:15px;color:var(--dim,#aaa)}
#v3d .v3msg>div{pointer-events:auto;max-width:560px;padding:18px 22px;border-radius:12px;background:var(--surface,#161b22);border:var(--bw,1px) solid var(--border,#333)}
#v3d .v3msg pre{white-space:pre-wrap;text-align:left;font-size:12px;color:var(--warn,#e5a50a);margin:10px 0 0}
#v3d .v3hud,#v3d .v3help{position:absolute;bottom:12px;font-size:12.5px;padding:5px 10px;border-radius:8px;background:rgba(10,12,16,.62);color:#e8e8e8;pointer-events:none}
#v3d .v3hud{left:12px;font-variant-numeric:tabular-nums}#v3d .v3hud:empty{display:none}
#v3d .v3help{right:12px;color:#c8c8c8}
`;
const SHADOW_LAMPS = 2, MAX_LAMPS = 16;   // point-light shadows cost 6 passes each; three.js slows past ~16 lights
// Blender lamp watts -> three.js candela. Radiometrically a point lamp is W / 4pi, but Blender's lamps come out
// a further pi dimmer than that (matched by eye against set_preview.py's pictures of the kitchen and school_hall).
const LAMP_CD = 1 / (4 * Math.PI * Math.PI);
let V = null;                              // the open viewer

const sleep = ms => new Promise(r => setTimeout(r, ms));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const api = (name, body) => fetch("/api/set3d/" + encodeURIComponent(name), body ? {method: "POST",
  headers: {"X-Dashboard": "1", "Content-Type": "application/json"}, body: JSON.stringify(body)} : {}).then(r => r.json());

// opts.looks: the set's looks ([{label, slug}], its own first; from /api/assets), opts.slug: the one to open in,
// opts.onLook(slug): told when the viewer switches look (the Assets card follows). Each look is its own model
// (/api/set3d/<set>@<slug>, built the first time it's opened), so the v2 / overgrown dressing shows too (#95).
export async function open(name, opts = {}) {
  close();
  if (!document.getElementById("v3dcss")) {
    const st = document.createElement("style"); st.id = "v3dcss"; st.textContent = CSS; document.head.appendChild(st);
  }
  const looks = opts.looks || [], el = document.createElement("div");
  let slug = looks.some(l => l.slug === opts.slug) ? opts.slug : "";
  const key = () => name + (slug ? "@" + slug : "");
  el.id = "v3d"; el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "3D view of " + name);
  el.innerHTML = `<div class="v3bar"><b>${esc(name)}</b>${looks.length > 1 ? `<select id="v3lk" class="sm"
        title="The set's looks: each one is its own 3D model (dressing like v2 or overgrown, and its light)"
        aria-label="Look">${looks.map(l => `<option value="${esc(l.slug)}"${l.slug === slug ? " selected" : ""}>${esc(l.label)}</option>`).join("")}</select>` : ""}
      <span class="tag" id="v3look" style="display:none"></span>
      <div class="v3grp" id="v3views">${["front", "back", "wide", "top"].map(v =>
        `<button class="sm ghost" data-view="${v}" title="Jump to the ${v} view">${v[0].toUpperCase() + v.slice(1)}</button>`).join("")}</div>
      <div class="v3grp"><label title="Hide a wall while the camera is behind it, like the renderer does"><input type="checkbox" id="v3cut" checked> Cut away walls</label>
        <label title="A grey 5-stud person at the origin, for scale"><input type="checkbox" id="v3who" checked> Stand-in</label>
        <label title="The set's stage area: where actors can stand"><input type="checkbox" id="v3stage" checked> Stage area</label></div>
      <span class="grow"></span>
      <button class="sm ghost" id="v3rebuild" title="Export the set from Blender again">Rebuild</button>
      <button class="sm" id="v3close" title="Close (Esc)">Close</button></div>
    <div class="v3view"><div class="v3msg" id="v3msg"></div><div class="v3hud" id="v3hud"></div>
      <div class="v3help">Drag to turn &middot; right-drag or Shift-drag to move &middot; scroll to zoom &middot; Esc to close</div></div>`;
  document.body.appendChild(el);
  V = {name, el, token: {}, disposed: false};
  const t = V.token;
  el.querySelector("#v3close").onclick = close;
  el.querySelector("#v3rebuild").onclick = () => load(key(), true);
  const sel = el.querySelector("#v3lk");
  if (sel) sel.onchange = () => {
    slug = sel.value;
    if (opts.onLook) opts.onLook(slug);
    // the same set in another look: keep looking from where you are (the walls never move between looks)
    if (V.camera) V.keep = {pos: V.camera.position.toArray(), target: V.controls.target.toArray()};
    load(key(), false);
  };
  window.addEventListener("keydown", onKey, true);
  window.addEventListener("hashchange", close);
  await load(key(), false, t);
}

export function close() {
  if (!V) return;
  const v = V; V = null;
  window.removeEventListener("keydown", onKey, true);
  window.removeEventListener("hashchange", close);
  teardown(v);
  v.el.remove();
}

function onKey(e) {          // while open, keys belong to the viewer (the dashboard's J/K/N... would act behind it)
  if (!V) return;
  e.stopImmediatePropagation();
  if (e.key === "Escape") { e.preventDefault(); close(); }
}

function msg(html) {
  const m = V && V.el.querySelector("#v3msg");
  if (m) m.innerHTML = html ? `<div>${html}</div>` : "";
}

// ------------------------------------------------ get the model (export it first if it's missing or out of date)
async function load(name, force, token) {
  if (!V) return;
  token = token || (V.token = {});
  teardown(V);
  msg(force ? "Asking Blender for a fresh 3D model..." : "Checking the 3D model...");
  let s = await api(name);
  if (force || ["missing", "stale", "failed"].includes(s.state)) {
    s = await api(name, {force: !!force});
    while (s.state === "busy") {                   // another set is exporting: wait for it, then ask again
      if (V?.token !== token) return;
      msg(`Waiting for <b>${esc(s.other)}</b> to finish building...`);
      await sleep(1500);
      s = await api(name, {force: !!force});
    }
  }
  const t0 = Date.now();
  while (s.state === "building") {
    if (V?.token !== token) return;
    msg(`Building the 3D model in Blender... <b>${Math.round((Date.now() - t0) / 1000)} s</b><br>
      <small>Usually 3 to 15 seconds. The next time it opens straight away.</small>`);
    await sleep(1000);
    s = await api(name);
  }
  if (V?.token !== token) return;
  if (s.state !== "ready" && s.state !== "stale") {
    msg(`Couldn't build the 3D model.${s.error ? `<pre>${esc(s.error)}</pre>` : ""}`);
    return;
  }
  await show(s, token);
}

// ------------------------------------------------ the scene
async function show(s, token) {
  const meta = s.meta, view = V.el.querySelector(".v3view");
  const look = V.el.querySelector("#v3look");
  look.textContent = meta.look + (s.mb >= 1 ? ` · ${s.mb} MB` : ""); look.style.display = "";
  msg(`Loading the model... ${s.mb >= 1 ? s.mb + " MB" : ""}`);
  let gltf;
  try {
    gltf = await new GLTFLoader().loadAsync(s.url, e => {
      if (e.total && V?.token === token) msg(`Loading the model... <b>${Math.round(100 * e.loaded / e.total)}%</b>`);
    });
  } catch (e) {
    if (V?.token === token) msg(`Couldn't read the model.<pre>${esc(e.message || e)}</pre>`);
    return;
  }
  if (V?.token !== token) { disposeTree(gltf.scene); return; }
  msg("");

  const renderer = new THREE.WebGLRenderer({antialias: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;              // the set doesn't move: redraw shadows only when walls change
  renderer.toneMapping = THREE.LinearToneMapping;     // Blender's "Standard" view: plain sRGB, exposure in stops
  renderer.toneMappingExposure = 2 ** (meta.exposure || 0);
  view.prepend(renderer.domElement);
  renderer.domElement.tabIndex = 0;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 5000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.screenSpacePanning = true;
  controls.maxDistance = 600;
  controls.minDistance = 1.5;

  // sky: Blender's ramp on the view direction's height, painted on a dome that follows the camera
  const sky = skyDome(meta.sky);
  scene.add(sky);

  // the set
  const set = gltf.scene;
  const cutGroups = meta.cutaways.map(() => []);
  const texBase = s.url.split("?")[0].replace(/[^/]+$/, ""), patched = new Set();
  set.traverse(o => {
    if (o.isMesh) {
      o.castShadow = o.receiveShadow = true;
      for (const m of [].concat(o.material)) {
        const p = meta.patterns && meta.patterns[m.name];
        if (p && !patched.has(m)) { patched.add(m); patternMaterial(m, p, texBase); }
      }
    }
    if (Number.isInteger(o.userData.cut) && cutGroups[o.userData.cut]) cutGroups[o.userData.cut].push(o);
  });
  scene.add(set);

  // lights (see set_glb.py: Blender's units -> three.js's physical ones)
  const amb = meta.ambient;
  scene.add(new THREE.AmbientLight(new THREE.Color(amb.color), amb.strength * Math.PI));
  const st = meta.stage, cx = (st.x0 + st.x1) / 2, cz = (st.z0 + st.z1) / 2, gy = meta.ground;
  const reach = Math.max(st.x1 - st.x0, st.z1 - st.z0) / 2 + 30;
  for (const sn of meta.suns) {
    const L = new THREE.DirectionalLight(new THREE.Color().setRGB(...sn.color), sn.energy);
    L.position.set(cx + sn.dir[0] * 300, gy + sn.dir[1] * 300, cz + sn.dir[2] * 300);
    L.target.position.set(cx, gy, cz);
    if (sn.shadow) {
      L.castShadow = true;
      Object.assign(L.shadow.camera, {left: -reach, right: reach, top: reach, bottom: -reach, near: 100, far: 500});
      L.shadow.mapSize.set(2048, 2048);
      // no "acne" stripes on big flat ground: push the lookup out by about two shadow texels
      L.shadow.bias = -0.0005; L.shadow.normalBias = 2 * (2 * reach / 2048);
    }
    scene.add(L, L.target);
  }
  const lamps = [...meta.lamps].sort((a, b) => b.energy - a.energy).slice(0, MAX_LAMPS);
  lamps.forEach((lp, i) => {
    const col = new THREE.Color().setRGB(...lp.color);
    // an area lamp sends its power over its front half only: twice a point lamp's strength that way
    const cd = lp.energy * LAMP_CD * (lp.kind === "area" ? 2 : 1);
    let L;
    if (lp.kind === "spot") {
      L = new THREE.SpotLight(col, cd, 0, lp.angle / 2, lp.blend, 2);
      L.target.position.set(lp.pos[0] + lp.dir[0], lp.pos[1] + lp.dir[1], lp.pos[2] + lp.dir[2]);
      scene.add(L.target);
    } else {
      L = new THREE.PointLight(col, cd, 0, 2);
    }
    L.position.set(...lp.pos);
    if (!meta.suns.some(s => s.shadow) && i < SHADOW_LAMPS) {
      L.castShadow = true; L.shadow.mapSize.set(1024, 1024); L.shadow.bias = -0.002; L.shadow.normalBias = 0.03;
    }
    scene.add(L);
  });

  // helpers: the grey 5-stud stand-in at the origin (as in the set pictures) and the stage area
  const who = standIn(gy);
  scene.add(who);
  const accent = getComputedStyle(document.body).getPropertyValue("--accent").trim() || "#f5a623";
  const stage = stageArea(st, gy, accent);
  scene.add(stage);

  Object.assign(V, {renderer, scene, camera, controls, set, sky, cutGroups, meta, gltf});
  const tog = (id, fn) => { const c = V.el.querySelector(id); c.onchange = () => fn(c.checked); };
  tog("#v3who", on => { who.visible = on; renderer.shadowMap.needsUpdate = true; });
  tog("#v3stage", on => { stage.visible = on; });
  tog("#v3cut", () => { V.cutDirty = true; });

  // views
  const views = V.el.querySelectorAll("[data-view]");
  const go = (k, now) => {
    const v = meta.views[k];
    if (!v) return;
    views.forEach(b => b.classList.toggle("on", b.dataset.view === k));
    V.fly = {from: camera.position.clone(), to: new THREE.Vector3(...v.pos), tf: controls.target.clone(),
             tt: new THREE.Vector3(...v.target), t0: performance.now(), ms: now ? 0 : 450};
  };
  views.forEach(b => b.onclick = () => go(b.dataset.view));
  controls.addEventListener("start", () => { V.fly = null; views.forEach(b => b.classList.remove("on")); });
  camera.position.set(...meta.views.wide.pos);
  controls.target.set(...meta.views.wide.target);
  go("wide", true);
  if (V.keep) {                                       // switched look: stay where the camera was
    V.fly = null; views.forEach(b => b.classList.remove("on"));
    camera.position.fromArray(V.keep.pos); controls.target.fromArray(V.keep.target); controls.update();
    V.keep = null;
  }

  // size
  const fit = () => {
    const w = view.clientWidth, h = view.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  V.ro = new ResizeObserver(fit); V.ro.observe(view); fit();

  // the plan.json point under the mouse (Blender axes: x, y = -three z, z = three y)
  const hud = V.el.querySelector("#v3hud"), ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  let pending = null, lastPick = 0;
  renderer.domElement.addEventListener("pointermove", e => { pending = e; });
  renderer.domElement.addEventListener("pointerleave", () => { pending = null; hud.textContent = ""; });
  V.pick = now => {
    if (!pending || now - lastPick < 90) return;
    lastPick = now;
    const r = renderer.domElement.getBoundingClientRect();
    ndc.set((pending.clientX - r.left) / r.width * 2 - 1, -(pending.clientY - r.top) / r.height * 2 + 1);
    pending = null;
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObject(set, true).find(h => h.object.visible && visibleUp(h.object));
    const f = v => (Math.abs(v) < 0.05 ? 0 : v).toFixed(1);
    hud.textContent = hit ? `x ${f(hit.point.x)}   y ${f(-hit.point.z)}   z ${f(hit.point.y)}   (plan.json studs)` : "";
  };

  renderer.shadowMap.needsUpdate = true;
  const tick = now => {
    if (!V || V.renderer !== renderer) return;
    V.raf = requestAnimationFrame(tick);
    if (V.fly) {
      const f = V.fly, k = f.ms ? Math.min(1, (now - f.t0) / f.ms) : 1, e = k < 1 ? 1 - (1 - k) ** 3 : 1;
      camera.position.lerpVectors(f.from, f.to, e);
      controls.target.lerpVectors(f.tf, f.tt, e);
      if (k >= 1) V.fly = null;
    }
    controls.update();
    sky.position.copy(camera.position);
    cutaways();
    V.pick(now);
    renderer.render(scene, camera);
  };
  V.raf = requestAnimationFrame(tick);
}

function visibleUp(o) {
  for (; o; o = o.parent) if (!o.visible) return false;
  return true;
}

// the renderer's rule (sets.update_cutaways): a wall group hides while the camera is behind all of its planes
function cutaways() {
  const {camera, meta, cutGroups, renderer} = V, c = camera.position, on = V.el.querySelector("#v3cut").checked;
  let changed = !!V.cutDirty;
  V.cutDirty = false;
  meta.cutaways.forEach((g, i) => {
    const hide = on && g.planes.every(({p, n}) => (c.x - p[0]) * n[0] + (c.y - p[1]) * n[1] + (c.z - p[2]) * n[2] < g.m);
    for (const o of cutGroups[i]) if (o.visible === hide) { o.visible = !hide; changed = true; }
  });
  if (changed) renderer.shadowMap.needsUpdate = true;
}

// Floors and grounds: set_glb.py's "patterns" (checkers and images laid out in the object's own Blender space,
// like the set builders' node trees), redrawn over the material's plain colour.
const GLSL_HSV = `
vec3 p_rgb2hsv(vec3 c){vec4 K=vec4(0.,-1./3.,2./3.,-1.);vec4 p=mix(vec4(c.bg,K.wz),vec4(c.gb,K.xy),step(c.b,c.g));
  vec4 q=mix(vec4(p.xyw,c.r),vec4(c.r,p.yzx),step(p.x,c.r));float d=q.x-min(q.w,q.y);
  return vec3(abs(q.z+(q.w-q.y)/(6.*d+1e-10)),d/(q.x+1e-10),q.x);}
vec3 p_hsv2rgb(vec3 c){vec3 p=abs(fract(c.xxx+vec3(1.,2./3.,1./3.))*6.-3.);return c.z*mix(vec3(1.),clamp(p-1.,0.,1.),c.y);}`;
const vec3s = v => `vec3(${v.map(x => (+x).toFixed(6)).join(",")})`;

function patternMaterial(mat, p, texBase) {
  let body, uniforms = {};
  if (p.kind === "checker") {
    // Blender's checker: cell parity of floor(p) on x, y, z (svm_checker)
    body = `vec3 q=(vObj*${vec3s(p.scale)}+${vec3s(p.loc)}+0.000001)*0.999999;ivec3 i=ivec3(abs(floor(q)));
      bool one=((i.x%2==i.y%2)==(i.z%2==1));diffuseColor.rgb=one?${vec3s(p.c1)}:${vec3s(p.c2)};`;
  } else if (p.kind === "image") {
    const tex = new THREE.TextureLoader().load(texBase + p.file);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 8;
    uniforms.pTex = {value: tex};
    mat.userData.tex = tex;
    body = `vec3 c=texture2D(pTex,(vObj*${vec3s(p.scale)}+${vec3s(p.loc)}).xy).rgb;`;
    for (const st of p.steps || []) {
      if (st.op === "bright") body += `c=max(c+${(+st.v).toFixed(5)},0.);`;
      else if (st.blend === "color")        // Blender's COLOR blend: the tint's hue and saturation, the image's value
        body += `{vec3 t=p_rgb2hsv(${vec3s(st.c)});vec3 h=p_rgb2hsv(c);c=mix(c,p_hsv2rgb(vec3(t.x,t.y,h.z)),${(+st.f).toFixed(5)});}`;
      else body += `c=mix(c,${vec3s(st.c)},${(+st.f).toFixed(5)});`;
    }
    body += "diffuseColor.rgb=c;";
  } else return;
  mat.userData.pattern = p;
  mat.customProgramCacheKey = () => "set3d:" + body;
  mat.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vObj;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvObj=vec3(position.x,-position.z,position.y);");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>",
        "#include <common>\nvarying vec3 vObj;\n" + (uniforms.pTex ? "uniform sampler2D pTex;\n" : "") + GLSL_HSV)
      .replace("#include <map_fragment>", "#include <map_fragment>\n{" + body + "}");
  };
  mat.needsUpdate = true;
}

function skyDome(stops) {
  const geo = new THREE.SphereGeometry(1, 48, 24), pos = geo.attributes.position;
  const cs = stops.map(([p, h]) => [p, new THREE.Color(h)]), col = new Float32Array(pos.count * 3), c = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const y = Math.max(0, pos.getY(i));
    let j = 0;
    while (j < cs.length - 1 && cs[j + 1][0] <= y) j++;
    if (j >= cs.length - 1 || y <= cs[0][0]) c.copy(cs[y <= cs[0][0] ? 0 : cs.length - 1][1]);
    else c.lerpColors(cs[j][1], cs[j + 1][1], (y - cs[j][0]) / (cs[j + 1][0] - cs[j][0]));
    col.set([c.r, c.g, c.b], i * 3);
  }
  geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({vertexColors: true, side: THREE.BackSide, depthWrite: false, fog: false}));
  m.scale.setScalar(2000);
  m.renderOrder = -1;
  m.frustumCulled = false;
  return m;
}

function standIn(gy) {           // set_preview.py's grey R6, 5 studs tall, facing the front camera
  const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({color: "#c9ced8", roughness: 0.6});
  for (const [x, z, w, h, d] of [[-0.5, 1, 1, 2, 1], [0.5, 1, 1, 2, 1], [0, 3, 2, 2, 1], [-1.5, 3, 1, 2, 1],
                                 [1.5, 3, 1, 2, 1], [0, 4.6, 1.2, 1.2, 1.2]]) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    b.position.set(x, gy + z, 0);
    b.castShadow = b.receiveShadow = true;
    g.add(b);
  }
  return g;
}

function stageArea(st, gy, color) {
  const y = gy + 0.05, g = new THREE.Group();
  const pts = [[st.x0, st.z0], [st.x1, st.z0], [st.x1, st.z1], [st.x0, st.z1]].map(([x, z]) => new THREE.Vector3(x, y, z));
  g.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({color})));
  const fill = new THREE.Mesh(new THREE.PlaneGeometry(st.x1 - st.x0, st.z1 - st.z0),
    new THREE.MeshBasicMaterial({color, transparent: true, opacity: 0.08, depthWrite: false, side: THREE.DoubleSide}));
  fill.rotation.x = -Math.PI / 2;
  fill.position.set((st.x0 + st.x1) / 2, y, (st.z0 + st.z1) / 2);
  g.add(fill);
  return g;
}

// ------------------------------------------------ cleanup
function disposeTree(root) {
  root.traverse(o => {
    if (o.geometry) o.geometry.dispose();
    for (const m of [].concat(o.material || [])) {
      for (const k in m) if (m[k] && m[k].isTexture) m[k].dispose();
      if (m.userData.tex) m.userData.tex.dispose();
      m.dispose();
    }
  });
}

function teardown(v) {
  if (!v || !v.renderer) return;
  cancelAnimationFrame(v.raf);
  if (v.ro) v.ro.disconnect();
  v.controls.dispose();
  disposeTree(v.scene);
  v.scene.traverse(o => { if (o.isLight && o.shadow && o.shadow.map) o.shadow.map.dispose(); });
  v.renderer.dispose();
  v.renderer.domElement.remove();
  for (const k of ["renderer", "scene", "camera", "controls", "set", "sky", "cutGroups", "meta", "gltf", "ro", "raf", "fly", "pick"]) delete v[k];
  const look = v.el.querySelector("#v3look");
  if (look) look.style.display = "none";
}

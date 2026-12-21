/* ============================================================================
   OPTIVA Monochrome Studio 3D Viewer (Brushed Titanium & Smoked Glass)
   Realistic neutral studio softbox reflections — zero neon glows or wireframes.
   ============================================================================ */
(function () {
  "use strict";

  const HOTSPOTS = {
    headset: [
      { title: "Curved Optical Glass", desc: "Laminated single-piece visor bonded seamlessly to CNC titanium." },
      { title: "Dual 4K Micro-OLED", desc: "23 million pixels paired with precision pancake lenses." },
      { title: "Neural Core N2 + R1", desc: "Sub-11ms sensor fusion across twelve cameras and five LiDAR arrays." },
      { title: "Woven Acoustic Strap", desc: "Breathable knit geometry with balanced aluminum audio pods." },
    ],
    glasses: [
      { title: "Sapphire Waveguides", desc: "Translucent optical projection inside minimalist 38-gram frames." },
      { title: "Titanium Micro-Hinges", desc: "Engineered for balanced all-day prescription wear." },
    ],
    audio: [
      { title: "Planar-Magnetic Drivers", desc: "11mm graphene diaphragms tuned for studio neutrality." },
      { title: "Anodized Case", desc: "Precision-machined aluminum enclosure with 40 hours playback." },
    ],
    band: [
      { title: "16-Channel sEMG", desc: "Captures subtle wrist gestures with sub-4ms latency." },
      { title: "Titanium Mesh", desc: "All-day breathable strap with integrated health core." },
    ],
    dock: [
      { title: "Space Titanium Plinth", desc: "Machined cylindrical aluminum enclosure with louver cooling." },
      { title: "N2 Ultra Engine", desc: "48-core desktop workstation tethered wirelessly over Wi-Fi 7." },
    ],
    ring: [
      { title: "Grade-5 Titanium", desc: "3.1-gram chamfered unibody rated to 100 meters." },
      { title: "Optical Sensor Strip", desc: "Recessed sapphire biometric passkey and vitals array." },
    ],
  };

  function createNeutralStudioEnv(THREE, renderer) {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 256;
    const ctx = c.getContext("2d");
    const g = ctx.createLinearGradient(0, 0, 0, 256);
    g.addColorStop(0, "#2c2c30");
    g.addColorStop(0.5, "#09090b");
    g.addColorStop(1, "#1c1c1f");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 512, 256);
    ctx.filter = "blur(8px)";
    ctx.fillStyle = "rgba(255,255,255,0.92)";
    ctx.fillRect(80, 14, 352, 28);
    ctx.fillStyle = "rgba(228,228,231,0.68)";
    ctx.fillRect(16, 86, 56, 88);
    ctx.fillRect(440, 82, 56, 92);
    ctx.fillStyle = "rgba(161,161,170,0.35)";
    ctx.fillRect(150, 198, 212, 16);
    const tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    const pmrem = new THREE.PMREMGenerator(renderer);
    const env = pmrem.fromEquirectangular(tex).texture;
    tex.dispose();
    pmrem.dispose();
    return env;
  }

  function roundedShape(THREE, w, h, r) {
    const s = new THREE.Shape();
    const x = -w / 2, y = -h / 2;
    s.moveTo(x + r, y);
    s.lineTo(x + w - r, y);
    s.quadraticCurveTo(x + w, y, x + w, y + r);
    s.lineTo(x + w, y + h - r);
    s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    s.lineTo(x + r, y + h);
    s.quadraticCurveTo(x, y + h, x, y + h - r);
    s.lineTo(x, y + r);
    s.quadraticCurveTo(x, y, x + r, y);
    return s;
  }

  function buildHardware(THREE, archetype, finishHex) {
    const group = new THREE.Group();
    const titanium = new THREE.MeshStandardMaterial({
      color: new THREE.Color(finishHex || "#c4c4c9"),
      metalness: 0.94,
      roughness: 0.24,
    });
    const anodized = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#18181b"),
      metalness: 0.78,
      roughness: 0.36,
    });
    const knit = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#2c2c30"),
      metalness: 0.05,
      roughness: 0.94,
    });
    const smokedGlass = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#070709"),
      metalness: 0.2,
      roughness: 0.05,
      clearcoat: 1.0,
      clearcoatRoughness: 0.04,
      reflectivity: 1.0,
    });

    if (archetype === "glasses") {
      [-0.98, 0.98].forEach((x) => {
        const frame = new THREE.Mesh(
          new THREE.ExtrudeGeometry(roundedShape(THREE, 1.46, 0.96, 0.26), { depth: 0.07, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 4 }),
          titanium
        );
        frame.position.set(x, 0, 0.16);
        group.add(frame);
        const lens = new THREE.Mesh(new THREE.ShapeGeometry(roundedShape(THREE, 1.34, 0.84, 0.22)), smokedGlass);
        lens.position.set(x, 0, 0.24);
        group.add(lens);
      });
      const bridge = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.036, 16, 32, Math.PI), titanium);
      bridge.position.set(0, 0.14, 0.2);
      group.add(bridge);
      [-1.72, 1.72].forEach((x) => {
        const t = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.08, 2.3), titanium);
        t.position.set(x, 0.08, -0.95);
        group.add(t);
      });
    } else if (archetype === "audio") {
      const cMesh = new THREE.Mesh(
        new THREE.ExtrudeGeometry(roundedShape(THREE, 2.05, 1.12, 0.42), { depth: 0.68, bevelEnabled: true, bevelThickness: 0.12, bevelSize: 0.1, bevelSegments: 6 }),
        anodized
      );
      cMesh.position.set(0, -0.92, -0.34);
      group.add(cMesh);
      [-0.66, 0.66].forEach((x, i) => {
        const pod = new THREE.Group();
        const bud = new THREE.Mesh(new THREE.SphereGeometry(0.42, 40, 40), titanium);
        bud.scale.set(1.0, 0.92, 1.12);
        pod.add(bud);
        const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.08, 0.9, 24), titanium);
        stem.position.set(0, -0.58, 0.04);
        pod.add(stem);
        pod.position.set(x, 0.34 + i * 0.12, 0.04);
        pod.rotation.z = i === 0 ? 0.14 : -0.14;
        group.add(pod);
      });
    } else if (archetype === "band") {
      const strap = new THREE.Mesh(new THREE.TorusGeometry(1.36, 0.22, 28, 72), knit);
      strap.rotation.x = Math.PI / 2.25;
      group.add(strap);
      const core = new THREE.Mesh(
        new THREE.ExtrudeGeometry(roundedShape(THREE, 1.28, 0.4, 0.12), { depth: 0.22, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.03, bevelSegments: 4 }),
        titanium
      );
      core.position.set(0, 0.2, 1.24);
      group.add(core);
    } else if (archetype === "dock") {
      const base = new THREE.Mesh(new THREE.CylinderGeometry(1.48, 1.62, 1.1, 64), titanium);
      base.position.y = -0.35;
      group.add(base);
      const recess = new THREE.Mesh(new THREE.CylinderGeometry(1.08, 1.08, 0.12, 64), smokedGlass);
      recess.position.y = 0.21;
      group.add(recess);
      const collar = new THREE.Mesh(new THREE.TorusGeometry(1.46, 0.035, 16, 64), anodized);
      collar.rotation.x = Math.PI / 2;
      collar.position.y = 0.18;
      group.add(collar);
    } else if (archetype === "ring") {
      const shell = new THREE.Mesh(new THREE.TorusGeometry(1.22, 0.26, 40, 84), titanium);
      group.add(shell);
      const inlay = new THREE.Mesh(new THREE.TorusGeometry(1.47, 0.025, 16, 84), smokedGlass);
      group.add(inlay);
    } else {
      const shellGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 2.86, 1.36, 0.54), {
        depth: 0.56, bevelEnabled: true, bevelThickness: 0.22, bevelSize: 0.14, bevelSegments: 10,
      });
      shellGeo.center();
      const shell = new THREE.Mesh(shellGeo, titanium);
      shell.position.set(0, 0, 0.52);
      group.add(shell);

      const visor = new THREE.Mesh(
        new THREE.SphereGeometry(1.66, 64, 48, 0, Math.PI * 2, 0, Math.PI * 0.56),
        smokedGlass
      );
      visor.rotation.x = Math.PI / 2;
      visor.scale.set(0.95, 0.43, 0.5);
      visor.position.set(0, 0, 0.44);
      group.add(visor);

      const sealGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 2.6, 1.16, 0.46), {
        depth: 0.34, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.06, bevelSegments: 6,
      });
      sealGeo.center();
      const seal = new THREE.Mesh(sealGeo, knit);
      seal.position.set(0, 0, 0.06);
      group.add(seal);

      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(-1.42, 0.02, 0.08),
        new THREE.Vector3(-1.6, 0.08, -0.78),
        new THREE.Vector3(-1.04, 0.14, -1.62),
        new THREE.Vector3(0, 0.16, -1.86),
        new THREE.Vector3(1.04, 0.14, -1.62),
        new THREE.Vector3(1.6, 0.08, -0.78),
        new THREE.Vector3(1.42, 0.02, 0.08),
      ]);
      const strap = new THREE.Mesh(new THREE.TubeGeometry(curve, 64, 0.17, 20, false), knit);
      strap.scale.set(1, 1.5, 1);
      group.add(strap);

      [-1.48, 1.48].forEach((tx) => {
        const pod = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.2, 0.2, 32), titanium);
        pod.rotation.z = Math.PI / 2;
        pod.position.set(tx, 0, -0.02);
        group.add(pod);
      });
    }

    return { group, titanium };
  }

  window.initOptiva3D = function (container) {
    if (!container || !window.THREE) return null;
    const THREE = window.THREE;
    const archetype = container.dataset.archetype || "headset";
    const initialFinish = container.dataset.finish || "#c4c4c9";

    const scene = new THREE.Scene();
    const width = container.clientWidth || 640;
    const height = container.clientHeight || 520;
    const camera = new THREE.PerspectiveCamera(35, width / height, 0.1, 100);
    camera.position.set(0, 0.45, 5.8);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.25;
    container.appendChild(renderer.domElement);

    scene.environment = createNeutralStudioEnv(THREE, renderer);
    scene.add(new THREE.AmbientLight(0xffffff, 0.38));
    const key = new THREE.DirectionalLight(0xffffff, 2.3);
    key.position.set(5, 7, 6);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xd4d4d8, 1.6);
    rim.position.set(-6, 2, -4);
    scene.add(rim);

    const { group, titanium } = buildHardware(THREE, archetype, initialFinish);
    scene.add(group);

    let autoRotate = true, isDragging = false, prevX = 0, prevY = 0;
    let targetRotY = -0.35, targetRotX = 0.06, targetZ = 5.8;
    const dom = renderer.domElement;

    const down = (x, y) => { isDragging = true; prevX = x; prevY = y; autoRotate = false; };
    const move = (x, y) => {
      if (!isDragging) return;
      targetRotY += (x - prevX) * 0.007;
      targetRotX = Math.max(-0.85, Math.min(0.85, targetRotX + (y - prevY) * 0.005));
      prevX = x; prevY = y;
    };
    const up = () => { isDragging = false; };

    dom.addEventListener("mousedown", (e) => down(e.clientX, e.clientY));
    window.addEventListener("mousemove", (e) => move(e.clientX, e.clientY));
    window.addEventListener("mouseup", up);
    dom.addEventListener("touchstart", (e) => { if (e.touches[0]) down(e.touches[0].clientX, e.touches[0].clientY); }, { passive: true });
    dom.addEventListener("touchmove", (e) => { if (e.touches[0]) move(e.touches[0].clientX, e.touches[0].clientY); }, { passive: true });
    dom.addEventListener("touchend", up);
    dom.addEventListener("wheel", (e) => {
      e.preventDefault();
      targetZ = Math.max(3.4, Math.min(9.5, targetZ + e.deltaY * 0.003));
    }, { passive: false });

    const animate = () => {
      requestAnimationFrame(animate);
      if (autoRotate) targetRotY += 0.0028;
      group.rotation.y += (targetRotY - group.rotation.y) * 0.07;
      group.rotation.x += (targetRotX - group.rotation.x) * 0.07;
      camera.position.z += (targetZ - camera.position.z) * 0.07;
      renderer.render(scene, camera);
    };
    animate();

    window.addEventListener("resize", () => {
      const nw = container.clientWidth, nh = container.clientHeight;
      if (nw > 0 && nh > 0) {
        camera.aspect = nw / nh;
        camera.updateProjectionMatrix();
        renderer.setSize(nw, nh);
      }
    });

    return {
      setAngle(p) {
        autoRotate = false;
        if (p === "front") { targetRotX = 0.02; targetRotY = 0; targetZ = 5.0; }
        else if (p === "side") { targetRotX = 0.05; targetRotY = Math.PI / 2; targetZ = 5.4; }
        else if (p === "top") { targetRotX = 0.65; targetRotY = 0.2; targetZ = 6.2; }
        else { targetRotX = 0.06; targetRotY = -0.35; targetZ = 5.8; autoRotate = true; }
      },
      setFinish(hex) { titanium.color.set(hex); },
      fullscreen() {
        if (!document.fullscreenElement) container.requestFullscreen?.();
        else document.exitFullscreen?.();
      },
      hotspots: HOTSPOTS[archetype] || HOTSPOTS.headset,
    };
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-optiva-3d]").forEach((el) => {
      const api = window.initOptiva3D(el);
      if (!api) return;
      const wrap = el.closest("[data-viewer-wrapper]") || document;
      wrap.querySelectorAll("[data-3d-angle]").forEach((b) => {
        b.addEventListener("click", () => {
          wrap.querySelectorAll("[data-3d-angle]").forEach((x) => x.classList.remove("active"));
          b.classList.add("active");
          api.setAngle(b.dataset["3dAngle"]);
        });
      });
      wrap.querySelectorAll("[data-3d-finish]").forEach((dot) => {
        dot.addEventListener("click", () => {
          wrap.querySelectorAll("[data-3d-finish]").forEach((x) => x.classList.remove("active"));
          dot.classList.add("active");
          api.setFinish(dot.dataset["3dFinish"]);
          const lbl = wrap.querySelector("[data-selected-finish-label]");
          if (lbl) lbl.textContent = dot.dataset.finishName || "";
          const inp = wrap.querySelector("[data-selected-finish-input]");
          if (inp) inp.value = dot.dataset.finishName || "";
        });
      });
      const fs = wrap.querySelector("[data-3d-fullscreen]");
      if (fs) fs.addEventListener("click", () => api.fullscreen());
      const hsBtn = wrap.querySelector("[data-3d-hotspot-next]");
      const hsCard = wrap.querySelector("[data-hotspot-card]");
      if (hsBtn && hsCard && api.hotspots.length) {
        let i = 0;
        hsBtn.addEventListener("click", () => {
          const h = api.hotspots[i % api.hotspots.length];
          hsCard.innerHTML = `<div class="optiva-eyebrow mb-1" style="font-size:0.62rem;">DETAIL ${(i % api.hotspots.length) + 1} / ${api.hotspots.length}</div><div class="fw-medium text-white mb-1">${h.title}</div><div style="color:#a1a1aa;">${h.desc}</div>`;
          hsCard.classList.remove("d-none");
          i++;
        });
      }
    });
  });
})();

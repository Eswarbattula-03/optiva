/* ============================================================================
   OPTIVA Studio 3D Hardware Engine (Three.js PBR)
   Apple Vision Pro-grade presentation: Brushed Titanium • Optical Glass • Softboxes
   Features:
   - Realistic 3D Smartphone (OPTIVA Phone Pro), Headset, Glasses, Audio, Band, Dock, Ring
   - Interactive Exploded-View internal architecture layers (0% -> 100%)
   - 360-degree drag rotation, mouse wheel zoom, two-finger pinch-to-zoom on mobile
   - Scroll-controlled rotation & explode API for GSAP ScrollTrigger
   - Live archetype switching, finish customization & IntersectionObserver pausing
   ============================================================================ */
(function () {
  "use strict";

  const HOTSPOTS = {
    smartphone: [
      { title: "Ceramic-Shield OLED Display", desc: "Edge-to-edge 120Hz ProMotion LTPO glass with 2,800-nit HDR studio luminance." },
      { title: "Grade-5 Titanium Frame", desc: "Micro-blasted aerospace rails chamfered for weightless precision and thermal flow." },
      { title: "Neural Core N2 Logic Board", desc: "Stacked 3nm custom silicon engineered for on-device spatial AI and real-time optics." },
      { title: "Solid-State Energy Cell", desc: "High-density graphite battery delivering full-day neural compute with magnetic Qi2." },
      { title: "Triple Sapphire Camera Array", desc: "Machined titanium lens rings shielding 48MP main, ultra-wide, and 5x periscope optics." },
    ],
    headset: [
      { title: "Curved Optical Glass", desc: "Laminated single-piece visor bonded seamlessly to CNC titanium." },
      { title: "Dual 4K Micro-OLED", desc: "23 million pixels paired with custom three-element pancake lenses." },
      { title: "Neural Core N2 + R1", desc: "Sub-11ms sensor fusion across twelve cameras and five LiDAR arrays." },
      { title: "Woven Acoustic Strap", desc: "Breathable knit geometry with balanced aluminum spatial audio pods." },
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
    g.addColorStop(0, "#38383d");
    g.addColorStop(0.45, "#09090b");
    g.addColorStop(1, "#222226");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 512, 256);
    ctx.filter = "blur(7px)";
    // Overhead softbox strip
    ctx.fillStyle = "rgba(255,255,255,0.96)";
    ctx.fillRect(72, 12, 368, 28);
    // Side rim softboxes for realistic metallic edge highlights
    ctx.fillStyle = "rgba(235,235,240,0.82)";
    ctx.fillRect(14, 70, 52, 108);
    ctx.fillRect(446, 68, 52, 112);
    // Subtle horizon bounce card
    ctx.fillStyle = "rgba(180,180,190,0.4)";
    ctx.fillRect(130, 196, 252, 18);
    const tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    const pmrem = new THREE.PMREMGenerator(renderer);
    const env = pmrem.fromEquirectangular(tex).texture;
    tex.dispose();
    pmrem.dispose();
    return env;
  }

  function createPhoneScreenTexture(THREE) {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 1080;
    const ctx = c.getContext("2d");
    const bg = ctx.createLinearGradient(0, 0, 512, 1080);
    bg.addColorStop(0, "#050507");
    bg.addColorStop(0.42, "#131318");
    bg.addColorStop(0.7, "#070709");
    bg.addColorStop(1, "#18181f");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 512, 1080);

    // Subtle light arc across OLED surface
    const rad = ctx.createRadialGradient(256, 460, 40, 256, 460, 340);
    rad.addColorStop(0, "rgba(255,255,255,0.16)");
    rad.addColorStop(0.55, "rgba(161,161,170,0.06)");
    rad.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = rad;
    ctx.fillRect(0, 0, 512, 1080);

    // Dynamic pill cutout
    ctx.fillStyle = "#000000";
    ctx.beginPath();
    ctx.roundRect(190, 34, 132, 34, 17);
    ctx.fill();

    // Minimalist clock & OPTIVA OS typography
    ctx.textAlign = "center";
    ctx.fillStyle = "rgba(255,255,255,0.62)";
    ctx.font = "500 20px Inter, -apple-system, sans-serif";
    ctx.fillText("O P T I V A   O S", 256, 176);

    ctx.fillStyle = "rgba(255,255,255,0.95)";
    ctx.font = "300 116px Inter, -apple-system, sans-serif";
    ctx.fillText("09:41", 256, 294);

    ctx.fillStyle = "rgba(212,212,216,0.72)";
    ctx.font = "400 20px Inter, -apple-system, sans-serif";
    ctx.fillText("Experience Beyond Reality.", 256, 342);

    // Concentric optical rings graphic
    ctx.strokeStyle = "rgba(255,255,255,0.22)";
    ctx.lineWidth = 1.5;
    for (let r = 90; r <= 180; r += 30) {
      ctx.beginPath();
      ctx.arc(256, 610, r, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.strokeStyle = "rgba(255,255,255,0.65)";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(256, 610, 62, 0, Math.PI * 2);
    ctx.stroke();

    // Bottom home indicator bar
    ctx.fillStyle = "rgba(255,255,255,0.72)";
    ctx.beginPath();
    ctx.roundRect(174, 1040, 164, 6, 3);
    ctx.fill();

    const tex = new THREE.CanvasTexture(c);
    tex.anisotropy = 4;
    return tex;
  }

  function createLogicBoardTexture(THREE) {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 512;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#101215";
    ctx.fillRect(0, 0, 512, 512);
    // Fine metallic PCB traces
    ctx.strokeStyle = "rgba(212,212,216,0.22)";
    ctx.lineWidth = 2;
    for (let i = 24; i < 490; i += 24) {
      ctx.beginPath();
      ctx.moveTo(i, 20);
      ctx.lineTo(i, 492);
      ctx.stroke();
    }
    ctx.strokeStyle = "rgba(161,161,170,0.18)";
    for (let j = 36; j < 490; j += 36) {
      ctx.beginPath();
      ctx.moveTo(20, j);
      ctx.lineTo(492, j);
      ctx.stroke();
    }
    // Silicon Neural Core N2 die
    ctx.fillStyle = "#27272a";
    ctx.strokeStyle = "rgba(255,255,255,0.55)";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.roundRect(146, 146, 220, 220, 16);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#e4e4e7";
    ctx.textAlign = "center";
    ctx.font = "600 44px Inter, sans-serif";
    ctx.fillText("N2", 256, 250);
    ctx.fillStyle = "#a1a1aa";
    ctx.font = "500 18px Inter, sans-serif";
    ctx.fillText("NEURAL CORE • 3NM", 256, 286);
    const tex = new THREE.CanvasTexture(c);
    return tex;
  }

  function createBatteryTexture(THREE) {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 512;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#141417";
    ctx.fillRect(0, 0, 512, 512);
    ctx.strokeStyle = "rgba(255,255,255,0.16)";
    ctx.lineWidth = 3;
    ctx.strokeRect(18, 18, 476, 476);
    ctx.fillStyle = "rgba(228,228,231,0.82)";
    ctx.textAlign = "center";
    ctx.font = "600 32px Inter, sans-serif";
    ctx.fillText("OPTIVA", 256, 200);
    ctx.fillStyle = "rgba(161,161,170,0.75)";
    ctx.font = "400 22px Inter, sans-serif";
    ctx.fillText("SOLID-STATE CELL", 256, 246);
    ctx.fillText("4,850 mAh • 18.8 Wh", 256, 286);
    const tex = new THREE.CanvasTexture(c);
    return tex;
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
    const layers = []; // { obj, baseZ, offsetZ }
    const disposables = [];

    const addLayer = (obj, baseZ, offsetZ) => {
      obj.position.z = baseZ;
      group.add(obj);
      layers.push({ obj, baseZ, offsetZ });
      return obj;
    };

    const titanium = new THREE.MeshStandardMaterial({
      color: new THREE.Color(finishHex || "#c4c4c9"),
      metalness: 0.96,
      roughness: 0.19,
    });
    const anodized = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#18181b"),
      metalness: 0.84,
      roughness: 0.32,
    });
    const matteBack = new THREE.MeshStandardMaterial({
      color: new THREE.Color(finishHex || "#c4c4c9").multiplyScalar(0.32),
      metalness: 0.58,
      roughness: 0.44,
    });
    const knit = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#2c2c30"),
      metalness: 0.05,
      roughness: 0.94,
    });
    const smokedGlass = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#070709"),
      metalness: 0.22,
      roughness: 0.04,
      clearcoat: 1.0,
      clearcoatRoughness: 0.03,
      reflectivity: 1.0,
    });
    const sapphireRing = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#d4d4d8"),
      metalness: 0.98,
      roughness: 0.12,
    });
    disposables.push(titanium, anodized, matteBack, knit, smokedGlass, sapphireRing);

    if (archetype === "smartphone") {
      // 1. Front OLED Display Layer (explodes forward)
      const screenTex = createPhoneScreenTexture(THREE);
      disposables.push(screenTex);
      const screenMat = new THREE.MeshPhysicalMaterial({
        map: screenTex,
        metalness: 0.12,
        roughness: 0.05,
        clearcoat: 1.0,
        clearcoatRoughness: 0.03,
      });
      disposables.push(screenMat);
      const frontGlass = new THREE.Mesh(
        new THREE.ShapeGeometry(roundedShape(THREE, 1.84, 3.84, 0.29)),
        screenMat
      );
      const bezelGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 1.92, 3.92, 0.33), {
        depth: 0.04, bevelEnabled: true, bevelThickness: 0.015, bevelSize: 0.01, bevelSegments: 4,
      });
      bezelGeo.center();
      const frontGroup = new THREE.Group();
      const frontBezel = new THREE.Mesh(bezelGeo, smokedGlass);
      frontGlass.position.z = 0.037;
      frontGroup.add(frontBezel, frontGlass);
      addLayer(frontGroup, 0.145, 1.15);

      // 2. Grade-5 Titanium Mid-Frame + side buttons
      const frameGroup = new THREE.Group();
      const frameGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 1.96, 3.96, 0.35), {
        depth: 0.22, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.02, bevelSegments: 6,
      });
      frameGeo.center();
      frameGroup.add(new THREE.Mesh(frameGeo, titanium));
      // Power & volume side buttons
      const btnPower = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.56, 0.08), titanium);
      btnPower.position.set(1.01, 0.55, 0);
      const btnVolUp = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.36, 0.08), titanium);
      btnVolUp.position.set(-1.01, 0.72, 0);
      const btnVolDn = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.36, 0.08), titanium);
      btnVolDn.position.set(-1.01, 0.25, 0);
      const usbPort = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.04, 0.08), anodized);
      usbPort.position.set(0, -1.99, 0);
      frameGroup.add(btnPower, btnVolUp, btnVolDn, usbPort);
      addLayer(frameGroup, 0.0, 0.0);

      // 3. Internal Logic Board (Neural Core N2)
      const pcbTex = createLogicBoardTexture(THREE);
      disposables.push(pcbTex);
      const pcbMat = new THREE.MeshStandardMaterial({ map: pcbTex, metalness: 0.55, roughness: 0.38 });
      disposables.push(pcbMat);
      const pcb = new THREE.Mesh(new THREE.BoxGeometry(1.42, 1.24, 0.06), pcbMat);
      pcb.position.set(0.04, 0.96, 0);
      addLayer(pcb, 0.02, -0.58);

      // 4. Solid-State Battery Pack
      const batTex = createBatteryTexture(THREE);
      disposables.push(batTex);
      const batMat = new THREE.MeshStandardMaterial({ map: batTex, metalness: 0.35, roughness: 0.48 });
      disposables.push(batMat);
      const battery = new THREE.Mesh(new THREE.BoxGeometry(1.44, 1.72, 0.08), batMat);
      battery.position.set(-0.04, -0.78, 0);
      addLayer(battery, -0.02, -1.05);

      // 5. Rear Frosted Titanium Glass + Triple Sapphire Camera Island
      const backGroup = new THREE.Group();
      const backGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 1.92, 3.92, 0.33), {
        depth: 0.04, bevelEnabled: true, bevelThickness: 0.016, bevelSize: 0.01, bevelSegments: 4,
      });
      backGeo.center();
      backGroup.add(new THREE.Mesh(backGeo, matteBack));

      // MagSafe ring accent on back
      const magRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.46, 0.018, 12, 48),
        new THREE.MeshStandardMaterial({ color: "#e4e4e7", metalness: 0.85, roughness: 0.3, transparent: true, opacity: 0.35 })
      );
      magRing.position.set(0, -0.1, -0.042);
      backGroup.add(magRing);

      // Camera plateau
      const plateauGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 0.96, 1.02, 0.2), {
        depth: 0.06, bevelEnabled: true, bevelThickness: 0.018, bevelSize: 0.016, bevelSegments: 4,
      });
      plateauGeo.center();
      const plateau = new THREE.Mesh(plateauGeo, smokedGlass);
      plateau.position.set(0.36, 1.28, -0.06);
      backGroup.add(plateau);

      // Triple camera sapphire lenses
      [
        [0.58, 1.5],
        [0.58, 1.06],
        [0.14, 1.28],
      ].forEach(([lx, ly]) => {
        const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.19, 0.07, 36), sapphireRing);
        ring.rotation.x = Math.PI / 2;
        ring.position.set(lx, ly, -0.11);
        const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.135, 0.078, 36), smokedGlass);
        glass.rotation.x = Math.PI / 2;
        glass.position.set(lx, ly, -0.115);
        const optic = new THREE.Mesh(
          new THREE.CylinderGeometry(0.055, 0.055, 0.084, 24),
          new THREE.MeshStandardMaterial({ color: "#1d4ed8", metalness: 0.9, roughness: 0.12 })
        );
        optic.rotation.x = Math.PI / 2;
        optic.position.set(lx, ly, -0.118);
        backGroup.add(ring, glass, optic);
      });

      // LiDAR dot & True Tone flash
      const lidar = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.06, 20), anodized);
      lidar.rotation.x = Math.PI / 2;
      lidar.position.set(0.14, 1.56, -0.098);
      const flash = new THREE.Mesh(
        new THREE.CylinderGeometry(0.055, 0.055, 0.06, 20),
        new THREE.MeshStandardMaterial({ color: "#f4f4f5", metalness: 0.2, roughness: 0.2 })
      );
      flash.rotation.x = Math.PI / 2;
      flash.position.set(0.14, 1.0, -0.098);
      backGroup.add(lidar, flash);

      addLayer(backGroup, -0.145, -1.65);

    } else if (archetype === "glasses") {
      [-0.98, 0.98].forEach((x) => {
        const frame = new THREE.Mesh(
          new THREE.ExtrudeGeometry(roundedShape(THREE, 1.46, 0.96, 0.26), { depth: 0.07, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 4 }),
          titanium
        );
        frame.position.set(x, 0, 0);
        addLayer(frame, 0.16, 0.35);
        const lens = new THREE.Mesh(new THREE.ShapeGeometry(roundedShape(THREE, 1.34, 0.84, 0.22)), smokedGlass);
        lens.position.set(x, 0, 0);
        addLayer(lens, 0.24, 0.95);
      });
      const bridge = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.036, 16, 32, Math.PI), titanium);
      bridge.position.set(0, 0.14, 0.2);
      addLayer(bridge, 0.2, 0.35);
      [-1.72, 1.72].forEach((x) => {
        const t = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.08, 2.3), titanium);
        t.position.set(x, 0.08, -0.95);
        addLayer(t, -0.95, -0.65);
      });
    } else if (archetype === "audio") {
      const cMesh = new THREE.Mesh(
        new THREE.ExtrudeGeometry(roundedShape(THREE, 2.05, 1.12, 0.42), { depth: 0.68, bevelEnabled: true, bevelThickness: 0.12, bevelSize: 0.1, bevelSegments: 6 }),
        anodized
      );
      cMesh.position.set(0, -0.92, -0.34);
      addLayer(cMesh, -0.34, -0.55);
      [-0.66, 0.66].forEach((x, i) => {
        const pod = new THREE.Group();
        const bud = new THREE.Mesh(new THREE.SphereGeometry(0.42, 40, 40), titanium);
        bud.scale.set(1.0, 0.92, 1.12);
        const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.08, 0.9, 24), titanium);
        stem.position.set(0, -0.58, 0.04);
        pod.add(bud, stem);
        pod.position.set(x, 0.34 + i * 0.12, 0.04);
        pod.rotation.z = i === 0 ? 0.14 : -0.14;
        addLayer(pod, 0.04, 0.95);
      });
    } else if (archetype === "band") {
      const strap = new THREE.Mesh(new THREE.TorusGeometry(1.36, 0.22, 28, 72), knit);
      strap.rotation.x = Math.PI / 2.25;
      addLayer(strap, 0, -0.35);
      const core = new THREE.Mesh(
        new THREE.ExtrudeGeometry(roundedShape(THREE, 1.28, 0.4, 0.12), { depth: 0.22, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.03, bevelSegments: 4 }),
        titanium
      );
      core.position.set(0, 0.2, 1.24);
      addLayer(core, 1.24, 0.85);
    } else if (archetype === "dock") {
      const base = new THREE.Mesh(new THREE.CylinderGeometry(1.48, 1.62, 1.1, 64), titanium);
      base.position.y = -0.35;
      addLayer(base, 0, 0);
      const recess = new THREE.Mesh(new THREE.CylinderGeometry(1.08, 1.08, 0.12, 64), smokedGlass);
      recess.position.y = 0.21;
      addLayer(recess, 0, 0.65);
      const collar = new THREE.Mesh(new THREE.TorusGeometry(1.46, 0.035, 16, 64), anodized);
      collar.rotation.x = Math.PI / 2;
      collar.position.y = 0.18;
      addLayer(collar, 0, 0.3);
    } else if (archetype === "ring") {
      const shell = new THREE.Mesh(new THREE.TorusGeometry(1.22, 0.26, 40, 84), titanium);
      addLayer(shell, 0, -0.2);
      const inlay = new THREE.Mesh(new THREE.TorusGeometry(1.47, 0.025, 16, 84), smokedGlass);
      addLayer(inlay, 0, 0.85);
    } else {
      // Flagship Vision One Pro Headset — Explodable layers
      const visor = new THREE.Mesh(
        new THREE.SphereGeometry(1.66, 64, 48, 0, Math.PI * 2, 0, Math.PI * 0.56),
        smokedGlass
      );
      visor.rotation.x = Math.PI / 2;
      visor.scale.set(0.95, 0.43, 0.5);
      addLayer(visor, 0.44, 1.45);

      // Dual internal micro-OLED pancake lens modules
      const opticsGroup = new THREE.Group();
      [-0.64, 0.64].forEach((ox) => {
        const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.48, 0.18, 40), sapphireRing);
        ring.rotation.x = Math.PI / 2;
        ring.position.set(ox, 0, 0);
        const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.39, 0.39, 0.2, 40), smokedGlass);
        lens.rotation.x = Math.PI / 2;
        lens.position.set(ox, 0, 0.01);
        opticsGroup.add(ring, lens);
      });
      addLayer(opticsGroup, 0.42, 0.72);

      const shellGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 2.86, 1.36, 0.54), {
        depth: 0.56, bevelEnabled: true, bevelThickness: 0.22, bevelSize: 0.14, bevelSegments: 10,
      });
      shellGeo.center();
      addLayer(new THREE.Mesh(shellGeo, titanium), 0.52, 0.0);

      const sealGeo = new THREE.ExtrudeGeometry(roundedShape(THREE, 2.6, 1.16, 0.46), {
        depth: 0.34, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.06, bevelSegments: 6,
      });
      sealGeo.center();
      addLayer(new THREE.Mesh(sealGeo, knit), 0.06, -0.78);

      const strapGroup = new THREE.Group();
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
      strapGroup.add(strap);
      [-1.48, 1.48].forEach((tx) => {
        const pod = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.2, 0.2, 32), titanium);
        pod.rotation.z = Math.PI / 2;
        pod.position.set(tx, 0, -0.02);
        strapGroup.add(pod);
      });
      addLayer(strapGroup, 0.0, -1.35);
    }

    const dispose = () => {
      group.traverse((node) => {
        if (node.geometry) node.geometry.dispose();
        if (node.material) {
          const mats = Array.isArray(node.material) ? node.material : [node.material];
          mats.forEach((m) => m.dispose?.());
        }
      });
      disposables.forEach((d) => d.dispose?.());
    };

    return { group, titanium, matteBack, layers, dispose };
  }

  window.initOptiva3D = function (container) {
    if (!container || !window.THREE) return null;
    const THREE = window.THREE;
    let archetype = container.dataset.archetype || "headset";
    let finishHex = container.dataset.finish || "#c4c4c9";

    const scene = new THREE.Scene();
    const width = container.clientWidth || 640;
    const height = container.clientHeight || 520;
    const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 100);
    camera.position.set(0, 0.35, 6.2);

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    } catch {
      container.innerHTML = `<div class="d-flex align-items-center justify-content-center h-100 text-center p-4" style="color:#a1a1aa;"><div><i class="bi bi-cube fs-1 d-block mb-2"></i><div class="small">Interactive 3D requires WebGL on this device.</div></div></div>`;
      return null;
    }

    const isMobile = window.innerWidth < 768;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobile ? 1.5 : 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.28;
    container.appendChild(renderer.domElement);

    scene.environment = createNeutralStudioEnv(THREE, renderer);
    scene.add(new THREE.AmbientLight(0xffffff, 0.4));
    const key = new THREE.DirectionalLight(0xffffff, 2.4);
    key.position.set(5, 7, 6);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xd4d4d8, 1.75);
    rim.position.set(-6, 2, -4);
    scene.add(rim);
    const fill = new THREE.DirectionalLight(0xe4e4e7, 0.75);
    fill.position.set(0, -4, 4);
    scene.add(fill);

    let model = buildHardware(THREE, archetype, finishHex);
    scene.add(model.group);

    let autoRotate = true, isDragging = false, prevX = 0, prevY = 0, pinchDist = null;
    let targetRotY = -0.35, targetRotX = 0.06, targetZ = archetype === "smartphone" ? 6.8 : 5.8;
    let targetExplode = 0, curExplode = 0;
    let isVisible = true, rafId = null;
    const dom = renderer.domElement;
    dom.style.touchAction = "pan-y pinch-zoom";

    const down = (x, y) => { isDragging = true; prevX = x; prevY = y; autoRotate = false; };
    const move = (x, y) => {
      if (!isDragging) return;
      targetRotY += (x - prevX) * 0.008;
      targetRotX = Math.max(-0.9, Math.min(0.9, targetRotX + (y - prevY) * 0.006));
      prevX = x; prevY = y;
    };
    const up = () => { isDragging = false; pinchDist = null; };

    dom.addEventListener("mousedown", (e) => down(e.clientX, e.clientY));
    window.addEventListener("mousemove", (e) => move(e.clientX, e.clientY));
    window.addEventListener("mouseup", up);

    dom.addEventListener("touchstart", (e) => {
      if (e.touches.length === 2) {
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        pinchDist = Math.hypot(dx, dy);
        isDragging = false;
      } else if (e.touches[0]) {
        down(e.touches[0].clientX, e.touches[0].clientY);
      }
    }, { passive: true });

    dom.addEventListener("touchmove", (e) => {
      if (e.touches.length === 2 && pinchDist !== null) {
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        const nd = Math.hypot(dx, dy);
        targetZ = Math.max(3.6, Math.min(10.0, targetZ - (nd - pinchDist) * 0.015));
        pinchDist = nd;
      } else if (e.touches[0]) {
        move(e.touches[0].clientX, e.touches[0].clientY);
      }
    }, { passive: true });

    dom.addEventListener("touchend", up);
    dom.addEventListener("wheel", (e) => {
      e.preventDefault();
      targetZ = Math.max(3.6, Math.min(10.0, targetZ + e.deltaY * 0.003));
    }, { passive: false });

    const animate = () => {
      if (!isVisible) { rafId = null; return; }
      rafId = requestAnimationFrame(animate);
      if (autoRotate) targetRotY += 0.0032;
      model.group.rotation.y += (targetRotY - model.group.rotation.y) * 0.075;
      model.group.rotation.x += (targetRotX - model.group.rotation.x) * 0.075;
      camera.position.z += (targetZ - camera.position.z) * 0.075;

      curExplode += (targetExplode - curExplode) * 0.085;
      model.layers.forEach((layer) => {
        layer.obj.position.z = layer.baseZ + layer.offsetZ * curExplode;
      });
      renderer.render(scene, camera);
    };

    const startLoop = () => { if (rafId === null && isVisible) animate(); };
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((entries) => {
        isVisible = entries[0]?.isIntersecting ?? true;
        if (isVisible) startLoop();
      }, { threshold: 0.05 });
      io.observe(container);
    }
    startLoop();

    const onResize = () => {
      const nw = container.clientWidth, nh = container.clientHeight;
      if (nw > 0 && nh > 0) {
        camera.aspect = nw / nh;
        camera.updateProjectionMatrix();
        renderer.setSize(nw, nh);
      }
    };
    window.addEventListener("resize", onResize);
    if ("ResizeObserver" in window) new ResizeObserver(onResize).observe(container);

    const api = {
      setAngle(p) {
        autoRotate = false;
        const baseZ = archetype === "smartphone" ? 6.8 : 5.8;
        if (p === "front") { targetRotX = 0.02; targetRotY = 0; targetZ = baseZ - 0.6; }
        else if (p === "side") { targetRotX = 0.04; targetRotY = Math.PI / 2; targetZ = baseZ + 0.1; }
        else if (p === "back") { targetRotX = 0.04; targetRotY = Math.PI; targetZ = baseZ - 0.4; }
        else if (p === "top") { targetRotX = 0.72; targetRotY = 0.18; targetZ = baseZ + 0.5; }
        else { targetRotX = 0.06; targetRotY = -0.35; targetZ = baseZ; autoRotate = true; }
      },
      setFinish(hex) {
        finishHex = hex;
        model.titanium.color.set(hex);
        if (model.matteBack) model.matteBack.color.set(hex).multiplyScalar(0.32);
      },
      setExplode(value) {
        targetExplode = Math.max(0, Math.min(1, Number(value) || 0));
      },
      setScrollProgress(p) {
        if (isDragging) return;
        autoRotate = false;
        const baseZ = archetype === "smartphone" ? 7.2 : 6.2;
        targetRotY = -0.5 + p * Math.PI * 1.45;
        targetRotX = 0.12 - Math.sin(p * Math.PI) * 0.14;
        targetZ = baseZ - Math.sin(p * Math.PI) * 0.85;
        // Peak exploded view mid-scroll, gently re-assemble near end
        targetExplode = Math.sin(p * Math.PI);
      },
      setArchetype(nextArch) {
        if (!nextArch || nextArch === archetype) return;
        archetype = nextArch;
        scene.remove(model.group);
        model.dispose();
        model = buildHardware(THREE, archetype, finishHex);
        scene.add(model.group);
        api.hotspots = HOTSPOTS[archetype] || HOTSPOTS.headset;
        targetZ = archetype === "smartphone" ? 6.8 : 5.8;
        targetRotY = -0.45;
        targetRotX = 0.06;
        curExplode = 0;
        if (targetExplode > 0) {
          // Preserve explode slider visually on switch
        }
      },
      fullscreen() {
        if (!document.fullscreenElement) container.requestFullscreen?.();
        else document.exitFullscreen?.();
      },
      hotspots: HOTSPOTS[archetype] || HOTSPOTS.headset,
    };

    container._optiva3D = api;
    return api;
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-optiva-3d]").forEach((el) => {
      const api = window.initOptiva3D(el);
      if (!api) return;
      const wrap = el.closest("[data-viewer-wrapper]") || document;
      const explodeSlider = wrap.querySelector("[data-3d-explode-slider]");
      const explodeBtn = wrap.querySelector("[data-3d-explode-toggle]");
      const explodeLabel = wrap.querySelector("[data-3d-explode-label]");

      const syncExplodeUI = (val) => {
        const num = Math.max(0, Math.min(1, Number(val) || 0));
        api.setExplode(num);
        if (explodeSlider) explodeSlider.value = String(Math.round(num * 100));
        if (explodeLabel) explodeLabel.textContent = `${Math.round(num * 100)}%`;
        if (explodeBtn) explodeBtn.classList.toggle("active", num > 0.05);
      };

      wrap.querySelectorAll("[data-3d-angle]").forEach((b) => {
        b.addEventListener("click", () => {
          wrap.querySelectorAll("[data-3d-angle]").forEach((x) => x.classList.remove("active"));
          b.classList.add("active");
          api.setAngle(b.dataset["3dAngle"]);
        });
      });

      wrap.querySelectorAll("[data-3d-archetype]").forEach((tab) => {
        tab.addEventListener("click", () => {
          wrap.querySelectorAll("[data-3d-archetype]").forEach((x) => x.classList.remove("active"));
          tab.classList.add("active");
          api.setArchetype(tab.dataset["3dArchetype"]);
          const titleEl = wrap.querySelector("[data-3d-model-title]");
          if (titleEl && tab.dataset.modelTitle) titleEl.textContent = tab.dataset.modelTitle;
          const hsCard = wrap.querySelector("[data-hotspot-card]");
          if (hsCard) hsCard.classList.add("d-none");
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

      if (explodeSlider) {
        explodeSlider.addEventListener("input", (e) => {
          syncExplodeUI(Number(e.target.value) / 100);
        });
      }
      if (explodeBtn) {
        explodeBtn.addEventListener("click", () => {
          const cur = explodeSlider ? Number(explodeSlider.value) : 0;
          syncExplodeUI(cur > 40 ? 0 : 1);
        });
      }

      const fs = wrap.querySelector("[data-3d-fullscreen]");
      if (fs) fs.addEventListener("click", () => api.fullscreen());

      const hsBtn = wrap.querySelector("[data-3d-hotspot-next]");
      const hsCard = wrap.querySelector("[data-hotspot-card]");
      if (hsBtn && hsCard) {
        let i = 0;
        hsBtn.addEventListener("click", () => {
          const list = api.hotspots || [];
          if (!list.length) return;
          const h = list[i % list.length];
          hsCard.innerHTML = `<div class="optiva-eyebrow mb-1" style="font-size:0.62rem;">COMPONENT ${(i % list.length) + 1} / ${list.length}</div><div class="fw-medium text-white mb-1">${h.title}</div><div style="color:#a1a1aa;">${h.desc}</div>`;
          hsCard.classList.remove("d-none");
          i++;
        });
      }
    });
  });
})();

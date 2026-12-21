/* OPTIVA Cinematic Scroll-Controlled Optical Sequence */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", () => {
    const canvas = document.getElementById("optiva-story-canvas");
    const wrapper = document.getElementById("optiva-story-wrapper");
    const steps = Array.from(document.querySelectorAll(".optiva-story-step"));
    if (!canvas || !wrapper) return;

    const ctx = canvas.getContext("2d");
    let progress = 0;

    function resize() {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(320, rect.width * dpr);
      canvas.height = Math.max(260, rect.height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw(progress);
    }

    function draw(p) {
      const w = canvas.getBoundingClientRect().width || 600;
      const h = canvas.getBoundingClientRect().height || 460;
      const cx = w / 2;
      const cy = h / 2;
      ctx.clearRect(0, 0, w, h);

      // Ambient dark radial field
      const grad = ctx.createRadialGradient(cx, cy, 20, cx, cy, Math.max(w, h) * 0.65);
      grad.addColorStop(0, `rgba(10, 132, 255, ${0.14 + p * 0.16})`);
      grad.addColorStop(0.55, "rgba(7, 10, 18, 0.92)");
      grad.addColorStop(1, "#030408");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);

      // Exploded layers spread out smoothly based on scroll progress
      const explode = Math.sin(p * Math.PI) * 95;
      const layers = [
        { label: "Sapphire Glass Visor", color: "#38bdf8", dy: -explode * 1.15, w: 220, h: 112, alpha: 0.72 },
        { label: "EyeSight OLED Panel", color: "#0a84ff", dy: -explode * 0.45, w: 205, h: 100, alpha: 0.68 },
        { label: "Dual 4K Micro-OLED Optics", color: "#818cf8", dy: explode * 0.25, w: 192, h: 92, alpha: 0.8 },
        { label: "Neural Core N2 Chassis", color: "#cbd5e1", dy: explode * 0.95, w: 215, h: 106, alpha: 0.7 },
      ];

      ctx.save();
      layers.forEach((layer, idx) => {
        const y = cy + layer.dy;
        const scale = 1 - idx * 0.02 + Math.sin(p * Math.PI * 2 + idx) * 0.03;
        const lw = layer.w * scale;
        const lh = layer.h * scale;

        ctx.save();
        ctx.translate(cx, y);
        ctx.strokeStyle = layer.color;
        ctx.lineWidth = idx === 2 ? 2.5 : 1.5;
        ctx.globalAlpha = layer.alpha;
        ctx.beginPath();
        ctx.roundRect(-lw / 2, -lh / 2, lw, lh, lh * 0.44);
        ctx.fillStyle = `rgba(10, 16, 30, ${0.42 + idx * 0.08})`;
        ctx.fill();
        ctx.stroke();

        // Dual internal lens glow on optical layer
        if (idx === 2) {
          [-48, 48].forEach((ox) => {
            const lg = ctx.createRadialGradient(ox, 0, 2, ox, 0, 34);
            lg.addColorStop(0, "rgba(56, 189, 248, 0.95)");
            lg.addColorStop(1, "rgba(10, 132, 255, 0)");
            ctx.fillStyle = lg;
            ctx.beginPath();
            ctx.arc(ox, 0, 34, 0, Math.PI * 2);
            ctx.fill();
          });
        }

        // Subtle label callout when exploded
        if (explode > 22) {
          ctx.fillStyle = "rgba(226, 232, 240, 0.85)";
          ctx.font = "500 11px Inter, sans-serif";
          ctx.textAlign = "left";
          ctx.fillText(layer.label.toUpperCase(), lw / 2 + 16, 4);
        }
        ctx.restore();
      });

      // Rotating precision reticle arcs
      ctx.strokeStyle = "rgba(255,255,255,0.1)";
      ctx.lineWidth = 1;
      for (let i = 0; i < 2; i++) {
        ctx.beginPath();
        ctx.arc(cx, cy, 168 + i * 32, p * Math.PI * 2 + i, p * Math.PI * 2 + i + Math.PI * 0.9);
        ctx.stroke();
      }

      // Frame indicator HUD
      ctx.fillStyle = "rgba(148, 163, 184, 0.7)";
      ctx.font = "600 10px Space Grotesk, sans-serif";
      ctx.textAlign = "left";
      ctx.fillText(`OPTICAL ASSEMBLY • FRAME ${String(Math.round(p * 120)).padStart(3, "0")} / 120`, 20, h - 18);
      ctx.restore();
    }

    function updateScroll() {
      const rect = wrapper.getBoundingClientRect();
      const total = Math.max(1, rect.height - window.innerHeight * 0.7);
      progress = Math.max(0, Math.min(1, -rect.top / total));
      draw(progress);

      const activeIdx = Math.min(steps.length - 1, Math.floor(progress * steps.length));
      steps.forEach((step, idx) => step.classList.toggle("active", idx === activeIdx));
    }

    window.addEventListener("scroll", updateScroll, { passive: true });
    window.addEventListener("resize", resize);
    resize();
    updateScroll();
  });
})();

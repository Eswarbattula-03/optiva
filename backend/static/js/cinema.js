/* ============================================================================
   OPTIVA TECHNOLOGIES — Restrained Editorial Scroll Choreography
   Slow camera push-ins, clean cross-dissolves, zero decorative gimmicks.
   ============================================================================ */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", () => {
    const prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const isMobile = window.innerWidth < 992;
    const hasGSAP = Boolean(window.gsap && window.ScrollTrigger) && !prefersReduced;
    if (hasGSAP) gsap.registerPlugin(ScrollTrigger);

    // 1. Official Brand Film Controls & Calm Hero Reveal
    const heroFilm = document.getElementById("optiva-hero-film");
    if (heroFilm) {
      const playBtn = document.getElementById("film-play-btn");
      const muteBtn = document.getElementById("film-mute-btn");
      const replayBtn = document.getElementById("film-replay-btn");
      const soundLabel = document.getElementById("film-sound-label");
      const progressFill = document.getElementById("film-progress-fill");

      const syncPlayIcon = () => {
        if (!playBtn) return;
        const paused = heroFilm.paused;
        playBtn.innerHTML = paused ? '<i class="bi bi-play-fill"></i>' : '<i class="bi bi-pause-fill"></i>';
        playBtn.setAttribute("aria-label", paused ? "Play film" : "Pause film");
      };

      const syncMuteIcon = () => {
        if (!muteBtn) return;
        const muted = heroFilm.muted;
        muteBtn.innerHTML = muted ? '<i class="bi bi-volume-mute-fill"></i>' : '<i class="bi bi-volume-up-fill"></i>';
        muteBtn.setAttribute("aria-label", muted ? "Unmute film" : "Mute film");
        if (soundLabel) soundLabel.textContent = muted ? "Sound Off" : "Sound On";
      };

      if (playBtn) {
        playBtn.addEventListener("click", () => {
          if (heroFilm.paused) heroFilm.play().catch(() => {});
          else heroFilm.pause();
          syncPlayIcon();
        });
      }

      if (muteBtn) {
        muteBtn.addEventListener("click", () => {
          heroFilm.muted = !heroFilm.muted;
          if (!heroFilm.muted && heroFilm.paused) heroFilm.play().catch(() => {});
          syncMuteIcon();
        });
      }

      if (replayBtn) {
        replayBtn.addEventListener("click", () => {
          heroFilm.currentTime = 0;
          heroFilm.play().catch(() => {});
          syncPlayIcon();
        });
      }

      heroFilm.addEventListener("timeupdate", () => {
        if (progressFill && heroFilm.duration > 0) {
          progressFill.style.width = `${(heroFilm.currentTime / heroFilm.duration) * 100}%`;
        }
      });
      heroFilm.addEventListener("play", syncPlayIcon);
      heroFilm.addEventListener("pause", syncPlayIcon);

      // Keep mobile/desktop autoplay effortless (including iOS Safari low-power mode)
      heroFilm.muted = true;
      heroFilm.playsInline = true;
      heroFilm.setAttribute("playsinline", "");
      heroFilm.setAttribute("webkit-playsinline", "");
      const tryPlay = () => {
        const p = heroFilm.play();
        if (p && typeof p.catch === "function") {
          p.catch(() => {
            const resumeOnce = () => {
              heroFilm.play().catch(() => {});
              window.removeEventListener("touchstart", resumeOnce);
              window.removeEventListener("click", resumeOnce);
            };
            window.addEventListener("touchstart", resumeOnce, { once: true, passive: true });
            window.addEventListener("click", resumeOnce, { once: true });
          });
        }
      };
      tryPlay();
      syncPlayIcon();
      syncMuteIcon();
    }

    const opening = document.querySelector(".cinema-opening");
    if (opening && hasGSAP) {
      gsap.from(".cinema-opening-kicker, .cinema-opening-title, .cinema-opening-sub, .cinema-opening-actions", {
        y: 18,
        opacity: 0,
        duration: 0.9,
        stagger: 0.1,
        ease: "power2.out",
        clearProps: "transform",
      });

      const heroImg = opening.querySelector(".cinema-opening-media img");
      if (heroImg && !isMobile) {
        gsap.to(heroImg, {
          scale: 1.1,
          ease: "none",
          scrollTrigger: { trigger: opening, start: "top top", end: "bottom top", scrub: 0.8 },
        });
      }
    }

    // 2. Pinned Full-Screen Chapters (Desktop smooth scrub)
    if (hasGSAP && !isMobile) {
      document.querySelectorAll("[data-pin-chapter]").forEach((chapter) => {
        const steps = Array.from(chapter.querySelectorAll(".pin-step-text"));
        const bgImg = chapter.querySelector(".pin-bg-img");
        if (!steps.length) return;

        const update = (p) => {
          if (bgImg) {
            bgImg.style.transform = `scale(${(1 + p * 0.08).toFixed(4)})`;
          }
          const n = steps.length;
          const seg = 1 / n;
          steps.forEach((el, idx) => {
            const start = idx * seg;
            const mid = start + seg * 0.48;
            const end = start + seg;
            let op = 0;
            let ty = 18;
            if (p >= start && p <= end) {
              if (p < mid) {
                const t = (p - start) / (mid - start);
                op = Math.min(1, t * 1.1);
                ty = (1 - t) * 18;
              } else {
                const t = (p - mid) / (end - mid);
                op = idx === n - 1 ? 1 : Math.max(0, 1 - t * 1.2);
                ty = idx === n - 1 ? 0 : -t * 14;
              }
            }
            el.style.opacity = op.toFixed(3);
            el.style.transform = `translate3d(0, ${ty.toFixed(1)}px, 0)`;
          });
        };

        ScrollTrigger.create({
          trigger: chapter,
          start: "top top",
          end: "bottom bottom",
          scrub: 0.5,
          onUpdate: (self) => update(self.progress),
        });
        update(0.02);
      });
    }

    // 3. Pure Photographic Scroll-Controlled Sequence Canvas (No fake sweeps)
    const seqCanvas = document.getElementById("cinema-seq-canvas");
    const seqSection = document.getElementById("cinema-seq-section");
    if (seqCanvas && seqSection) {
      const ctx = seqCanvas.getContext("2d");
      const rawUrls = JSON.parse(seqCanvas.dataset.frames || "[]");
      const hudLabel = document.getElementById("seq-hud-label");
      const hudFrame = document.getElementById("seq-hud-frame");
      const hudFill = document.getElementById("seq-hud-fill");
      const captions = Array.from(seqSection.querySelectorAll("[data-seq-caption]"));
      const stageNames = ["VISOR", "PROFILE", "OPTICS", "SPACE"];

      const loaded = rawUrls.map((url) => {
        const img = new Image();
        img.src = url;
        return img;
      });

      let curP = 0;

      const drawCover = (img, alpha, zoom) => {
        if (!img.complete || !img.naturalWidth) return;
        const cw = seqCanvas.clientWidth || window.innerWidth;
        const ch = seqCanvas.clientHeight || window.innerHeight;
        const ir = img.naturalWidth / img.naturalHeight;
        const cr = cw / ch;
        let dw, dh;
        if (ir > cr) { dh = ch * zoom; dw = dh * ir; }
        else { dw = cw * zoom; dh = dw / ir; }
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.drawImage(img, (cw - dw) / 2, (ch - dh) / 2, dw, dh);
        ctx.restore();
      };

      const render = (p) => {
        const cw = seqCanvas.clientWidth || window.innerWidth;
        const ch = seqCanvas.clientHeight || window.innerHeight;
        ctx.clearRect(0, 0, cw, ch);
        ctx.fillStyle = "#000000";
        ctx.fillRect(0, 0, cw, ch);
        if (!loaded.length) return;

        const scaled = p * (loaded.length - 1);
        const i0 = Math.floor(scaled);
        const i1 = Math.min(loaded.length - 1, i0 + 1);
        const f = scaled - i0;
        const easeF = f * f * (3 - 2 * f);

        drawCover(loaded[i0], 1, 1.02 + f * 0.05);
        if (i1 !== i0) drawCover(loaded[i1], easeF, 1.07 - f * 0.05);

        // Clean cinema scrim so white typography stays effortlessly legible
        const grad = ctx.createLinearGradient(0, 0, 0, ch);
        grad.addColorStop(0, "rgba(0,0,0,0.45)");
        grad.addColorStop(0.5, "rgba(0,0,0,0.08)");
        grad.addColorStop(1, "rgba(0,0,0,0.78)");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, cw, ch);

        if (hudFrame) hudFrame.textContent = `${String(Math.round(p * 120)).padStart(3, "0")} / 120`;
        if (hudFill) hudFill.style.width = `${(p * 100).toFixed(1)}%`;
        const idx = Math.min(stageNames.length - 1, Math.floor(p * stageNames.length));
        if (hudLabel) hudLabel.textContent = stageNames[idx];

        captions.forEach((cap, ci) => {
          const on = ci === Math.min(captions.length - 1, Math.floor(p * captions.length));
          cap.style.opacity = on ? "1" : "0";
          cap.style.transform = on ? "translate3d(0,0,0)" : "translate3d(0,12px,0)";
        });
      };

      const resize = () => {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const w = seqCanvas.clientWidth || window.innerWidth;
        const h = seqCanvas.clientHeight || window.innerHeight;
        seqCanvas.width = w * dpr;
        seqCanvas.height = h * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        render(curP);
      };

      loaded.forEach((img) => { img.onload = () => render(curP); });
      window.addEventListener("resize", resize);
      resize();

      if (hasGSAP && !isMobile) {
        ScrollTrigger.create({
          trigger: seqSection,
          start: "top top",
          end: "bottom bottom",
          scrub: 0.45,
          onUpdate: (self) => { curP = self.progress; render(curP); },
        });
      }
    }

    // 4. Anatomy Component Pins
    const pins = Array.from(document.querySelectorAll(".anatomy-pin"));
    const aTitle = document.getElementById("anatomy-detail-title");
    const aBody = document.getElementById("anatomy-detail-body");
    const aStat = document.getElementById("anatomy-detail-stat");
    pins.forEach((pin) => {
      pin.addEventListener("click", () => {
        pins.forEach((x) => x.classList.remove("active"));
        pin.classList.add("active");
        if (aTitle) aTitle.textContent = pin.dataset.title || "";
        if (aBody) aBody.textContent = pin.dataset.desc || "";
        if (aStat) aStat.textContent = pin.dataset.stat || "";
      });
    });

    // 5. Subtle Frame Camera Parallax on Desktop
    if (hasGSAP && !isMobile) {
      document.querySelectorAll("[data-parallax-y]").forEach((el) => {
        const amt = parseFloat(el.dataset.parallaxY || "24");
        gsap.fromTo(el, { y: -amt }, {
          y: amt,
          ease: "none",
          scrollTrigger: { trigger: el.parentElement, start: "top bottom", end: "bottom top", scrub: 0.8 },
        });
      });
    }
    // 6. Scroll-Controlled 3D Rotation & Exploded-View Chapter
    document.querySelectorAll("[data-scroll-3d]").forEach((section) => {
      const viewerEl = section.querySelector("[data-optiva-3d]");
      const captions = Array.from(section.querySelectorAll("[data-s3d-caption]"));
      const hudFill = section.querySelector("[data-s3d-fill]");
      const hudLabel = section.querySelector("[data-s3d-label]");
      const stages = ["CHASSIS", "OPTICS", "INTERNAL", "ASSEMBLED"];

      const applyProgress = (p) => {
        const api = viewerEl && viewerEl._optiva3D;
        if (api && typeof api.setScrollProgress === "function") {
          api.setScrollProgress(p);
        }
        if (hudFill) hudFill.style.width = `${(p * 100).toFixed(1)}%`;
        const idx = Math.min(stages.length - 1, Math.floor(p * stages.length));
        if (hudLabel) hudLabel.textContent = stages[idx];
        captions.forEach((cap, ci) => {
          const on = ci === Math.min(captions.length - 1, Math.floor(p * captions.length));
          cap.style.opacity = on ? "1" : "0";
          cap.style.transform = on ? "translate3d(0,0,0)" : "translate3d(0,12px,0)";
        });
      };

      if (hasGSAP && !isMobile) {
        ScrollTrigger.create({
          trigger: section,
          start: "top top",
          end: "bottom bottom",
          scrub: 0.55,
          onUpdate: (self) => applyProgress(self.progress),
        });
        // Delay initial sync slightly until Three.js mounts _optiva3D
        setTimeout(() => applyProgress(0.02), 80);
      } else {
        applyProgress(0.0);
        if (captions.length) {
          captions[0].style.opacity = "1";
          captions[0].style.transform = "translate3d(0,0,0)";
        }
      }
    });
  });
})();

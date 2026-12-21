/* OPTIVA OS Companion App — Theme Persistence, PWA, Spatial Workspace & WebRTC */
(function () {
  "use strict";

  const getCookie = (name) => {
    const m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
    return m ? decodeURIComponent(m[2]) : "";
  };

  // Register Service Worker for Desktop/Mobile PWA installation
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/static/service-worker.js").catch(() => {});
  }

  // Dark / Light theme toggle persisted to localStorage + Django DB
  document.addEventListener("DOMContentLoaded", () => {
    const root = document.documentElement;
    const saved = localStorage.getItem("optiva_app_theme");
    if (saved && (saved === "dark" || saved === "light") && !root.dataset.serverThemeLocked) {
      root.setAttribute("data-app-theme", saved);
    }

    const syncThemeIcons = () => {
      const isLight = root.getAttribute("data-app-theme") === "light";
      document.querySelectorAll("[data-theme-toggle] i").forEach((icon) => {
        icon.className = isLight ? "bi bi-moon" : "bi bi-sun";
      });
    };
    syncThemeIcons();

    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const next = root.getAttribute("data-app-theme") === "light" ? "dark" : "light";
        root.setAttribute("data-app-theme", next);
        localStorage.setItem("optiva_app_theme", next);
        syncThemeIcons();
        const url = btn.dataset.themeUrl;
        if (url) {
          fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
            body: JSON.stringify({ theme: next }),
          }).catch(() => {});
        }
      });
    });

    // Live Spatial Workspace drag + save + content update + environment switcher
    const desktop = document.getElementById("spatial-desktop");
    if (desktop) {
      const apiUrl = desktop.dataset.apiUrl;
      const postWS = (payload) =>
        fetch(apiUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
          body: JSON.stringify(payload),
        }).then((r) => r.json());

      let topZ = 20;
      const bindWindow = (winEl) => {
        const head = winEl.querySelector(".spatial-win-head");
        const id = winEl.dataset.winId;
        let dragging = false, sx = 0, sy = 0, ox = 0, oy = 0;

        if (head && window.innerWidth >= 992) {
          head.addEventListener("mousedown", (e) => {
            if (e.target.closest("button")) return;
            dragging = true;
            topZ += 1;
            winEl.style.zIndex = topZ;
            sx = e.clientX;
            sy = e.clientY;
            ox = parseInt(winEl.style.left || "0", 10);
            oy = parseInt(winEl.style.top || "0", 10);
          });
          window.addEventListener("mousemove", (e) => {
            if (!dragging) return;
            const nx = Math.max(0, Math.min(desktop.clientWidth - winEl.offsetWidth, ox + (e.clientX - sx)));
            const ny = Math.max(0, Math.min(desktop.clientHeight - 60, oy + (e.clientY - sy)));
            winEl.style.left = `${nx}px`;
            winEl.style.top = `${ny}px`;
          });
          window.addEventListener("mouseup", () => {
            if (!dragging) return;
            dragging = false;
            postWS({ action: "move", id, x: parseInt(winEl.style.left, 10), y: parseInt(winEl.style.top, 10) });
          });
        }

        const ta = winEl.querySelector("textarea");
        if (ta) {
          let timer;
          ta.addEventListener("input", () => {
            clearTimeout(timer);
            timer = setTimeout(() => postWS({ action: "update_content", id, content: ta.value }), 500);
          });
        }

        const del = winEl.querySelector("[data-win-delete]");
        if (del) {
          del.addEventListener("click", async () => {
            await postWS({ action: "delete", id });
            winEl.remove();
          });
        }
      };

      desktop.querySelectorAll(".spatial-win").forEach(bindWindow);

      document.querySelectorAll("[data-ws-env]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const env = btn.dataset.wsEnv;
          desktop.classList.remove("spatial-env-obsidian", "spatial-env-gallery", "spatial-env-horizon");
          desktop.classList.add(`spatial-env-${env}`);
          document.querySelectorAll("[data-ws-env]").forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          await postWS({ action: "env", environment: env });
        });
      });

      const addForm = document.getElementById("ws-add-form");
      if (addForm) {
        addForm.addEventListener("submit", async (e) => {
          e.preventDefault();
          const title = addForm.querySelector("[name='title']").value.trim() || "Spatial Note";
          const res = await postWS({ action: "create", title, window_type: "note", content: "" });
          if (res.ok) {
            const el = document.createElement("div");
            el.className = "spatial-win";
            el.dataset.winId = res.id;
            el.style.cssText = `left:${res.x}px;top:${res.y}px;width:280px;z-index:${++topZ};`;
            el.innerHTML = `<div class="spatial-win-head"><span>${res.title}</span><button type="button" class="btn btn-link p-0 text-secondary" data-win-delete><i class="bi bi-x"></i></button></div><div class="spatial-win-body"><textarea rows="4" placeholder="Type notes — auto-saved to your OPTIVA account..."></textarea></div>`;
            desktop.appendChild(el);
            bindWindow(el);
            addForm.reset();
          }
        });
      }
    }

    // Live clock update
    const clockEl = document.getElementById("os-live-clock");
    if (clockEl) {
      const updateClock = () => {
        clockEl.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      };
      updateClock();
      setInterval(updateClock, 15000);
    }

    // Virtual Meeting Room (Real browser getUserMedia camera / mic / screen-share)
    const videoEl = document.getElementById("meeting-local-video");
    if (videoEl) {
      let localStream = null;
      const placeholder = document.getElementById("meeting-cam-placeholder");
      const statusEl = document.getElementById("meeting-status");
      const camBtn = document.getElementById("meeting-cam-btn");
      const micBtn = document.getElementById("meeting-mic-btn");
      const shareBtn = document.getElementById("meeting-share-btn");

      const startMedia = async () => {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
          if (statusEl) statusEl.textContent = "Camera/mic requires HTTPS or localhost.";
          return;
        }
        try {
          localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
          videoEl.srcObject = localStream;
          if (placeholder) placeholder.classList.add("d-none");
          if (statusEl) statusEl.textContent = "Live camera & audio connected";
        } catch {
          if (statusEl) statusEl.textContent = "Camera or microphone permission denied — ready in audio-only/standby mode.";
        }
      };
      startMedia();

      if (camBtn) {
        camBtn.addEventListener("click", () => {
          if (!localStream) return startMedia();
          const tracks = localStream.getVideoTracks();
          const on = tracks.length ? !tracks[0].enabled : false;
          tracks.forEach((t) => (t.enabled = on));
          camBtn.innerHTML = on ? '<i class="bi bi-camera-video"></i>' : '<i class="bi bi-camera-video-off"></i>';
        });
      }

      if (micBtn) {
        micBtn.addEventListener("click", () => {
          if (!localStream) return;
          const tracks = localStream.getAudioTracks();
          const on = tracks.length ? !tracks[0].enabled : false;
          tracks.forEach((t) => (t.enabled = on));
          micBtn.innerHTML = on ? '<i class="bi bi-mic"></i>' : '<i class="bi bi-mic-mute"></i>';
        });
      }

      if (shareBtn) {
        shareBtn.addEventListener("click", async () => {
          if (!navigator.mediaDevices?.getDisplayMedia) return;
          try {
            const screen = await navigator.mediaDevices.getDisplayMedia({ video: true });
            videoEl.srcObject = screen;
            videoEl.style.transform = "none";
            if (statusEl) statusEl.textContent = "Sharing screen";
            screen.getVideoTracks()[0].onended = () => {
              if (localStream) {
                videoEl.srcObject = localStream;
                videoEl.style.transform = "scaleX(-1)";
              }
              if (statusEl) statusEl.textContent = "Screen sharing ended";
            };
          } catch {}
        });
      }
    }
  });
})();

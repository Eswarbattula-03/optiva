/* OPTIVA TECHNOLOGIES — Core Client Script */
(function () {
  "use strict";

  // Helper: read CSRF token from cookie
  window.optivaGetCookie = function (name) {
    const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
    return match ? decodeURIComponent(match[2]) : "";
  };

  // Toast notifications
  window.optivaToast = function (message, type = "info") {
    let container = document.getElementById("optiva-toasts");
    if (!container) {
      container = document.createElement("div");
      container.id = "optiva-toasts";
      container.className = "optiva-toast-container";
      document.body.appendChild(container);
    }
    const toast = document.createElement("div");
    toast.className = `optiva-toast ${type}`;
    toast.innerHTML = `<span>${message}</span><button type="button" class="btn-close btn-close-white" style="font-size:0.65rem;" aria-label="Close"></button>`;
    toast.querySelector("button").addEventListener("click", () => toast.remove());
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.transition = "opacity 0.3s ease, transform 0.3s ease";
      toast.style.opacity = "0";
      toast.style.transform = "translateX(20px)";
      setTimeout(() => toast.remove(), 320);
    }, 4200);
  };

  // Scroll progress bar & sticky navbar state
  const progressBar = document.getElementById("optiva-scroll-progress");
  const navbar = document.querySelector(".optiva-navbar");
  const onScroll = () => {
    const doc = document.documentElement;
    const scrolled = doc.scrollTop;
    const total = doc.scrollHeight - doc.clientHeight;
    if (progressBar && total > 0) {
      progressBar.style.width = `${Math.min(100, (scrolled / total) * 100)}%`;
    }
    if (navbar) {
      navbar.classList.toggle("scrolled", scrolled > 24);
    }
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Auto-dismiss server Django messages
  document.querySelectorAll(".optiva-toast[data-autodismiss]").forEach((el) => {
    setTimeout(() => {
      el.style.opacity = "0";
      setTimeout(() => el.remove(), 320);
    }, 4500);
  });

  // AJAX Add to Cart forms
  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("form[data-ajax-cart]");
    if (!form) return;
    e.preventDefault();
    const btn = form.querySelector("button[type='submit']");
    const origHtml = btn ? btn.innerHTML : "";
    if (btn) btn.disabled = true;
    try {
      const resp = await fetch(form.action, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": window.optivaGetCookie("csrftoken"),
          Accept: "application/json",
        },
        body: new FormData(form),
      });
      const data = await resp.json();
      if (data.ok) {
        document.querySelectorAll("[data-cart-badge]").forEach((b) => {
          b.textContent = data.cart_count;
          b.classList.remove("d-none");
        });
        window.optivaToast(data.message, "success");
      } else {
        window.optivaToast(data.message || "Could not update bag.", "error");
      }
    } catch {
      form.submit();
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = origHtml;
      }
    }
  });

  // AJAX Wishlist toggles
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-wishlist-toggle]");
    if (!btn) return;
    e.preventDefault();
    const url = btn.getAttribute("data-wishlist-toggle");
    try {
      const resp = await fetch(url, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": window.optivaGetCookie("csrftoken"),
          Accept: "application/json",
        },
      });
      if (resp.redirected) {
        window.location.href = resp.url;
        return;
      }
      const data = await resp.json();
      if (data.ok) {
        btn.classList.toggle("text-danger", data.added);
        const icon = btn.querySelector("i");
        if (icon) {
          icon.classList.toggle("bi-heart-fill", data.added);
          icon.classList.toggle("bi-heart", !data.added);
        }
        document.querySelectorAll("[data-wishlist-badge]").forEach((b) => {
          b.textContent = data.wishlist_count;
          b.classList.toggle("d-none", data.wishlist_count === 0);
        });
        window.optivaToast(data.message, "success");
      }
    } catch {
      window.optivaToast("Please sign in to save items to your wishlist.", "warning");
    }
  });

  // AJAX Newsletter form
  document.querySelectorAll("form[data-newsletter-form]").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const resp = await fetch(form.action, {
          method: "POST",
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            "X-CSRFToken": window.optivaGetCookie("csrftoken"),
            Accept: "application/json",
          },
          body: new FormData(form),
        });
        const data = await resp.json();
        window.optivaToast(data.message, data.ok ? "success" : "error");
        if (data.ok) form.reset();
      } catch {
        form.submit();
      }
    });
  });

  // GSAP + ScrollTrigger reveals (graceful fallback if CDN blocked)
  document.addEventListener("DOMContentLoaded", () => {
    const reveals = document.querySelectorAll(".reveal-up");
    if (window.gsap && window.ScrollTrigger) {
      gsap.registerPlugin(ScrollTrigger);
      reveals.forEach((el, idx) => {
        gsap.to(el, {
          opacity: 1,
          y: 0,
          duration: 0.75,
          delay: (idx % 3) * 0.06,
          ease: "power3.out",
          scrollTrigger: {
            trigger: el,
            start: "top 88%",
            once: true,
          },
        });
      });
    } else {
      reveals.forEach((el) => {
        el.style.opacity = "1";
        el.style.transform = "none";
      });
    }
  });
})();

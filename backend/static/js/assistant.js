/* OPTIVA AI Assistant Client (REST API + Voice Input + Product Cards) */
(function () {
  "use strict";

  function formatRichText(text) {
    const escaped = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
    return escaped
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`(.+?)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br>");
  }

  document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("optiva-ai-form");
    const input = document.getElementById("optiva-ai-input");
    const feed = document.getElementById("optiva-ai-messages");
    const voiceBtn = document.getElementById("optiva-ai-voice");
    const resetBtn = document.getElementById("optiva-ai-reset");
    if (!form || !input || !feed) return;

    const appendMessage = (role, html, provider = "", products = []) => {
      const wrap = document.createElement("div");
      wrap.className = `optiva-msg ${role === "user" ? "optiva-msg-user" : "optiva-msg-assistant"}`;
      wrap.innerHTML = html;
      if (provider && role === "assistant") {
        const meta = document.createElement("div");
        meta.className = "mt-2 small text-secondary";
        meta.style.fontSize = "0.7rem";
        meta.textContent = `Powered by ${provider}`;
        wrap.appendChild(meta);
      }
      feed.appendChild(wrap);

      if (products && products.length) {
        const row = document.createElement("div");
        row.className = "row g-2 mt-1";
        row.style.maxWidth = "92%";
        products.forEach((p) => {
          const col = document.createElement("div");
          col.className = "col-sm-6 col-md-4";
          col.innerHTML = `
            <a href="${p.url}" class="d-block p-2 rounded-3 border text-decoration-none" style="background:rgba(255,255,255,0.04);border-color:rgba(255,255,255,0.12)!important;">
              ${p.image ? `<img src="${p.image}" alt="${p.name}" class="w-100 rounded-2 mb-2" style="height:82px;object-fit:cover;">` : ""}
              <div class="fw-semibold text-white small text-truncate">${p.name}</div>
              <div class="small" style="color:#38bdf8;">${p.price}</div>
            </a>`;
          row.appendChild(col);
        });
        feed.appendChild(row);
      }
      feed.scrollTop = feed.scrollHeight;
    };

    const sendQuery = async (message) => {
      if (!message.trim()) return;
      appendMessage("user", formatRichText(message));
      input.value = "";

      const typing = document.createElement("div");
      typing.className = "optiva-msg optiva-msg-assistant text-secondary";
      typing.textContent = "OPTIVA AI is thinking...";
      feed.appendChild(typing);
      feed.scrollTop = feed.scrollHeight;

      try {
        const resp = await fetch(form.dataset.chatUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": window.optivaGetCookie("csrftoken"),
          },
          body: JSON.stringify({ message }),
        });
        const data = await resp.json();
        typing.remove();
        if (data.ok) {
          appendMessage("assistant", formatRichText(data.reply), data.provider, data.suggested_products);
        } else {
          appendMessage("assistant", data.error || "Unable to process request right now.");
        }
      } catch {
        typing.remove();
        appendMessage("assistant", "Connection interrupted. Please try again.");
      }
    };

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      sendQuery(input.value);
    });

    document.querySelectorAll("[data-ai-prompt]").forEach((btn) => {
      btn.addEventListener("click", () => sendQuery(btn.dataset.aiPrompt));
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", async () => {
        await fetch(resetBtn.dataset.resetUrl, {
          method: "POST",
          headers: { "X-CSRFToken": window.optivaGetCookie("csrftoken") },
        });
        feed.innerHTML = `<div class="optiva-msg optiva-msg-assistant"><strong>New session started.</strong> How can OPTIVA AI help you today?</div>`;
      });
    }

    // Web Speech API voice input
    if (voiceBtn) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        voiceBtn.title = "Voice input not supported in this browser";
        voiceBtn.addEventListener("click", () => {
          window.optivaToast("Voice input requires a Web Speech compatible browser (Chrome/Edge).", "warning");
        });
      } else {
        const recognition = new SpeechRecognition();
        recognition.lang = "en-IN";
        recognition.interimResults = false;
        voiceBtn.addEventListener("click", () => {
          voiceBtn.classList.add("text-info");
          recognition.start();
          window.optivaToast("Listening... speak your OPTIVA question.", "info");
        });
        recognition.onresult = (event) => {
          const transcript = event.results[0][0].transcript;
          input.value = transcript;
          sendQuery(transcript);
        };
        recognition.onend = () => voiceBtn.classList.remove("text-info");
        recognition.onerror = () => {
          voiceBtn.classList.remove("text-info");
          window.optivaToast("Voice capture cancelled or unavailable.", "warning");
        };
      }
    }
  });
})();

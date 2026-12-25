/**
 * ANUJ WAGMORE - PORTFOLIO AI CHATBOT WIDGET
 * Self-mounting floating chat UI connected to FastAPI /chat endpoint.
 */

(function () {
  const MAX_HISTORY_ITEMS = 10;
  const WELCOME_MESSAGE =
    "Hi! I'm Anuj's portfolio assistant. Ask me about his AI/ML projects, skills, open-source contributions, or how to get in touch.";

  function resolveChatEndpoint() {
    if (window.PORTFOLIO_CHATBOT_API_URL) {
      return window.PORTFOLIO_CHATBOT_API_URL;
    }

    const meta = document.querySelector('meta[name="chatbot-api-url"]');
    if (meta && meta.content) {
      return meta.content.trim();
    }

    const host = window.location.hostname;
    const isLocal =
      !host || host === "localhost" || host === "127.0.0.1" || window.location.protocol === "file:";

    return isLocal ? "http://127.0.0.1:8000/chat" : null;
  }

  function createWidgetMarkup() {
    return `
      <div class="chatbot-widget" id="portfolioChatWidget" data-chatbot-mounted="true">
        <button
          type="button"
          class="chatbot-toggle-btn"
          id="chatToggleBtn"
          aria-label="Open Portfolio AI Assistant"
          aria-expanded="false"
          aria-controls="chatPanel"
        >
          <span class="chatbot-toggle-icon" aria-hidden="true">
            <i class="fa-solid fa-robot"></i>
          </span>
          <span class="chatbot-toggle-label">Ask AI</span>
        </button>

        <div
          class="chatbot-panel"
          id="chatPanel"
          role="dialog"
          aria-label="Anuj Wagmore Portfolio AI Assistant"
          aria-hidden="true"
        >
          <header class="chatbot-header">
            <div class="chatbot-header-info">
              <div class="chatbot-avatar" aria-hidden="true">
                <i class="fa-solid fa-brain"></i>
              </div>
              <div class="chatbot-header-text">
                <h2 class="chatbot-title">Anuj's AI Assistant</h2>
                <p class="chatbot-subtitle">
                  <span class="chatbot-status-dot" aria-hidden="true"></span>
                  <span>Ask about him</span>
                </p>
              </div>
            </div>
            <div class="chatbot-header-actions">
              <button
                type="button"
                class="chatbot-icon-btn"
                id="chatClearBtn"
                title="New conversation"
                aria-label="Clear chat"
              >
                <i class="fa-solid fa-rotate-right"></i>
              </button>
              <button
                type="button"
                class="chatbot-icon-btn"
                id="chatCloseBtn"
                title="Close chat"
                aria-label="Close chat"
              >
                <i class="fa-solid fa-xmark"></i>
              </button>
            </div>
          </header>

          <div class="chatbot-messages" id="chatMessages" aria-live="polite"></div>

          <div class="chatbot-suggestions" id="chatSuggestions" aria-label="Suggested questions">
            <button type="button" class="chatbot-chip" data-question="What projects has Anuj built?">Projects</button>
            <button type="button" class="chatbot-chip" data-question="What are Anuj's core AI and ML skills?">Skills</button>
            <button type="button" class="chatbot-chip" data-question="Tell me about Anuj's open-source contributions.">Open Source</button>
            <button type="button" class="chatbot-chip" data-question="How can I contact Anuj or view his LinkedIn?">Contact</button>
          </div>

          <form class="chatbot-form" id="chatForm">
            <input
              type="text"
              id="chatInput"
              class="chatbot-input"
              placeholder="Ask about Anuj's projects, skills..."
              maxlength="1000"
              autocomplete="off"
              required
            />
            <button
              type="submit"
              id="chatSendBtn"
              class="chatbot-send-btn"
              aria-label="Send message"
            >
              <i class="fa-solid fa-paper-plane"></i>
            </button>
          </form>
        </div>
      </div>
    `;
  }

  function appendPlainWithBold(container, text) {
    const boldPattern = /\*\*([^*]+)\*\*/g;
    let lastIndex = 0;
    let match;

    while ((match = boldPattern.exec(text)) !== null) {
      if (match.index > lastIndex) {
        container.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
      }
      const strong = document.createElement("strong");
      strong.textContent = match[1];
      container.appendChild(strong);
      lastIndex = match.index + match[0].length;
    }

    if (lastIndex < text.length) {
      container.appendChild(document.createTextNode(text.slice(lastIndex)));
    }
  }

  function appendFormattedMessage(container, text) {
    const urlPattern = /(https?:\/\/[^\s)<>]+)/g;
    let lastIndex = 0;
    let match;

    while ((match = urlPattern.exec(text)) !== null) {
      if (match.index > lastIndex) {
        appendPlainWithBold(container, text.slice(lastIndex, match.index));
      }

      const rawUrl = match[0];
      const cleanedUrl = rawUrl.replace(/[.,!?;:]+$/, "");
      const trailingPunctuation = rawUrl.slice(cleanedUrl.length);

      const link = document.createElement("a");
      link.href = cleanedUrl;
      link.textContent = cleanedUrl;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      container.appendChild(link);

      if (trailingPunctuation) {
        container.appendChild(document.createTextNode(trailingPunctuation));
      }
      lastIndex = match.index + rawUrl.length;
    }

    if (lastIndex < text.length) {
      appendPlainWithBold(container, text.slice(lastIndex));
    }
  }

  function initPortfolioChatbot() {
    if (!document.getElementById("portfolioChatWidget")) {
      document.body.insertAdjacentHTML("beforeend", createWidgetMarkup());
    }

    const widget = document.getElementById("portfolioChatWidget");
    const toggleBtn = document.getElementById("chatToggleBtn");
    const closeBtn = document.getElementById("chatCloseBtn");
    const clearBtn = document.getElementById("chatClearBtn");
    const panel = document.getElementById("chatPanel");
    const messagesEl = document.getElementById("chatMessages");
    const suggestionsEl = document.getElementById("chatSuggestions");
    const form = document.getElementById("chatForm");
    const input = document.getElementById("chatInput");
    const sendBtn = document.getElementById("chatSendBtn");

    if (!widget || widget.dataset.initialized === "true") {
      return;
    }
    widget.dataset.initialized = "true";

    let history = [];
    let isBusy = false;

    function scrollToBottom() {
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function addMessage(role, text) {
      const bubble = document.createElement("div");
      bubble.className = `chatbot-message ${role}`;
      appendFormattedMessage(bubble, text);
      messagesEl.appendChild(bubble);
      scrollToBottom();
      return bubble;
    }

    function showTyping() {
      const bubble = document.createElement("div");
      bubble.className = "chatbot-message assistant chatbot-typing";
      bubble.setAttribute("aria-label", "Assistant is typing");
      bubble.innerHTML = "<span></span><span></span><span></span>";
      messagesEl.appendChild(bubble);
      scrollToBottom();
      return bubble;
    }

    function setOpen(open) {
      widget.classList.toggle("open", open);
      toggleBtn.setAttribute("aria-expanded", String(open));
      panel.setAttribute("aria-hidden", String(!open));
      if (open) {
        setTimeout(() => input.focus(), 50);
      }
    }

    function setLoading(loading) {
      isBusy = loading;
      input.disabled = loading;
      sendBtn.disabled = loading;
    }

    function resetChat() {
      if (isBusy) return;
      history = [];
      messagesEl.innerHTML = "";
      addMessage("assistant", WELCOME_MESSAGE);
      if (suggestionsEl) {
        suggestionsEl.classList.remove("hidden");
      }
      input.focus();
    }

    async function sendQuestion(rawQuestion) {
      const question = rawQuestion.trim();
      if (!question || isBusy) return;

      addMessage("user", question);
      input.value = "";
      if (suggestionsEl) {
        suggestionsEl.classList.add("hidden");
      }

      const endpoint = resolveChatEndpoint();
      if (!endpoint) {
        addMessage(
          "error",
          "Chatbot backend URL is not configured for production yet. Please run locally or contact Anuj at anujwagmore835@gmail.com."
        );
        return;
      }

      setLoading(true);
      const typingBubble = showTyping();

      try {
        const response = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question: question,
            history: history.slice(-MAX_HISTORY_ITEMS),
          }),
        });

        const data = await response.json().catch(() => null);
        if (!response.ok || !data || typeof data.answer !== "string") {
          const detail = data && data.detail ? data.detail : `HTTP ${response.status}`;
          throw new Error(detail);
        }

        typingBubble.remove();
        addMessage("assistant", data.answer);

        history.push({ role: "user", content: question });
        history.push({ role: "assistant", content: data.answer });
        if (history.length > MAX_HISTORY_ITEMS) {
          history = history.slice(-MAX_HISTORY_ITEMS);
        }
      } catch (err) {
        typingBubble.remove();
        addMessage(
          "error",
          "Sorry, I couldn't reach the chatbot server. Make sure the FastAPI backend is running on http://127.0.0.1:8000."
        );
        console.warn("Portfolio chatbot request failed:", err);
      } finally {
        setLoading(false);
        input.focus();
      }
    }

    addMessage("assistant", WELCOME_MESSAGE);

    toggleBtn.addEventListener("click", () => setOpen(true));
    closeBtn.addEventListener("click", () => setOpen(false));
    clearBtn.addEventListener("click", resetChat);

    if (suggestionsEl) {
      suggestionsEl.addEventListener("click", (event) => {
        const chip = event.target.closest(".chatbot-chip");
        if (!chip) return;
        const prompt = chip.getAttribute("data-question") || chip.textContent;
        sendQuestion(prompt);
      });
    }

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      sendQuestion(input.value);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && widget.classList.contains("open")) {
        setOpen(false);
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initPortfolioChatbot);
  } else {
    initPortfolioChatbot();
  }
})();

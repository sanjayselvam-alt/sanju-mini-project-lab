(() => {
  const $ = (id) => document.getElementById(id);
  const messagesEl = $("messages"), form = $("form"), prompt = $("prompt"), send = $("send");
  const history = [];
  let config = { mode: "demo", retrieval: "bm25", access_key_required: false };

  function bubble(role, content, sources = []) {
    const article = document.createElement("article");
    article.className = "message " + role;
    const who = document.createElement("span");
    who.className = "who";
    who.textContent = role === "assistant" ? "SANJU AI" : "YOU";
    const p = document.createElement("p");
    p.textContent = content;
    article.append(who, p);
    if (sources.length) {
      const details = document.createElement("div");
      details.className = "sources";
      const label = document.createElement("strong");
      label.textContent = "Retrieved sources";
      details.append(label);
      for (const source of sources) {
        const tag = document.createElement("span");
        tag.textContent = source;
        details.append(tag);
      }
      article.append(details);
    }
    messagesEl.append(article);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  async function loadConfig() {
    try {
      const response = await fetch("/api/config", { cache: "no-store" });
      if (!response.ok) throw new Error("Configuration endpoint unavailable");
      config = await response.json();
      const semantic = config.retrieval === "semantic_embeddings";
      const retrievalName = semantic ? "Semantic vectors" : "BM25 local search";
      const modeName = config.mode === "openai_compatible" ? "CHIMK AI · LLM" : semantic ? "Embedding provider" : "Offline";
      $("mode").textContent = modeName + " · " + retrievalName;
      if (config.mode === "openai_compatible") {
        $("mode").classList.add("model");
        $("provider-title").textContent = semantic ? "CHIMK AI gateway · semantic + generative model" : "CHIMK AI gateway · generative model + BM25";
        $("provider-desc").textContent = semantic
          ? "Sanju AI retrieves relevant knowledge with semantic vectors and routes generation through the protected CHIMK AI gateway."
          : "Sanju AI retrieves relevant local notes with BM25, then routes the prompt and context through the protected CHIMK AI gateway.";
      } else {
        $("provider-title").textContent = semantic ? "Semantic embedding retrieval" : "Local BM25 retrieval";
        $("provider-desc").textContent = semantic
          ? "Question and knowledge notes are embedded by the configured provider; answers are retrieved passages, not generated."
          : "No external model or embedding API is called. Local notes are ranked with BM25.";
      }
      if (config.access_key_required) $("access-wrap").classList.remove("hidden");
    } catch {
      $("mode").textContent = "Service unavailable";
      $("provider-desc").textContent = "The server configuration could not be loaded.";
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const content = prompt.value.trim();
    if (!content || send.disabled) return;
    if (content.length > 4000) { bubble("assistant", "Please keep each message under 4,000 characters."); return; }
    history.push({ role: "user", content });
    bubble("user", content);
    prompt.value = "";
    send.disabled = true;
    send.textContent = "Thinking…";
    const placeholder = document.createElement("article");
    placeholder.className = "message assistant pending";
    placeholder.textContent = config.retrieval === "semantic_embeddings" ? "Searching semantic vectors…" : "Searching knowledge…";
    messagesEl.append(placeholder);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    const headers = { "Content-Type": "application/json" };
    const accessKey = $("access-key").value;
    if (accessKey) headers["x-chat-access-key"] = accessKey;
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        credentials: "omit",
        cache: "no-store",
        headers,
        body: JSON.stringify({ messages: history.slice(-12) })
      });
      const data = await response.json().catch(() => ({}));
      placeholder.remove();
      if (!response.ok) throw new Error(data.error || "The chat request failed.");
      if (data.generation_status === "local_fallback") {
        $("mode").textContent = "Local fallback · BM25";
        $("mode").classList.remove("model");
        $("provider-title").textContent = "Local knowledge fallback";
        $("provider-desc").textContent = "The hosted model is unavailable. Sanju AI is showing retrieved local notes instead of an AI-generated response.";
      } else if (data.generation_status === "generated") {
        $("mode").textContent = "CHIMK AI · LLM · " + (data.retrieval || "BM25");
        $("mode").classList.add("model");
      }
      const answerText = data.notice ? data.notice + "\n\n" + data.answer : data.answer;
      history.push({ role: "assistant", content: answerText });
      bubble("assistant", answerText, data.sources || []);
      while (history.length > 12) history.shift();
    } catch (error) {
      placeholder.remove();
      bubble("assistant", error.message || "The server could not be reached. Try again.");
      history.pop();
    } finally {
      send.disabled = false;
      send.textContent = "Send ↗";
      prompt.focus();
    }
  });

  prompt.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  $("clear").addEventListener("click", () => {
    history.length = 0;
    messagesEl.replaceChildren();
    bubble("assistant", "New conversation. Ask about Rust, Cargo, HTTP APIs, SQL, Python, RAG, embeddings, or AI provider security.");
    prompt.focus();
  });

  loadConfig();
})();
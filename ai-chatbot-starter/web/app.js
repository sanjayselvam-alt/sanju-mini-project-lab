const form = document.querySelector("#chat-form");
const prompt = document.querySelector("#prompt");
const messagesEl = document.querySelector("#messages");
const statusEl = document.querySelector("#status");
const sendButton = document.querySelector("#send");
const clearButton = document.querySelector("#clear");
const history = [];

function addMessage(role, content) {
  const article = document.createElement("article");
  article.className = `message ${role}`;
  const label = document.createElement("span");
  label.className = "role";
  label.textContent = role === "user" ? "YOU" : "ASSISTANT";
  const text = document.createElement("p");
  text.textContent = content;
  article.append(label, text);
  messagesEl.append(article);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const content = prompt.value.trim();
  if (!content || content.length > 4000 || sendButton.disabled) return;
  history.push({ role: "user", content });
  addMessage("user", content);
  prompt.value = "";
  sendButton.disabled = true;
  statusEl.textContent = "Waiting for the configured AI provider…";
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: history })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    const answer = String(data.answer || "").trim();
    if (!answer) throw new Error("The provider returned an empty response.");
    history.push({ role: "assistant", content: answer });
    addMessage("assistant", answer);
    statusEl.textContent = "Response received. Messages remain in this browser session only.";
  } catch (error) {
    history.pop();
    statusEl.textContent = error.message || "Could not reach the local chatbot server.";
  } finally {
    sendButton.disabled = false;
    prompt.focus();
  }
});

clearButton.addEventListener("click", () => {
  history.length = 0;
  messagesEl.replaceChildren();
  addMessage("assistant", "Chat cleared. Start a new conversation whenever you're ready.");
  statusEl.textContent = "Conversation cleared from browser memory.";
});
